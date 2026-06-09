"""Type definitions for CortexTrace SDK"""

from enum import Enum
from typing import Any, Dict, Optional


class EventType(str, Enum):
    """Supported event types for tracing"""
    LLM_CALL = "llm_call"
    TOOL_CALL = "tool_call"
    SIDE_EFFECT = "side_effect"
    RETRIEVAL = "retrieval"
    ERROR = "error"


class EventStatus(str, Enum):
    """Status of trace events"""
    SUCCESS = "success"
    ERROR = "error"
    PENDING = "pending"
    TIMEOUT = "timeout"


class TraceEvent:
    """Represents a trace event to be sent to CortexTrace"""
    
    def __init__(
        self,
        trace_id: str,
        span_id: str,
        type: EventType,
        name: str,
        status: EventStatus = EventStatus.SUCCESS,
        parent_span_id: Optional[str] = None,
        input: Optional[Dict[str, Any]] = None,
        output: Optional[Dict[str, Any]] = None,
        extra: Optional[Dict[str, Any]] = None,
    ):
        self.trace_id = trace_id
        self.span_id = span_id
        self.type = type
        self.name = name
        self.status = status
        self.parent_span_id = parent_span_id
        self.input = input or {}
        self.output = output or {}
        self.extra = extra or {}

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for API submission"""
        return {
            "trace_id": self.trace_id,
            "span_id": self.span_id,
            "type": self.type.value,
            "name": self.name,
            "status": self.status.value,
            "parent_span_id": self.parent_span_id,
            "input": self.input,
            "output": self.output,
            "extra": self.extra,
        }
