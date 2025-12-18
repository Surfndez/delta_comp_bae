#!/usr/bin/env python3

"""

# tag::description[]
`server.py`provides the API module using FastStream application. It is accessible via the NATS broker.
This module sets up a FastAPI application with the NATS broker and handles incoming API requests.

# end::description[]

# tag::usage[]
# Running the server.py:
cd application
uv run server.py
# end::usage[]

"""

# fmt: off
import faststream.asyncapi.utils as fs_utils # isort: skip

fs_utils.to_camelcase = lambda x: x  # Disable camelcase conversion in asyncapi
# fmt: on
# allow following import being below lambda-update above:
# ruff: noqa: E402

from contextlib import asynccontextmanager

import asyncio
import logging

from fastapi import FastAPI, WebSocket
from fastapi.requests import Request
from fastapi.staticfiles import StaticFiles
from faststream.asyncapi import get_app_schema, get_asyncapi_html
from faststream.nats.fastapi import Logger, NatsBroker, NatsRouter
from starlette.responses import FileResponse, HTMLResponse, StreamingResponse

import uvicorn

# from api.auth import router as auth_router
from api.cam_settings import router as cam_settings_router
from api.cam_streaming import router as cam_streaming_router
from api.helpers import ExceptionMiddleware

logger = logging.getLogger()
logger.setLevel(logging.INFO)
formatter = logging.Formatter(
	"%(asctime)s.%(msecs)03d %(threadName)s \t%(levelname)s:\t%(message)s",
	datefmt="%Y-%m-%d %H:%M:%S",
)
console_handler = logging.StreamHandler()
console_handler.setFormatter(formatter)
logger.addHandler(console_handler)
faststream_logger = logging.getLogger("faststream")
faststream_logger.setLevel(logging.WARNING)

NATS_URL = "nats://127.0.0.1:4222"


broker = NatsBroker(NATS_URL, logger=faststream_logger, drain_timeout=5)
router = NatsRouter(
	NATS_URL,
	schema_url="/asyncapi",
	include_in_schema=True,
	middlewares=[ExceptionMiddleware],
	logger=faststream_logger,
)
# router.include_router(auth_router)
router.include_router(cam_settings_router)
router.include_router(cam_streaming_router)

logging.getLogger("public").setLevel(logging.WARNING)


@asynccontextmanager
async def lifespan(app: FastAPI):
	"""
	Sync the lifespan of the broker to the FastAPI application.
	"""
	await broker.start()
	yield
	await broker.stop()


app = FastAPI(lifespan=lifespan)
app.include_router(router)


@router.subscriber("public", title="public")
async def public_logger(msg: str, _logger: Logger):
	"""
	Log incoming messages from the 'public' topic.
	"""
	logger.info(f"Received message: {msg}")
	print(broker.__dict__)


@router.after_startup
async def test_send(*args):
	"""
	Send a test message to the NATS server after the application starts.
	"""
	print("Application started, sending test message...")
	print("Args:", args)
	await broker.publish("Hi!", "public")


class FrameStore:
	"""
	A simple in-memory store for video frames.
	"""

	def __init__(self):
		"""
		Initialize the FrameStore with an empty frame and an asyncio event.
		"""
		self.frame = None
		self.event = asyncio.Event()

	def receive_frame(self, frame: bytes):
		"""
		Store a new frame and notify any waiting consumers.
		"""
		self.frame = frame
		self.event.set()


frame_store = FrameStore()


@app.websocket("/video_ws")
async def websocket_endpoint(websocket: WebSocket):
	"""
	Receive video frames via WebSocket and store them in the FrameStore.
	"""
	await websocket.accept()
	while True:
		frame = await websocket.receive()
		try:
			frame_store.receive_frame(frame=frame["bytes"])
		except KeyError:
			print(frame)
			break


async def send_frames(request):
	"""
	Generator function to stream video frames from the FrameStore as MJPEG.
	"""
	while not await request.is_disconnected():
		await frame_store.event.wait()
		frame_store.event.clear()
		yield b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + frame_store.frame + b"\r\n"
	print(f"Request {request} disconnected from video stream")


@app.get("/video")
async def get_video(request: Request):
	"""
	Serve the driver window as MJPEG stream.
	"""
	print("Got now video request:", request)
	return StreamingResponse(
		send_frames(request),
		status_code=206,
		headers={
			"Cache-Control": "no-cache, private",
			"Pragma": "no-cache",
		},
		media_type="multipart/x-mixed-replace;boundary=frame",
	)


@app.get("/config/{page}")
async def read_index():
	"""
	Serve the main HTML file for the frontend application.
	"""
	return FileResponse("../frontend/dist/index.html")


@app.get("/asyncapi")
async def get_asyncapi():
	"""
	Serve the AsyncAPI documentation page.
	"""
	return HTMLResponse(get_asyncapi_html(get_app_schema(router)))


# app.mount("/asyncapi", make_asyncapi_asgi(router))
app.mount("/", StaticFiles(directory="../frontend/dist/", html=True), name="static")


if __name__ == "__main__":
	uvicorn.run("__main__:app", host="0.0.0.0", port=8888, log_level="warning", reload=False, ws_ping_timeout=None)  # noqa: S104
