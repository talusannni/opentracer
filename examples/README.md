"""
CortexTrace Python SDK Examples

This directory contains examples showing how to use CortexTrace:

## Examples

1. **simple_llm_trace.py** - Basic LLM call tracing
   A minimal example showing the fundamentals of CortexTrace
   Run: `python simple_llm_trace.py`

2. **auto_instrumentation_example.py** - Auto-instrumentation example
   Demonstrates automatic tracing without manual span management
   Run: `python auto_instrumentation_example.py`

3. **langchain_integration_example.py** - LangChain integration
   Shows how to integrate CortexTrace with LangChain
   Run: `python langchain_integration_example.py`

4. **groq_agent.py** - Groq agent example
   Demonstrates tracing with Groq's LLM API
   Run: `python groq_agent.py`

## Quick Start

### 1. Start CortexTrace Server

```bash
cd /path/to/cortextrace
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 2. Run an Example

```bash
cd examples

# Simple example
python simple_llm_trace.py

# Auto-instrumentation example
python auto_instrumentation_example.py

# LangChain integration
python langchain_integration_example.py

# Groq agent example
python groq_agent.py
```

### 3. View Your Traces

Open your browser to:
- Dashboard: http://localhost:8000
- Your trace: http://localhost:8000/ui/{trace_id}

## SDK Features

### Basic Usage

```python
from cortextrace_sdk import Tracer

tracer = Tracer()

# LLM call
with tracer.llm_call("gpt4_inference") as span:
    span.set_input(prompt="Hello")
    response = call_llm("Hello")
    span.set_output(response=response)
    span.record_model("gpt-4", "openai")
    span.record_tokens(100, 50)

# Tool call
with tracer.tool_call("search_database") as span:
    span.set_input(query="users")
    results = search_db("users")
    span.set_output(count=len(results))

# Retrieval
with tracer.retrieval("vector_search") as span:
    span.set_input(query="embeddings", top_k=5)
    docs = search_vectors("embeddings", 5)
    span.set_output(documents=docs)

# Side effects (email, database writes, etc.)
with tracer.side_effect("send_email") as span:
    span.set_input(to="user@example.com")
    send_email("user@example.com", "Hello")
    span.set_output(sent=True)

# Error tracking
with tracer.step("risky_operation") as span:
    try:
        result = risky_operation()
        span.set_output(result=result)
    except Exception as e:
        span.set_error(e)
```

### Metadata & Metrics

```python
with tracer.llm_call("gpt4") as span:
    # Token usage
    span.record_tokens(input_tokens=200, output_tokens=150)
    
    # Model information
    span.record_model("gpt-4-turbo", "openai")
    
    # Custom metadata
    span.set_metadata(
        cost=0.0015,
        temperature=0.7,
        max_tokens=1000,
    )
    
    # Track retries
    for attempt in range(3):
        try:
            result = llm_call()
            break
        except Exception:
            span.record_retry()
```

### Nested Spans (Parent-Child Relationships)

```python
with tracer.step("workflow") as parent_span:
    parent_id = parent_span.span_id
    
    with tracer.step("substep_1", parent_span_id=parent_id):
        # This span will be linked to parent_span
        pass
    
    with tracer.step("substep_2", parent_span_id=parent_id):
        # This span will also be linked to parent_span
        pass
```

### Batch Operations

```python
tracer = Tracer(auto_submit=False)  # Collect events first

# Record many events...
for i in range(100):
    with tracer.step(f"batch_step_{i}"):
        pass

# Submit all at once
tracer.submit_all()
```

## Replay Workflow

After capturing a trace with an error:

1. **View the trace**: http://localhost:8000/ui/{trace_id}
2. **Create a replay**: POST /api/v1/replay
   ```json
   {
     "trace_id": "{trace_id}",
     "mode": "dry_run",
     "overrides": {
       "llm_prompt": "Modified prompt"
     }
   }
   ```
3. **View results**: Compare original vs replay outputs
4. **Dry-run safety**: Use `mode: "dry_run"` to prevent side effects (emails, payments, etc.)

## Integration Tips

- Use `auto_submit=True` (default) for real-time event tracking
- Use `auto_submit=False` for batch processing
- Events are automatically enhanced with latency and metadata
- Errors are captured with stack traces
- Token usage and cost tracking built-in
"""
