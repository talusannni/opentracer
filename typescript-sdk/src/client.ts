/**
 * HTTP client for CortexTrace API
 */

import { TraceEvent } from "./types";

export class CortexTraceClient {
  private apiUrl: string;
  private apiKey?: string;
  private headers: Record<string, string>;

  constructor(apiUrl: string, apiKey?: string) {
    this.apiUrl = apiUrl;
    this.apiKey = apiKey;
    this.headers = {
      "Content-Type": "application/json",
    };
    
    if (apiKey) {
      this.headers["Authorization"] = `Bearer ${apiKey}`;
    }
  }

  async submitEvent(event: TraceEvent): Promise<void> {
    const url = `${this.apiUrl}/trace`;
    
    try {
      const response = await fetch(url, {
        method: "POST",
        headers: this.headers,
        body: JSON.stringify(event),
      });

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }
    } catch (error) {
      console.error(`Failed to submit event: ${error}`);
      throw error;
    }
  }

  async submitEvents(events: TraceEvent[]): Promise<number> {
    let submitted = 0;
    
    for (const event of events) {
      try {
        await this.submitEvent(event);
        submitted++;
      } catch (error) {
        console.error(`Failed to submit event ${event.span_id}: ${error}`);
      }
    }

    return submitted;
  }

  async getTrace(traceId: string): Promise<TraceEvent[]> {
    const url = `${this.apiUrl}/trace/${traceId}`;
    
    try {
      const response = await fetch(url, {
        method: "GET",
        headers: this.headers,
      });

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      return await response.json();
    } catch (error) {
      console.error(`Failed to get trace: ${error}`);
      throw error;
    }
  }

  close(): void {
    // Cleanup if needed (e.g., close connections)
  }
}
