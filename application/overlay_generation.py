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
import logging
import time

from PIL import Image, ImageDraw

import cupy as cp
import cv2
import numpy as np

logger = logging.getLogger(__name__)

WIDTH = 1280
HEIGHT = 720


def generate_overlay(camera_name: str, filename: str) -> Image.Image:
	"""
	Generate an overlay image with the given camera name and filename.

	Args:
		camera_name (str): The name of the camera.
		filename (str): The filename of the current recording.

	Returns:
		Image.Image: The generated overlay image.

	"""
	# Create a blank image with transparent background
	image = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
	draw = ImageDraw.Draw(image)

	## # Load a font
	## font_path = "arial.ttf"  # Update this path to a valid font file on your system
	font_size = 24
	## font = ImageFont.truetype(font_path, font_size)

	# Get the current timestamp
	year = datetime.datetime.now().strftime("%Y-%m-%d")
	time_string = datetime.datetime.now().strftime("%H:%M:%S")

	# Define text positions
	p = 10  # padding

	# Draw text on the image
	text_color = (255, 255, 255, 255)  # White color
	stroke_color = (0, 0, 0, 255)  # Black color for better visibility
	text_kwargs = {
		"font_size": font_size,
		"fill": text_color,
		"stroke_width": 2,
		"stroke_fill": stroke_color,
	}
	draw.text((p, p), f"{year}", anchor="lt", **text_kwargs)
	draw.text((WIDTH - p, p), f"{time_string}", anchor="rt", **text_kwargs)
	draw.text((WIDTH // 2, p), f"{camera_name}", anchor="mt", **text_kwargs)
	draw.text((WIDTH // 2, HEIGHT - p), f"{filename}", anchor="mb", **text_kwargs)

	return image


def generate_recording_overlays_and_feed_to_alternating_frame_store(
	recording_mask,
	recording_mask_inverse,
	camera_name: str,
	filename: str,
	terminate_event,
):
	"""
	Generate overlay images and feed them to the given frame store.
	"""
	stream = cp.cuda.Stream()
	while not terminate_event.is_set():
		overlay_image = generate_overlay(camera_name, filename)
		# convert overlay_image to cupy array
		with stream:
			overlay_image = cp.asarray(overlay_image)
			alpha = overlay_image[:, :, 3]
			mask = alpha[:, :, np.newaxis] / 255.0
			inverse_mask = 1 - mask
			overlay_image = overlay_image[:, :, :3]  # Remove alpha channel
			overlay_masked = overlay_image * mask
			# convert to uint8
			overlay_masked = overlay_masked.astype(cp.uint8)
			inverse_mask = inverse_mask.astype(cp.uint8)
		stream.synchronize()
		recording_mask.store_frame(overlay_masked)
		recording_mask_inverse.store_frame(inverse_mask)
		logger.info("Stored new overlay frame")
		time.sleep(1 - time.time() % 1)  # wait until the next full second


def generate_test_overlay_and_save():
	"""
	Generate a test overlay and save it as a PNG file.
	"""
	camera_name = "Test Camera"
	filename = "test_recording.mp4"
	overlay_image = generate_overlay(camera_name, filename)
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
			overlay_image = generate_overlay(camera_name, filename)
			# show overlay image with opencv:
			cv2.imshow("Overlay", cv2.cvtColor(np.array(overlay_image), cv2.COLOR_RGBA2BGRA))
			if cv2.waitKey(1) & 0xFF == ord("q"):
				break
			time.sleep(1)
	except KeyboardInterrupt:
		print("Stopped generating overlays.")


if __name__ == "__main__":
	generate_test_overlay_per_second_and_display()
