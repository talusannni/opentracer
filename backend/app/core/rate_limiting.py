# app/core/rate_limiting.py

from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from fastapi import Request, Response, HTTPException, status
from app.core.config import settings
from app.core.logging import logger
import os
import time
from collections import defaultdict

# Initialize rate limiter
limiter = Limiter(key_func=get_remote_address)

# Rate limit configurations
RATE_LIMITS = {
    "default": "100/minute",
    "login": "5/minute",
    "register": "3/minute",
    "password_reset": "3/minute",
    "trace_api": "1000/minute"
}

# Check if rate limiting is enabled
RATE_LIMITING_ENABLED = os.getenv("RATE_LIMIT_ENABLED", "true").lower() == "true"

# API key failure tracking (in-memory)
api_key_failures = defaultdict(list)
API_KEY_FAILURE_THRESHOLD = 5
API_KEY_FAILURE_WINDOW = 60  # seconds

def get_rate_limit(limit_type: str = "default") -> str:
    """Get rate limit for specific type"""
    return RATE_LIMITS.get(limit_type, RATE_LIMITS["default"])

def is_debug_mode(request: Request) -> bool:
    """Check if we're in debug mode"""
    # Check various debug indicators
    debug_indicators = [
        os.getenv("DEBUG", "false").lower() == "true",
        os.getenv("BYPASS_RATE_LIMIT", "false").lower() == "true",
        request.query_params.get("debug") == "true",
        request.headers.get("X-Debug-Mode") == "true",
        request.headers.get("X-Debug-User") == "true"
    ]
    
    return any(debug_indicators)

async def rate_limit_exceeded_handler(request: Request, exc: RateLimitExceeded):
    """Handle rate limit exceeded errors"""
    logger.warning(f"Rate limit exceeded for {request.client.host}: {exc.detail}")
    
    return Response(
        content={"detail": "Rate limit exceeded", "retry_after": exc.retry_after},
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        headers={"Retry-After": str(exc.retry_after)}
    )

def get_limiter():
    """Get the rate limiter instance"""
    return limiter if RATE_LIMITING_ENABLED else None

def record_api_key_failure(api_key_prefix: str, client_ip: str) -> bool:
    """
    Record a failed API key attempt and check if it should be throttled.
    
    Returns True if the request should be throttled (blocked).
    """
    if not RATE_LIMITING_ENABLED:
        return False
    
    current_time = time.time()
    key = f"{api_key_prefix}:{client_ip}"
    
    # Clean up old failures outside the window
    api_key_failures[key] = [
        t for t in api_key_failures[key] 
        if current_time - t < API_KEY_FAILURE_WINDOW
    ]
    
    # Add current failure
    api_key_failures[key].append(current_time)
    
    # Check if threshold exceeded
    if len(api_key_failures[key]) >= API_KEY_FAILURE_THRESHOLD:
        logger.warning(
            f"API key failure threshold exceeded for {api_key_prefix} from {client_ip}: "
            f"{len(api_key_failures[key])} failures in {API_KEY_FAILURE_WINDOW}s"
        )
        return True
    
    return False

def reset_api_key_failures(api_key_prefix: str, client_ip: str):
    """Reset failure count for an API key (called on successful validation)"""
    key = f"{api_key_prefix}:{client_ip}"
    if key in api_key_failures:
        del api_key_failures[key]
