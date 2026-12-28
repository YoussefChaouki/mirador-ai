import { cn } from "@/lib/cn";
import type { AgentName } from "@/lib/schemas";
import type { StreamState } from "@/lib/use-analyze-stream";
import { progress } from "./progress";

const SLOPE =
  "M0 176L40 170L62 150L100 142L150 146L188 118L222 122L262 96L300 104L352 112L398 84L436 88L468 66L500 72L556 82L604 58L640 62L672 44L700 50L752 60L806 34L836 38L872 12L900 6L934 26L962 32L1000 58";
const POINTS = [...SLOPE.matchAll(/(\d+) (\d+)/g)].map((m) => [Number(m[1]), Number(m[2])] as const);

/** Height of the slope at `x` percent of the width, in percent of the drawing. */
function slopeAt(x: number): number {
  const i = Math.max(1, POINTS.findIndex(([px]) => px >= x * 10));
  const [x1, y1] = POINTS[i - 1] ?? [0, 0];
  const [x2, y2] = POINTS[i] ?? [1000, 0];
  return (y1 + ((y2 - y1) * (x * 10 - x1)) / (x2 - x1)) / 2;
}

const plural = (n: number, word: string) => `${n} ${word}${n === 1 ? "" : "s"}`;

/** The run as a climb: the ground turns black behind the agent at work. */
export function Ascent({ state, order }: { state: StreamState; order: AgentName[] }) {
  const { active } = progress(state, order);
  const failed = state.status === "error";
  const results: Record<AgentName, string | false> = {
    planner: state.planCount > 0 && plural(state.planCount, "task"),
    researcher: state.findingsCount > 0 && plural(state.findingsCount, "finding"),
    analyst: state.surfacesCount > 0 && plural(state.surfacesCount, "threat"),
    critic: state.criticScore !== null && `${Math.round(state.criticScore * 100)}% covered`,
    reader: state.severityChanges !== null && plural(state.severityChanges, "change"),
    writer: state.reportId !== null && "Report ready",
  };
  const station = (i: number) => ((i + 0.5) * 100) / order.length;
  const climbed = active >= order.length ? 100 : station(active);

  return (
    <div>
      <div className="relative h-[130px] sm:h-[200px]" aria-hidden>
        <svg viewBox="0 0 1000 200" preserveAspectRatio="none" className="h-full w-full">
          <path
            d={`${SLOPE}V200H0Z`}
            className="fill-ink transition-[clip-path] duration-700 ease-out"
            style={{ clipPath: `inset(0 ${100 - climbed}% 0 0)` }}
          />
          <path d={SLOPE} fill="none" stroke="currentColor" strokeWidth="2.5" vectorEffect="non-scaling-stroke" />
        </svg>
        {order.map((agent, i) => (
          <span
            key={agent}
            className={cn(
              "absolute -ml-[9px] -mt-[9px] h-[18px] w-[18px] rounded-full border-[3px] border-ink",
              i < active ? "bg-ink" : "bg-white",
              i === active && !failed && "waypoint-active",
              i === active && failed && "bg-sev-critical",
            )}
            style={{ left: `${station(i)}%`, top: `${slopeAt(station(i))}%` }}
          />
        ))}
      </div>
      <ol className="grid bg-ink pb-5 pt-3 text-center text-white" style={{ gridTemplateColumns: `repeat(${order.length}, minmax(0, 1fr))` }}>
        {order.map((agent, i) => (
          <li key={agent} aria-current={i === active ? "step" : undefined} className="px-0.5">
            <span
              className={cn(
                "block capitalize sm:text-lg",
                order.length > 5 ? "text-[11px]" : "text-[13px]",
                i === active ? "font-extrabold text-sign" : i < active ? "font-semibold" : "text-white/70",
              )}
            >
              {agent}
            </span>
            <span className="block min-h-[2.4em] text-[13px] leading-tight text-white/85 sm:min-h-0 sm:text-[15px]">
              {results[agent] || ""}
            </span>
          </li>
        ))}
      </ol>
    </div>
  );
}
