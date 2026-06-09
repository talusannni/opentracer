# CortexTrace TypeScript SDK

TypeScript/JavaScript SDK for tracing AI/LLM applications with CortexTrace.

## Installation

```bash
npm install @cortextrace/sdk
```

## Quick Start

```typescript
import { Tracer, EventType } from "@cortextrace/sdk";

// Initialize tracer
const tracer = new Tracer({
  apiUrl: "http://localhost:8000/api/v1",
  apiKey: "your-api-key",
  autoSubmit: true,
});

// Trace an LLM call
const span = tracer.llmCall("openai_inference");
span.setInput({ model: "gpt-4", prompt: "Explain quantum computing" });

// Your LLM call here
const response = await callOpenAI("Explain quantum computing");

span.setOutput({ response });
span.recordTokens(100, 500);
span.recordModel("gpt-4", "openai");
span.recordCost(0.02);
span.end();

// Or use the trace method for automatic tracing
await tracer.trace("my_llm_call", async (span) => {
  span.setInput({ prompt: "Hello" });
  const result = await callLLM("Hello");
  span.setOutput({ result });
  span.recordTokens(10, 50);
  return result;
}, EventType.LLM_CALL);
```

## API Reference

### Tracer

#### Constructor

```typescript
new Tracer(config?: TracerConfig)
```

**Config:**
- `apiUrl`: CortexTrace API URL (default: "http://localhost:8000/api/v1")
- `apiKey`: API key for authentication
- `traceId`: Custom trace ID (auto-generated if not provided)
- `autoSubmit`: Automatically submit events as they complete (default: true)

#### Methods

##### `step(name, eventType, parentSpanId?)`
Create a generic span for tracking a step.

```typescript
const span = tracer.step("my_step", EventType.LLM_CALL);
```

##### `llmCall(name?, parentSpanId?)`
Create a span for an LLM call.

```typescript
const span = tracer.llmCall("openai_call");
```

##### `toolCall(name, parentSpanId?)`
Create a span for a tool call.

```typescript
const span = tracer.toolCall("search_api");
```

##### `retrieval(name, parentSpanId?)`
Create a span for a retrieval operation.

```typescript
const span = tracer.retrieval("vector_search");
```

##### `sideEffect(name, parentSpanId?)`
Create a span for a side effect (e.g., sending email, writing to DB).

```typescript
const span = tracer.sideEffect("send_email");
```

##### `trace(name, fn, eventType?)`
Execute a function with automatic tracing.

```typescript
const result = await tracer.trace("my_operation", async (span) => {
  span.setInput({ data: "value" });
  const output = await doWork();
  span.setOutput({ output });
  return output;
}, EventType.LLM_CALL);
```

##### `submitAll()`
Submit all recorded events to CortexTrace.

```typescript
await tracer.submitAll();
```

##### `getTrace()`
Get all events in this trace.

```typescript
const events = tracer.getTrace();
```

##### `close()`
Close the tracer and cleanup resources.

```typescript
tracer.close();
```

### Span

#### Methods

##### `setInput(data)`
Set input parameters for this span.

```typescript
span.setInput({ prompt: "Hello", model: "gpt-4" });
```

##### `setOutput(data)`
Set output/result for this span.

```typescript
span.setOutput({ response: "Hi there!" });
```

##### `setMetadata(data)`
Set additional metadata.

```typescript
span.setMetadata({ temperature: 0.7, max_tokens: 1000 });
```

##### `recordTokens(inputTokens, outputTokens)`
Record token usage for LLM calls.

```typescript
span.recordTokens(100, 500);
```

##### `recordCost(cost, currency?)`
Record estimated cost for this span.

```typescript
span.recordCost(0.02, "USD");
```

##### `recordModel(model, provider?)`
Record the model and provider used.

```typescript
span.recordModel("gpt-4", "openai");
```

##### `setError(error, message?)`
Record an error that occurred.

```typescript
try {
  await riskyOperation();
} catch (error) {
  span.setError(error, "Operation failed");
}
```

##### `recordRetry()`
Record a retry attempt.

```typescript
span.recordRetry();
```

##### `end()`
End the span and create a trace event.

```typescript
span.end();
```

##### `step(name, eventType?)`
Create a child span.

```typescript
const childSpan = span.step("validation", EventType.TOOL_CALL);
```

## Event Types

- `EventType.LLM_CALL`: LLM inference calls
- `EventType.TOOL_CALL`: Tool/function calls
- `EventType.RETRIEVAL`: Data retrieval operations
- `EventType.SIDE_EFFECT`: Side effects (email, DB writes, etc.)
- `EventType.ERROR`: Error events

## Event Status

- `EventStatus.SUCCESS`: Operation completed successfully
- `EventStatus.ERROR`: Operation failed
- `EventStatus.PENDING`: Operation in progress
- `EventStatus.TIMEOUT`: Operation timed out

## Complete Example

```typescript
import { Tracer, EventType } from "@cortextrace/sdk";

async function main() {
  const tracer = new Tracer({
    apiUrl: "http://localhost:8000/api/v1",
    autoSubmit: true,
  });

  try {
    // LLM call
    await tracer.trace("generate_summary", async (span) => {
      span.setInput({ prompt: "Summarize this document" });
      
      const response = await callLLM("Summarize this document");
      
      span.setOutput({ response });
      span.recordTokens(150, 300);
      span.recordModel("gpt-4", "openai");
      span.recordCost(0.015);
      
      return response;
    }, EventType.LLM_CALL);

    // Tool call
    await tracer.trace("search_database", async (span) => {
      span.setInput({ query: "SELECT * FROM users" });
      
      const results = await database.query("SELECT * FROM users");
      
      span.setOutput({ count: results.length });
      
      return results;
    }, EventType.TOOL_CALL);

    // Side effect
    await tracer.trace("send_email", async (span) => {
      span.setInput({ to: "user@example.com", subject: "Hello" });
      
      await sendEmail("user@example.com", "Hello", "Body");
      
      span.setOutput({ sent: true });
      
      return true;
    }, EventType.SIDE_EFFECT);

    console.log("Trace completed successfully");
  } finally {
    tracer.close();
  }
}

main().catch(console.error);
```

## Browser Support

The SDK works in browser environments. For Node.js, ensure you have a fetch polyfill if using Node.js < 18:

```bash
npm install node-fetch
```

```typescript
import fetch from "node-fetch";
// @ts-ignore
global.fetch = fetch;
```

## License

MIT
