#!/usr/bin/env python3

"""
This script is used to generate the dynamic overlays in this project.
This is currently used when the camera streams are recorded.

Following information will be shown:

- Timestamp
- Camera name
- Filename of the current recording
"""

import datetime
import math
import logging
import time

from dataclasses import dataclass
from PIL import Image, ImageDraw, ImageFont

import cupy as cp
import cv2
import numpy as np
import cupyx.scipy.ndimage

logger = logging.getLogger(__name__)

WIDTH = 1280
HEIGHT = 720


@dataclass
class StaticOverlay:
	"""
	A mostly static overlay image with its corresponding masks for blending.
	It will only update verry occasionally and therefor doesn't need explicit update synchronization with other tasks.
	"""
	mask: cp.ndarray = cp.zeros((WIDTH, HEIGHT, 3), dtype=cp.float16)
	inverse_mask: cp.ndarray = cp.zeros((WIDTH, HEIGHT, 3), dtype=cp.float16)


def unit_vector(x1: float, y1: float, x2: float, y2: float) -> tuple[float, float]:
	"""Compute the unit vector from point (x1, y1) to point (x2, y2).

	Args:
		x1 (float): X-coordinate of the starting point.
		y1 (float): Y-coordinate of the starting point.
		x2 (float): X-coordinate of the ending point.
		y2 (float): Y-coordinate of the ending point.

	Returns:
		tuple[float, float]: Unit vector (ux, uy) in the direction from (x1, y1) to (x2, y2).
	"""
	# Step 1: Compute the direction vector from tail (x1, y1) to tip (x2, y2)
	dx = x2 - x1
	dy = y2 - y1

	# Step 2: Compute the length (magnitude) of this vector
	length = math.hypot(dx, dy)  # Equivalent to sqrt(dx**2 + dy**2)

	# Step 3: Normalize the direction vector to get the unit vector
	ux = dx / length
	uy = dy / length

	# Step 4: Return the unit vector as a tuple
	return ux, uy

def perpendicular_vector(ux: float, uy: float) -> tuple[float, float]:
	"""Compute the vector perpendicular to a given unit vector, rotated 90 degrees counterclockwise.

	Args:
		ux (float): X-component of the unit vector.
		uy (float): Y-component of the unit vector.

	Returns:
		tuple[float, float]: Perpendicular unit vector (-uy, ux).
	"""

	# Rotating the direction vector 90 degrees counterclockwise:
	# (ux, uy) --> (-uy, ux)
	return -uy, ux

def calculate_arrow_polygon(
	x1: float,
	y1: float,
	x2: float,
	y2: float,
	arrowhead_height: int,
	tail_thickness: int,
) -> tuple[tuple[int, int], ...]:
	"""
	Calculates the 7-point polygon representing an arrow with a rectangular tail
	and equilateral triangle head.

	Args:
		x1: Tail center x-coordinate.
		y1: Tail center y-coordinate.
		x2: Arrow tip x-coordinate.
		y2: Arrow tip y-coordinate.
		arrowhead_height: Height of the equilateral triangle arrowhead.
		tail_thickness: Width of the rectangular tail.

	Returns:
		A tuple of 7 (x, y) points forming the arrow polygon.
	"""
	# Step 1: Get unit direction vector and perpendicular vector
	ux, uy = unit_vector(x1, y1, x2, y2)
	px, py = perpendicular_vector(ux, uy)

	# Step 2: Base of the triangle is arrowhead_height units back from tip
	# This is also the middle point of rectangle's side touching the triangle
	base_cx = x2 - arrowhead_height * ux
	base_cy = y2 - arrowhead_height * uy

	# Step 3: Calculate Triangle base width
	# h = √3/2 * a --> a = 2*h/√3 --> a/2 = h/√3
	tri_base_half_width = arrowhead_height / math.sqrt(3)

	# Step 4: Tail rectangle corners: points 1 and 2
	tail_half = tail_thickness / 2
	p1 = (x1 + px * tail_half, y1 + py * tail_half)
	p2 = (x1 - px * tail_half, y1 - py * tail_half)

	# Step 5: Tail rectangle corners: points 3 and 7
	# We calculate them from the middle point between those two points that is also
	# the mid-point of the triangle's base.
	p3 = (base_cx - px * tail_half, base_cy - py * tail_half)
	p7 = (base_cx + px * tail_half, base_cy + py * tail_half)

	# Step 6: Triangle base points
	p4 = (base_cx - px * tri_base_half_width, base_cy - py * tri_base_half_width)
	p6 = (base_cx + px * tri_base_half_width, base_cy + py * tri_base_half_width)

	# Point 5 is just the user input
	p5 = (x2, y2)

	# Step 7: Convert points from float to int and return the polygon
	return tuple(map(
		lambda p: (int(round(p[0])), int(round(p[1]))),
		[p1, p2, p3, p4, p5, p6, p7],
	))


def pillow_image_to_masks(image_cp: cp.ndarray) -> tuple[cp.ndarray, cp.ndarray]:
	"""
	Convert a Pillow RGBA image to cupy masks for blending.
	"""
	#stream = cp.cuda.Stream()
	#with stream:
	
	# convert RGBA to GBRA
	image_cp = image_cp[:, :, [2, 1, 0, 3]]  # RGBA to BGRA
	alpha = image_cp[:, :, 3]
	mask = alpha[:, :, cp.newaxis] # / 255.0
	image_cp = image_cp[:, :, :3]  # Remove alpha channel
	inverse_mask = cp.ones((720, 1280, 3), dtype=cp.float16)
	inverse_mask -= mask
	#inverse_mask = inverse_mask / 255.0  # divide another time by 255 to directly apply to frame
	mask = image_cp  * (1 - inverse_mask)

	#stream.synchronize()

	return mask, inverse_mask


def generate_annotation_overlay(static_overlay: StaticOverlay, overlay_settings: list):
	"""
	Generate a static annotation overlay image with its masks.

	Returns:
		StaticOverlay: The generated static overlay with masks.

	"""
	anti_aliasing_factor = 4
	aaf = anti_aliasing_factor
	# Create a blank image with transparent background
	image = Image.new("RGBA", (WIDTH*aaf, HEIGHT*aaf), (0, 0, 0, 0))
	draw = ImageDraw.Draw(image, mode="RGBA")
	draw.fontmode = "L"
	#draw.font = font

	for element in overlay_settings:
		e = element
		match element["type"]:
			case "line":
				draw.line([p*aaf for p in element["points"]], fill=element["stroke"], width=element["strokeWidth"]*aaf)
			case "text":
				font = ImageFont.truetype("OpenSans-Regular.ttf", e["fontSize"]*aaf)
				draw.text((e["x"]*aaf, e["y"]*aaf), e["text"], fill=e["fill"], font_size=e["fontSize"]*aaf, font=font)
				#draw.text((e["x"], e["y"]), e["text"], fill=(0, 0, 0, 255), font_size=e["fontSize"], stroke_width=0)  # , font=font)
			case "arrow":
				polygon = calculate_arrow_polygon(
					x1=element["points"][0]*aaf,
					y1=element["points"][1]*aaf,
					x2=element["points"][2]*aaf,
					y2=element["points"][3]*aaf,
					arrowhead_height=int(5+ e["strokeWidth"]*aaf * 2.5),
					tail_thickness=e["strokeWidth"]*aaf,
				)
				draw.polygon(polygon, fill=element["fill"])

	start = time.time()
	#image = image.resize((WIDTH, HEIGHT))
	stream = cp.cuda.Stream()
	with stream:
		image_cp = cp.asarray(image)
		image_cp = image_cp / cp.array(255.0, dtype=cp.float16)
		if aaf>1:
			image_cp = image_cp.reshape((HEIGHT, aaf, WIDTH, aaf, 4)).mean(axis=(1, 3))		

		mask, inverse_mask = pillow_image_to_masks(image_cp)

		cp.copyto(static_overlay.mask, mask)
		cp.copyto(static_overlay.inverse_mask, inverse_mask)
		cp.get_default_memory_pool().free_all_blocks()
	stream.synchronize()
	print("Total overlay generation took {:.3f} seconds".format(time.time() - start))


def generate_recording_overlay(camera_name: str, filename: str) -> Image.Image:
	"""
	Generate an overlay image with the given camera name and filename.

	Args:
		camera_name (str): The name of the camera.
		filename (str): The filename of the current recording.

	Returns:
		Image.Image: The generated overlay image.

	"""
	# Create a blank image with transparent background
	anti_aliasing_factor = 1
	aaf = anti_aliasing_factor
	image = Image.new("RGBA", (WIDTH*aaf, HEIGHT*aaf), (0, 0, 0, 0))
	draw = ImageDraw.Draw(image)

	## # Load a font
	## font_path = "arial.ttf"  # Update this path to a valid font file on your system
	font_size = 20
	font = ImageFont.truetype("OpenSans-Regular.ttf", font_size*aaf)

	# Get the current timestamp
	year = datetime.datetime.now().strftime("%Y-%m-%d")
	time_string = datetime.datetime.now().strftime("%H:%M:%S")

	# Define text positions
	p = 10*aaf  # padding

	# Draw text on the image
	text_color = (255, 255, 255, 255)  # White color
	stroke_color = (0, 0, 0, 255)  # Black color for better visibility
	text_kwargs = {
		"font_size": font_size*aaf,
		"fill": text_color,
		"stroke_width": 2*aaf,
		"stroke_fill": stroke_color,
		"font": font,
	}
	draw.text((p, p), f"{year}", anchor="lt", **text_kwargs)
	draw.text((WIDTH*aaf - p, p), f"{time_string}", anchor="rt", **text_kwargs)
	draw.text((WIDTH*aaf // 2, p), f"{camera_name}", anchor="mt", **text_kwargs)
	draw.text((WIDTH*aaf // 2, HEIGHT*aaf - p), f"{filename}", anchor="mb", **text_kwargs)

	#draw.line((10*aaf, 10*aaf, 100*aaf, 100*aaf), fill="#0f0", width=2*aaf)

	#image = image.resize((WIDTH, HEIGHT))

	return image


def generate_recording_overlays_and_feed_to_alternating_frame_store(
	recording_mask,
	recording_mask_inverse,
	button_settings,
	RECORDING_OVERLAY_UPDATE_EVENT,
	terminate_event,
):
	"""
	Generate overlay images and feed them to the given frame store.
	"""
	stream = cp.cuda.Stream()
	while not terminate_event.is_set():
		if button_settings["recording"]:
			if not filename:
				filename = f'rec_{datetime.datetime.utcnow().strftime("%Y-%m-%d_%H-%M-%S")}.mp4'
				button_settings["recording_filename"] = filename
		else:
			filename = ""
			button_settings["recording_filename"] = filename
		cam = button_settings["current_web_stream"]
		overlay_image = generate_recording_overlay(cam, filename)
		# convert overlay_image to cupy array
		with stream:
			image_cp = cp.asarray(overlay_image)
			image_cp = image_cp / 255.0
			image_cp = image_cp.astype(cp.float16)
			overlay_masked, inverse_mask = pillow_image_to_masks(image_cp)
		stream.synchronize()
		recording_mask.store_frame(overlay_masked)
		recording_mask_inverse.store_frame(inverse_mask)
		logger.info("Stored new overlay frame")
		if RECORDING_OVERLAY_UPDATE_EVENT.is_set():
			RECORDING_OVERLAY_UPDATE_EVENT.clear()
		RECORDING_OVERLAY_UPDATE_EVENT.wait(1 - time.time() % 1)  # wait until the next full second or update event


def generate_test_overlay_and_save():
	"""
	Generate a test overlay and save it as a PNG file.
	"""
	camera_name = "Test Camera"
	filename = "test_recording.mp4"
	overlay_image = generate_recording_overlay(camera_name, filename)
	overlay_image.save("test_overlay.png")
	print("Test overlay saved as 'test_overlay.png'")


def generate_test_overlay_per_second_and_display():
	"""
	Generate a test overlay every second and display it.
	"""
	camera_name = "Test Camera"
	filename = "test_recording.mp4"

	try:
		while True:
			overlay_image = generate_recording_overlay(camera_name, filename)
			# show overlay image with opencv:
			cv2.imshow("Overlay", cv2.cvtColor(np.array(overlay_image), cv2.COLOR_RGBA2BGRA))
			if cv2.waitKey(1) & 0xFF == ord("q"):
				break
			time.sleep(1)
	except KeyboardInterrupt:
		print("Stopped generating overlays.")


if __name__ == "__main__":
	generate_test_overlay_and_save()
	#generate_test_overlay_per_second_and_display()
