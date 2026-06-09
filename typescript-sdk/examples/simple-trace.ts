/**
 * Simple example: Basic LLM tracing
 */

import { Tracer, EventType } from "../src";

async function mockLLMCall(prompt: string): Promise<string> {
  // Simulate an LLM call
  return `Response to: ${prompt}`;
}

async function main() {
  console.log("CortexTrace TypeScript SDK - Simple Example\n");

  const tracer = new Tracer({
    apiUrl: "http://localhost:8000/api/v1",
    autoSubmit: true,
  });

  console.log(`Trace ID: ${tracer.traceId}\n`);

  try {
    // Method 1: Manual span creation
    const span = tracer.llmCall("generate_summary");
    span.setInput({ prompt: "Summarize the benefits of AI" });

    const response = await mockLLMCall("Summarize the benefits of AI");

    span.setOutput({ response });
    span.recordTokens(15, 50);
    span.recordModel("gpt-4", "openai");
    span.recordCost(0.01);
    span.end();

    console.log("✓ Trace recorded successfully!");
    console.log(`  Trace ID: ${tracer.traceId}`);
    console.log(`  Events: ${tracer.getTrace().length}`);

    // Method 2: Using trace() method
    await tracer.trace("another_call", async (span) => {
      span.setInput({ prompt: "What is machine learning?" });
      const result = await mockLLMCall("What is machine learning?");
      span.setOutput({ response: result });
      span.recordTokens(10, 30);
      return result;
    }, EventType.LLM_CALL);

    console.log("✓ Second trace recorded successfully!");
    console.log(`  Total events: ${tracer.getTrace().length}`);

    // Print trace details
    console.log("\nTrace Events:");
    for (const event of tracer.getTrace()) {
      console.log(`\nEvent: ${event.name}`);
      console.log(`  Type: ${event.type}`);
      console.log(`  Status: ${event.status}`);
      console.log(`  Latency: ${event.extra.latency_ms}ms`);
    }
  } finally {
    tracer.close();
  }
}

main().catch(console.error);
