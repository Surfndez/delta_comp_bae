#!/usr/bin/env python3
"""
This modules handles the Video Recording functionality.
It allows starting and stopping video recordings for different camera streams.
"""

import cv2
import gi
gi.require_version('Gst', '1.0')
from gi.repository import Gst
import time
import cupy as cp
import numpy as np


import logging


logger = logging.getLogger(__name__)

#def gst_writer_pipeline_h265(path: str, width: int, height: int) -> str:
#	pipeline = (
#		"appsrc is-live=true format=time do-timestamp=true ! "
#		f"video/x-raw,format=BGR,width={width},height={height} ! "
#		"queue max-size-buffers=2 leaky=downstream ! "
#		"videoconvert ! video/x-raw,format=NV12 ! "
#		"nvvidconv ! video/x-raw(memory:NVMM),format=NV12 ! "
#		"nvv4l2h265enc maxperf-enable=1 insert-sps-pps=true ! "
#		"h265parse config-interval=1 ! "
#		"qtmux ! "
#		f"filesink location={path} sync=false async=false "
#	)
#	print(pipeline)


class VariableFPSEncoder:
	def __init__(self, width, height, pix_fmt="RGB", output_file="output.mp4"):
		Gst.init(None)
		self.width = width
		self.height = height
		self.pix_fmt = pix_fmt
		self.output_file = output_file

		# GStreamer pipeline string
		pipeline_str = (
			f'appsrc name=src is-live=true format=time '
			f'caps=video/x-raw,format={pix_fmt},width={width},height={height},framerate=0/1 ! '
			'videoconvert ! video/x-raw,format=NV12 ! '
			'nvvidconv ! video/x-raw(memory:NVMM),format=NV12 ! '
			'nvv4l2h265enc maxperf-enable=1 insert-sps-pps=true !'
			'h265parse !'
			'mp4mux !'
			f'filesink location={output_file}'
		#	"rtph265pay pt=96 ! "
		#	"udpsink host=10.0.0.255 port=5000 buffer-size=1024"
		)
		print(f"\n\n\n{pipeline_str}\n\n\n")
		self.pipeline = Gst.parse_launch(pipeline_str)
		self.appsrc = self.pipeline.get_by_name('src')
		caps = Gst.Caps.from_string(f'video/x-raw,format={pix_fmt},width={width},height={height},framerate=0/1')
		self.appsrc.set_property('caps', caps)
		self.pipeline.set_state(Gst.State.PLAYING)
		self.start_time = time.time()
		self.frame_count = 0

	def push_frame(self, frame):
		"""
		Push a frame to the encoder.
		frame: either a numpy array or a cupy array of shape (height, width, 3), dtype=uint8
		"""
		if isinstance(frame, cp.ndarray):
			frame_np = cp.asnumpy(frame)
		elif isinstance(frame, np.ndarray):
			frame_np = frame
		else:
			raise ValueError("Frame must be a numpy or cupy array.")

		now = time.time()
		pts_ns = int((now - self.start_time) * 1e9)

		buf = Gst.Buffer.new_allocate(None, frame_np.nbytes, None)
		buf.fill(0, frame_np.tobytes())
		buf.pts = pts_ns
		buf.dts = pts_ns
		buf.duration = Gst.SECOND // 30  # Duration is just a placeholder
		self.appsrc.emit('push-buffer', buf)
		self.frame_count += 1

	def close(self):
		self.appsrc.emit('end-of-stream')
		bus = self.pipeline.get_bus()
		msg = bus.timed_pop_filtered(
			Gst.CLOCK_TIME_NONE,
			Gst.MessageType.EOS | Gst.MessageType.ERROR
		)
		self.pipeline.set_state(Gst.State.NULL)
		logger.info(f"Encoding complete. {self.frame_count} frames written to {self.output_file}")



class VideoRecorder:
	"""
	Class to read video frames from a camera stream and save them to a file.
	The rotation will be managed by an external class.
	"""

	def __init__(self, button_settings, frame_store, recording_mask, recording_mask_inverse):
		"""
		Initialize the VideoRecorder with a frame store and output filename.
		"""
		self.frame_store = frame_store
		self.recording_mask = recording_mask
		self.recording_mask_inverse = recording_mask_inverse
		self.button_settings = button_settings
		self.writer = None  # VariableFPSEncoder(1280, 720, pix_fmt="BGR", output_file=filename)
		logger.info(f"VideoRecorder initialized")
	
	def start_recording(self, terminate_event):
		"""
		Start recording video frames to the specified file.
		"""
		start = None
		stream = cp.cuda.Stream()
		second = 0
		fps = 0
		idle_time = 0
		while not terminate_event.is_set():
			start = time.time()
			with self.frame_store.condition:
				self.frame_store.condition.wait()
			idle_time += time.time() - start
			if self.button_settings["recording_filename"] and self.writer is None:
				filename = self.button_settings["recording_filename"]
				self.writer = VariableFPSEncoder(1280, 720, pix_fmt="BGR", output_file=filename)
				logger.info(f"VideoRecorder started writing to {filename}")
				self.idle_time = 0
			if not self.button_settings["recording_filename"] and self.writer is not None:
				self.writer.close()
				logger.info(f"VideoRecorder stopped writing.")
				self.writer = None
			if self.writer is None:
				continue
			fps += 1
			if second != int(time.time()):
				second = int(time.time())
				logger.info(f"Recording FPS: {fps}, Idle Time: {idle_time:.3f}s")
				fps = 0
				idle_time = 0
			frame = self.frame_store.get_latest_frame()
			mask = self.recording_mask.get_latest_frame()
			inverse_mask = self.recording_mask_inverse.get_latest_frame()
			with stream:
				frame = frame * inverse_mask + mask
				frame = frame * 255.0
				frame = frame.astype(cp.int8)
			stream.synchronize()
			frame = cp.asnumpy(frame)
			self.writer.push_frame(frame)
			if start is None:
				start = time.time()


if __name__ == "__main__":
	v = VideoRecorder(None, "test.mp4")
