#!/usr/bin/env python3
"""
CAM Streaming module for FastStream application.
"""

import json
import logging

from faststream.nats.fastapi import Logger, NatsRouter, NatsBroker
from pydantic import BaseModel, Field

from api.helpers import ExceptionMiddleware, SuccessResponse

logger = logging.getLogger(__name__)

router = NatsRouter(include_in_schema=True, name="Cam Streaming", middlewares=[ExceptionMiddleware])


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
	#logger.info(f"Streaming frame of cam: {cam_id} to: {subject}")
	async with NatsBroker() as broker:
		await broker.publish(json.dumps({"cam_id": cam_id, "frame": frame}), subject=subject)
