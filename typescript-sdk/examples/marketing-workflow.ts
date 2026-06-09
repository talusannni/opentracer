/**
 * Complete example: Marketing AI workflow
 */

import { Tracer, EventType } from "../src";

interface Lead {
  id: string;
  name: string;
  email: string;
  company: string;
}

async function enrichLead(lead: Lead): Promise<Record<string, any>> {
  // Simulate tool call to enrich lead data
  return {
    ...lead,
    industry: "Technology",
    company_size: "100-500",
    location: "San Francisco",
  };
}

async function identifyPainPoints(leadData: Record<string, any>): Promise<string[]> {
  // Simulate LLM call to identify pain points
  return [
    "High customer acquisition cost",
    "Low conversion rates",
    "Inefficient sales process",
  ];
}

async function generateMessage(
  leadData: Record<string, any>,
  painPoints: string[]
): Promise<string> {
  // Simulate LLM call to generate personalized message
  return `Hi ${leadData.name}, I noticed that ${leadData.company} is facing challenges with ${painPoints[0].toLowerCase()}. Our solution can help reduce costs by 30%. Would you be interested in a demo?`;
}

async function sendEmail(to: string, subject: string, body: string): Promise<boolean> {
  // Simulate sending email
  console.log(`Email sent to ${to}: ${subject}`);
  return true;
}

async function main() {
  console.log("CortexTrace TypeScript SDK - Marketing Workflow Example\n");

  const tracer = new Tracer({
    apiUrl: "http://localhost:8000/api/v1",
    autoSubmit: true,
  });

  const leads: Lead[] = [
    { id: "1", name: "John Doe", email: "john@example.com", company: "TechCorp" },
    { id: "2", name: "Jane Smith", email: "jane@example.com", company: "InnovateInc" },
    { id: "3", name: "Bob Johnson", email: "bob@example.com", company: "StartupXYZ" },
  ];

  try {
    for (const lead of leads) {
      console.log(`\nProcessing lead: ${lead.name}`);

      // Lead enrichment (tool call)
      const enrichedLead = await tracer.trace(
        "enrich_lead",
        async (span) => {
          span.setInput({ lead_id: lead.id });
          const result = await enrichLead(lead);
          span.setOutput({ enriched: true });
          return result;
        },
        EventType.TOOL_CALL
      );

      // Pain point identification (LLM call)
      const painPoints = await tracer.trace(
        "identify_pain_points",
        async (span) => {
          span.setInput({ lead_data: enrichedLead });
          const result = await identifyPainPoints(enrichedLead);
          span.setOutput({ pain_points: result });
          span.recordTokens(200, 100);
          span.recordModel("gpt-4", "openai");
          return result;
        },
        EventType.LLM_CALL
      );

      // Message generation (LLM call)
      const message = await tracer.trace(
        "generate_message",
        async (span) => {
          span.setInput({ lead_data: enrichedLead, pain_points: painPoints });
          const result = await generateMessage(enrichedLead, painPoints);
          span.setOutput({ message: result });
          span.recordTokens(150, 200);
          span.recordModel("gpt-4", "openai");
          span.recordCost(0.02);
          return result;
        },
        EventType.LLM_CALL
      );

      // Send email (side effect)
      await tracer.trace("send_email", async (span) => {
        span.setInput({
          to: lead.email,
          subject: "Personalized message for your business",
        });
        const sent = await sendEmail(
          lead.email,
          "Personalized message for your business",
          message
        );
        span.setOutput({ sent });
        return sent;
      }, EventType.SIDE_EFFECT);
    }

    console.log("\n✓ Marketing workflow completed successfully!");
    console.log(`  Trace ID: ${tracer.traceId}`);
    console.log(`  Total events: ${tracer.getTrace().length}`);
    console.log(`  Leads processed: ${leads.length}`);

    // Print summary
    const events = tracer.getTrace();
    const llmCalls = events.filter((e) => e.type === EventType.LLM_CALL);
    const toolCalls = events.filter((e) => e.type === EventType.TOOL_CALL);
    const sideEffects = events.filter((e) => e.type === EventType.SIDE_EFFECT);

    console.log("\nSummary:");
    console.log(`  LLM calls: ${llmCalls.length}`);
    console.log(`  Tool calls: ${toolCalls.length}`);
    console.log(`  Side effects: ${sideEffects.length}`);
  } finally {
    tracer.close();
  }
}

main().catch(console.error);
