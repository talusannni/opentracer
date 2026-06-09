"""
Simple Example: Basic LLM Tracing

A minimal example showing how to trace an LLM call with CortexTrace.
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cortextrace_sdk import Tracer


def chat_with_llm(prompt: str) -> str:
    """Simple LLM chat function"""
    # In real usage, you'd call OpenAI, Claude, etc.
    return f"Response to: {prompt}"


def main():
    print("CortexTrace: Simple LLM Tracing Example\n")
    
    # Create tracer
    tracer = Tracer()
    print(f"Trace ID: {tracer.trace_id}\n")
    
    try:
        # Record an LLM call
        with tracer.llm_call("generate_summary") as span:
            user_prompt = "Summarize the benefits of AI"
            
            # Set input
            span.set_input(prompt=user_prompt)
            
            # Call LLM (or in real code, call OpenAI API)
            response = chat_with_llm(user_prompt)
            
            # Set output and metadata
            span.set_output(response=response)
            span.record_model("gpt-4", "openai")
            span.record_tokens(input_tokens=15, output_tokens=50)
        
        print("Trace recorded successfully!")
        print(f"  Trace ID: {tracer.trace_id}")
        print(f"  Events: {len(tracer.get_trace())}")
        
        # Optional: Print trace details
        for event in tracer.get_trace():
            print(f"\nEvent: {event.name}")
            print(f"  Type: {event.type}")
            print(f"  Status: {event.status}")
            print(f"  Latency: {event.extra.get('latency_ms')}ms")
    
    finally:
        tracer.close()


if __name__ == "__main__":
    main()
