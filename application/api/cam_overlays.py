#!/usr/bin/env python3
"""
Auth module for FastStream application.
"""

import logging

from faststream.nats.fastapi import Logger, NatsRouter
from pydantic import BaseModel, Field

from api.helpers import ExceptionMiddleware, SuccessResponse

logger = logging.getLogger(__name__)

router = NatsRouter(include_in_schema=True, name="Cam Overlay Management", middlewares=[ExceptionMiddleware])


class SetCamOverlay(BaseModel):
	"""Model for login requests."""

	cam_id: str = Field(examples=["cam_1"])
	overlay: str = Field(examples=["<JSON Encoded Overlay Data>"])


@router.subscriber("cam_overlays.set_cam_overlay")
@router.publisher(
	"success_response",
	schema=SuccessResponse,
)
async def set_cam_overlay(message: SetCamOverlay, logger: Logger) -> SuccessResponse:
	"""
	Receive cam overlay setting and respond with a success or error message.

	return-schema: SuccessResponse
	"""
	logger.info(f"Checking login for username: {message.username}")
	if message.token == "admin":  # noqa: S105
		return {"success": True}
	else:
		return {"success": False}
