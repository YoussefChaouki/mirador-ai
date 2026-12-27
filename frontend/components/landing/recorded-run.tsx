import { ReportHorizon } from "@/components/panorama/report-horizon";
import { cn } from "@/lib/cn";

// Recorded on 2026-07-24, see docs/WALKTHROUGH.md. Times are in seconds.
const TOTAL = 80.8;
const AGENTS = [
  { name: "Planner", role: "Splits the target into research tasks", steps: [{ from: 0, to: 6.6, result: "6 tasks" }] },
  {
    name: "Researcher",
    role: "Searches the sources and drops what is off topic",
    steps: [
      { from: 6.6, to: 26.7, result: "7 findings" },
      { from: 40.2, to: 58, result: "9 findings" },
    ],
  },
  {
    name: "Analyst",
    role: "Groups the evidence into threats and rates them",
    steps: [
      { from: 26.7, to: 35.6, result: "2 threats" },
      { from: 58, to: 76.2, result: "3 threats" },
    ],
  },
  {
    name: "Critic",
    role: "Computes OWASP coverage and asks for more below 60%",
    steps: [
      { from: 35.6, to: 40.2, result: "40%" },
      { from: 76.2, to: 80.1, result: "60%" },
    ],
  },
  { name: "Writer", role: "Assembles the report", steps: [{ from: 80.1, to: TOTAL, result: "Report" }] },
];

const VECTORS = [
  "Authenticated users can exploit the Starlette vulnerability by uploading excessively large files without filename restrictions, leading to resource exhaustion.",
  "Exploitation of SSO integration vulnerabilities to inject unauthorized data or manipulate sessions.",
  "Potential SQL injection through improperly sanitized inputs in the SSO authentication process.",
];

const RESULT = [{ severity: "high" }, { severity: "high" }, { severity: "low" }] as const;

const pct = (seconds: number) => `${(seconds / TOTAL) * 100}%`;

export function RecordedRun() {
  return (
    <section className="shell py-16 sm:py-24">
      <h2 className="max-w-[24ch] text-section">One real run: the critic sent the work back once</h2>
      <p className="mt-4 max-w-[66ch] text-ink-soft">
        Target: a FastAPI service answering questions over internal HR documents, open to signed-in
        staff only. Recorded in July 2026 with GPT-4o, in 81 seconds. With the current models, expect a
        few minutes.
      </p>

      <ol className="mt-10">
        {AGENTS.map((agent) => (
          <li
            key={agent.name}
            className="grid gap-x-8 gap-y-3 border-t border-rule py-4 md:grid-cols-[290px_1fr] md:items-center"
          >
            <div>
              <h3 className="text-lg font-bold leading-tight">{agent.name}</h3>
              <p className="text-[15px] leading-snug text-ink-soft">{agent.role}</p>
            </div>
            <div className="relative h-9">
              {agent.steps.map((step, i) => {
                const inside = step.to - step.from > 15;
                const late = step.from > TOTAL * 0.7;
                return (
                  <div key={step.from}>
                    <span
                      className={cn("scroll-grow absolute inset-y-0 min-w-[5px]", i ? "bg-sign" : "bg-ink")}
                      style={{ left: pct(step.from), width: pct(step.to - step.from) }}
                    />
                    <span
                      className={cn(
                        "scroll-fade absolute top-1/2 -translate-y-1/2 whitespace-nowrap px-1.5 text-sm font-semibold sm:px-2.5 sm:text-[15px]",
                        inside && i === 0 && "text-white",
                      )}
                      style={
                        inside
                          ? { left: pct(step.from) }
                          : late
                            ? { right: pct(TOTAL - step.from) }
                            : { left: pct(step.to) }
                      }
                    >
                      {step.result}
                    </span>
                  </div>
                );
              })}
            </div>
          </li>
        ))}
      </ol>
      <div className="flex flex-wrap gap-x-7 gap-y-1 border-t border-rule pt-3 text-[15px]">
        <span className="flex items-center gap-2">
          <i className="h-3 w-5 bg-ink" />
          First pass
        </span>
        <span className="flex items-center gap-2">
          <i className="h-3 w-5 bg-sign" />
          Second pass, on the gaps only
        </span>
      </div>

      <div className="mt-14 grid bg-sign md:grid-cols-2">
        <div className="scroll-rise flex items-end overflow-clip px-5 pt-8 sm:px-8">
          <ReportHorizon threats={RESULT} compact />
        </div>
        <div className="bg-ink px-6 py-8 text-white sm:px-10 sm:py-10">
          <h3 className="text-xl font-bold">It found three threats: two high, one low</h3>
          <p className="mt-1">Three of the attack paths, as written in the report:</p>
          <ul className="mt-5 space-y-4">
            {VECTORS.map((v) => (
              <li key={v} className="border-t border-white/30 pt-4 leading-snug">
                {v}
              </li>
            ))}
          </ul>
        </div>
      </div>
    </section>
  );
}
