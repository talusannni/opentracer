"""
LlamaIndex integration for automatic tracing
"""

from typing import Any, Dict, Optional
from ..tracer import Tracer
from ..types import EventType


class LlamaIndexTracer:
    """
    Automatic tracing for LlamaIndex applications
    
    Usage:
        from cortextrace_sdk.integrations import LlamaIndexTracer
        
        # Initialize tracer
        cortex_tracer = Tracer(api_url="http://localhost:8000/api/v1")
        llamaindex_tracer = LlamaIndexTracer(cortex_tracer)
        
        # Use with LlamaIndex
        llamaindex_tracer.setup()
        
        # Your LlamaIndex code
        index = VectorStoreIndex.from_documents(documents)
        query_engine = index.as_query_engine()
        response = query_engine.query("What is the meaning of life?")
    """
    
    def __init__(self, tracer: Tracer):
        self.tracer = tracer
        self.current_span = None
    
    def setup(self):
        """
        Setup LlamaIndex tracing
        """
        try:
            from llama_index import set_global_handler
            from llama_index.callbacks import CallbackManager
            
            class CortexTraceCallbackHandler:
                def __init__(self, cortex_tracer: Tracer):
                    self.cortex_tracer = cortex_tracer
                    self.current_span = None
                
                def on_event(self, event_type: str, payload: Dict[str, Any]) -> None:
                    """Handle LlamaIndex events"""
                    if event_type == "llm-start":
                        self.current_span = self.cortex_tracer.llm_call("llamaindex_llm")
                        self.current_span.set_input(**payload)
                    
                    elif event_type == "llm-end":
                        if self.current_span:
                            self.current_span.set_output(**payload)
                            if "token_usage" in payload:
                                token_usage = payload["token_usage"]
                                self.current_span.record_tokens(
                                    token_usage.get("prompt_tokens", 0),
                                    token_usage.get("completion_tokens", 0)
                                )
                            self.current_span.end()
                            self.current_span = None
                    
                    elif event_type == "llm-error":
                        if self.current_span:
                            error = payload.get("error", Exception("Unknown error"))
                            self.current_span.set_error(error)
                            self.current_span.end()
                            self.current_span = None
                    
                    elif event_type == "query-start":
                        self.current_span = self.cortex_tracer.retrieval("llamaindex_query")
                        self.current_span.set_input(**payload)
                    
                    elif event_type == "query-end":
                        if self.current_span:
                            self.current_span.set_output(**payload)
                            self.current_span.end()
                            self.current_span = None
            
            callback_handler = CortexTraceCallbackHandler(self.tracer)
            callback_manager = CallbackManager([callback_handler])
            set_global_handler("simple", callback_manager)
            
        except ImportError:
            raise ImportError(
                "LlamaIndex is not installed. Install it with: pip install llama-index"
            )


def trace_llamaindex_index(index, tracer: Tracer):
    """
    Wrap a LlamaIndex with automatic tracing
    
    Usage:
        from llama_index import VectorStoreIndex
        from cortextrace_sdk.integrations import trace_llamaindex_index
        
        index = VectorStoreIndex.from_documents(documents)
        traced_index = trace_llamaindex_index(index, tracer)
    """
    llamaindex_tracer = LlamaIndexTracer(tracer)
    llamaindex_tracer.setup()
    return index


def trace_llamaindex_query_engine(query_engine, tracer: Tracer):
    """
    Wrap a LlamaIndex query engine with automatic tracing
    
    Usage:
        from cortextrace_sdk.integrations import trace_llamaindex_query_engine
        
        query_engine = index.as_query_engine()
        traced_engine = trace_llamaindex_query_engine(query_engine, tracer)
    """
    llamaindex_tracer = LlamaIndexTracer(tracer)
    llamaindex_tracer.setup()
    return query_engine
