#!/usr/bin/env python3
"""
Auth module for FastStream application.
"""

from typing import Optional

import logging

from faststream import BaseMiddleware
from pydantic import BaseModel

logger = logging.getLogger(__name__)


class SuccessResponse(BaseModel):
	"""Response model for operations with returning just success indicator"""

	success: bool = True
	massage: Optional[str] = "Error message."


class ExceptionMiddleware(BaseMiddleware):
	"""
	Middleware to handle exceptions in processing of messages.
	"""

	async def consume_scope(self, call_next, msg):
		"""
		Catch exceptions during handling of incoming messages.
		"""
		try:
			return await call_next(msg)
		except Exception as e:
			logger.error(msg)
			# logger.exception(f"Error in middleware: {type(e)} - {e}")
			if "ValidationError" in str(type(e)):
				return {"success": False, "message": "Validation error occurred."}
			return {"success": False, "message": "An unexpected error occurred."}
