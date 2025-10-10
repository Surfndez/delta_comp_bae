#!/usr/bin/env python3
"""
This is the main module for the application.

It will
- Stream the video of multiple cameras
- Output one of the streams in a live window
"""

import asyncio
import base64
import json
import logging
import threading
import time

from faststream.nats.fastapi import NatsBroker
from nvjpeg import NvJpeg

import cupy as cp
import cupyx
import cupyx.scipy.ndimage
import cv2
import numpy as np

from overlay_generation import generate_recording_overlays_and_feed_to_alternating_frame_store

# logging setup
logger = logging.getLogger()
logger.setLevel(logging.INFO)
formatter = logging.Formatter(
	"%(asctime)s.%(msecs)03d %(threadName)s \t%(levelname)s:   \t%(message)s",
	datefmt="%Y-%m-%d %H:%M:%S",
)
console_handler = logging.StreamHandler()
console_handler.setFormatter(formatter)
logger.addHandler(console_handler)


# global controls
TERMINATE = threading.Event()
VIDEO_NODES = [
	"/dev/video0",
	"/dev/video2",
]
CAM_STREAMS = [
	"cam0",
	"cam1",
	"pip",
	"pbp",
]
current_cam_stream = "none"
current_pip_settings = {
	"x": 50,
	"y": 50,
	"width": 320,
	"height": 180,
}


# overlay loading and preprocessing
overlay = cv2.imread("overlays/overlay.png", flags=cv2.IMREAD_UNCHANGED)
alpha = overlay[:, :, 3]
mask = alpha[:, :, np.newaxis] / 255.0
inverse_mask = 1 - mask
overlay = overlay[:, :, :3]  # Remove alpha channel
overlay_masked = overlay * mask

inverse_mask = cp.asarray(inverse_mask)
overlay_masked = cp.asarray(overlay_masked)


class AlternatingFrameStore:
	"""
	This class stores frames in two slots and alternates between them.
	The alternation prevents glitches in concurent frame read and write.
	"""

	def __init__(self, size):
		"""
		Initialize the frame store with two empty slots.
		"""
		self.size = size
		self.slot_a = cp.zeros(self.size, dtype=cp.uint8)
		self.slot_b = cp.zeros(self.size, dtype=cp.uint8)
		self.slot_a_active = cp.array(True, dtype=cp.bool_)
		self.stream = cp.cuda.Stream()
		self.event = threading.Event()

	def store_frame(self, frame):
		"""
		Store a new frame in the inactive slot and switch the active slot.
		"""
		with self.stream:
			if not self.slot_a_active:
				cp.copyto(self.slot_a, frame)
				self.slot_a_active = True
			else:
				cp.copyto(self.slot_b, frame)
				self.slot_a_active = False
		self.stream.synchronize()
		self.event.set()

	def get_latest_frame(self):
		"""
		Get the latest stored frame from the active slot.
		"""
		if self.slot_a_active:
			return self.slot_a
		else:
			return self.slot_b


def capture_frames(video_node, frame_store):
	"""
	Capture frames from the video node and put them in the AlternatingFrameStore.
	"""
	cam_index = VIDEO_NODES.index(video_node)
	gst_command = f"v4l2src device={video_node} ! image/jpeg,format=MJPG,width=1280,height=720 ! jpegdec ! \
		videoconvert ! video/x-raw,format=BGR ! appsink max-buffers=1 drop=True"
	cap = cv2.VideoCapture(gst_command, cv2.CAP_GSTREAMER)
	cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
	current_second = 0
	fps = 0
	while not TERMINATE.is_set():
		if int(time.time()) != current_second:
			current_second = int(time.time())
			logger.info(f"FPS {cam_index}: {fps}")
			fps = 0
		ret, numpyframe = cap.read()
		fps += 1
		if not ret:
			logger.error("Failed to capture frame from camera.")
			continue

		try:
			with frame_store.stream:
				frame = cp.asarray(numpyframe)
				frame = frame * inverse_mask
				frame = frame + overlay_masked
				frame = frame.astype(np.uint8)
			frame_store.stream.synchronize()
			frame_store.store_frame(frame)
		except Exception as e:
			logger.error(f"Error in overlay processing: {e}")

	logger.info(f"Terminating capture thread for {video_node}")
	cap.release()


async def async_send_frames(driver_frame, recording_mask, recording_mask_inverse):
	"""
	Asynchronously send frames from the driver_frame store to the NATS broker.
	"""
	nj = NvJpeg()
	logger.info("Starting frame sending thread")
	second = 0
	fps = 0
	idle_time = 0
	length = 0
	encoding = 0
	sending = 0
	stream = cp.cuda.Stream()
	async with NatsBroker(drain_timeout=10, flush_timeout=10, pending_size=1000) as broker:
		while not TERMINATE.is_set():
			fps += 1
			new_second = int(time.time())
			if new_second != second:
				second = new_second
				logger.info(
					f"Frame sending thread FPS display: {fps}, msg length: {length}, \
					encoding time: {encoding:.4f}s, sending time: {sending:.4f}s, idle time: {idle_time:.4f}s",
				)
				fps = 0
				length = 0
				encoding = 0
				sending = 0
				idle_time = 0
			# logger.info("Sending frames")
			start = time.time()
			if not driver_frame.event.wait(timeout=3):
				continue
			driver_frame.event.clear()
			idle_time += time.time() - start
			cam_id = 0
			with stream:
				frame = driver_frame.get_latest_frame()
				mask = recording_mask.get_latest_frame()
				inverse_mask = recording_mask_inverse.get_latest_frame()

				frame = frame * inverse_mask
				frame = frame + mask

				frame = cp.asnumpy(frame)
			stream.synchronize()
			start = time.time()
			# encode frame to jpeg
			encoded = nj.encode(frame, 80)
			stored_frame = base64.b64encode(encoded).decode("utf-8")
			encoding += time.time() - start
			start = time.time()
			subject = f"cam_streaming.stream_frame.{cam_id}"
			message = json.dumps({"cam_id": cam_id, "frame": stored_frame})
			length += len(message)
			await broker.publish(message, subject=subject)
			sending += time.time() - start


def deasync_send_frames(*args, **kwargs):
	"""
	Deasynchronous wrapper for async_send_frames.
	"""
	asyncio.run(async_send_frames(*args, **kwargs))


async def async_subscribe_settings():
	"""
	Asynchronously subscribe to settings updates from the NATS broker.
	"""
	global current_cam_stream, current_pip_settings
	logger.info("Starting subscribe settings thread")
	async with NatsBroker() as broker:
		while True:
			await asyncio.sleep(0.1)
			# request cam stream going to the web interface
			erg = await broker.request("", "cam_streaming.get_current_cam_stream")
			erg = erg.raw_message.data.decode()
			if erg != current_cam_stream:
				logger.info(f"Received new current cam stream: {erg}")
				current_cam_stream = erg

			# request pip settings
			erg = await broker.request("", "cam_settings.get_cam_pip_settings")
			erg = erg.raw_message.data.decode()
			erg = json.loads(erg)
			current_pip_settings = erg


def deasync_get_subscribe_settings(*args, **kwargs):
	"""
	Deasynchronous wrapper for async_subscribe_settings.
	"""
	asyncio.run(async_subscribe_settings(*args, **kwargs))


def display_driver_frame(driver_frame, recording_mask, recording_mask_inverse):
	"""
	Live display the frames from the driver_frame store in a window.
	"""
	time.sleep(1)
	while not TERMINATE.is_set():
		erg = driver_frame.event.wait(timeout=3)
		if not erg:
			logger.warning("Timeout waiting for frame")
			time.sleep(0.5)
			continue
		driver_frame.event.clear()
		frame = driver_frame.get_latest_frame()
		mask = recording_mask.get_latest_frame()
		inverse_mask = recording_mask_inverse.get_latest_frame()
		frame = frame * inverse_mask
		frame = frame + mask
		frame = cp.asnumpy(frame)
		cv2.imshow("Driver Window^2", frame)
		if cv2.waitKey(1) & 0xFF == ord("q"):
			break
	TERMINATE.set()
	cv2.destroyAllWindows()


def main():  # noqa: PLR0912, PLR0915
	"""
	Main function to setup and start the application.
	"""
	logger.info("Starting the application...")

	# Initialize video capture for multiple cameras
	camera_ids = [
		0,
		2,
	]
	frame_stores = []
	for camera_id, video_node in zip(camera_ids, VIDEO_NODES):
		logger.info(f"Initializing camera {camera_id} with node: {video_node}")
		frame_store = AlternatingFrameStore((720, 1280, 3))
		frame_stores.append(frame_store)
		threading.Thread(
			target=capture_frames,
			args=(video_node, frame_store),
			name=f"CameraThread-{camera_id}",
		).start()

	# Initialize the state for main processing loop
	driver_frame = AlternatingFrameStore((720, 1280, 3))
	recording_mask = AlternatingFrameStore((720, 1280, 3))
	recording_mask_inverse = AlternatingFrameStore((720, 1280, 3))
	pbp_frame = cp.zeros((720, 1280, 3), dtype=cp.uint8)
	pip_frame = cp.zeros((720, 1280, 3), dtype=cp.uint8)

	# Start the application threads
	threading.Thread(
		target=deasync_send_frames,
		args=(driver_frame, recording_mask, recording_mask_inverse),
		name="WebStreaming",
		daemon=True,
	).start()
	threading.Thread(
		target=display_driver_frame,
		args=(driver_frame, recording_mask, recording_mask_inverse),
		name="DriverDisplay",
	).start()
	threading.Thread(
		target=deasync_get_subscribe_settings,
		args=(),
		name="SubscribeSettings",
		daemon=True,
	).start()
	threading.Thread(
		target=generate_recording_overlays_and_feed_to_alternating_frame_store,
		args=(recording_mask, recording_mask_inverse, "Camera 0", "recording_cam0.mp4", TERMINATE),
		name="RecordingOverlay",
		daemon=True,
	).start()

	# Main processing loop
	processing_stream = cp.cuda.Stream()
	idle_time = 0
	cuda_sync_time = 0
	current_second = 0
	fps = 0
	frame_stores[0].event.clear()
	frame_stores[1].event.clear()
	while not TERMINATE.is_set():
		idle_start = time.time()
		match current_cam_stream:
			case "cam0":
				sync_event = frame_stores[0].event
			case "cam1":
				sync_event = frame_stores[1].event
			case "pip":
				sync_event = frame_stores[0].event
			case "pbp":
				sync_event = frame_stores[0].event
			case _:
				logger.info("No cam stream selected")
				time.sleep(0.5)
				continue
		if not sync_event.wait(timeout=1):
			logger.warning("Timeout waiting for sync frame in main loop")
			continue
		idle_time += time.time() - idle_start
		frame_stores[0].event.clear()
		frame_stores[1].event.clear()

		with processing_stream:
			first_frame = frame_stores[0].get_latest_frame()
			second_frame = frame_stores[1].get_latest_frame()

			# get the top half of the combined frame
			h, w, _ = second_frame.shape
			pbp_frame[0 : h // 2, 0:w, :] = second_frame[0 : h // 2, 0:w, :]
			# get the bottom half of the combined frame
			pbp_frame[h // 2 : h, 0:w, :] = first_frame[h // 2 : h, 0:w, :]

			# overlay the second frame as a smaller picture in picture on the first frame
			h, w, _ = second_frame.shape
			pip_h = current_pip_settings["height"]
			pip_w = current_pip_settings["width"]
			# x and y are swapped because the frames are in (height, width) format
			x = current_pip_settings["y"]
			y = current_pip_settings["x"]
			pip_frame[0:h, 0:w, :] = first_frame[0:h, 0:w, :]
			# scale down the second frame with cp and place it in the top-left corner
			try:
				pip_frame[x : pip_h + x, y : pip_w + y, :] = cupyx.scipy.ndimage.zoom(
					second_frame,
					(pip_h / h, pip_w / w, 1),
					order=1,
				)
			except ValueError:
				# will occur if the current_pip_settings change during assignment
				pass
			except KeyboardInterrupt:
				break

		start = time.time()
		processing_stream.synchronize()
		cuda_sync_time += time.time() - start

		match current_cam_stream:
			case "cam0":
				frame = first_frame
			case "cam1":
				frame = second_frame
			case "pip":
				frame = pip_frame
			case "pbp":
				frame = pbp_frame
			case _:
				frame = None

		if frame is not None:
			driver_frame.store_frame(frame)

		fps += 1
		new_second = int(time.time())
		if new_second != current_second:
			current_second = new_second
			logger.info(
				f"Main loop statistics: FPS: {fps} idle time: {idle_time:.4f}s, \
				cuda sync time: {cuda_sync_time:.4f}s",
			)
			logger.info(f"current_cam_stream: {current_cam_stream}")
			fps = 0
			idle_time = 0
			cuda_sync_time = 0

	logger.info("Stopping the application...")
	# Release resources
	TERMINATE.set()
	logger.info("Application stopped.")


if __name__ == "__main__":
	try:
		main()
	except Exception:
		logger.exception("Application error:")
	finally:
		logger.info("Stopping the application...")
		TERMINATE.set()
