import { engrave, foreground } from "@/lib/engraving";
import { LookoutShape } from "./lookout";

// OWASP LLM Top 10, 2026. The rank sets the height of the summit.
const SUMMITS = [
  { rank: 6, name: "Unbounded consumption" },
  { rank: 3, name: "Excessive agency" },
  { rank: 9, name: "Vector weaknesses" },
  { rank: 1, name: "Prompt injection" },
  { rank: 7, name: "Misinformation" },
  { rank: 4, name: "Supply chain" },
  { rank: 10, name: "Improper output handling" },
  { rank: 2, name: "Information disclosure" },
  { rank: 8, name: "Hidden context exposure" },
  { rank: 5, name: "Data and model poisoning" },
] as const;

interface LayoutProps {
  width: number;
  height: number;
  /** Where the names start, measured from the top. */
  labels: number;
  tallest: number;
  shortest: number;
  inset: [left: number, right: number];
  angle: number;
  font: number;
  spread: number;
  cut: number;
  tower: { x: number; y: number; scale: number };
  slope: number;
  className: string;
}

function Layout(p: LayoutProps) {
  const [left, right] = p.inset;
  const gap = (p.width - left - right) / (SUMMITS.length - 1);
  const drawn = SUMMITS.map((s, i) => {
    const summit = {
      x: left + i * gap,
      height: p.tallest - ((s.rank - 1) / 9) * (p.tallest - p.shortest),
    };
    return { ...s, ...summit, ...engrave(summit, s.rank, p.height, { spread: p.spread, cut: p.cut }) };
  });

  return (
    <svg
      viewBox={`0 0 ${p.width} ${p.height}`}
      className={p.className}
      role="img"
      aria-label={`Ten summits named after the OWASP LLM Top 10: ${[...SUMMITS]
        .sort((a, b) => a.rank - b.rank)
        .map((s) => s.name)
        .join(", ")}.`}
    >
      {[...drawn]
        .sort((a, b) => b.height - a.height)
        .map((s) => (
          <g key={s.rank}>
            <path d={s.body} className="fill-sign" />
            <path d={s.shade} fill="currentColor" />
            <path d={s.ridge} fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinejoin="round" />
          </g>
        ))}
      {drawn.map((s) => (
        <g key={s.rank}>
          <path d={`M${s.x} ${p.labels + 6}V${p.height - s.height - 5}`} stroke="currentColor" strokeWidth="1" />
          <text
            transform={`translate(${s.x + (p.angle === -90 ? p.font * 0.34 : 0)} ${p.labels}) rotate(${p.angle})`}
            fontSize={p.font}
            fontWeight={s.rank <= 3 ? 750 : 500}
            fill="currentColor"
          >
            {s.name}
          </text>
        </g>
      ))}
      <path d={foreground(p.width, p.height + 1, p.slope, 11)} fill="currentColor" />
      <g transform={`translate(${p.tower.x} ${p.tower.y}) scale(${p.tower.scale})`} fill="currentColor">
        <LookoutShape />
      </g>
    </svg>
  );
}

export function Horizon() {
  return (
    <>
      <Layout
        className="hidden w-full md:block"
        width={1440}
        height={520}
        labels={176}
        tallest={318}
        shortest={150}
        inset={[250, 215]}
        angle={-38}
        font={17}
        spread={0.74}
        cut={6.5}
        slope={128}
        tower={{ x: 92, y: 420, scale: 1.75 }}
      />
      <Layout
        className="w-full md:hidden"
        width={390}
        height={430}
        labels={196}
        tallest={212}
        shortest={92}
        inset={[62, 22]}
        angle={-90}
        font={14}
        spread={0.42}
        cut={5}
        slope={62}
        tower={{ x: 26, y: 384, scale: 0.78 }}
      />
    </>
  );
}
