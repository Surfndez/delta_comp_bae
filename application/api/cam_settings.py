#!/usr/bin/env python3
"""
Module for interaction with the camera settings.
"""

from typing import Annotated, Literal, Optional, Required

import json
import logging

import os.path

from faststream.nats.fastapi import Logger, NatsRouter
from pydantic import BaseModel, Field

from api.helpers import ExceptionMiddleware, SuccessResponse
from settings import VIDEO_NODES, CAM_STREAMS, AVAILABLE_CAM_STREAMS



logger = logging.getLogger(__name__)

router = NatsRouter(include_in_schema=True, name="Cam Settings", middlewares=[ExceptionMiddleware])

SETTINGS_FOLDER = "user_settings/"


# default cam settings as starting values:
pip_settings = {
	"x": 50,
	"y": 50,
	"width": 320,
	"height": 180,
	"main_cam": VIDEO_NODES[0],
	"sub_cam": VIDEO_NODES[1],
}
pbp_settings = {
	"y_top": 50,
	"height_top": 320,
	"y_bottom": 25,
	"main_cam": VIDEO_NODES[0],
	"sub_cam": VIDEO_NODES[1],
}
cam_overlay = {}
temporary_settings = {}
# load existing settings if available
if os.path.exists(f"{SETTINGS_FOLDER}pip_settings.json"):
	logger.info("Loading existing PIP settings")
	with open(f"{SETTINGS_FOLDER}pip_settings.json", "r") as f:
		pip_settings = json.load(f)
if os.path.exists(f"{SETTINGS_FOLDER}pbp_settings.json"):
	logger.info("Loading existing PBP settings")
	with open(f"{SETTINGS_FOLDER}pbp_settings.json", "r") as f:
		pbp_settings = json.load(f)
for cam in VIDEO_NODES:
	if os.path.exists(f"{SETTINGS_FOLDER}cam_overlay_{cam}.json"):
		logger.info(f"Loading existing overlay settings for {cam}")
		with open(f"{SETTINGS_FOLDER}cam_overlay_{cam}.json", "r") as f:
			cam_overlay[cam] = json.load(f)


class Cam(BaseModel):
	"""Model for accessing cam by its id."""

	cam: str = Field(examples=["cam_1"])


class CamOverlayElement(BaseModel):
	"""
	Definition fo the attributes of a single overlay element.
	"""

	def model_dump(self, **kwargs):
		"""Override to exclude None values by default"""
		kwargs.setdefault("exclude_unset", True)
		return super().model_dump(**kwargs)

	# type: str = Field(examples=["line", "arrow", "text"])
	type: Annotated[Literal["line", "arrow", "text"], Required]
	cursor: str = Field(examples=["pointer"])
	opacity: Optional[float] = Field(default=None, examples=[0.0])
	# Text specific attributes
	x: Optional[int] = 0
	y: Optional[int] = 0
	# text: Annotated[str, Optional] = Field(examples=["Sample Text"])
	text: Optional[str] = Field(default=None, examples=["Sample Text"])
	# text: Optional[str]
	fontSize: Optional[int] = Field(default=None, examples=[20])
	fill: Optional[str] = Field(default=None, examples=["#00FF00"])
	draggable: Optional[bool] = False
	# Line specific attributes
	points: list[int] = Field(default=None, examples=[[10, 10, 100, 100]])
	stroke: Optional[str] = Field(default=None, examples=["#FF0000"])
	strokeWidth: Optional[int] = Field(default=None, examples=[2])
	lineCap: Optional[str] = Field(default=None, examples=["round"])
	lineJoin: Optional[str] = Field(default=None, examples=["round"])
	# Arrow specific attributes
	pointerLength: Optional[int] = Field(default=None, examples=[10])
	pointerWidth: Optional[int] = Field(default=None, examples=[10])


class CamOverlay(BaseModel):
	"""Model for describing cam overlay data."""

	cam: Optional[Literal[tuple([e for e in AVAILABLE_CAM_STREAMS])]]
	overlay: list[CamOverlayElement] = Field(examples=["<JSON Encoded Overlay Data>"])


class CamPBPSettings(BaseModel):
	"""Model for describing cam PBP settings."""

	y_top: int = Field(examples=[50])
	height_top: int = Field(examples=[320])
	y_bottom: int = Field(examples=[25])
	main_cam: Literal[tuple([e for e in AVAILABLE_CAM_STREAMS])]
	sub_cam: Literal[tuple([e for e in AVAILABLE_CAM_STREAMS])]


class CamPIPSettings(BaseModel):
	"""Model for describing cam PIP settings."""

	x: int = Field(examples=[50])
	y: int = Field(examples=[50])
	width: int = Field(examples=[320])
	height: int = Field(examples=[180])
	main_cam: Literal[tuple([e for e in AVAILABLE_CAM_STREAMS])]
	sub_cam: Literal[tuple([e for e in AVAILABLE_CAM_STREAMS])]


@router.subscriber("cam_settings.set_cam_overlay")
@router.publisher(
	"set_cam_overlay",
	schema=SuccessResponse,
)
async def set_cam_overlay(message: CamOverlay, logger: Logger) -> SuccessResponse:
	"""
	Receive cam overlay data and respond with a success or error message.

	return-schema: SuccessResponse
	"""
	global cam_overlay
	logger.info("Saving overlay data")
	cam_overlay[message.cam] = [m.model_dump() for m in message.overlay]
	print("CAM:", message.cam, "Overlay:", cam_overlay)
	with open(f"{SETTINGS_FOLDER}cam_overlay_{message.cam}.json", "w") as f:
		json.dump(cam_overlay[message.cam], f)
	return {"success": True}


@router.subscriber("cam_settings.get_cam_overlay")
@router.publisher(
	"get_cam_overlay",
	schema=CamOverlay,
)
async def get_cam_overlay(message: Cam, logger: Logger) -> CamOverlay:
	"""
	Receive cam id and respond with the current overlay data.

	return-schema: CamOverlay
	"""
	logger.info("Getting overlay data")
	print(cam_overlay)
	return cam_overlay.get(message.cam, [])


@router.subscriber("cam_settings.validate_cam_overlay")
@router.publisher(
	"validate_cam_overlay",
	schema=SuccessResponse,
)
async def validate_cam_overlay(message: CamOverlay, logger: Logger) -> SuccessResponse:
	"""
	Validate the provided cam overlay data.

	return-schema: SuccessResponse
	"""
	return {"success": True}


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
	logger.info("Saving PIP settings")
	pip_settings = message.model_dump()
	with open(f"{SETTINGS_FOLDER}pip_settings.json", "w") as f:
		json.dump(pip_settings, f)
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
	logger.info("Getting PIP settings")
	return pip_settings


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
	logger.info("Saving PBP settings")
	pbp_settings = message.model_dump()
	with open(f"{SETTINGS_FOLDER}pbp_settings.json", "w") as f:
		json.dump(pbp_settings, f)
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
	logger.info("Getting PBP settings")
	return pbp_settings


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


@router.subscriber("cam_settings.set_temporary_settings")
@router.publisher(
	"success_response",
	schema=SuccessResponse,
)
async def set_temporary_settings(message: dict, logger: Logger) -> SuccessResponse:
	"""
	Receive temporary settings and respond with a success or error message.

	return-schema: SuccessResponse
	"""
	global temporary_settings
	logger.info("Saving temporary settings")
	temporary_settings = message
	return {"success": True}


@router.subscriber("cam_settings.get_temporary_settings")
@router.publisher(
	"temporary_settings",
	schema=dict,
)
async def get_temporary_settings(logger: Logger) -> dict:
	"""
	Respond with the current temporary settings.

	return-schema: dict
	"""
	logger.info("Getting temporary settings")
	return temporary_settings

