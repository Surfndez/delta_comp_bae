#!/usr/bin/env python3
"""
Module for interaction with the camera settings.
"""

import logging

from faststream.nats.fastapi import Logger, NatsRouter
from pydantic import BaseModel, Field

from api.helpers import ExceptionMiddleware, SuccessResponse

logger = logging.getLogger(__name__)

router = NatsRouter(include_in_schema=True, name="Cam Settings", middlewares=[ExceptionMiddleware])


# defailt cam settings as starting values:
pip_settings = {"x": 50, "y": 50, "width": 320, "height": 180}
pbp_settings = {"y_top": 50, "height_top": 320, "y_bottom": 25}


class CamId(BaseModel):
	"""Model for accessing cam by its id."""
	cam_id: str = Field(examples=["cam_1"])


class CamOverlay(BaseModel):
	"""Model for describing cam overlay data."""
	overlay: str = Field(examples=["<JSON Encoded Overlay Data>"])


class SetCamOverlay(CamId, CamOverlay):
	"""Model for setting cam overlay data."""
	pass


class CamPBPSettings(BaseModel):
	"""Model for describing cam PBP settings."""
	y_top: int = Field(examples=[50])
	height_top: int = Field(examples=[320])
	y_bottom: int = Field(examples=[25])


class CamPIPSettings(BaseModel):
	"""Model for describing cam PIP settings."""
	x: int = Field(examples=[50])
	y: int = Field(examples=[50])
	width: int = Field(examples=[320])
	height: int = Field(examples=[180])


@router.subscriber("cam_settings.set_cam_overlay")
@router.publisher(
	"success_response",
	schema=SuccessResponse,
)
async def set_cam_overlay(message: SetCamOverlay, logger: Logger) -> SuccessResponse:
	"""
	Receive cam overlay setting and respond with a success or error message.

	return-schema: SuccessResponse
	"""
	logger.info(f"Setting overlay for camera: {message.cam_id}")
	return {"success": True}


@router.subscriber("cam_settings.get_cam_overlay")
@router.publisher(
	"cam_overlay",
	schema=CamOverlay,
)
async def get_cam_overlay(message: CamId, logger: Logger) -> CamOverlay:
	"""
	Receive cam id and respond with the current overlay data.

	return-schema: CamOverlay
	"""
	logger.info(f"Getting overlay for camera: {message.cam_id}")
	return {"overlay": "<JSON Encoded Overlay Data>"}


@router.subscriber("cam_settings.set_cam_pip_settings")
@router.publisher(
	"success_response",
	schema=SuccessResponse,
)
async def set_cam_pip_settings(message: CamPIPSettings, logger: Logger) -> SuccessResponse:
	"""
	Receive cam PIP settings and respond with a success or error message.

	return-schema: SuccessResponse
	"""
	global pip_settings
	logger.info(f"Saving PIP settings")
	pip_settings = message.model_dump()
	return {"success": True}


@router.subscriber("cam_settings.get_cam_pip_settings")
@router.publisher(
	"cam_pip_settings",
	schema=CamPIPSettings,
)
async def get_cam_pip_settings(logger: Logger) -> CamPIPSettings:
	"""
	Receive cam id and respond with the current PIP settings.

	return-schema: CamPIPSettings
	"""
	global pip_settings
	logger.info(f"Getting PIP settings")
	return pip_settings


@router.subscriber("cam_settings.set_cam_pbp_settings")
@router.publisher(
	"success_response",
	schema=SuccessResponse,
)
async def set_cam_pbp_settings(message: CamPBPSettings, logger: Logger) -> SuccessResponse:
	"""
	Receive cam PBP settings and respond with a success or error message.

	return-schema: SuccessResponse
	"""
	global pbp_settings
	logger.info(f"Saving PBP settings")
	pbp_settings = message.model_dump()
	return {"success": True}


@router.subscriber("cam_settings.get_cam_pbp_settings")
@router.publisher(
	"cam_pbp_settings",
	schema=CamPBPSettings,
)
async def get_cam_pbp_settings(logger: Logger) -> CamPBPSettings:
	"""
	Receive cam id and respond with the current PBP settings.

	return-schema: CamPBPSettings
	"""
	global pbp_settings
	logger.info(f"Getting PBP settings")
	return pbp_settings


@router.subscriber("cam_settings.validate_pip_settings")
@router.publisher(
	"validation_response",
	schema=SuccessResponse,
)
async def validate_pip_settings(message: CamPIPSettings, logger: Logger) -> SuccessResponse:
	"""
	Validate the provided PIP settings.

	return-schema: SuccessResponse
	"""
	return {"success": True}


@router.subscriber("cam_settings.validate_pbp_settings")
@router.publisher(
	"validation_response",
	schema=SuccessResponse,
)
async def validate_pbp_settings(message: CamPBPSettings, logger: Logger) -> SuccessResponse:
	"""
	Validate the provided PBP settings.

	return-schema: SuccessResponse
	"""
	return {"success": True}
