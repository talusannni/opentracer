import time
import uuid
from typing import Callable
from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

from app.core.logging import logger, log_request, log_response, log_error
from app.core.exceptions import CortexTraceException


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Middleware for logging requests and responses"""
    
    def __init__(self, app: ASGIApp):
        super().__init__(app)
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        request_id = str(uuid.uuid4())
        start_time = time.time()
        
        # Log incoming request
        log_request(
            request_id=request_id,
            method=request.method,
            path=request.url.path,
            query_params=str(request.query_params)
        )
        
        try:
            response = await call_next(request)
            process_time = time.time() - start_time
            
            # Log successful response
            log_response(
                request_id=request_id,
                status_code=response.status_code,
                process_time=process_time
            )
            
            # Add request ID to response headers
            response.headers["X-Request-ID"] = request_id
            return response
            
        except Exception as e:
            process_time = time.time() - start_time
            
            # Log error
            log_error(
                request_id=request_id,
                error=e,
                process_time=process_time
            )
            
            # Handle application exceptions
            if isinstance(e, CortexTraceException):
                return JSONResponse(
                    status_code=500,
                    content={
                        "error": type(e).__name__,
                        "message": e.message,
                        "details": e.details,
                        "request_id": request_id
                    }
                )
            
            # Handle unknown exceptions
            return JSONResponse(
                status_code=500,
                content={
                    "error": "InternalServerError",
                    "message": "An unexpected error occurred",
                    "request_id": request_id
                }
            )


class SecurityHeadersMiddleware:
    """Add security headers to all responses"""
    
    def __init__(self, app):
        self.app = app
    
    async def __call__(self, scope, receive, send):
        if scope["type"] == "http":
            request = Request(scope, receive)
            
            async def send_wrapper(message):
                if message["type"] == "http.response.start":
                    headers = dict(message.get("headers", []))
                    
                    # Add comprehensive security headers
                    headers[b"X-Content-Type-Options"] = b"nosniff"
                    headers[b"X-Frame-Options"] = b"DENY"
                    headers[b"X-XSS-Protection"] = b"1; mode=block"
                    headers[b"Referrer-Policy"] = b"strict-origin-when-cross-origin"
                    headers[b"Content-Security-Policy"] = (
                        b"default-src 'self'; "
                        b"script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
                        b"style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net https://fonts.googleapis.com; "
                        b"connect-src 'self'; "
                        b"img-src 'self' data: https://fastapi.tiangolo.com; "
                        b"font-src 'self' https://fonts.gstatic.com;"
                    )
                    
                    # Add HSTS for HTTPS (only in production)
                    from app.core.config import settings
                    if settings.ENVIRONMENT == "production":
                        headers[b"Strict-Transport-Security"] = b"max-age=31536000; includeSubDomains; preload"
                    
                    message["headers"] = [(k, v) for k, v in headers.items()]
                
                await send(message)
            
            await self.app(scope, receive, send_wrapper)
