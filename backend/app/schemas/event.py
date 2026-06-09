from pydantic import BaseModel
from typing import Any, Dict, Optional
from uuid import UUID
from datetime import datetime


class EventCreate(BaseModel):
    trace_id: UUID
    span_id: UUID
    event_type: str
    timestamp: datetime
    payload: Optional[Dict[str, Any]] = None