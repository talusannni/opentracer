"""Main Tracer class for CortexTrace SDK"""

import uuid
import asyncio
from typing import Any, Dict, Optional, List
from contextvars import ContextVar
import logging

from .client import CortexTraceClient
from .span import Span
from .types import EventType, EventStatus, TraceEvent

logger = logging.getLogger(__name__)

# Context variable for storing current trace
_current_trace: ContextVar[Optional["Tracer"]] = ContextVar("_current_trace", default=None)


def trace_context():
    """Get the current trace context"""
    return _current_trace.get()


class Tracer:
    """Main class for tracing AI workflows"""
    
    def __init__(
        self,
        api_url: str = "http://localhost:8000/api/v1",
        api_key: Optional[str] = None,
        trace_id: Optional[str] = None,
        auto_submit: bool = True,
        async_mode: bool = False,
    ):
        """
        Initialize Tracer
        
        Args:
            api_url: Base URL for CortexTrace API
            api_key: API key for authentication
            trace_id: Custom trace ID (auto-generated if not provided)
            auto_submit: Automatically submit events as they complete
            async_mode: Use async HTTP client
        """
        self.api_url = api_url
        self.api_key = api_key
        self.trace_id = trace_id or str(uuid.uuid4())
        self.auto_submit = auto_submit
        self.async_mode = async_mode
        
        self.client = CortexTraceClient(
            api_url=api_url,
            api_key=api_key,
            async_mode=async_mode,
        )
        
        self.spans: Dict[str, Span] = {}
        self.events: List[TraceEvent] = []
    
    def __enter__(self):
        """Context manager entry"""
        _current_trace.set(self)
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        _current_trace.set(None)
        if not self.auto_submit:
            self.submit_all()
    
    def step(
        self,
        name: str,
        event_type: EventType = EventType.LLM_CALL,
        parent_span_id: Optional[str] = None,
    ) -> Span:
        """
        Create a new span for tracking a step in the workflow
        
        Usage:
            with tracer.step("call_llm", EventType.LLM_CALL) as span:
                span.set_input(prompt="Hello")
                # do work
                span.set_output(response="Hi there!")
        
        Args:
            name: Name of this step
            event_type: Type of event (llm_call, tool_call, retrieval, side_effect, error)
            parent_span_id: Parent span ID for nested spans
        
        Returns:
            Span object
        """
        span = Span(
            trace_id=self.trace_id,
            name=name,
            event_type=event_type,
            parent_span_id=parent_span_id,
            on_event=self._on_event_complete,
        )
        self.spans[span.span_id] = span
        return span
    
    def llm_call(self, name: str = "llm_call", parent_span_id: Optional[str] = None) -> Span:
        """
        Create a span for an LLM call
        
        Usage:
            with tracer.llm_call("openai_call") as span:
                span.set_input(model="gpt-4", prompt="Hello")
                # call LLM
                span.set_output(response="Hi!")
                span.record_tokens(100, 50)
                span.record_model("gpt-4", "openai")
        """
        return self.step(name, EventType.LLM_CALL, parent_span_id)
    
    def tool_call(self, name: str, parent_span_id: Optional[str] = None) -> Span:
        """
        Create a span for a tool call
        
        Usage:
            with tracer.tool_call("search_api") as span:
                span.set_input(query="latest news")
                # call tool
                span.set_output(results=[...])
        """
        return self.step(name, EventType.TOOL_CALL, parent_span_id)
    
    def retrieval(self, name: str, parent_span_id: Optional[str] = None) -> Span:
        """
        Create a span for a retrieval operation
        
        Usage:
            with tracer.retrieval("vector_search") as span:
                span.set_input(query="embeddings", top_k=5)
                # retrieve
                span.set_output(documents=[...])
        """
        return self.step(name, EventType.RETRIEVAL, parent_span_id)
    
    def side_effect(self, name: str, parent_span_id: Optional[str] = None) -> Span:
        """
        Create a span for a side effect (e.g., sending email, writing to DB)
        
        Usage:
            with tracer.side_effect("send_email") as span:
                span.set_input(to="user@example.com", subject="Hello")
                # send email
                span.set_output(sent=True)
        """
        return self.step(name, EventType.SIDE_EFFECT, parent_span_id)
    
    def _on_event_complete(self, event: TraceEvent):
        """Internal callback when a span completes"""
        self.events.append(event)
        if self.auto_submit:
            try:
                self.client.submit_event(event.to_dict())
                logger.debug(f"Submitted event: {event.name}")
            except Exception as e:
                logger.error(f"Failed to submit event: {e}")
    
    def submit_all(self):
        """Submit all recorded events to CortexTrace"""
        submitted = 0
        for event in self.events:
            try:
                self.client.submit_event(event.to_dict())
                submitted += 1
            except Exception as e:
                logger.error(f"Failed to submit event {event.span_id}: {e}")
        
        logger.info(f"Submitted {submitted}/{len(self.events)} events")
        return submitted
    
    async def submit_all_async(self):
        """Submit all recorded events to CortexTrace (async)"""
        tasks = []
        for event in self.events:
            tasks.append(self.client.submit_event_async(event.to_dict()))
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        submitted = sum(1 for r in results if not isinstance(r, Exception))
        logger.info(f"Submitted {submitted}/{len(self.events)} events")
        return submitted
    
    def get_trace(self) -> List[TraceEvent]:
        """Get all events in this trace"""
        return self.events.copy()
    
    def close(self):
        """Close client connections"""
        self.client.close()
    
    async def aclose(self):
        """Close async client connections"""
        await self.client.aclose()
