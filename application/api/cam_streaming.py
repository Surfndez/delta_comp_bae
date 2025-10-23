#!/usr/bin/env python3
"""
CAM Streaming module for FastStream application.
"""

from typing import Literal

import json
import logging

from faststream.nats.fastapi import Logger, NatsBroker, NatsRouter
from pydantic import BaseModel, Field

from api.helpers import ExceptionMiddleware, SuccessResponse
from settings import VIDEO_NODES, CAM_STREAMS, AVAILABLE_CAM_STREAMS

logger = logging.getLogger(__name__)

router = NatsRouter(include_in_schema=True, name="Cam Streaming", middlewares=[ExceptionMiddleware])
CURRENT_CAM_STREAM = "none"


class StreamCamFrame(BaseModel):
	"""Model for login requests."""

	cam_id: str = Field(examples=["cam_1"])
	frame: str = Field(examples=["<JPEG and base64 encoded frame>"])


@router.publisher(
	"cam_streaming.stream_frame.*",
	schema=StreamCamFrame,
	description="Stream camera frame to all subscribers",
)
def stream_cam_frame_dummy():
	"""Dummy function for publisher documentation"""
	return


async def stream_cam_frame(cam_id: str, frame: str):
	"""
	Receive cam frame and stream it to all subscribers.

	return-schema: None
	"""
	subject = f"cam_streaming.stream_frame.{cam_id}"
	# logger.info(f"Streaming frame of cam: {cam_id} to: {subject}")
	async with NatsBroker() as broker:
		await broker.publish(json.dumps({"cam_id": cam_id, "frame": frame}), subject=subject)


class SubsribeCamStream(BaseModel):
	"""Model for subscribing to a cam stream."""

	stream: Literal[tuple([e for e in AVAILABLE_CAM_STREAMS])]


@router.subscriber("cam_streaming.subscribe_cam_stream")
@router.publisher(
	"subscribe_cam_stream_response",
	schema=SuccessResponse,
)
async def subscribe_cam_stream(stream: SubsribeCamStream, _: Logger) -> SuccessResponse:
	"""
	Subscribe to a specific camera stream.

	return-schema: SuccessResponse
	"""
	global CURRENT_CAM_STREAM
	logger.info(f"Subscribing to cam stream: {stream.stream}")
	CURRENT_CAM_STREAM = stream.stream
	return {"success": True}


@router.subscriber("cam_streaming.get_current_cam_stream")
@router.publisher(
	"current_cam_stream_response",
	schema=SubsribeCamStream,
)
async def get_current_cam_stream(logger: Logger) -> str:
	"""
	Get the current camera stream.

	return-schema: SubsribeCamStream
	"""
	logger.info(f"Current cam stream: {CURRENT_CAM_STREAM}")
	return CURRENT_CAM_STREAM


@router.subscriber("cam_streaming.get_video_nodes")
@router.publisher(
	"video_nodes_response",
	schema=list,
)
async def get_video_nodes(logger: Logger) -> list:
	"""
	Get the list of available video nodes.

	return-schema: list
	"""
	logger.info("Getting video nodes")
	return VIDEO_NODES
