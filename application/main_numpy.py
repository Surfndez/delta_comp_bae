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
import multiprocessing
import queue
import threading
import numpy as np

from nvjpeg import NvJpeg
from nvidia import nvcomp
from nvidia import nvimgcodec
import cupy as cp
import cupyx
import cupyx.scipy.ndimage

import json
from faststream.nats.fastapi import Logger, NatsRouter, NatsBroker

from api.cam_streaming import stream_cam_frame

import namedthreads
namedthreads.patch()

multiprocessing.set_start_method('spawn', force=True)

logger = logging.getLogger()
logger.setLevel(logging.INFO)
formatter = logging.Formatter(
	"%(asctime)s.%(msecs)03d %(threadName)s \t%(levelname)s:\t%(message)s",
	datefmt="%Y-%m-%d %H:%M:%S",
)
console_handler = logging.StreamHandler()
console_handler.setFormatter(formatter)
logger.addHandler(console_handler)

overlay = cv2.imread("overlays/overlay.png",flags=cv2.IMREAD_UNCHANGED)
alpha = overlay[:, :, 3]
mask = alpha[:, :, np.newaxis] / 255.0
inverse_mask = (1 - mask)
overlay = overlay[:, :, :3]  # Remove alpha channel
overlay_masked = overlay * mask

inverse_mask = cp.asarray(inverse_mask)
overlay_masked = cp.asarray(overlay_masked)


TERMINATE = threading.Event()
CURRENT_CAM_STREAM = "none"
CURURRENT_PIP_SETTINGS = {
	"x": 50,
	"y": 50,
	"width": 320,
	"height": 180,
}

video_nodes = [
	"/dev/video0",
	"/dev/video2",
]


MODES = [
	"cam0",
	"cam1",
	"pip",
	"pbp",
]
CURRENT_MODE = 0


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
		if not self.slot_a_active:
			cp.copyto(self.slot_a, frame)
			self.slot_a_active = True
		else:
			cp.copyto(self.slot_b, frame)
			self.slot_a_active = False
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
	global TERMINATE
	cam_index = video_nodes.index(video_node)
	gst_command = f"v4l2src device={video_node} ! image/jpeg,format=MJPG,width=1280,height=720 ! jpegdec ! videoconvert ! video/x-raw,format=BGR ! appsink max-buffers=1 drop=True"
	cap = cv2.VideoCapture(gst_command, cv2.CAP_GSTREAMER)
	cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
	current_second = int(time.time())
	fps = 0
	while not TERMINATE.is_set():
		if int(time.time()) != current_second:
			current_second = int(time.time())
			print(f"FPS {cam_index}:", fps)
			fps = 0
		ret, numpyframe = cap.read()
		fps += 1
		if not ret:
			logger.error("Failed to capture frame from camera.")
			continue

		try:
			start = time.time()
			with frame_store.stream:
				frame = cp.asarray(numpyframe)
				#"""
				frame = frame * inverse_mask
				mid = time.time()
				frame = frame + overlay_masked
				#frame = cv2.addWeighted(frame, 0.5, overlay, 1.0, 0)
				#frame = cv2.add(frame, overlay)
				end = time.time()
				## """
				frame = frame.astype(np.uint8)
				frame_store.store_frame(frame)
		except Exception as e:
			print("Error:", e)
			logger.error(f"Error in overlay processing: {e}")
		

		#if frame_queue.full():
		#	frame_queue.get()
		#frame_queue.put(numpyframe)
	print("Terminating capture thread for", video_node)
	cap.release()


async def async_send_frames(driver_frame):
	global TERMINATE
	#encoder = nvimgcodec.Encoder()

	nj = NvJpeg()
	logger.info("Starting frame sending thread")
	second = int(time.time())
	fps = 0
	length = 0
	encoding = 0
	sending = 0
	nvcomp_codec = nvcomp.Codec(algorithm="Deflate")
	enc = nvimgcodec.Encoder()
	async with NatsBroker(drain_timeout=10, flush_timeout=10, pending_size=1000) as broker:
		while not TERMINATE.is_set():
			fps += 1
			new_second = int(time.time())
			if new_second != second:
				second = new_second
				print(f"Frame sending thread FPS display: {fps}, msg length: {length}, encoding time: {encoding:.4f}s, sending time: {sending:.4f}s")
				fps = 0
				length = 0
				encoding = 0
				sending = 0
			#logger.info("Sending frames")
			if not driver_frame.event.wait(timeout=3):
				continue
			driver_frame.event.clear()
			frames = [driver_frame.get_latest_frame(),]
			for cam_id, frame in enumerate(frames):
				start = time.time()

				frame = cp.asnumpy(frame)
			#	encoded = frame
			#	print(encoded.shape, encoded.nbytes, type(encoded))
				encoded = nj.encode(frame, 80)

			#	cv2.imshow("Web-Stream", frame)
			#	if cv2.waitKey(1) & 0xFF == ord("q"):
			#		break

			#	nvcomp_frame = nvcomp.as_array(frame)
			#	encoded = nvcomp_codec.encode(nvcomp_frame)
			#	encoded = encoded.cpu()

			#	frame = nvimgcodec.as_image(cp.asnumpy(frame))
			#	encoded = enc.encode(frame, "jp2")



				stored_frame = base64.b64encode(encoded).decode("utf-8")
			#	stored_frame = encoded
				encoding += time.time() - start
				#print(type(stored_frame), len(stored_frame))
				start = time.time()
				subject = f"cam_streaming.stream_frame.{cam_id}"
				message = json.dumps({"cam_id": cam_id, "frame": stored_frame})
				length += len(message)
				#message = json.dumps({"cam_id": cam_id, "frame": "dummy_frame"})
				await broker.publish(message, subject=subject)
				sending += time.time() - start
				#print(time.time())
				#asyncio.run(stream_cam_frame(f"cam0", stored_frame))

def deasync_send_frames(*args, **kwargs):
	asyncio.run(async_send_frames(*args, **kwargs))


async def async_subscribe_settings():
	global CURRENT_CAM_STREAM, CURURRENT_PIP_SETTINGS
	logger.info("Starting subscribe settings thread")
	async with NatsBroker() as broker:
		while True:
			await asyncio.sleep(0.1)
			# request cam stream going to the web interface
			erg = await broker.request("", "cam_streaming.get_current_cam_stream")
			erg = erg.raw_message.data.decode()
			if erg != CURRENT_CAM_STREAM:
				logger.info(f"Received new current cam stream: {erg}")
				CURRENT_CAM_STREAM = erg
			
			# request pip settings
			erg = await broker.request("", "cam_settings.get_cam_pip_settings")
			erg = erg.raw_message.data.decode()
			erg = json.loads(erg)
			CURURRENT_PIP_SETTINGS = erg


def deasync_get_subscribe_settings(*args, **kwargs):
	asyncio.run(async_subscribe_settings(*args, **kwargs))


def disaply_driver_frame(driver_frame):
	global TERMINATE
	while not TERMINATE.is_set():
		if not driver_frame.event.wait(timeout=3):
			continue
		driver_frame.event.clear()
		frame = driver_frame.get_latest_frame()
		frame = cp.asnumpy(frame)
		cv2.imshow("Driver Window^2", frame)
		if cv2.waitKey(1) & 0xFF == ord("q"):
			break
	TERMINATE.set()
	cv2.destroyAllWindows()


def main():
	"""
	Main function to start the application.
	"""
	global TERMINATE, CURRENT_MODE
	logger.info("Starting the application...")

	# Initialize video capture for multiple cameras
	camera_ids = [
		0,
		2,
	]  # Example camera IDs
	frame_stores = []
	for camera_id, video_node in zip(camera_ids, video_nodes):

		logger.info(f"Initializing camera {camera_id} with node: {video_node}")
		#capture_frames(video_node, frame_queue)
		frame_store = AlternatingFrameStore((720, 1280, 3))
		frame_stores.append(frame_store)
		threading.Thread(
			target=capture_frames,
			args=(video_node, frame_store),
			name=f"CameraThread-{camera_id}",
		).start()

	driver_frame = AlternatingFrameStore((720, 1280, 3))
	pbp_frame = cp.zeros((720, 1280, 3), dtype=cp.uint8)
	pip_frame = cp.zeros((720, 1280, 3), dtype=cp.uint8)
	current_second = 0
	fps = 0

	threading.Thread(
		target=deasync_send_frames,
		args=(driver_frame,),
		name="DeasyncStreamingThread",
	).start()
	threading.Thread(
		target=disaply_driver_frame,
		args=(driver_frame,),
		name="DisplayDriverFrame-Thread",
	).start()
	threading.Thread(
		target=deasync_get_subscribe_settings,
		args=(),
		name="deasync_get_subscribe_settings-Thread",
		daemon=True,
	).start()


	processing_stream = cp.cuda.Stream()
	idle_time = 0
	while not TERMINATE.is_set():

		idle_start = time.time()
		match CURRENT_CAM_STREAM:
			case "cam0":
				frame_stores[0].event.wait()
			case "cam1":
				frame_stores[1].event.wait()
			case "pip":
				frame_stores[0].event.wait()
			case "pbp":
				frame_stores[0].event.wait()
		idle_time += time.time() - idle_start
		frame_stores[0].event.clear()
		frame_stores[1].event.clear()

		with processing_stream:
			first_frame = frame_stores[0].get_latest_frame()
			second_frame = frame_stores[1].get_latest_frame()

			# get the top half of the combined frame
			h, w, _ = second_frame.shape
			pbp_frame[0:h//2, 0:w, :] = second_frame[0:h//2, 0:w, :]
			# get the bottom half of the combined frame
			pbp_frame[h//2:h, 0:w, :] = first_frame[h//2:h, 0:w, :]
			
			# overlay the second frame as a smaller picture in picture on the first frame
			h, w, _ = second_frame.shape
			pip_h = CURURRENT_PIP_SETTINGS["height"]
			pip_w = CURURRENT_PIP_SETTINGS["width"]
			# x and y are swapped because the frames are in (height, width) format
			x = CURURRENT_PIP_SETTINGS["y"]
			y = CURURRENT_PIP_SETTINGS["x"]
			pip_frame[0:h, 0:w, :] = first_frame[0:h, 0:w, :]
			# scale down the second frame with cp and place it in the top-left corner
			try:
				pip_frame[x:pip_h+x, y:pip_w+y, :] = cupyx.scipy.ndimage.zoom(second_frame, (pip_h/h, pip_w/w, 1), order=1)
			except ValueError:
				# will occur if the CURURRENT_PIP_SETTINGS change during assignment
				pass
			except KeyboardInterrupt:
				break

			match CURRENT_CAM_STREAM:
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
			CURRENT_MODE = (CURRENT_MODE + 1) % len(MODES)
			print("FPS display:", fps)
			print("CURRENT_CAM_STREAM:", CURRENT_CAM_STREAM)
			print("Main loop idle time per second:", idle_time)
			fps = 0
			idle_time = 0

	logger.info("Stopping the application...")
	# Release resources
	TERMINATE.set()
	logger.info("Application stopped.")


if __name__ == "__main__":
	try:
		main()
	except Exception as e:
		logger.exception(f"Application error: {e}")
		logger.info("Stopping the application...")
		TERMINATE.set()
