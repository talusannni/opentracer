/**
 * Type definitions for CortexTrace SDK
 */

export enum EventType {
  LLM_CALL = "llm_call",
  TOOL_CALL = "tool_call",
  RETRIEVAL = "retrieval",
  SIDE_EFFECT = "side_effect",
  ERROR = "error"
}

export enum EventStatus {
  SUCCESS = "success",
  ERROR = "error",
  PENDING = "pending",
  TIMEOUT = "timeout"
}

export interface TokenUsage {
  input_tokens: number;
  output_tokens: number;
  total_tokens: number;
}

export interface TraceEvent {
  trace_id: string;
  span_id: string;
  type: EventType;
  name: string;
  status: EventStatus;
  parent_span_id?: string;
  input: Record<string, any>;
  output: Record<string, any>;
  extra: Record<string, any>;
  timestamp?: string;
}

export interface TracerConfig {
  apiUrl?: string;
  apiKey?: string;
  traceId?: string;
  autoSubmit?: boolean;
}

export interface SpanConfig {
  traceId: string;
  name: string;
  eventType: EventType;
  parentSpanId?: string;
}
