#!/usr/bin/env python3
"""
Test script to capture video using OpenCV with GStreamer pipeline.
"""

import cv2

# GStreamer pipeline for videotestsrc
gst_pipeline = "videotestsrc ! video/x-raw,format=BGR,width=640,\
	height=480,framerate=30/1 ! appsink"
#print(cv2.getBuildInformation())


def main():
	"""
	Capture video and show frames in an output window.
	"""
	# OpenCV VideoCapture using GStreamer pipeline
	cap = cv2.VideoCapture(gst_pipeline, cv2.CAP_GSTREAMER)

	if not cap.isOpened():
		print("ERROR: Unable to open GStreamer pipeline.")
		return

	while True:
		ret, frame = cap.read()
		if not ret:
			print("ERROR: Unable to read frame from pipeline.")
			break

		cv2.imshow("GStreamer Videotestsrc", frame)
		if cv2.waitKey(1) & 0xFF == 27:  # ESC key to exit
			break

	cap.release()
	cv2.destroyAllWindows()


if __name__ == "__main__":
	main()
