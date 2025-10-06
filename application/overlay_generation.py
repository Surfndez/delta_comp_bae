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
import numpy as np

from PIL import Image, ImageDraw, ImageFont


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
	image = Image.new("RGBA", (WIDTH, HEIGHT), (128, 128, 128, 255))
	draw = ImageDraw.Draw(image)

	## # Load a font
	## font_path = "arial.ttf"  # Update this path to a valid font file on your system
	font_size = 24
	fs = font_size
	## font = ImageFont.truetype(font_path, font_size)

	# Get the current timestamp
	year = datetime.datetime.now().strftime("%Y-%m-%d")
	time_string = datetime.datetime.now().strftime("%H:%M:%S")

	# Define text positions
	padding = 10
	p = padding
	o = font_size + 5  # offset between lines
	timestamp_position = (padding, padding)
	camera_name_position = (padding, padding + font_size + 5)
	filename_position = (padding, padding + 2 * (font_size + 5))

	# Draw text on the image
	text_color = (255, 255, 255, 128)  # White color
	stroke_color = (0, 0, 0, 128)    # Black color for better visibility
	text_kwargs = {
		"font_size": font_size,
		"fill": text_color,
		"stroke_width": 2,
		"stroke_fill": stroke_color,
	}
	draw.text((p, p), f"{year}", anchor="lt", **text_kwargs)
	draw.text((WIDTH - p, p), f"{time_string}", anchor="rt", **text_kwargs)
	draw.text((WIDTH//2, p), f"{camera_name}", anchor="mt", **text_kwargs)
	draw.text((WIDTH//2, HEIGHT-p), f"{filename}", anchor="mb", **text_kwargs)

	return image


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
	import time
	import cv2

	camera_name = "Test Camera"
	filename = "test_recording.mp4"

	try:
		while True:
			overlay_image = generate_overlay(camera_name, filename)
			# show overlay image with opencv:
			cv2.imshow("Overlay", cv2.cvtColor(np.array(overlay_image), cv2.COLOR_RGBA2BGRA))
			if cv2.waitKey(1) & 0xFF == ord('q'):
				break
			time.sleep(1)
	except KeyboardInterrupt:
		print("Stopped generating overlays.")


if __name__ == "__main__":
	generate_test_overlay_per_second_and_display()
