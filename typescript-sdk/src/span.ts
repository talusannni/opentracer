/**
 * Span class for tracking individual execution steps
 */

import { v4 as uuidv4 } from "uuid";
import { EventType, EventStatus, TraceEvent } from "./types";

type EventCallback = (event: TraceEvent) => void;

export class Span {
  public readonly traceId: string;
  public readonly spanId: string;
  public readonly name: string;
  public readonly eventType: EventType;
  public readonly parentSpanId?: string;
  
  private startTime: number;
  private endTime?: number;
  private status: EventStatus;
  private input: Record<string, any>;
  private output: Record<string, any>;
  private extra: Record<string, any>;
  private error?: Error;
  private retryCount: number;
  private onEvent?: EventCallback;

  constructor(
    traceId: string,
    name: string,
    eventType: EventType,
    onEvent?: EventCallback,
    parentSpanId?: string
  ) {
    this.traceId = traceId;
    this.spanId = uuidv4();
    this.name = name;
    this.eventType = eventType;
    this.parentSpanId = parentSpanId;
    this.onEvent = onEvent;
    
    this.startTime = Date.now();
    this.status = EventStatus.PENDING;
    this.input = {};
    this.output = {};
    this.extra = {};
    this.retryCount = 0;
  }

  setInput(data: Record<string, any>): this {
    this.input = data;
    return this;
  }

  setOutput(data: Record<string, any>): this {
    this.output = data;
    this.status = EventStatus.SUCCESS;
    return this;
  }

  setMetadata(data: Record<string, any>): this {
    Object.assign(this.extra, data);
    return this;
  }

  recordRetry(): void {
    this.retryCount++;
    this.extra["retry_count"] = this.retryCount;
  }

  recordTokens(inputTokens: number, outputTokens: number): this {
    const tokenUsage = {
      input_tokens: inputTokens,
      output_tokens: outputTokens,
      total_tokens: inputTokens + outputTokens,
    };
    this.extra["token_usage"] = tokenUsage;
    return this;
  }

  recordCost(cost: number, currency: string = "USD"): this {
    this.extra["estimated_cost"] = cost;
    this.extra["currency"] = currency;
    return this;
  }

  recordModel(model: string, provider: string = "unknown"): this {
    this.extra["model"] = model;
    this.extra["provider"] = provider;
    return this;
  }

  setError(error: Error, message?: string): void {
    this.error = error;
    this.status = EventStatus.ERROR;
    this.extra["error_type"] = error.constructor.name;
    this.extra["error_message"] = message || error.message;
    this.extra["stack_trace"] = error.stack || "";
  }

  end(): TraceEvent {
    this.endTime = Date.now();
    const latencyMs = this.endTime - this.startTime;
    this.extra["latency_ms"] = latencyMs;

    const event: TraceEvent = {
      trace_id: this.traceId,
      span_id: this.spanId,
      type: this.eventType,
      name: this.name,
      status: this.status,
      parent_span_id: this.parentSpanId,
      input: this.input,
      output: this.output,
      extra: this.extra,
      timestamp: new Date(this.startTime).toISOString(),
    };

    if (this.onEvent) {
      try {
        this.onEvent(event);
      } catch (error) {
        console.error("Error in span callback:", error);
      }
    }

    return event;
  }

  step(name: string, eventType: EventType = EventType.TOOL_CALL): Span {
    const childSpan = new Span(
      this.traceId,
      name,
      eventType,
      this.onEvent,
      this.spanId
    );
    return childSpan;
  }
}
