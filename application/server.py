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


NATS_URL = "nats://127.0.0.1:4222"


broker = NatsBroker(NATS_URL)
router = NatsRouter(NATS_URL, schema_url="/asyncapi", include_in_schema=True, middlewares=[ExceptionMiddleware])
#router.include_router(auth_router)
router.include_router(cam_settings_router)
router.include_router(cam_streaming_router)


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
async def public_logger(msg: str, logger: Logger):
	"""
	Log incoming messages from the 'public' topic.
	"""
	logger.info(f"Received message: {msg}")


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
	uvicorn.run("__main__:app", host="0.0.0.0", port=8888, log_level="debug", reload=True)  # noqa: S104
