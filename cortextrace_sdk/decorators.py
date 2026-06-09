"""
Decorators for automatic tracing of functions and methods
"""

import functools
from typing import Callable, Optional, Any
from .tracer import Tracer, trace_context
from .types import EventType


def trace_llm(
    name: Optional[str] = None,
    model: Optional[str] = None,
    provider: Optional[str] = None,
):
    """
    Decorator to automatically trace LLM calls
    
    Usage:
        @trace_llm(name="my_llm_call", model="gpt-4", provider="openai")
        async def call_llm(prompt: str) -> str:
            # LLM call here
            return response
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            tracer = trace_context()
            if not tracer:
                return await func(*args, **kwargs)
            
            span_name = name or func.__name__
            with tracer.llm_call(span_name) as span:
                # Record input
                span.set_input(args=args, kwargs=kwargs)
                if model:
                    span.record_model(model, provider or "unknown")
                
                try:
                    result = await func(*args, **kwargs)
                    span.set_output(result=result)
                    return result
                except Exception as e:
                    span.set_error(e)
                    raise
        
        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs):
            tracer = trace_context()
            if not tracer:
                return func(*args, **kwargs)
            
            span_name = name or func.__name__
            with tracer.llm_call(span_name) as span:
                # Record input
                span.set_input(args=args, kwargs=kwargs)
                if model:
                    span.record_model(model, provider or "unknown")
                
                try:
                    result = func(*args, **kwargs)
                    span.set_output(result=result)
                    return result
                except Exception as e:
                    span.set_error(e)
                    raise
        
        # Return appropriate wrapper based on function type
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
    
    return decorator


def trace_tool(name: Optional[str] = None):
    """
    Decorator to automatically trace tool calls
    
    Usage:
        @trace_tool(name="search_api")
        def search(query: str) -> list:
            # Tool call here
            return results
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            tracer = trace_context()
            if not tracer:
                return await func(*args, **kwargs)
            
            span_name = name or func.__name__
            with tracer.tool_call(span_name) as span:
                span.set_input(args=args, kwargs=kwargs)
                
                try:
                    result = await func(*args, **kwargs)
                    span.set_output(result=result)
                    return result
                except Exception as e:
                    span.set_error(e)
                    raise
        
        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs):
            tracer = trace_context()
            if not tracer:
                return func(*args, **kwargs)
            
            span_name = name or func.__name__
            with tracer.tool_call(span_name) as span:
                span.set_input(args=args, kwargs=kwargs)
                
                try:
                    result = func(*args, **kwargs)
                    span.set_output(result=result)
                    return result
                except Exception as e:
                    span.set_error(e)
                    raise
        
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
    
    return decorator


def trace_retrieval(name: Optional[str] = None):
    """
    Decorator to automatically trace retrieval operations
    
    Usage:
        @trace_retrieval(name="vector_search")
        def search_vectors(query: str, top_k: int) -> list:
            # Retrieval here
            return documents
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            tracer = trace_context()
            if not tracer:
                return await func(*args, **kwargs)
            
            span_name = name or func.__name__
            with tracer.retrieval(span_name) as span:
                span.set_input(args=args, kwargs=kwargs)
                
                try:
                    result = await func(*args, **kwargs)
                    span.set_output(result=result)
                    return result
                except Exception as e:
                    span.set_error(e)
                    raise
        
        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs):
            tracer = trace_context()
            if not tracer:
                return func(*args, **kwargs)
            
            span_name = name or func.__name__
            with tracer.retrieval(span_name) as span:
                span.set_input(args=args, kwargs=kwargs)
                
                try:
                    result = func(*args, **kwargs)
                    span.set_output(result=result)
                    return result
                except Exception as e:
                    span.set_error(e)
                    raise
        
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
    
    return decorator


def trace_side_effect(name: Optional[str] = None):
    """
    Decorator to automatically trace side effects (email, DB writes, etc.)
    
    Usage:
        @trace_side_effect(name="send_email")
        def send_email(to: str, subject: str, body: str) -> bool:
            # Send email here
            return True
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            tracer = trace_context()
            if not tracer:
                return await func(*args, **kwargs)
            
            span_name = name or func.__name__
            with tracer.side_effect(span_name) as span:
                span.set_input(args=args, kwargs=kwargs)
                
                try:
                    result = await func(*args, **kwargs)
                    span.set_output(result=result)
                    return result
                except Exception as e:
                    span.set_error(e)
                    raise
        
        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs):
            tracer = trace_context()
            if not tracer:
                return func(*args, **kwargs)
            
            span_name = name or func.__name__
            with tracer.side_effect(span_name) as span:
                span.set_input(args=args, kwargs=kwargs)
                
                try:
                    result = func(*args, **kwargs)
                    span.set_output(result=result)
                    return result
                except Exception as e:
                    span.set_error(e)
                    raise
        
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
    
    return decorator


def trace_function(
    name: Optional[str] = None,
    event_type: EventType = EventType.LLM_CALL
):
    """
    Generic decorator for tracing any function
    
    Usage:
        @trace_function(name="my_function", event_type=EventType.TOOL_CALL)
        def my_function(data: str) -> str:
            # Function logic here
            return result
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            tracer = trace_context()
            if not tracer:
                return await func(*args, **kwargs)
            
            span_name = name or func.__name__
            with tracer.step(span_name, event_type) as span:
                span.set_input(args=args, kwargs=kwargs)
                
                try:
                    result = await func(*args, **kwargs)
                    span.set_output(result=result)
                    return result
                except Exception as e:
                    span.set_error(e)
                    raise
        
        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs):
            tracer = trace_context()
            if not tracer:
                return func(*args, **kwargs)
            
            span_name = name or func.__name__
            with tracer.step(span_name, event_type) as span:
                span.set_input(args=args, kwargs=kwargs)
                
                try:
                    result = func(*args, **kwargs)
                    span.set_output(result=result)
                    return result
                except Exception as e:
                    span.set_error(e)
                    raise
        
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
    
    return decorator


# Import asyncio at module level
import asyncio
