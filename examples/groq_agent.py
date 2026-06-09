"""
Groq AI Agent with CortexTrace Integration

This example demonstrates a simple AI agent that uses Groq's fast LLM API
with full CortexTrace tracing for debugging and optimization.
"""

import os
import asyncio
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cortextrace_sdk import Tracer, EventType
import httpx


class GroqAgent:
    """Simple AI agent using Groq API with CortexTrace tracing"""
    
    def __init__(self, api_key: str, tracer: Tracer):
        self.api_key = api_key
        self.tracer = tracer
        self.base_url = "https://api.groq.com/openai/v1"
        self.model = "llama3-70b-8192"
    
    async def chat(self, message: str, system_prompt: str = None) -> str:
        """Send a message to Groq with tracing"""
        with self.tracer.llm_call("groq_chat") as span:
            span.set_input(
                model=self.model,
                message=message,
                system_prompt=system_prompt
            )
            span.record_model(self.model, "groq")
            
            try:
                headers = {
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json"
                }
                
                payload = {
                    "model": self.model,
                    "messages": []
                }
                
                if system_prompt:
                    payload["messages"].append({
                        "role": "system",
                        "content": system_prompt
                    })
                
                payload["messages"].append({
                    "role": "user",
                    "content": message
                })
                
                async with httpx.AsyncClient(timeout=60.0) as client:
                    response = await client.post(
                        f"{self.base_url}/chat/completions",
                        headers=headers,
                        json=payload
                    )
                    response.raise_for_status()
                    
                    data = response.json()
                    result = data["choices"][0]["message"]["content"]
                    
                    # Record token usage
                    usage = data.get("usage", {})
                    input_tokens = usage.get("prompt_tokens", 0)
                    output_tokens = usage.get("completion_tokens", 0)
                    span.record_tokens(input_tokens, output_tokens)
                    
                    # Record cost (Groq pricing: ~$0.59/1M input, $0.79/1M output for Llama3-70b)
                    input_cost = (input_tokens / 1_000_000) * 0.59
                    output_cost = (output_tokens / 1_000_000) * 0.79
                    span.record_cost(input_cost + output_cost, "USD")
                    
                    span.set_output(
                        response=result,
                        input_tokens=input_tokens,
                        output_tokens=output_tokens,
                        total_tokens=input_tokens + output_tokens
                    )
                    
                    return result
            
            except Exception as e:
                span.set_error(e)
                raise


async def run_agent_demo():
    """Run the Groq agent demo with CortexTrace tracing"""
    print("=" * 60)
    print("Groq AI Agent with CortexTrace Integration")
    print("=" * 60)
    
    # Get Groq API key from environment
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        print("\n[X] Error: GROQ_API_KEY environment variable not set")
        print("Please set it in .env file: GROQ_API_KEY=your_key_here")
        return
    
    # Initialize CortexTrace tracer
    tracer = Tracer(
        api_url="http://localhost:8000/api/v1",
        auto_submit=True,
    )
    
    print(f"\n[TRACE] Trace ID: {tracer.trace_id}")
    print("[INFO] All operations will be traced and submitted to CortexTrace\n")
    
    try:
        # Create agent
        agent = GroqAgent(api_key, tracer)
        
        with tracer:
            # Example 1: Simple question
            print("[EXAMPLE 1] Simple Question")
            print("-" * 40)
            response1 = await agent.chat(
                "What is quantum computing in one sentence?",
                system_prompt="You are a helpful AI assistant. Be concise."
            )
            print(f"Response: {response1}\n")
            
            # Example 2: Code generation
            print("[EXAMPLE 2] Code Generation")
            print("-" * 40)
            response2 = await agent.chat(
                "Write a Python function to calculate fibonacci numbers",
                system_prompt="You are a coding assistant. Provide clean, well-commented code."
            )
            print(f"Response: {response2}\n")
            
            # Example 3: Analysis task
            print("[EXAMPLE 3] Analysis Task")
            print("-" * 40)
            response3 = await agent.chat(
                "Analyze the pros and cons of using TypeScript vs JavaScript for web development",
                system_prompt="You are a technical analyst. Provide balanced insights."
            )
            print(f"Response: {response3}\n")
        
        # Get trace summary
        events = tracer.get_trace()
        print("=" * 60)
        print("📊 TRACE SUMMARY")
        print("=" * 60)
        print(f"Total events traced: {len(events)}")
        
        for i, event in enumerate(events, 1):
            print(f"\nEvent {i}: {event.name}")
            print(f"  Type: {event.type}")
            print(f"  Status: {event.status}")
            print(f"  Latency: {event.extra.get('latency_ms', 0)}ms")
            print(f"  Tokens: {event.extra.get('token_usage', {})}")
            print(f"  Cost: ${event.extra.get('estimated_cost', 0):.6f}")
            print(f"  Model: {event.extra.get('model', 'N/A')}")
        
        total_cost = sum(e.extra.get('estimated_cost', 0) for e in events)
        total_tokens = sum(e.extra.get('token_usage', {}).get('total_tokens', 0) for e in events)
        
        print("\n" + "=" * 60)
        print("💰 TOTAL COST & TOKENS")
        print("=" * 60)
        print(f"Total Cost: ${total_cost:.6f}")
        print(f"Total Tokens: {total_tokens}")
        
        print("\n" + "=" * 60)
        print("🔗 VIEW TRACE IN CORTEXTRACE")
        print("=" * 60)
        print(f"Open in browser: http://localhost:8000/api/v1/ui/{tracer.trace_id}")
        print(f"Or view via API: http://localhost:8000/api/v1/trace/{tracer.trace_id}")
        
    finally:
        tracer.close()
        print("\n[SUCCESS] Agent demo completed")


if __name__ == "__main__":
    asyncio.run(run_agent_demo())
