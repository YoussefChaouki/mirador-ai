import { cn } from "@/lib/cn";
import type { StreamState } from "@/lib/use-analyze-stream";
import { ORDER, progress } from "./progress";

const SLOPE =
  "M0 176L40 170L62 150L100 142L150 146L188 118L222 122L262 96L300 104L352 112L398 84L436 88L468 66L500 72L556 82L604 58L640 62L672 44L700 50L752 60L806 34L836 38L872 12L900 6L934 26L962 32L1000 58";
/** Height of the slope at each station, in percent of the drawing. */
const STATION_Y = [71, 52, 36, 25, 3] as const;

const plural = (n: number, word: string) => `${n} ${word}${n === 1 ? "" : "s"}`;

/** The run as a climb: the ground turns black behind the agent at work. */
export function Ascent({ state }: { state: StreamState }) {
  const { active } = progress(state);
  const failed = state.status === "error";
  const results = [
    state.planCount > 0 && plural(state.planCount, "task"),
    state.findingsCount > 0 && plural(state.findingsCount, "finding"),
    state.surfacesCount > 0 && plural(state.surfacesCount, "threat"),
    state.criticScore !== null && `${Math.round(state.criticScore * 100)}% covered`,
    state.reportId !== null && "Report ready",
  ];
  const climbed = active >= ORDER.length ? 100 : active * 20 + 10;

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
        {ORDER.map((agent, i) => (
          <span
            key={agent}
            className={cn(
              "absolute -ml-[9px] -mt-[9px] h-[18px] w-[18px] rounded-full border-[3px] border-ink",
              i < active ? "bg-ink" : "bg-white",
              i === active && !failed && "waypoint-active",
              i === active && failed && "bg-sev-critical",
            )}
            style={{ left: `${i * 20 + 10}%`, top: `${STATION_Y[i]}%` }}
          />
        ))}
      </div>
      <ol className="grid grid-cols-5 bg-ink pb-5 pt-3 text-center text-white">
        {ORDER.map((agent, i) => (
          <li key={agent} aria-current={i === active ? "step" : undefined} className="px-0.5">
            <span
              className={cn(
                "block text-[13px] capitalize sm:text-lg",
                i === active ? "font-extrabold text-sign" : i < active ? "font-semibold" : "text-white/70",
              )}
            >
              {agent}
            </span>
            <span className="block min-h-[2.4em] text-[13px] leading-tight text-white/85 sm:min-h-0 sm:text-[15px]">
              {results[i] || ""}
            </span>
          </li>
        ))}
      </ol>
    </div>
  );
}
