#!/usr/bin/env python3
"""
Auth module for FastStream application.
"""

import logging

from faststream.nats.fastapi import Logger, NatsRouter
from pydantic import BaseModel, Field

from api.helpers import ExceptionMiddleware

logger = logging.getLogger(__name__)


router = NatsRouter(include_in_schema=True, name="Auth Router", middlewares=[ExceptionMiddleware])


class Login(BaseModel):
	"""Model for login requests."""

	username: str = Field(examples=["admin"])
	password: str = Field(examples=["secret123"])


class AuthToken(BaseModel):
	"""Model for token check."""

	token: str = Field(examples=["random-token"])


class LoginResponse(BaseModel):
	"""Response model for login requests."""

	success: bool
	message: str = Field(examples=["Login successful!"])


@router.subscriber("auth.check")
@router.publisher("auth.login_response")
async def check_login(message: AuthToken, logger: Logger) -> LoginResponse:
	"""
	Check auth token and respond with a success or error message.
	"""
	logger.info(f"Checking login for username: {message.username}")
	if message.token == "admin":  # noqa: S105
		return {"success": True, "message": "Token valid!"}
	else:
		return {"success": False, "message": "Invalid token!"}


@router.subscriber("auth.login", no_reply=False)
@router.publisher("auth.login_response")
async def login(message: Login, logger: Logger) -> LoginResponse:
	"""
	Handle login requests and respond with a success or error message.
	"""
	logger.info(f"Login attempt with username: {message.username}")
	if message.username == "admin" and message.password == "admin":  # noqa: S105
		return {"status": "success", "message": "Login successful!"}
	else:
		return {"status": "error", "message": "Invalid credentials!"}
