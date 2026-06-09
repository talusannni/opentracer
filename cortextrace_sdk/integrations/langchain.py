"""
LangChain integration for automatic tracing
"""

from typing import Any, Dict, Optional
from ..tracer import Tracer, trace_context
from ..types import EventType


class LangChainTracer:
    """
    Automatic tracing for LangChain applications
    
    Usage:
        from cortextrace_sdk.integrations import LangChainTracer
        
        # Initialize tracer
        cortex_tracer = Tracer(api_url="http://localhost:8000/api/v1")
        langchain_tracer = LangChainTracer(cortex_tracer)
        
        # Use with LangChain
        from langchain.callbacks import CallbackHandler
        
        callback = langchain_tracer.get_callback_handler()
        chain = LLMChain(llm=llm, callbacks=[callback])
    """
    
    def __init__(self, tracer: Tracer):
        self.tracer = tracer
        self.current_span = None
    
    def get_callback_handler(self):
        """
        Get a LangChain callback handler for automatic tracing
        
        Returns a callback handler that can be used with LangChain chains
        """
        try:
            from langchain.callbacks.base import BaseCallbackHandler
            from langchain.schema import LLMResult, AgentAction, AgentFinish
            
            class CortexTraceCallbackHandler(BaseCallbackHandler):
                def __init__(self, cortex_tracer: Tracer):
                    self.cortex_tracer = cortex_tracer
                    self.current_span = None
                
                def on_llm_start(
                    self, serialized: Dict[str, Any], prompts: list, **kwargs
                ) -> None:
                    """Called when LLM starts"""
                    self.current_span = self.cortex_tracer.llm_call("langchain_llm")
                    self.current_span.set_input(prompts=prompts, **serialized)
                
                def on_llm_end(self, response: LLMResult, **kwargs) -> None:
                    """Called when LLM ends"""
                    if self.current_span:
                        generations = response.generations
                        output = [gen[0].text for gen in generations]
                        self.current_span.set_output(output=output)
                        
                        # Record token usage if available
                        if response.llm_output and "token_usage" in response.llm_output:
                            token_usage = response.llm_output["token_usage"]
                            self.current_span.record_tokens(
                                token_usage.get("prompt_tokens", 0),
                                token_usage.get("completion_tokens", 0)
                            )
                        
                        self.current_span.end()
                        self.current_span = None
                
                def on_llm_error(
                    self, error: Exception, **kwargs
                ) -> None:
                    """Called when LLM errors"""
                    if self.current_span:
                        self.current_span.set_error(error)
                        self.current_span.end()
                        self.current_span = None
                
                def on_tool_start(
                    self, serialized: Dict[str, Any], input_str: str, **kwargs
                ) -> None:
                    """Called when tool starts"""
                    self.current_span = self.cortex_tracer.tool_call(
                        serialized.get("name", "langchain_tool")
                    )
                    self.current_span.set_input(input=input_str, **serialized)
                
                def on_tool_end(self, output: str, **kwargs) -> None:
                    """Called when tool ends"""
                    if self.current_span:
                        self.current_span.set_output(output=output)
                        self.current_span.end()
                        self.current_span = None
                
                def on_tool_error(
                    self, error: Exception, **kwargs
                ) -> None:
                    """Called when tool errors"""
                    if self.current_span:
                        self.current_span.set_error(error)
                        self.current_span.end()
                        self.current_span = None
                
                def on_chain_start(
                    self, serialized: Dict[str, Any], inputs: Dict[str, Any], **kwargs
                ) -> None:
                    """Called when chain starts"""
                    self.current_span = self.cortex_tracer.step(
                        serialized.get("name", "langchain_chain"),
                        EventType.LLM_CALL
                    )
                    self.current_span.set_input(**inputs)
                
                def on_chain_end(self, outputs: Dict[str, Any], **kwargs) -> None:
                    """Called when chain ends"""
                    if self.current_span:
                        self.current_span.set_output(**outputs)
                        self.current_span.end()
                        self.current_span = None
                
                def on_chain_error(
                    self, error: Exception, **kwargs
                ) -> None:
                    """Called when chain errors"""
                    if self.current_span:
                        self.current_span.set_error(error)
                        self.current_span.end()
                        self.current_span = None
            
            return CortexTraceCallbackHandler(self.tracer)
        
        except ImportError:
            raise ImportError(
                "LangChain is not installed. Install it with: pip install langchain"
            )


def trace_langchain_chain(chain, tracer: Tracer):
    """
    Wrap a LangChain chain with automatic tracing
    
    Usage:
        from langchain.chains import LLMChain
        from cortextrace_sdk.integrations import trace_langchain_chain
        
        chain = LLMChain(llm=llm, prompt=prompt)
        traced_chain = trace_langchain_chain(chain, tracer)
    """
    callback_handler = LangChainTracer(tracer).get_callback_handler()
    chain.callbacks = chain.callbacks or []
    chain.callbacks.append(callback_handler)
    return chain


def trace_langchain_agent(agent, tracer: Tracer):
    """
    Wrap a LangChain agent with automatic tracing
    
    Usage:
        from langchain.agents import initialize_agent
        from cortextrace_sdk.integrations import trace_langchain_agent
        
        agent = initialize_agent(tools, llm, agent="zero-shot-react-description")
        traced_agent = trace_langchain_agent(agent, tracer)
    """
    callback_handler = LangChainTracer(tracer).get_callback_handler()
    agent.callback_manager = agent.callback_manager or []
    agent.callback_manager.add_handler(callback_handler)
    return agent
