# app/schemas/trace.py

from pydantic import BaseModel, Field, validator
from typing import Optional, Dict, Any, List
from datetime import datetime
from enum import Enum
import re


class TraceEventType(str, Enum):
    LLM_CALL = "llm_call"
    TOOL_CALL = "tool_call"
    RETRIEVAL = "retrieval"
    SIDE_EFFECT = "side_effect"
    ERROR = "error"


class TraceEventStatus(str, Enum):
    SUCCESS = "success"
    ERROR = "error"
    PENDING = "pending"
    TIMEOUT = "timeout"


class TraceEventCreate(BaseModel):
    trace_id: str = Field(..., min_length=1, max_length=255, description="Unique identifier for the trace")
    span_id: str = Field(..., min_length=1, max_length=255, description="Unique identifier for the span")
    parent_span_id: Optional[str] = Field(None, max_length=255, description="Parent span identifier")

    type: TraceEventType = Field(..., description="Type of trace event")
    name: str = Field(..., min_length=1, max_length=255, description="Name of the event")

    status: TraceEventStatus = Field(TraceEventStatus.SUCCESS, description="Status of the event")

    input: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Input data")
    output: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Output data")
    extra: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Additional metadata")

    timestamp: Optional[datetime] = Field(None, description="Event timestamp")

    @validator('trace_id', 'span_id', 'parent_span_id')
    def validate_ids(cls, v):
        if v is not None:
            # Allow alphanumeric, hyphens, and underscores
            if not re.match(r'^[a-zA-Z0-9_-]+$', v):
                raise ValueError('ID can only contain alphanumeric characters, hyphens, and underscores')
        return v

    @validator('name')
    def validate_name(cls, v):
        # Sanitize name to prevent XSS
        return re.sub(r'[<>"\']', '', v)

    @validator('input', 'output', 'extra')
    def validate_json_fields(cls, v):
        if v is not None and isinstance(v, dict):
            # Limit size to prevent DoS
            if len(str(v)) > 1000000:  # 1MB limit
                raise ValueError('JSON payload too large')
        return v


class TraceEventResponse(BaseModel):
    id: str
    trace_id: str
    span_id: str
    parent_span_id: Optional[str]
    type: str
    name: str
    status: str
    input: Optional[Dict[str, Any]]
    output: Optional[Dict[str, Any]]
    extra: Optional[Dict[str, Any]]
    timestamp: datetime

    class Config:
        from_attributes = True


class TraceListResponse(BaseModel):
    traces: List[TraceEventResponse]
    total: int
    skip: int
    limit: int
    has_more: bool


class TraceQueryParams(BaseModel):
    trace_id: Optional[str] = None
    span_id: Optional[str] = None
    type: Optional[TraceEventType] = None
    status: Optional[TraceEventStatus] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    min_cost: Optional[float] = None
    page: int = Field(1, ge=1, description="Page number")
    size: int = Field(50, ge=1, le=1000, description="Page size")