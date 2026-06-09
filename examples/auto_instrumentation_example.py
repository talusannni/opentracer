"""
Example: Auto-instrumentation with decorators
"""

import sys
import os
import asyncio

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cortextrace_sdk import Tracer, trace_llm, trace_tool, trace_retrieval, trace_side_effect


# Simulated functions
@trace_llm(name="openai_call", model="gpt-4", provider="openai")
async def call_llm(prompt: str) -> str:
    """Simulated LLM call with automatic tracing"""
    await asyncio.sleep(0.1)
    return f"Response to: {prompt}"


@trace_tool(name="search_database")
async def search_database(query: str) -> list:
    """Simulated tool call with automatic tracing"""
    await asyncio.sleep(0.05)
    return [{"id": 1, "name": "Result 1"}, {"id": 2, "name": "Result 2"}]


@trace_retrieval(name="vector_search")
async def vector_search(query: str, top_k: int = 5) -> list:
    """Simulated retrieval with automatic tracing"""
    await asyncio.sleep(0.03)
    return [
        {"text": f"Document {i}", "score": 0.9 - i * 0.1}
        for i in range(top_k)
    ]


@trace_side_effect(name="send_email")
async def send_email(to: str, subject: str, body: str) -> bool:
    """Simulated side effect with automatic tracing"""
    await asyncio.sleep(0.02)
    print(f"Email sent to {to}: {subject}")
    return True


async def main():
    print("CortexTrace Auto-instrumentation Example\n")
    
    # Initialize tracer
    tracer = Tracer(
        api_url="http://localhost:8000/api/v1",
        auto_submit=True,
    )
    
    print(f"Trace ID: {tracer.trace_id}\n")
    
    try:
        # Use decorated functions - they will be automatically traced
        with tracer:
            # LLM call
            response = await call_llm("Explain quantum computing")
            print(f"LLM Response: {response}\n")
            
            # Tool call
            results = await search_database("SELECT * FROM users")
            print(f"Database Results: {results}\n")
            
            # Retrieval
            docs = await vector_search("machine learning", top_k=3)
            print(f"Retrieved Documents: {docs}\n")
            
            # Side effect
            sent = await send_email(
                "user@example.com",
                "Hello",
                "This is a test email"
            )
            print(f"Email Sent: {sent}\n")
        
        print("✓ All functions traced successfully!")
        print(f"  Total events: {len(tracer.get_trace())}")
        
        # Print trace details
        for event in tracer.get_trace():
            print(f"\nEvent: {event.name}")
            print(f"  Type: {event.type}")
            print(f"  Status: {event.status}")
            print(f"  Latency: {event.extra.get('latency_ms')}ms")
    
    finally:
        tracer.close()


if __name__ == "__main__":
    asyncio.run(main())
