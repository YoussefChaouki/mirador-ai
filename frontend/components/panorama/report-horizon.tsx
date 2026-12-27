import { engrave } from "@/lib/engraving";
import type { Severity } from "@/lib/schemas";
import { describeBreakdown, surfaces } from "@/lib/severity";

const HEIGHT: Record<Severity, number> = { critical: 0.74, high: 0.58, medium: 0.42, low: 0.24 };

function Layout({
  all,
  label,
  width,
  height,
  className,
}: {
  all: Severity[];
  label: string;
  width: number;
  height: number;
  className: string;
}) {
  const crowded = width / all.length < 74;
  const drawn = all.map((severity, i) => {
    // Alternate around the middle so the most severe stand in the centre.
    const slot = Math.floor((all.length - 1) / 2) + (i % 2 ? 1 : -1) * Math.ceil(i / 2);
    const summit = {
      x: (width * (slot + 0.5)) / all.length,
      height: height * HEIGHT[severity] * (1 - (i % 3) * 0.035),
    };
    return { severity, ...summit, ...engrave(summit, i + 3, height, { spread: 0.86 }) };
  });

  return (
    <svg viewBox={`0 0 ${width} ${height}`} className={`overflow-visible ${className}`} role="img" aria-label={label}>
      {[...drawn].reverse().sort((a, b) => b.height - a.height).map((s, i) => (
        <g key={i}>
          <path d={s.body} className="fill-sign" />
          <path d={s.shade} fill="currentColor" />
          <path d={s.ridge} fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinejoin="round" />
        </g>
      ))}
      {drawn.map((s, i) => (
        <text
          key={i}
          fontSize={15}
          fontWeight={s.severity === "critical" || s.severity === "high" ? 750 : 500}
          fill="currentColor"
          textAnchor={crowded ? "start" : "middle"}
          transform={`translate(${s.x + (crowded ? 5 : 0)} ${height - s.height - 9})${crowded ? " rotate(-90)" : ""}`}
          className="capitalize"
        >
          {s.severity}
        </text>
      ))}
    </svg>
  );
}

/** The surfaces of one report as a skyline: the more severe, the higher. */
export function ReportHorizon({
  breakdown,
  compact = false,
}: {
  breakdown: Record<string, number>;
  /** Always use the narrow drawing, for half-width columns. */
  compact?: boolean;
}) {
  const all = surfaces(breakdown);
  if (all.length === 0) return null;
  const label = `Severity of the surfaces: ${describeBreakdown(breakdown)}`;
  if (compact) {
    return <Layout all={all} label={label} width={350} height={210} className="w-full" />;
  }
  return (
    <>
      <Layout all={all} label={label} width={1176} height={250} className="hidden w-full sm:block" />
      <Layout all={all} label={label} width={350} height={250} className="w-full sm:hidden" />
    </>
  );
}
