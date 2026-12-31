import { isKnownAgent, type AgentName } from "@/lib/schemas";
import type { StreamState } from "@/lib/use-analyze-stream";

const AGENTS: AgentName[] = ["planner", "researcher", "analyst", "critic", "writer"];

/** The reader only takes part when the user gave a document. */
export function agents(withDocument: boolean): AgentName[] {
  return withDocument ? [...AGENTS.slice(0, 4), "reader", "writer"] : AGENTS;
}

export interface Progress {
  /** Position of the agent at work in the order; its length once finished. */
  active: number;
  /** Research pass under way, starting at 1. */
  pass: number;
}

/**
 * The stream only announces finished steps, so the agent at work is the one
 * after the last event, or the researcher when the critic asked for more.
 */
export function progress(state: StreamState, order: AgentName[]): Progress {
  const verdicts = state.events.filter(
    (e) => e.agent === "critic" && e.payload["critic_recommendation"] === "re_research",
  );
  const researchSteps = state.events.filter(
    (e) => e.agent === "researcher" && e.event_type === "node_completed",
  ).length;
  if (state.status === "completed") {
    return { active: order.length, pass: Math.max(1, researchSteps) };
  }

  const last = state.activeAgent;
  const lastIndex = last && isKnownAgent(last) ? order.indexOf(last) : -1;
  const lastEvent = state.events.filter((e) => e.agent === "critic").at(-1);
  const sentBack = last === "critic" && verdicts.length > 0 && lastEvent === verdicts.at(-1);
  const active = sentBack ? order.indexOf("researcher") : Math.min(lastIndex + 1, order.length - 1);
  return { active, pass: Math.max(1, researchSteps + (active === 1 ? 1 : 0)) };
}
