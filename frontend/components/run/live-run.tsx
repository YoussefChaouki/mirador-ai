"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import type { AgentName } from "@/lib/schemas";
import { formatElapsed } from "@/lib/format";
import { useAnalyzeStream } from "@/lib/use-analyze-stream";
import { Ascent } from "./ascent";
import { RunLog } from "./log";
import { agents, progress } from "./progress";

const REDIRECT_DELAY_MS = 1600;

const DOING: Record<AgentName, string> = {
  planner: "Splitting the target into research tasks",
  researcher: "Searching MITRE ATLAS, arXiv and NVD",
  analyst: "Grouping the evidence into threats",
  critic: "Checking coverage against the OWASP list",
  reader: "Checking each threat against your document",
  writer: "Writing the report",
};

interface Props {
  sessionId: string;
  target: string;
  documentId?: string;
}

export function LiveRun({ sessionId, target, documentId }: Props) {
  const order = agents(documentId !== undefined);
  const state = useAnalyzeStream(target, sessionId, documentId);
  const router = useRouter();
  const running = state.status === "connecting" || state.status === "streaming";
  const elapsed = useElapsed(state.startedAt, running);
  const { active, pass } = progress(state, order);

  // Leave the last step on screen for a moment before opening the report.
  useEffect(() => {
    if (state.status !== "completed" || !state.reportId) return;
    const timer = window.setTimeout(() => router.push(`/reports/${state.reportId}`), REDIRECT_DELAY_MS);
    return () => window.clearTimeout(timer);
  }, [state.status, state.reportId, router]);

  const title =
    state.status === "error"
      ? "The analysis stopped"
      : state.status === "completed"
        ? "The report is ready"
        : state.status === "connecting"
          ? "Starting the agents"
          : DOING[order[active] ?? "writer"];

  return (
    <>
      <section className="bg-sign pt-8 sm:pt-12">
        <div className="shell grid gap-x-14 gap-y-4 md:grid-cols-[1fr_auto]">
          <div>
            <h1 className="text-page" aria-live="polite">{title}</h1>
            <p className="mt-3 line-clamp-3 max-w-[70ch] leading-snug">{target}</p>
          </div>
          <p className="md:text-right">
            <span className="block text-page tabular-nums" role="timer">{formatElapsed(elapsed)}</span>
            {pass > 1 ? `Research pass ${pass} of 3 at most` : running ? "Usually a few minutes" : ""}
          </p>
        </div>
        <div className="mt-6">
          <Ascent state={state} order={order} />
        </div>
      </section>

      <section className="shell pt-10">
        {state.status === "error" && (
          <div role="alert" className="mb-10 max-w-[760px] border-2 border-sev-critical p-5">
            <p className="font-bold">
              {state.error === "stream lost" ? "The connection to the API was lost." : state.error}
            </p>
            <p className="mt-1">
              {documentId
                ? "You can try again. A document can be used for 24 hours: after that, upload it again."
                : "You can start the same analysis again."}
            </p>
            <button type="button" className="signpost mt-5" onClick={() => window.location.reload()}>
              Try again
            </button>
          </div>
        )}
        {state.status === "completed" && state.reportId && (
          <p className="mb-8">
            <Link className="signpost" href={`/reports/${state.reportId}`}>Open the report</Link>
          </p>
        )}
        <h2 className="mb-4 text-xl font-bold">What happened so far</h2>
        {state.events.length === 0 && running ? (
          <p className="text-ink-soft">Waiting for the first agent.</p>
        ) : (
          <RunLog events={state.events} startedAt={state.startedAt ?? 0} />
        )}
      </section>
    </>
  );
}

function useElapsed(startedAt: number | null, running: boolean): number {
  const [elapsed, setElapsed] = useState(0);
  useEffect(() => {
    if (startedAt === null || !running) return;
    const tick = () => setElapsed(Date.now() - startedAt);
    tick();
    const id = window.setInterval(tick, 500);
    return () => window.clearInterval(id);
  }, [startedAt, running]);
  return elapsed;
}
