#!/usr/bin/env python3

"""
API module for FastStream application using NATS broker.
This module sets up a FastAPI application with a NATS broker,
subscribes to a topic, and handles login requests.
It also includes a test message sending functionality after the application starts.
"""

# fmt: off
import faststream.asyncapi.utils as fs_utils # isort: skip

fs_utils.to_camelcase = lambda x: x  # Disable camelcase conversion in asyncapi
# fmt: on

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from faststream.asgi import make_asyncapi_asgi
from faststream.nats.fastapi import Logger, NatsBroker, NatsRouter
from starlette.responses import FileResponse, HTMLResponse
from faststream.asyncapi import get_asyncapi_html, get_app_schema

import uvicorn

#from api.auth import router as auth_router
from api.cam_settings import router as cam_settings_router
from api.cam_streaming import router as cam_streaming_router
from api.helpers import ExceptionMiddleware

import logging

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


#NatsBroker(servers=('nats://localhost:4222'), *, error_cb=None, disconnected_cb=None, closed_cb=None, discovered_server_cb=None, reconnected_cb=None, name=SERVICE_NAME, pedantic=False, verbose=False, allow_reconnect=True, connect_timeout=DEFAULT_CONNECT_TIMEOUT, reconnect_time_wait=DEFAULT_RECONNECT_TIME_WAIT, max_reconnect_attempts=DEFAULT_MAX_RECONNECT_ATTEMPTS, ping_interval=DEFAULT_PING_INTERVAL, max_outstanding_pings=DEFAULT_MAX_OUTSTANDING_PINGS, dont_randomize=False, flusher_queue_size=DEFAULT_MAX_FLUSHER_QUEUE_SIZE, no_echo=False, tls=None, tls_hostname=None, user=None, password=None, token=None, drain_timeout=DEFAULT_DRAIN_TIMEOUT, signature_cb=None, user_jwt_cb=None, user_credentials=None, nkeys_seed=None, nkeys_seed_str=None, inbox_prefix=DEFAULT_INBOX_PREFIX, pending_size=DEFAULT_PENDING_SIZE, flush_timeout=None, graceful_timeout=None, decoder=None, parser=None, dependencies=(), middlewares=(), security=None, asyncapi_url=None, protocol='nats', protocol_version='custom', description=None, tags=None, logger=EMPTY, log_level=INFO, log_fmt=None, apply_types=True, validate=True, _get_dependant=None, _call_decorators=())


broker = NatsBroker(NATS_URL, logger=faststream_logger, drain_timeout=5)
router = NatsRouter(NATS_URL, schema_url="/asyncapi", include_in_schema=True, middlewares=[ExceptionMiddleware], logger=faststream_logger)
#router.include_router(auth_router)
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


@app.get("/config/{page}")
async def read_index():
    return FileResponse("../frontend/dist/index.html")


@app.get("/asyncapi")
async def get_asyncapi():
	return HTMLResponse(get_asyncapi_html(get_app_schema(router)))


#app.mount("/asyncapi", make_asyncapi_asgi(router))
app.mount("/", StaticFiles(directory="../frontend/dist/", html=True), name="static")


if __name__ == "__main__":
	uvicorn.run("__main__:app", host="0.0.0.0", port=8888, log_level="warning", reload=False)  # noqa: S104
