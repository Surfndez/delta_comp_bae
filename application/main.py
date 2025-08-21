"""
This is the main module for the application.

It will
- Stream the video of multiple cameras
- Output the streams in multiple windows
"""

import asyncio
import base64
import logging
import time

import cv2

from api.cam_streaming import stream_cam_frame

logger = logging.getLogger()
logger.setLevel(logging.INFO)
formatter = logging.Formatter(
	"%(asctime)s.%(msecs)03d %(threadName)s \t%(levelname)s:\t%(message)s",
	datefmt="%Y-%m-%d %H:%M:%S",
)
console_handler = logging.StreamHandler()
console_handler.setFormatter(formatter)
logger.addHandler(console_handler)


def main():
	"""
	Main function to start the application.
	"""
	logger.info("Starting the application...")

	# Initialize video capture for multiple cameras
	camera_ids = [
		0,
	]  # Example camera IDs
	gst_commands = [
		# "v4l2src device=/dev/video0 ! image/jpeg,format=MJPG,width=1280,height=720 ! jpegdec ! videoconvert ! video/x-raw,format=BGR ! appsink max-buffers=1 drop=True",
		"v4l2src device=/dev/video0 ! image/jpeg,format=MJPG,width=1280,height=720 ! jpegdec ! videoconvert ! video/x-raw,format=BGR ! appsink max-buffers=1 drop=True",
	]
	captures = []
	for camera_id, gst_command in zip(camera_ids, gst_commands):
		logger.info(f"Initializing camera {camera_id} with GStreamer command: {gst_command}")
		cap = cv2.VideoCapture(gst_command, cv2.CAP_GSTREAMER)
		captures.append(cap)

	current_second = int(time.time())
	while True:
		frames = []
		for cap in captures:
			erg = cap.read()
			ret, frame = erg
			#print(f"Frame shape: {frame.shape if frame is not None else 'None'}")
			if not ret:
				logger.error("Failed to capture frame from camera.")
				# exit()
				#time.sleep(0.01)
				continue
			frames.append(frame)

		# Display the frames in separate windows
		for i, frame in enumerate(frames):
			cv2.imshow(f"Camera {i}", frame)
		
		if True:  # int(time.time()) != current_second:
			current_second = int(time.time())
			for i, frame in enumerate(frames):
				retval, buffer_img = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
				stored_frame = base64.b64encode(buffer_img).decode("utf-8")
				asyncio.run(stream_cam_frame(f"cam_{i}", stored_frame))

		if cv2.waitKey(1) & 0xFF == ord("q"):
			break

	# Release resources
	for cap in captures:
		cap.release()
	cv2.destroyAllWindows()
	logger.info("Application stopped.")


if __name__ == "__main__":
	main()
