import structlog
import sys
from typing import Any, Dict

# Configure structured logging
structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
        structlog.processors.JSONRenderer()
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    wrapper_class=structlog.stdlib.BoundLogger,
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger()

def log_request(request_id: str, method: str, path: str, **kwargs: Any) -> None:
    """Log incoming request"""
    logger.info(
        "request_received",
        request_id=request_id,
        method=method,
        path=path,
        **kwargs
    )

def log_response(request_id: str, status_code: int, **kwargs: Any) -> None:
    """Log response"""
    logger.info(
        "response_sent",
        request_id=request_id,
        status_code=status_code,
        **kwargs
    )

def log_error(request_id: str, error: Exception, **kwargs: Any) -> None:
    """Log error"""
    logger.error(
        "error_occurred",
        request_id=request_id,
        error_type=type(error).__name__,
        error_message=str(error),
        **kwargs
    )
