# CortexTrace Python SDK

The official Python SDK for CortexTrace - trace, debug, and optimize your AI applications.

## Installation

```bash
pip install cortextrace-sdk
```

Or install from source:
```bash
git clone https://github.com/cortextrace/cortextrace.git
cd cortextrace/cortextrace_sdk
pip install -e .
```

## Quick Start

```python
from cortextrace_sdk import Tracer

# Initialize tracer
tracer = Tracer(api_url="http://localhost:8000/api/v1")

# Trace an LLM call
with tracer.llm_call("gpt4_call") as span:
    span.set_input(prompt="Hello, world!")
    response = "Hi there!"  # Your LLM call here
    span.set_output(response=response)
    span.record_model("gpt-4", "openai")
    span.record_tokens(input_tokens=2, output_tokens=10)

# View your trace
print(f"Trace ID: {tracer.trace_id}")
tracer.close()
```

## Core Concepts

### Tracer

The main entry point for tracing your application.

```python
tracer = Tracer(
    api_url="http://localhost:8000/api/v1",  # CortexTrace server
    api_key=None,                             # Optional auth
    trace_id=None,                            # Auto-generated if not provided
    auto_submit=True,                         # Send events immediately
    async_mode=False,                         # Sync or async
)
```

### Spans

A span represents a single operation (LLM call, tool call, etc.).

```python
# LLM call
with tracer.llm_call("my_llm_call") as span:
    span.set_input(prompt="...")
    # do work
    span.set_output(response="...")
    span.record_tokens(100, 50)
    span.record_model("gpt-4", "openai")

# Tool call
with tracer.tool_call("search_database") as span:
    span.set_input(query="...")
    # do work
    span.set_output(results=[...])

# Retrieval
with tracer.retrieval("vector_search") as span:
    span.set_input(query="...")
    # do work
    span.set_output(documents=[...])

# Side effect (email, DB write, API call, etc.)
with tracer.side_effect("send_email") as span:
    span.set_input(to="...", subject="...")
    # do work
    span.set_output(sent=True)

# Generic step
with tracer.step("custom_step", EventType.TOOL_CALL) as span:
    span.set_input(...)
    # do work
    span.set_output(...)
```

### Error Handling

Errors are automatically captured:

```python
with tracer.llm_call("risky_call") as span:
    try:
        result = risky_operation()
        span.set_output(result=result)
    except Exception as e:
        span.set_error(e, message="Operation failed")
        raise
```

### Metadata

Track custom metadata:

```python
with tracer.llm_call("gpt4") as span:
    # Model and tokens
    span.record_model("gpt-4-turbo", "openai")
    span.record_tokens(input_tokens=200, output_tokens=150)
    
    # Custom metadata
    span.set_metadata(
        temperature=0.7,
        max_tokens=1000,
        cost=0.0015,
        latency_target_ms=500,
    )
    
    # Retry tracking
    for attempt in range(3):
        try:
            result = llm.complete(...)
            break
        except Exception:
            span.record_retry()
```

### Nested Spans (Parent-Child Relationships)

```python
with tracer.step("workflow") as parent:
    parent_id = parent.span_id
    
    with tracer.step("step_1", parent_span_id=parent_id):
        # Child of parent
        pass
    
    with tracer.step("step_2", parent_span_id=parent_id):
        # Also child of parent
        pass
```

### Batch Operations

```python
# Collect events first
tracer = Tracer(auto_submit=False)

for i in range(100):
    with tracer.step(f"batch_step_{i}"):
        do_work()

# Submit all at once
tracer.submit_all()
```

### Context Variable

Get the current tracer in nested functions:

```python
from cortextrace_sdk import trace_context

def helper_function():
    tracer = trace_context()
    if tracer:
        with tracer.step("helper_step"):
            # do work
            pass

with Tracer() as tracer:
    helper_function()  # Can access tracer via context
```

## Real-World Examples

### Example 1: RAG Application

```python
from cortextrace_sdk import Tracer, EventType

tracer = Tracer()

# Retrieve documents
with tracer.retrieval("vector_search") as span:
    span.set_input(query="latest AI news", top_k=5)
    docs = retrieval_system.search("latest AI news", top_k=5)
    span.set_output(documents=[d.id for d in docs])

# Generate response with LLM
with tracer.llm_call("generate_answer") as span:
    context = "\n".join([d.content for d in docs])
    prompt = f"Based on:\n{context}\n\nAnswer: How is AI evolving?"
    
    span.set_input(prompt=prompt, context_docs=len(docs))
    response = llm.complete(prompt)
    span.set_output(response=response)
    span.record_model("gpt-4", "openai")
    span.record_tokens(600, 200)

tracer.close()
```

### Example 2: Tool Use

```python
tracer = Tracer()

# Call a tool
with tracer.tool_call("get_weather") as span:
    location = "San Francisco"
    span.set_input(location=location)
    
    weather = weather_api.get(location)
    span.set_output(
        temperature=weather.temp,
        condition=weather.condition,
    )

# Use result in LLM
with tracer.llm_call("summarize") as span:
    prompt = f"Weather in {location}: {weather.condition}, {weather.temp}°F. Summarize."
    span.set_input(prompt=prompt)
    
    summary = llm.complete(prompt)
    span.set_output(summary=summary)
    span.record_model("gpt-3.5-turbo", "openai")

tracer.close()
```

### Example 3: Multi-step Workflow with Error Handling

```python
tracer = Tracer(trace_id="workflow_001")

try:
    # Step 1: Validate input
    with tracer.step("validate_input") as span:
        span.set_input(data=user_input)
        if not validate(user_input):
            span.set_error(ValueError("Invalid input"))
            raise ValueError("Invalid input")
        span.set_output(valid=True)
    
    # Step 2: Process with retries
    max_retries = 3
    with tracer.step("process_data") as span:
        for attempt in range(max_retries):
            try:
                result = process(user_input)
                span.set_output(result=result)
                break
            except Exception as e:
                span.record_retry()
                if attempt == max_retries - 1:
                    span.set_error(e)
                    raise
    
    # Step 3: Send result (side effect)
    with tracer.side_effect("send_result") as span:
        span.set_input(recipient="user@example.com")
        send_email(user_email, result)
        span.set_output(sent=True)

except Exception as e:
    print(f"Error: {e}")
finally:
    tracer.close()
```

## Async Support

```python
import asyncio
from cortextrace_sdk import Tracer

async def main():
    tracer = Tracer(async_mode=True)
    
    # Use async submission
    with tracer.llm_call("async_call") as span:
        response = await llm.complete_async("Hello")
        span.set_output(response=response)
    
    await tracer.submit_all_async()
    await tracer.aclose()

asyncio.run(main())
```

## Configuration

### Environment Variables

```bash
export CORTEXTRACE_URL="http://cortextrace.mycompany.com/api/v1"
export CORTEXTRACE_API_KEY="your-api-key"
export CORTEXTRACE_AUTO_SUBMIT="true"
```

### Programmatic Configuration

```python
from cortextrace_sdk import Tracer

tracer = Tracer(
    api_url=os.getenv("CORTEXTRACE_URL", "http://localhost:8000/api/v1"),
    api_key=os.getenv("CORTEXTRACE_API_KEY"),
    auto_submit=os.getenv("CORTEXTRACE_AUTO_SUBMIT", "true").lower() == "true",
)
```

## API Reference

### Tracer

```python
tracer = Tracer(
    api_url: str = "http://localhost:8000/api/v1",
    api_key: Optional[str] = None,
    trace_id: Optional[str] = None,
    auto_submit: bool = True,
    async_mode: bool = False,
)

# Methods
tracer.step(name, event_type, parent_span_id) -> Span
tracer.llm_call(name, parent_span_id) -> Span
tracer.tool_call(name, parent_span_id) -> Span
tracer.retrieval(name, parent_span_id) -> Span
tracer.side_effect(name, parent_span_id) -> Span
tracer.get_trace() -> List[TraceEvent]
tracer.submit_all() -> int
tracer.close() -> None
```

### Span

```python
span = tracer.step("my_step")

# Methods
span.set_input(**kwargs) -> Span
span.set_output(**kwargs) -> Span
span.set_metadata(**kwargs) -> Span
span.record_retry() -> None
span.record_tokens(input_tokens, output_tokens) -> None
span.record_model(model, provider) -> None
span.set_error(error, message) -> None
span.end() -> TraceEvent
```

## Troubleshooting

### Connection Error

```
Error: Failed to submit trace event: Connection refused
```

**Solution**: Make sure CortexTrace server is running:
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

### Authentication Error

```
Error: 401 Unauthorized
```

**Solution**: Provide valid API key:
```python
tracer = Tracer(api_key="your-valid-api-key")
```

### Events Not Appearing

**Solution**: Make sure `auto_submit=True` (default) or call `tracer.submit_all()`:
```python
tracer = Tracer(auto_submit=True)  # Default
# OR
tracer.submit_all()  # If auto_submit=False
```

## Contributing

We welcome contributions! Please see [CONTRIBUTING.md](../../CONTRIBUTING.md)

## License

MIT License - See [LICENSE](../../LICENSE)

## Support

-  GitHub Issues: [Report bugs](https://github.com/talusannni/opentracer/issues)
- � GitHub Discussions: [Ask questions](https://github.com/talusannni/opentracer/discussions)
