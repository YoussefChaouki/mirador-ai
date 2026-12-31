import type { Severity } from "@/lib/schemas";
import { describeBreakdown, surfaces } from "@/lib/severity";

const FILL: Record<Severity, string> = {
  critical: "fill-sev-critical",
  high: "fill-sev-high",
  medium: "fill-sev-medium",
  low: "fill-sev-low",
};
const HEIGHT: Record<Severity, number> = { critical: 28, high: 21, medium: 14, low: 8 };

/** One small summit per surface: the more severe, the taller. */
export function Summits({ breakdown }: { breakdown: Record<string, number> }) {
  const all = surfaces(breakdown);
  const width = Math.max(1, all.length) * 11 + 7;
  return (
    <svg
      viewBox={`0 0 ${width} 28`}
      width={width}
      height={28}
      role="img"
      aria-label={`Severity: ${describeBreakdown(breakdown)}`}
      className="max-w-full"
    >
      {all.map((severity, i) => (
        <path
          key={i}
          d={`M${i * 11} 28L${i * 11 + 9} ${28 - HEIGHT[severity]}L${i * 11 + 18} 28Z`}
          className={`${FILL[severity]} stroke-white`}
          strokeWidth="1.2"
        />
      ))}
    </svg>
  );
}

export function SeverityMark({ severity }: { severity: Severity }) {
  return (
    <svg viewBox="0 0 18 28" width={12} height={18} aria-hidden className="inline-block">
      <path d={`M0 28L9 ${28 - HEIGHT[severity]}L18 28Z`} className={FILL[severity]} />
    </svg>
  );
}
