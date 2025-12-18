"""
This modules defines some settings that need top be imported in several modules.
"""

VIDEO_NODES = [
	"video0",
	"video1",
	# "video2",
	# "video3",
	# "video4",
]
CAM_STREAMS = [
	"pip",
	"pbp",
]
AVAILABLE_CAM_STREAMS = VIDEO_NODES + CAM_STREAMS
BRIGHTNESS_STEPS = (
	100,
	50,
	20,
	10,
	5,
	1,
	0,
	1,
	5,
	10,
	20,
	50,
)
