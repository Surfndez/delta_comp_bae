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
import queue
import threading
import numpy as np
import pyds

from nvjpeg import NvJpeg
import gi

gi.require_version('Gst', '1.0')
gi.require_version('GLib', '2.0')

from gi.repository import Gst, GLib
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

nj = NvJpeg()

overlay = cv2.imread("overlays/overlay.png",flags=cv2.IMREAD_UNCHANGED)
alpha = overlay[:, :, 3]
mask = alpha[:, :, np.newaxis] / 255.0
inverse_mask = (1 - mask)
overlay = overlay[:, :, :3]  # Remove alpha channel
overlay_masked = overlay * mask


TERMINATE = False
IMAGE = 1


def capture_frames(video_node, frame_queue):
	"""
	Capture frames from the video node and put them in the frame queue.
	"""
	global TERMINATE, IMAGE
	def update_overlay_image(pipeline, overlay):
		"""
		Update the overlay image based on the current system state.
		"""
		global IMAGE
		# Get the current position in the pipeline
		success, position = pipeline.query_position(Gst.Format.TIME)
		if not success:
			logging.info("Failed to get the position, using the default image.")
			# use the default image
			image_file_path = f"overlays/blank.png"
		else:
			# Select the new image filename
			if IMAGE == 1:
				IMAGE = 2
				image_file_path = f"overlays/blank.png"
			else:
				IMAGE = 1
				image_file_path = f"overlays/overlay{IMAGE}.png"

		# Apply the image file path
		overlay.set_property("location", image_file_path)
		return True
	
	def update_overlay_text(pipeline, textoverlay):
		"""
		Update the overlay text based on the current system state.
		"""
		# Get the current position in the pipeline
		success, position = pipeline.query_position(Gst.Format.TIME)
		if not success:
			logging.info("Failed to get the position, using the default text.")
			# use the default text
			text = "Default Overlay Text"
		else:
			# Select the new text
			current_time = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
			text = f"Current Time: {current_time}"

		# Apply the text
		textoverlay.set_property("text", text)
		return True
	
	Gst.init ()
	gst_command = f"v4l2src device={video_node} ! image/jpeg,format=MJPG,width=1280,height=720 ! jpegdec ! videoconvert ! video/x-raw,format=BGR ! appsink max-buffers=1 drop=True"
	gst_command = f"v4l2src device={video_node} ! image/jpeg,format=MJPG,width=1280,height=720 ! jpegdec ! nvvidconv ! nvstreammux name=probe_element ! nvdsosd ! videoconvert ! fpsdisplaysink"
	#gst_command = f"v4l2src device={video_node} ! image/jpeg,format=MJPG,width=1280,height=720 ! jpegdec ! videoconvert ! gdkpixbufoverlay location=/home/edgekit/delta_comp_bae/feat_add_web_page/application/overlays/overlay2.png name=overlay ! videoconvert ! fpsdisplaysink video-sink=nveglglessink"
	#gst_command = f"v4l2src device={video_node} ! image/jpeg,format=MJPG,width=1280,height=720 ! jpegdec ! videoconvert ! textoverlay halignment=center valignment=top name=textoverlay ! videoconvert ! gloverlay location=/home/edgekit/delta_comp_bae/feat_add_web_page/application/overlays/overlay2.png name=overlay ! videoconvert ! fpsdisplaysink video-sink=glimagesink"
	#gst_command = f"v4l2src device={video_node} ! image/jpeg,format=MJPG,width=1280,height=720 ! jpegdec ! videoconvert ! fpsdisplaysink"
	pipeline = Gst.parse_launch(gst_command)
	# Select overlay node in pipeline
	#overlay = pipeline.get_by_name("overlay")
	# Update overlay image every second
	#GLib.timeout_add(3000, update_overlay_image, pipeline, overlay)
	#textoverlay = pipeline.get_by_name("textoverlay")
	#textoverlay.set_property("text", "Camera Overlay Text")
	#GLib.timeout_add(100, update_overlay_text, pipeline, textoverlay)
	def overlay_probe(pad, info):
		#sample = pad.get_current_caps().get_structure(0)
		#width = sample.get_value('width')
		#height = sample.get_value('height')
		#print("Overlay probe called, width:", width, "height:", height, sample, type(sample))
		gst_buffer = info.get_buffer()
		if not gst_buffer:
			print("Unable to get GstBuffer ")
			return Gst.PadProbeReturn.OK
		#print("gst_buffer pts:", gst_buffer.pts, "dts:", gst_buffer.dts, "offset:", gst_buffer.offset, "size:", gst_buffer.get_size())
		# get the frame of the buffer
		success, map_info = gst_buffer.map(Gst.MapFlags.READ)
		if not success:
			print("Unable to map gst_buffer ")
			return Gst.PadProbeReturn.OK
		frame_data = map_info.data
		frame = np.frombuffer(frame_data, dtype=np.uint8)
		#print(frame.shape, frame.size)
		frame = cv2.flip(frame, 0)
		# save frame back to buffer
		frame_data = frame.tobytes()
		map_info.data = frame
		return Gst.PadProbeReturn.OK
	probe_element = pipeline.get_by_name("probe_element")
	probe_element_sink = probe_element.get_static_pad("sink")
	probe_element_sink.add_probe(Gst.PadProbeType.BUFFER, overlay_probe)
	loop = GLib.MainLoop()
	pipeline.set_state(Gst.State.PLAYING)
	try:
		print("loop.run now, loop-delay:", time.time())
		loop.run()
	except:
		pass
	pipeline.set_state(Gst.State.NULL)



	#cap = cv2.VideoCapture(gst_command, cv2.CAP_GSTREAMER)
#	current_second = int(time.time())
#	fps = 0
#	while not TERMINATE:
#		if int(time.time()) != current_second:
#			current_second = int(time.time())
#			print("FPS:", fps)
#			fps = 0
#		ret, frame = cap.read()
#		fps += 1
#		if not ret:
#			logger.error("Failed to capture frame from camera.")
#			continue
#		if frame_queue.full():
#			frame_queue.get()
#		frame_queue.put(frame)
#	print("Terminating capture thread for", video_node)
#	cap.release()



def main():
	"""
	Main function to start the application.
	"""
	global TERMINATE
	logger.info("Starting the application...")

	# Initialize video capture for multiple cameras
	camera_ids = [
		0,
	]  # Example camera IDs
	video_nodes = [
		"/dev/video0",
	]
	queues = []
	for camera_id, video_node in zip(camera_ids, video_nodes):
		logger.info(f"Initializing camera {camera_id} with node: {video_node}")
		frame_queue = queue.Queue(maxsize=3)
		capture_frames(video_node, frame_queue)
		exit()
		threading.Thread(
			target=capture_frames,
			args=(video_node, frame_queue),
			name=f"CameraThread-{camera_id}",
		).start()
		queues.append(frame_queue)

	current_second = int(time.time())
	do_overlay = False
	frame_count = 0
	toggle_count = 0
	while True:
		if int(time.time()) != current_second:
			current_second = int(time.time())
			#toggle_count += 1
			#if toggle_count % 5 == 0:
			#	logger.info("Toggling overlay every 5 seconds")
			#	do_overlay = not do_overlay
			#print("Toggling overlay:", do_overlay, "Frames:", frame_count)
			frame_count = 0
		frames = []
		for frame_queue in queues:
			frame = frame_queue.get()

			frame_count += 1
			if do_overlay:
				start = time.time()
				frame = frame * inverse_mask
				mid = time.time()
				frame = frame + overlay_masked
				#frame = cv2.addWeighted(frame, 0.5, overlay, 1.0, 0)
				#frame = cv2.add(frame, overlay)
				end = time.time()
				frame = frame.astype(np.uint8)
				#end = time.time()
				logger.info(f"Overlay applied in {mid - start:.4f}s, conversion in {end - mid:.4f}s, total {end - start:.4f}s")
			frames.append(frame)

		# Display the frames in separate windows
		#for i, frame in enumerate(frames):
		#	cv2.imshow(f"Camera {i}", frame)
		
		if True:  # int(time.time()) != current_second:
			#current_second = int(time.time())
			for i, frame in enumerate(frames):
				#retval, buffer_img = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 95])
				buffer_img = nj.encode(frame, 95)
				stored_frame = base64.b64encode(buffer_img).decode("utf-8")
				asyncio.run(stream_cam_frame(f"cam_{i}", stored_frame))

		if cv2.waitKey(1) & 0xFF == ord("q"):
			break

	# Release resources
	TERMINATE = True
	cv2.destroyAllWindows()
	logger.info("Application stopped.")


if __name__ == "__main__":
	main()
