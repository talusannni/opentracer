"""Span class for tracking individual execution steps"""

import uuid
import time
from typing import Any, Dict, Optional, Callable
from contextlib import contextmanager
import logging

from .types import EventType, EventStatus, TraceEvent

logger = logging.getLogger(__name__)


class Span:
    """Represents a single span/step in a trace"""
    
    def __init__(
        self,
        trace_id: str,
        name: str,
        event_type: EventType = EventType.LLM_CALL,
        parent_span_id: Optional[str] = None,
        on_event: Optional[Callable[[TraceEvent], None]] = None,
    ):
        """
        Initialize a span
        
        Args:
            trace_id: ID of the parent trace
            name: Name of this span
            event_type: Type of event (llm_call, tool_call, etc.)
            parent_span_id: Parent span ID if this is a child span
            on_event: Callback function when event is ready to submit
        """
        self.trace_id = trace_id
        self.span_id = str(uuid.uuid4())
        self.name = name
        self.event_type = event_type
        self.parent_span_id = parent_span_id
        self.on_event = on_event
        
        self.start_time = time.time()
        self.end_time: Optional[float] = None
        self.status = EventStatus.PENDING
        self.input: Dict[str, Any] = {}
        self.output: Dict[str, Any] = {}
        self.extra: Dict[str, Any] = {}
        self.error: Optional[Exception] = None
        self.retry_count = 0
        self.token_usage: Dict[str, Any] = {}
        self.model: Optional[str] = None
        self.provider: Optional[str] = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_val:
            self.set_error(exc_val)
        self.end()
        return False
    
    def set_input(self, **kwargs) -> "Span":
        """Set input parameters for this span"""
        self.input = kwargs
        return self
    
    def set_output(self, **kwargs) -> "Span":
        """Set output/result for this span"""
        self.output = kwargs
        self.status = EventStatus.SUCCESS
        return self
    
    def set_metadata(self, **kwargs) -> "Span":
        """Set additional metadata"""
        self.extra.update(kwargs)
        return self
    
    def record_retry(self):
        """Record a retry attempt"""
        self.retry_count += 1
        self.extra["retry_count"] = self.retry_count
    
    def record_tokens(self, input_tokens: int = 0, output_tokens: int = 0):
        """Record token usage for LLM calls"""
        self.token_usage = {
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "total_tokens": input_tokens + output_tokens,
        }
        self.extra["token_usage"] = self.token_usage
        return self
    
    def record_cost(self, cost: float, currency: str = "USD") -> "Span":
        """Record estimated cost for this span"""
        self.extra["estimated_cost"] = float(cost)
        self.extra["currency"] = currency
        return self

    def record_model(self, model: str, provider: str = "unknown"):
        """Record the model and provider used"""
        self.model = model
        self.provider = provider
        self.extra["model"] = model
        self.extra["provider"] = provider
        return self
    
    def set_error(self, error: Exception, message: Optional[str] = None):
        """Record an error that occurred"""
        self.error = error
        self.status = EventStatus.ERROR
        self.extra["error_type"] = type(error).__name__
        self.extra["error_message"] = message or str(error)
        if hasattr(error, "__traceback__"):
            import traceback
            self.extra["stack_trace"] = traceback.format_exc()
    
    def end(self) -> TraceEvent:
        """
        End the span and create a trace event
        
        Returns:
            TraceEvent object representing this span
        """
        self.end_time = time.time()
        latency_ms = int((self.end_time - self.start_time) * 1000)
        self.extra["latency_ms"] = latency_ms
        
        event = TraceEvent(
            trace_id=self.trace_id,
            span_id=self.span_id,
            type=self.event_type,
            name=self.name,
            status=self.status,
            parent_span_id=self.parent_span_id,
            input=self.input,
            output=self.output,
            extra=self.extra,
        )
        
        # Call callback if provided
        if self.on_event:
            try:
                self.on_event(event)
            except Exception as e:
                logger.error(f"Error in span callback: {e}")
        
        return event
    
    @contextmanager
    def step(self, name: str, event_type: EventType = EventType.TOOL_CALL):
        """
        Context manager for creating a child span
        
        Usage:
            with span.step("validate_input", EventType.TOOL_CALL) as child_span:
                child_span.set_input(data=data)
                # do work
                child_span.set_output(valid=True)
        """
        child_span = Span(
            trace_id=self.trace_id,
            name=name,
            event_type=event_type,
            parent_span_id=self.span_id,
            on_event=self.on_event,
        )
        try:
            yield child_span
        except Exception as e:
            child_span.set_error(e)
            raise
        finally:
            child_span.end()
