from typing import Any, Dict, Optional
from fastapi import HTTPException, status
from pydantic import BaseModel


class CortexTraceException(Exception):
    """Base exception for CortexTrace application"""
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        self.message = message
        self.details = details or {}
        super().__init__(self.message)


class DatabaseException(CortexTraceException):
    """Database related exceptions"""
    pass


class ValidationException(CortexTraceException):
    """Validation related exceptions"""
    pass


class AuthenticationException(CortexTraceException):
    """Authentication related exceptions"""
    pass


class AuthorizationException(CortexTraceException):
    """Authorization related exceptions"""
    pass


class TraceNotFoundException(CortexTraceException):
    """Trace not found exception"""
    pass


class ErrorResponse(BaseModel):
    """Standard error response model"""
    error: str
    message: str
    details: Optional[Dict[str, Any]] = None


def create_http_exception(
    status_code: int,
    error_type: str,
    message: str,
    details: Optional[Dict[str, Any]] = None
) -> HTTPException:
    """Create a standardized HTTP exception"""
    return HTTPException(
        status_code=status_code,
        detail=ErrorResponse(
            error=error_type,
            message=message,
            details=details
        ).dict()
    )
