/**
 * Main Tracer class for CortexTrace SDK
 */

import { v4 as uuidv4 } from "uuid";
import { EventType, EventStatus, TraceEvent, TracerConfig } from "./types";
import { CortexTraceClient } from "./client";
import { Span } from "./span";

let currentTracer: Tracer | null = null;

export function getCurrentTracer(): Tracer | null {
  return currentTracer;
}

export class Tracer {
  public readonly traceId: string;
  public readonly apiUrl: string;
  public readonly apiKey?: string;
  public readonly autoSubmit: boolean;
  
  private client: CortexTraceClient;
  private spans: Map<string, Span>;
  private events: TraceEvent[];

  constructor(config: TracerConfig = {}) {
    this.apiUrl = config.apiUrl || "http://localhost:8000/api/v1";
    this.apiKey = config.apiKey;
    this.traceId = config.traceId || uuidv4();
    this.autoSubmit = config.autoSubmit !== false;
    
    this.client = new CortexTraceClient(this.apiUrl, this.apiKey);
    this.spans = new Map();
    this.events = [];
  }

  /**
   * Create a generic span for tracking a step
   */
  step(
    name: string,
    eventType: EventType = EventType.LLM_CALL,
    parentSpanId?: string
  ): Span {
    const span = new Span(
      this.traceId,
      name,
      eventType,
      this.onEventComplete.bind(this),
      parentSpanId
    );
    this.spans.set(span.spanId, span);
    return span;
  }

  /**
   * Create a span for an LLM call
   */
  llmCall(name: string = "llm_call", parentSpanId?: string): Span {
    return this.step(name, EventType.LLM_CALL, parentSpanId);
  }

  /**
   * Create a span for a tool call
   */
  toolCall(name: string, parentSpanId?: string): Span {
    return this.step(name, EventType.TOOL_CALL, parentSpanId);
  }

  /**
   * Create a span for a retrieval operation
   */
  retrieval(name: string, parentSpanId?: string): Span {
    return this.step(name, EventType.RETRIEVAL, parentSpanId);
  }

  /**
   * Create a span for a side effect (e.g., sending email, writing to DB)
   */
  sideEffect(name: string, parentSpanId?: string): Span {
    return this.step(name, EventType.SIDE_EFFECT, parentSpanId);
  }

  /**
   * Execute a function with automatic tracing
   */
  async trace<T>(
    name: string,
    fn: (span: Span) => Promise<T> | T,
    eventType: EventType = EventType.LLM_CALL
  ): Promise<T> {
    const span = this.step(name, eventType);
    try {
      const result = await fn(span);
      return result;
    } catch (error) {
      if (error instanceof Error) {
        span.setError(error);
      }
      throw error;
    } finally {
      span.end();
    }
  }

  private onEventComplete(event: TraceEvent): void {
    this.events.push(event);
    if (this.autoSubmit) {
      try {
        this.client.submitEvent(event);
      } catch (error) {
        console.error(`Failed to submit event: ${error}`);
      }
    }
  }

  /**
   * Submit all recorded events to CortexTrace
   */
  async submitAll(): Promise<number> {
    const submitted = await this.client.submitEvents(this.events);
    console.log(`Submitted ${submitted}/${this.events.length} events`);
    return submitted;
  }

  /**
   * Get all events in this trace
   */
  getTrace(): TraceEvent[] {
    return [...this.events];
  }

  /**
   * Close the tracer and cleanup resources
   */
  close(): void {
    if (!this.autoSubmit && this.events.length > 0) {
      this.submitAll();
    }
    this.client.close();
  }

  /**
   * Set this tracer as the current context tracer
   */
  static setCurrent(tracer: Tracer): void {
    currentTracer = tracer;
  }

  /**
   * Get the current context tracer
   */
  static getCurrent(): Tracer | null {
    return currentTracer;
  }
}
