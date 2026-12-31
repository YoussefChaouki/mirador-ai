import type { AgentEvent } from "@/lib/schemas";
import { formatElapsed } from "@/lib/format";

const count = (event: AgentEvent, key: string): number | null => {
  const value = event.payload[key];
  return typeof value === "number" ? value : null;
};
const plural = (n: number, word: string) => `${n} ${word}${n === 1 ? "" : "s"}`;

/** What happened, in one sentence. */
function sentence(event: AgentEvent): string {
  if (event.event_type === "started") return "The analysis started.";
  if (event.event_type === "completed") return "The report is ready.";
  if (event.event_type === "error") {
    return `The analysis failed: ${String(event.payload["error"] ?? "unknown error")}`;
  }

  switch (event.agent) {
    case "planner": {
      const n = count(event, "plan_count");
      return n === null ? "The planner finished." : `The planner split the target into ${plural(n, "research task")}.`;
    }
    case "researcher": {
      const n = count(event, "findings_count");
      return n === null ? "The researcher finished." : `The researcher now has ${plural(n, "relevant finding")}.`;
    }
    case "analyst": {
      const n = count(event, "threat_surfaces_count");
      return n === null ? "The analyst finished." : `The analyst grouped them into ${plural(n, "threat")}.`;
    }
    case "critic": {
      const score = count(event, "critic_score");
      const covered =
        score === null ? "The critic reviewed the result" : `The critic measured ${Math.round(score * 100)}% OWASP coverage`;
      return event.payload["critic_recommendation"] === "re_research"
        ? `${covered} and asked for more research.`
        : `${covered} and closed the research.`;
    }
    case "reader": {
      const searches = count(event, "document_searches_count") ?? 0;
      const changes = count(event, "severity_changes_count") ?? 0;
      const added = count(event, "new_threats_count") ?? 0;
      const more = added > 0 ? ` It also found ${plural(added, "threat")} that the research had missed.` : "";
      return `The reader made ${plural(searches, "search").replace("searchs", "searches")} in your document and changed ${changes === 0 ? "no severity" : changes === 1 ? "1 severity" : `${changes} severities`}.${more}`;
    }
    case "writer":
      return "The writer assembled the report.";
    default:
      return `${event.agent}: ${event.event_type}`;
  }
}

export function RunLog({ events, startedAt }: { events: AgentEvent[]; startedAt: number }) {
  return (
    <ol aria-live="polite" className="max-w-[760px]">
      {events.map((event, i) => (
        <li key={`${event.timestamp}-${i}`} className="grid grid-cols-[64px_1fr] border-t border-rule py-3 leading-snug">
          <time dateTime={event.timestamp} className="tabular-nums text-ink-soft">
            {formatElapsed(new Date(event.timestamp).getTime() - startedAt)}
          </time>
          <span>{sentence(event)}</span>
        </li>
      ))}
    </ol>
  );
}
