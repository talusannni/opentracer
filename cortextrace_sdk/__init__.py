"""CortexTrace SDK - Official Python SDK for CortexTrace"""

__version__ = "0.1.0"
__author__ = "CortexTrace Python SDK"

from .tracer import Tracer, trace_context
from .span import Span
from .client import CortexTraceClient
from .types import EventType, EventStatus, TraceEvent
from .decorators import (
    trace_llm,
    trace_tool,
    trace_retrieval,
    trace_side_effect,
    trace_function,
)

__all__ = [
    "Tracer",
    "trace_context",
    "Span",
    "CortexTraceClient",
    "EventType",
    "EventStatus",
    "TraceEvent",
    "trace_llm",
    "trace_tool",
    "trace_retrieval",
    "trace_side_effect",
    "trace_function",
]
