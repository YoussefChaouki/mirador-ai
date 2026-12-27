import { engrave } from "@/lib/engraving";
import type { Severity } from "@/lib/schemas";

const HEIGHT: Record<Severity, number> = { critical: 0.72, high: 0.56, medium: 0.4, low: 0.24 };

export interface HorizonThreat {
  severity: Severity;
  name?: string;
}

function Layout({
  threats,
  width,
  height,
  className,
}: {
  threats: readonly HorizonThreat[];
  width: number;
  height: number;
  className: string;
}) {
  const slot = width / threats.length;
  // Too narrow for the word: the number alone, the height still tells.
  const wordy = slot >= 58;
  return (
    <svg
      viewBox={`0 0 ${width} ${height}`}
      className={`overflow-visible ${className}`}
      role="group"
      aria-label="One summit per threat, from the most to the least severe"
    >
      {threats.map((threat, i) => {
        const summit = { x: slot * (i + 0.5), height: height * HEIGHT[threat.severity] };
        const drawn = engrave(summit, i + 3, height, { spread: Math.min(0.86, (slot * 0.9) / summit.height) });
        const top = height - summit.height;
        const picture = (
          <g className="summit-rise" style={{ animationDelay: `${i * 90}ms` }}>
            <path d={drawn.body} className="summit-body fill-sign" />
            <path d={drawn.shade} fill="currentColor" />
            <path d={drawn.ridge} fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinejoin="round" />
            <text x={summit.x} y={top - (wordy ? 28 : 10)} fontSize={22} fontWeight={800} fill="currentColor" textAnchor="middle">
              {i + 1}
            </text>
            {wordy && (
              <text x={summit.x} y={top - 10} fontSize={15} fontWeight={500} fill="currentColor" textAnchor="middle" className="capitalize">
                {threat.severity}
              </text>
            )}
          </g>
        );
        return threat.name ? (
          <a key={i} href={`#threat-${i + 1}`} className="summit" aria-label={`${i + 1}. ${threat.name}, ${threat.severity}`}>
            {picture}
          </a>
        ) : (
          <g key={i}>{picture}</g>
        );
      })}
    </svg>
  );
}

/** The threats of one report, most severe first: the more severe, the higher. */
export function ReportHorizon({
  threats,
  compact = false,
}: {
  threats: readonly HorizonThreat[];
  /** Always use the narrow drawing, for half-width columns. */
  compact?: boolean;
}) {
  if (threats.length === 0) return null;
  if (compact) return <Layout threats={threats} width={350} height={230} className="w-full" />;
  return (
    <>
      <Layout threats={threats} width={1176} height={270} className="hidden w-full sm:block print:block" />
      <Layout threats={threats} width={350} height={230} className="w-full sm:hidden print:hidden" />
    </>
  );
}
