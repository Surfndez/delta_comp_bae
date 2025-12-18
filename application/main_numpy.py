#!/usr/bin/env python3
"""

# tag::description[]
`main_numpy.py` is the main module for the application.

It will:

- Record the stream of multiple cameras
- Apply a cunfigurable overlay over the camera streams
- Generate a new PIP and PBP stream
- Output one of the streams in a live window
- Stream the selected stream to a web interface via NATS

# end::description[]

# tag::usage[]
# to start the main_numpy.py application, run:
cd application
python3 main_numpy.py
# end::usage[]
"""

import namedthreads
namedthreads.patch()

import asyncio
import base64
import json
import logging
import math
import os
import threading
import time

from faststream.nats.fastapi import NatsBroker
from nvjpeg import NvJpeg

import cupy as cp
import cupyx
import cupyx.scipy.ndimage
import cv2
import nats
import numpy as np
import websockets.asyncio.client

from overlay_generation import generate_recording_overlays_and_feed_to_alternating_frame_store, StaticOverlay, generate_annotation_overlay
from video_recording import VideoRecorder
from settings import VIDEO_NODES, CAM_STREAMS, AVAILABLE_CAM_STREAMS, BRIGHTNESS_STEPS

import sys
sys.setswitchinterval(0.001)

# logging setup
logger = logging.getLogger()
logger.setLevel(logging.WARNING)
formatter = logging.Formatter(
	"%(asctime)s.%(msecs)03d %(threadName)s \t%(levelname)s:   \t%(message)s",
	datefmt="%Y-%m-%d %H:%M:%S",
)
console_handler = logging.StreamHandler()
console_handler.setFormatter(formatter)
logger.addHandler(console_handler)


# global controls
TERMINATE = threading.Event()
RECORDING_OVERLAY_UPDATE_EVENT = threading.Event()

current_web_stream = "video0"
current_pip_settings = {
	"x": 50,
	"y": 50,
	"width": 320,
	"height": 180,
	"main_cam": VIDEO_NODES[0],
	"sub_cam": VIDEO_NODES[1],
}
current_pbp_settings = {
	"y_top": 50,
	"height_top": 320,
	"y_bottom": 25,
	"main_cam": VIDEO_NODES[0],
	"sub_cam": VIDEO_NODES[1],
}
temporary_web_settings = {
}
frame_display_delay = 0
button_settings = {
	"show_overlays": True,
	"current_brighness_step": 0,
	"zoom_level": 1,
	"zoom_center_x": 640,
	"zoom_center_y": 360,
	"invert_colors": False,
	"recording": False,
	"current_web_stream": current_web_stream,
}


# overlay loading and preprocessing
annotation_overlays = []
for i, node in enumerate(VIDEO_NODES):
	overlay_masked = cp.zeros((720, 1280, 3), dtype=cp.float16)
	inverse_mask = cp.zeros((720, 1280, 3), dtype=cp.float16)
	overlay = StaticOverlay(mask=overlay_masked, inverse_mask=inverse_mask)
	annotation_overlays.append(overlay)

temporary_annotation_overlay = StaticOverlay(mask=cp.zeros((720, 1280, 3), dtype=cp.float16), inverse_mask=cp.ones((720, 1280, 3), dtype=cp.float16))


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
		self.slot_a = cp.zeros(self.size, dtype=cp.float16)
		self.slot_b = cp.zeros(self.size, dtype=cp.float16)
		self.slot_a_active = cp.array(True, dtype=cp.bool_)
		self.stream = cp.cuda.Stream()
		self.event_generated = 0
		self.condition = threading.Condition()
		self.async_condition = asyncio.Condition()
		self.count = 0

	def store_frame(self, frame):
		"""
		Store a new frame in the inactive slot and switch the active slot.
		"""
		with self.stream:
			if not self.slot_a_active:
				cp.copyto(self.slot_a, frame)
			else:
				cp.copyto(self.slot_b, frame)
		#self.stream.synchronize()  # first finish to copy the new frame ...
		thread = threading.Thread(target=self.stream.synchronize)
		thread.start()
		thread.join()

		with self.stream:
			if not self.slot_a_active:
				self.slot_a_active = True
			else:
				self.slot_a_active = False
		self.stream.synchronize()  # ... then switch the active slot

		self.event_generated = time.perf_counter()
		self.count = (self.count + 1) % 256
		with self.condition:
			self.condition.notify_all()
		async def notify_async():
			async with self.async_condition:
				self.async_condition.notify_all()
		try:
			asyncio.get_running_loop().run_until_complete(notify_async())
		except RuntimeError:
			asyncio.run(notify_async())

	def get_latest_frame(self):
		"""
		Get the latest stored frame from the active slot.
		"""
		if self.slot_a_active:
			return self.slot_a
		else:
			return self.slot_b
	
	def wait_for_new_frame(self, last_frame=None, timeout=1):
		"""
		Wait for a new frame to be stored.
		"""
		if last_frame != None and self.count != last_frame:
			return True
		with self.condition:
			return self.condition.wait(timeout=timeout)


def capture_frames(video_node, frame_store):
	"""
	Capture frames from the video node and put them in the AlternatingFrameStore.
	"""
	cam_index = VIDEO_NODES.index(video_node)
	gst_command = f"v4l2src device=/dev/{video_node} ! image/jpeg,format=MJPG,width=1280,height=720 ! jpegdec ! \
		videoconvert ! video/x-raw,format=BGR ! appsink max-buffers=1 drop=True"
	if video_node != "video4":
		gst_command = f"v4l2src device=/dev/{video_node} ! \
			video/x-raw,format=NV12 ! \
			videoscale ! video/x-raw,width=1280,height=720 ! \
			videoconvert ! \
			video/x-raw,format=BGR ! appsink max-buffers=1 drop=True"
	cap = cv2.VideoCapture(gst_command, cv2.CAP_GSTREAMER)
	cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
	current_second = 0
	capturing_time = 0
	processing_time = 0
	fps = 0
	overlay = annotation_overlays[cam_index]
	while not TERMINATE.is_set():
		if int(time.time()) != current_second:
			current_second = int(time.time())
			logger.info(f"FPS {cam_index}: {fps}, capturing_time: {capturing_time:.4f}s, processing_time: {processing_time:.4f}s")
			fps = 0
			capturing_time = 0
			processing_time = 0
		start = time.time()
		ret, numpyframe = cap.read()
		capturing_time += time.time() - start
		fps += 1
		if not ret:
			logger.error("Failed to capture frame from camera.")
			continue
		start = time.time()
		try:
			with frame_store.stream:
				frame = cp.asarray(numpyframe)
				frame = frame / cp.array(255.0, dtype=cp.float16)
				if button_settings["invert_colors"]:
					frame = 1.0 - frame
				if not video_node in temporary_web_settings.keys():
					active_overlay = overlay
				else:
					active_overlay = temporary_annotation_overlay
				if button_settings["show_overlays"]:
					frame = frame * active_overlay.inverse_mask
					frame = frame + active_overlay.mask
			frame_store.stream.synchronize()
			frame_store.store_frame(frame)
		except Exception as e:
			logger.error(f"Error in overlay processing: {e}")
		processing_time = time.time() - start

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
	max_fps = 30
	even = False
	#async with NatsBroker(drain_timeout=10, flush_timeout=10, pending_size=1000) as broker:
	async with websockets.asyncio.client.connect("ws://127.0.0.1:8888/video_ws", ping_timeout=None) as websocket:
		while not TERMINATE.is_set():
			new_second = int(time.time())
			if new_second != second:
				second = new_second
				logger.info((
					f"Frame sending thread FPS display: {fps}, msg length: {length}, "
					f"encoding time: {encoding:.4f}s, sending time: {sending:.4f}s, idle time: {idle_time:.4f}s"
				))
				fps = 0
				length = 0
				encoding = 0
				sending = 0
				idle_time = 0
			# logger.info("Sending frames")
			start = time.time()
			with driver_frame.condition:
				if not driver_frame.condition.wait(timeout=0.25):
					await asyncio.sleep(0.001)
					continue
			#async with driver_frame.async_condition:
			#	if not await driver_frame.async_condition.wait():
			#		continue
			idle_time += time.time() - start
			if fps >= max_fps:
				even = False  # send the next frame afte hitting max_fps
				continue
			even = not even
			if not even:
				continue
			fps += 1
			cam_id = 0
			with stream:
				frame = driver_frame.get_latest_frame()
				mask = recording_mask.get_latest_frame()
				inverse_mask = recording_mask_inverse.get_latest_frame()

				frame = frame * inverse_mask
				frame = frame + mask
				frame = frame * 255
				frame = frame.astype(cp.uint8)
				frame = cp.asnumpy(frame)
			stream.synchronize()
			start = time.time()
			# encode frame to jpeg
			encoded = nj.encode(frame, 80)
			#stored_frame = base64.b64encode(encoded).decode("utf-8")
			encoding += time.time() - start
			start = time.time()
			#subject = f"cam_streaming.stream_frame.{cam_id}"
			#message = json.dumps({"cam_id": cam_id, "frame": stored_frame})
			#length += len(message)
			#await broker.publish(message, subject=subject)
			await websocket.send(encoded)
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
	global current_web_stream, current_pip_settings, temporary_web_settings, current_pbp_settings
	logger.info("Starting subscribe settings thread")
	
	async with NatsBroker() as broker:
		#while True:
		#await asyncio.sleep(0.01)
		# request cam stream going to the web interface
		erg = await broker.request("", "cam_streaming.get_current_cam_stream")
		erg = erg.raw_message.data.decode()
		if erg != current_web_stream and erg != "none":
			logger.info(f"Received new current cam stream: {erg}")
			current_web_stream = erg
			button_settings["current_web_stream"] = erg

		# request pip settings
		erg = await broker.request("", "cam_settings.get_cam_pip_settings")
		erg = erg.raw_message.data.decode()
		erg = json.loads(erg)
		current_pip_settings = erg

		# request pbp settings
		erg = await broker.request("", "cam_settings.get_cam_pbp_settings")
		erg = erg.raw_message.data.decode()
		erg = json.loads(erg)
		current_pbp_settings = erg

		# request temporary settings
		erg = await broker.request("", "cam_settings.get_temporary_settings")
		erg = erg.raw_message.data.decode()
		erg = json.loads(erg)
		temporary_web_settings = erg
		for video_node in VIDEO_NODES:
			if video_node in temporary_web_settings.keys():
				#logger.info(f"Temporary overlay active for {video_node}")
				generate_annotation_overlay(temporary_annotation_overlay, temporary_web_settings[video_node])

		for video_node in VIDEO_NODES:
			# request annotation overlay for each camera
			erg = await broker.request({"cam": video_node}, f"cam_settings.get_cam_overlay")
			erg = erg.raw_message.data.decode()
			overlay_data = json.loads(erg)
			print(f"got overlay for cam {video_node}: {overlay_data}")
			generate_annotation_overlay(annotation_overlays[VIDEO_NODES.index(video_node)], overlay_data)
		await asyncio.sleep(1)
	
	nc = await nats.connect("nats://127.0.0.1:4222")
	async def handle_set_cam_overlay(msg):
		subject = msg.subject
		reply = msg.reply
		data = msg.data.decode()
		print("Received a message on '{subject} {reply}': {data}".format(
			subject=subject, reply=reply, data=data))
		overlay_data = json.loads(data)
		video_node = overlay_data["cam"]
		generate_annotation_overlay(annotation_overlays[VIDEO_NODES.index(video_node)], overlay_data["overlay"])
	sub = await nc.subscribe("cam_settings.set_cam_overlay", cb=handle_set_cam_overlay)

	async def handle_subscribe_cam_stream(msg):
		global current_web_stream
		current_web_stream = json.loads(msg.data.decode())["stream"]
		button_settings["current_web_stream"] = current_web_stream
		logger.info(f"Received new current cam stream: {current_web_stream}")
	sub = await nc.subscribe("cam_streaming.subscribe_cam_stream", cb=handle_subscribe_cam_stream)

	async def handle_set_temporary_settings(msg):
		global temporary_web_settings
		temporary_web_settings = json.loads(msg.data.decode())
		for video_node in VIDEO_NODES:
			if video_node in temporary_web_settings.keys():
				#logger.info(f"Temporary overlay active for {video_node}")
				start = time.time()
			#	generate_annotation_overlay(temporary_annotation_overlay, temporary_web_settings[video_node])
				#print(f"Temporary overlay generation time: {time.time() - start:.4f}s")
				threading.Thread(
					target=generate_annotation_overlay,
					args=(temporary_annotation_overlay, temporary_web_settings[video_node]),
				).start()
	sub = await nc.subscribe("cam_settings.set_temporary_settings", cb=handle_set_temporary_settings)


	while not TERMINATE.is_set():
		await asyncio.sleep(0.1)
	print("async_subscribe_settings done...")


def deasync_get_subscribe_settings(*args, **kwargs):
	"""
	Deasynchronous wrapper for async_subscribe_settings.
	"""
	asyncio.run(async_subscribe_settings(*args, **kwargs))


def display_driver_frame(driver_frame, recording_mask, recording_mask_inverse):
	"""
	Live display the frames from the driver_frame store in a window.
	"""
	global frame_display_delay
	time.sleep(1)
	stream = cp.cuda.Stream()
	last_frame = -1
	full_frame = cp.zeros((800, 1280, 3), dtype=cp.float32)
	cv2.namedWindow("Driver_Window", cv2.WINDOW_NORMAL)
	cv2.setWindowProperty("Driver_Window", cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)
	while not TERMINATE.is_set():
		if not driver_frame.wait_for_new_frame(last_frame):
			continue
		last_frame = driver_frame.count
		frame = driver_frame.get_latest_frame()
		mask = recording_mask.get_latest_frame()
		inverse_mask = recording_mask_inverse.get_latest_frame()
		with stream:
			if button_settings["show_overlays"]:
				frame = frame * inverse_mask
				frame = frame + mask
			frame = frame.astype(cp.float32)
			# copy frame in full_frame
			cp.copyto(full_frame[40:760, 0:1280, :], frame)
			#cp.copyto(full_frame[0:720, 0:1280, :], frame)
		stream.synchronize()
		frame = cp.asnumpy(full_frame)
		cv2.imshow("Driver_Window", frame)
		if frame_display_delay:
			delay = time.perf_counter() - frame_display_delay
			logger.info(f"Frame display delay: {delay:.4f}s")
			frame_display_delay = 0
		if cv2.waitKey(1) & 0xFF == ord("q"):
			break
	TERMINATE.set()
	cv2.destroyAllWindows()


def poll_button_press():
	"""
	Poll for button press to terminate the application.
	"""
	global button_settings, current_web_stream
	buttons = {
		"osd": "1",
		"rec": "1",
		"pol": "1",
		"dim": "1",
		"view": "1",
		"cam": "1",
		"left": "1",
		"right": "1",
		"up": "1",
		"down": "1",
		"enter": "1",
	}

	while not TERMINATE.is_set():
		button_states = os.popen("gpioget gpiochip2 0 1 2 3 4 5 6 7 8 9 10").read().strip().replace(" ", "")
		for index, button in enumerate(buttons.items()):
			if button[1] != button_states[index]:
				if button_states[index] == "0":
					logger.warn(f"Button {button[0]} pressed")
					buttons[button[0]] = "0"
					if button[0] == "osd":
						button_settings["show_overlays"] = not button_settings["show_overlays"]
					elif button[0] == "cam":
						try:
							current_web_stream = VIDEO_NODES[(VIDEO_NODES.index(current_web_stream) + 1) % len
							(VIDEO_NODES)]
							button_settings["current_web_stream"] = current_web_stream
						except ValueError:
							pass
						RECORDING_OVERLAY_UPDATE_EVENT.set()
					elif button[0] == "view":
						if current_web_stream in VIDEO_NODES:
							current_web_stream = "pip"
						elif current_web_stream == "pip":
							current_web_stream = "pbp"
						else:
							current_web_stream = VIDEO_NODES[0]
						button_settings["current_web_stream"] = current_web_stream
						RECORDING_OVERLAY_UPDATE_EVENT.set()
					elif button[0] == "dim":
						button_settings["current_brighness_step"] = (
							button_settings["current_brighness_step"] + 1
						) % len(BRIGHTNESS_STEPS)
						brightness_value = BRIGHTNESS_STEPS[button_settings["current_brighness_step"]]
						pwm_duty_value = int(40000 / 100 * brightness_value)
						os.popen(f"echo {pwm_duty_value} > /sys/class/pwm/pwmchip1/pwm0/duty_cycle").read()
						os.popen(f"echo {pwm_duty_value} > /sys/class/pwm/pwmchip3/pwm0/duty_cycle").read()
					elif button[0] == "enter":
						if button_settings["zoom_level"] == 1:
							button_settings["zoom_level"] = 1.5
							zl = button_settings["zoom_level"]
							center_x = button_settings["zoom_center_x"]
							center_x = max(center_x, math.ceil(640/zl))
							center_x = min(center_x, 1280 - math.ceil(640/zl))
							button_settings["zoom_center_x"] = center_x
							center_y = button_settings["zoom_center_y"]
							center_y = max(center_y, math.ceil(360/zl))
							center_y = min(center_y, 720 - math.ceil(360/zl))
							button_settings["zoom_center_y"] = center_y
						elif button_settings["zoom_level"] == 1.5:
							button_settings["zoom_level"] = 2
						else:
							button_settings["zoom_level"] = 1
						print(f"Zoom level: {button_settings['zoom_level']}")
					elif button[0] in ("up", "down", "left", "right"):
						zl = button_settings["zoom_level"]
						move_step = {1: 0, 1.5: 50, 2: 25}[zl]
						if button[0] == "up":
							axis = "y"
							direction = -1
						elif button[0] == "down":
							axis = "y"
							direction = 1
						elif button[0] == "left":
							axis = "x"
							direction = -1
						elif button[0] == "right":
							axis = "x"
							direction = 1
						if axis == "x":
							center_x = button_settings["zoom_center_x"] + direction * move_step
							center_x = max(center_x, math.ceil(640/zl))
							center_x = min(center_x, 1280 - math.ceil(640/zl))
							button_settings["zoom_center_x"] = center_x
						elif axis == "y":
							center_y = button_settings["zoom_center_y"] + direction * move_step
							center_y = max(center_y, math.ceil(360/zl))
							center_y = min(center_y, 720 - math.ceil(360/zl))
							button_settings["zoom_center_y"] = center_y
						print(f"Zoom center: ({button_settings['zoom_center_x']}, {button_settings['zoom_center_y']})")
					elif button[0] == "pol":
						button_settings["invert_colors"] = not button_settings["invert_colors"]
					elif button[0] == "rec":
						button_settings["recording"] = not button_settings["recording"]
						RECORDING_OVERLAY_UPDATE_EVENT.set()
				else:
					logger.warn(f"Button {button[0]} released")
					buttons[button[0]] = "1"
		time.sleep(0.01)


def main():  # noqa: PLR0912, PLR0915
	"""
	Main function to setup and start the application.
	"""
	global frame_display_delay, current_web_stream
	logger.info("Starting the application...")

	# Initialize video capture for multiple cameras
	frame_stores = []
	for video_node in VIDEO_NODES:
		cam_index = VIDEO_NODES.index(video_node)
		logger.info(f"Initializing camera {cam_index} with node: {video_node}")
		frame_store = AlternatingFrameStore((720, 1280, 3))
		frame_stores.append(frame_store)
		threading.Thread(
			target=capture_frames,
			args=(video_node, frame_store),
			name=f"CameraThread-{cam_index}",
		).start()

	# Initialize the state for main processing loop
	driver_frame = AlternatingFrameStore((720, 1280, 3))
	recording_mask = AlternatingFrameStore((720, 1280, 3))
	recording_mask_inverse = AlternatingFrameStore((720, 1280, 3))
	pbp_frame = cp.zeros((720, 1280, 3), dtype=cp.float16)
	pip_frame = cp.zeros((720, 1280, 3), dtype=cp.float16)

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
		args=(recording_mask, recording_mask_inverse, button_settings, RECORDING_OVERLAY_UPDATE_EVENT, TERMINATE),
		name="RecordingOverlay",
		daemon=True,
	).start()
	threading.Thread(
		target=poll_button_press,
		args=(),
		name="poll_button_press",
	).start()
	dirver_display_recorder = VideoRecorder(button_settings, driver_frame, recording_mask, recording_mask_inverse)
	threading.Thread(
		target=dirver_display_recorder.start_recording,
		args=(TERMINATE,),
		name="DriverDisplayRecorder",
	).start()

	# Main processing loop
	processing_stream = cp.cuda.Stream()
	idle_time = 0
	cuda_sync_time = 0
	current_second = 0
	event_delay = 0
	fps = 0
	frame_processing_time = 0
	max_frame_processing_time = 0
	last_frame = 255
	frame = cp.zeros((720, 1280, 3), dtype=cp.float16)
	while not TERMINATE.is_set():
		idle_start = time.time()
		match current_web_stream:
			case "pip":
				sync_store = frame_stores[0]
			case "pbp":
				sync_store = frame_stores[0]
			case video_node:
				if not video_node in VIDEO_NODES:
					logger.info("No valid cam stream selected")
					time.sleep(0.5)
					continue
				sync_store = frame_stores[VIDEO_NODES.index(video_node)]
		#if not sync_event.wait(timeout=1):
		#	logger.warning("Timeout waiting for sync frame in main loop")
		#	continue
	#	with sync_store.condition:
	#		erg = sync_store.condition.wait(timeout=3)
	#		if not erg:
	#			logger.warning("Timeout waiting for sync frame in main loop")
	#			continue
	#	if sync_store.count == last_frame:
	#		with sync_store.condition:
	#			erg = sync_store.condition.wait(timeout=1)
	#			if not erg:
	#				if TERMINATE.is_set():
	#					break
	#				logger.warning("Timeout waiting for sync frame in main loop")
	#				continue
		if not sync_store.wait_for_new_frame(last_frame):
			logger.info("Timeout waiting for sync frame in main loop")
			continue
		last_frame = sync_store.count
		event_received = time.perf_counter()
		event_delay += event_received - sync_store.event_generated
		idle_time += time.time() - idle_start

		with processing_stream:
			frames = [store.get_latest_frame() for store in frame_stores]
			if current_web_stream == "pip" and temporary_web_settings:
				pip_settings = temporary_web_settings
			else:
				pip_settings = current_pip_settings
			if current_web_stream == "pbp" and temporary_web_settings:
				pbp_settings = temporary_web_settings
			else:
				pbp_settings = current_pbp_settings

			try:
				# build the pbp frame
				first_frame = frames[VIDEO_NODES.index(pbp_settings["main_cam"])]
				second_frame = frames[VIDEO_NODES.index(pbp_settings["sub_cam"])]

				h_max, w, _ = second_frame.shape
				y_top = pbp_settings["y_top"]
				h = pbp_settings["height_top"]
				y_bottom = pbp_settings["y_bottom"]
				pbp_frame[0 : h, 0 : w, :] = first_frame[y_top : h+y_top, 0 : w, :]
				# get the bottom half of the combined frame
				ho = h + y_bottom
				pbp_frame[h : h_max, 0 : w, :] = second_frame[y_bottom : y_bottom + (h_max-h), 0:w, :]
			except KeyError:
				logger.error("Failed to load pbp settings")
			except ValueError:
				# will occur if the current_pbp_settings change during assignment
				pass


			# build the pip frame
			try:
				first_frame = frames[VIDEO_NODES.index(pip_settings["main_cam"])]
				second_frame = frames[VIDEO_NODES.index(pip_settings["sub_cam"])]
			except KeyError:
				logger.error("Failed to load pip settings")

			h, w, _ = second_frame.shape
			try:
				pip_h = pip_settings["height"]
				pip_w = pip_settings["width"]
				# x and y are swapped because the frames are in (height, width) format
				x = pip_settings["y"]
				y = pip_settings["x"]
			except KeyError:
				logger.error("Failed to load pip settings")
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

		show_frame = True
		match current_web_stream:
			case "pip":
				cp.copyto(frame, pip_frame)
			case "pbp":
				cp.copyto(frame, pbp_frame)
			case _:
				if not current_web_stream in VIDEO_NODES:
					show_frame = None
				else:
					cam_index = VIDEO_NODES.index(current_web_stream)
					cp.copyto(frame, frames[cam_index])
					if button_settings["zoom_level"] != 1:
						zoomed_frame = False
						center_x_zoomed = int(button_settings["zoom_center_x"]*button_settings["zoom_level"])
						center_y_zoomed = int(button_settings["zoom_center_y"]*button_settings["zoom_level"])

						if button_settings["zoom_level"] == 1.5:
							zoomed_frame = cupyx.scipy.ndimage.zoom(
								frame,
								(1.5, 1.5, 1),
								order=1,
							)[
								center_y_zoomed - 360:center_y_zoomed + 360,
								center_x_zoomed - 640:center_x_zoomed + 640,
								:,
							]
						elif button_settings["zoom_level"] == 2:
							zoomed_frame = cupyx.scipy.ndimage.zoom(
								frame,
								(2, 2, 1),
								order=1,
							)[
								center_y_zoomed - 360:center_y_zoomed + 360,
								center_x_zoomed - 640:center_x_zoomed + 640,
								:,
							]
						cp.copyto(frame, zoomed_frame)


		if show_frame:
			driver_frame.store_frame(frame)
		
		proc_time = time.perf_counter() - event_received
		frame_processing_time += proc_time
		max_frame_processing_time = max(max_frame_processing_time, proc_time)

		fps += 1
		new_second = int(time.time())
		if new_second != current_second:
			frame_display_delay = sync_store.event_generated
			current_second = new_second
			logger.info((
				f"Main loop statistics: FPS: {fps} idle time: {idle_time:.4f}s, "
				f"cuda sync time: {cuda_sync_time:.4f}s "
				f"frame_processing_time: {frame_processing_time:.4f}s, "
				f"max_frame_processing_time: {max_frame_processing_time:.4f}s, "
				f"event delay: {event_delay/fps:.6f}s/f"
			))
			logger.info(f"current_web_stream: {current_web_stream}")
			fps = 0
			idle_time = 0
			cuda_sync_time = 0
			event_delay = 0
			frame_processing_time = 0
			max_frame_processing_time = 0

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
