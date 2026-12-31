"use client";

import { useRef, useState } from "react";
import { engrave, foreground } from "@/lib/engraving";
import { OWASP } from "@/lib/owasp";
import { cn } from "@/lib/cn";
import { LookoutShape } from "./lookout";

// Ranks from left to right.
const SKYLINE = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10];

interface Gust {
  x: number;
  y: number;
  scale: number;
  delay: number;
}

interface LayoutProps {
  gusts: Gust[];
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

// Gusts: a long line that ends in a curl. Each has its place and its moment.
const GUST = "M0 0C90 -16 150 14 236 0C280 -8 284 -44 256 -44C236 -44 236 -20 254 -20";
// On a wide screen they cross the open sky, to the right of the title.
const WIDE_GUSTS = [
  { x: 720, y: -150, scale: 1.25, delay: 0 },
  { x: 980, y: -70, scale: 1, delay: 1.7 },
  { x: 620, y: -20, scale: 0.85, delay: 3.4 },
  { x: 1010, y: -215, scale: 1.1, delay: 5 },
];
const NARROW_GUSTS = [
  { x: 210, y: -24, scale: 0.5, delay: 0 },
  { x: 250, y: -58, scale: 0.42, delay: 2.4 },
];

const WIDE: LayoutProps = {
  gusts: WIDE_GUSTS,
  className: "hidden w-full md:block lg:-mt-6",
  width: 1440,
  height: 520,
  labels: 176,
  tallest: 318,
  shortest: 150,
  inset: [278, 205],
  angle: -38,
  font: 17,
  spread: 0.74,
  cut: 6.5,
  slope: 128,
  tower: { x: 84, y: 420, scale: 1.75 },
};

const NARROW: LayoutProps = {
  gusts: NARROW_GUSTS,
  className: "mt-8 w-full md:hidden",
  width: 390,
  height: 430,
  labels: 196,
  tallest: 212,
  shortest: 92,
  inset: [76, 18],
  angle: -90,
  font: 14,
  spread: 0.42,
  cut: 5,
  slope: 62,
  tower: { x: 26, y: 384, scale: 0.78 },
};

function draw(p: LayoutProps) {
  const [left, right] = p.inset;
  const gap = (p.width - left - right) / (SKYLINE.length - 1);
  const summits = SKYLINE.map((rank, i) => {
    const summit = {
      x: left + i * gap,
      height: p.tallest - ((rank - 1) / 9) * (p.tallest - p.shortest),
    };
    return { rank, ...summit, ...engrave(summit, rank, p.height, { spread: p.spread, cut: p.cut }) };
  });
  return {
    names: summits,
    // Odd ranks stand behind even ones, so the row reads as a range.
    summits: summits.toSorted((a, b) => (a.rank % 2 === b.rank % 2 ? a.rank - b.rank : b.rank % 2 - (a.rank % 2))),
    slope: foreground(p.width, p.height + 1, p.slope, 11),
  };
}

/** The first ranks sink faster on scroll. */
const sink = (rank: number) => `scroll-sink-${rank <= 3 ? "far" : rank <= 6 ? "mid" : "near"}`;

/** Where the lamp stands in the tower, and the angle from there to a summit. */
function lamp(p: LayoutProps) {
  return { x: p.tower.x, y: p.tower.y - 60 * p.tower.scale };
}
function aim(p: LayoutProps, summit: { x: number; height: number }) {
  const from = lamp(p);
  // A little below the top, where the rock is wide enough to catch the light.
  const y = p.height - summit.height * 0.8;
  return (Math.atan2(y - from.y, summit.x - from.x) * 180) / Math.PI;
}

const DRAWN = { wide: draw(WIDE), narrow: draw(NARROW) };

function Layout({
  p,
  drawn,
  selected,
  aimed,
  onSelect,
}: {
  p: LayoutProps;
  drawn: ReturnType<typeof draw>;
  selected: number;
  /** The visitor chose a summit: the lamp stops sweeping and lights it. */
  aimed: boolean;
  onSelect: (rank: number) => void;
}) {
  const light = lamp(p);
  const target = drawn.summits.find((s) => s.rank === selected);
  const angle = aimed && target ? aim(p, target) : 6;
  const reach = p.width * 1.05;
  const beam = `beam-${p.width}`;
  return (
    <svg viewBox={`0 0 ${p.width} ${p.height}`} className={`overflow-visible ${p.className}`} role="group" aria-label="OWASP LLM Top 10">
      {drawn.summits.map((s) => {
        const on = s.rank === selected;
        return (
          <g key={s.rank} aria-hidden onClick={() => onSelect(s.rank)} className={cn("summit", sink(s.rank))}>
            <path d={s.body} className={on ? "fill-white" : "summit-body fill-sign"} />
            <path d={s.shade} fill="currentColor" />
            <path d={s.ridge} fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinejoin="round" />
            <path d={`M${s.x} ${p.labels + 6}V${p.height - s.height - 5}`} stroke="currentColor" strokeWidth={on ? 2.5 : 1} />
          </g>
        );
      })}
      <g className="pointer-events-none" fill="currentColor">
        <defs>
          <linearGradient id={beam} gradientUnits="userSpaceOnUse" x1="0" y1="0" x2={reach} y2="0">
            <stop offset="0" stopColor="#fff" stopOpacity="0.9" />
            <stop offset="0.35" stopColor="#fff" stopOpacity="0.5" />
            <stop offset="1" stopColor="#fff" stopOpacity="0" />
          </linearGradient>
        </defs>
        <g transform={`translate(${light.x} ${light.y})`}>
          <g className="beam-aim" style={{ transform: `rotate(${angle}deg)` }}>
            <path
              className={cn("beam-sweep", aimed && "beam-still")}
              d={`M0 -3L${reach} ${-reach * 0.085}V${reach * 0.085}L0 3Z`}
              fill={`url(#${beam})`}
            />
          </g>
        </g>
        {/* Above the beam, which would fade them, and in order for the keyboard. */}
        {drawn.names.map((s) => {
          const on = s.rank === selected;
          return (
            <g key={s.rank} className={sink(s.rank)}>
              <text
                role="button"
                tabIndex={0}
                aria-pressed={on}
                onClick={() => onSelect(s.rank)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" || e.key === " ") {
                    e.preventDefault();
                    onSelect(s.rank);
                  }
                }}
                className="summit-name pointer-events-auto cursor-pointer"
                transform={`translate(${s.x + (p.angle === -90 ? p.font * 0.34 : 0)} ${p.labels}) rotate(${p.angle})`}
                fontSize={p.font}
                fontWeight={on ? 800 : 500}
              >
                {`${s.rank}. ${OWASP[s.rank - 1]?.name}`}
              </text>
            </g>
          );
        })}
        {p.gusts.map((g) => (
          <path
            key={g.delay}
            d={GUST}
            pathLength={1}
            transform={`translate(${g.x} ${g.y}) scale(${g.scale})`}
            stroke="currentColor"
            className="gust"
            style={{ animationDelay: `${g.delay}s` }}
          />
        ))}
        <path d={drawn.slope.ground} />
        {drawn.slope.firs.map((d, i) => (
          <path
            key={i}
            d={d}
            className="fir"
            style={{ animationDelay: `${((i / drawn.slope.firs.length) * 3 - 6).toFixed(2)}s` }}
          />
        ))}
        <g transform={`translate(${p.tower.x} ${p.tower.y}) scale(${p.tower.scale})`}>
          <LookoutShape />
          <path d="M0 -98V-128" stroke="currentColor" strokeWidth="2.5" />
          <path d="M0 -128C10 -133 18 -122 32 -127L27 -119L32 -111C18 -106 10 -117 0 -112Z" className="flag" />
        </g>
      </g>
    </svg>
  );
}

/** Ten summits, one per OWASP risk. Selecting one explains it below. */
export function Horizon() {
  const [selected, setSelected] = useState(1);
  const [aimed, setAimed] = useState(false);
  const [still, setStill] = useState(false);
  const panel = useRef<HTMLDivElement>(null);
  function select(rank: number) {
    setSelected(rank);
    setAimed(true);
    // On a small screen the explanation can be below the fold.
    panel.current?.scrollIntoView({ block: "nearest" });
  }
  const risk = OWASP[selected - 1] ?? OWASP[0];

  return (
    <div className={cn(still && "scene-still")}>
      <Layout p={WIDE} drawn={DRAWN.wide} selected={selected} aimed={aimed} onSelect={select} />
      <Layout p={NARROW} drawn={DRAWN.narrow} selected={selected} aimed={aimed} onSelect={select} />
      <div className="relative bg-ink pb-9 pt-2 text-white">
        <div className="shell grid gap-x-16 gap-y-6 md:grid-cols-[3fr_2fr]">
          <div ref={panel} aria-live="polite" className="scroll-mb-8 min-h-[172px] sm:min-h-[116px]">
            <h2 className="text-2xl font-bold text-sign">
              {selected}. {risk.name}
            </h2>
            <p className="mt-1.5 max-w-[60ch] text-lg leading-snug">{risk.summary}</p>
          </div>
          <div className="max-w-[46ch] text-[15px] leading-snug text-white/85">
            <p>
            Each summit is one of the ten main risks for AI applications, ranked by OWASP in 2026.
            The highest is number 1, on the left. Select one to see what it is.
            </p>
            <button
              type="button"
              onClick={() => setStill(!still)}
              className="mt-2 py-1 font-semibold text-white underline underline-offset-4 hover:decoration-2 motion-reduce:hidden"
            >
              {still ? "Start the animation" : "Stop the animation"}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
