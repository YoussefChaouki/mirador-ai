"use client";

import { useRef, useState } from "react";
import { engrave, foreground } from "@/lib/engraving";
import { OWASP } from "@/lib/owasp";
import { LookoutShape } from "./lookout";

// Ranks from left to right. The order only makes a readable skyline.
const SKYLINE = [6, 3, 9, 1, 7, 4, 10, 2, 8, 5];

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

const WIDE: LayoutProps = {
  className: "hidden w-full md:block lg:-mt-6",
  width: 1440,
  height: 520,
  labels: 176,
  tallest: 318,
  shortest: 150,
  inset: [250, 215],
  angle: -38,
  font: 17,
  spread: 0.74,
  cut: 6.5,
  slope: 128,
  tower: { x: 92, y: 420, scale: 1.75 },
};

const NARROW: LayoutProps = {
  className: "mt-8 w-full md:hidden",
  width: 390,
  height: 430,
  labels: 196,
  tallest: 212,
  shortest: 92,
  inset: [62, 22],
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
    // Tallest first: they stand behind the others.
    summits: summits.sort((a, b) => a.rank - b.rank),
    slope: foreground(p.width, p.height + 1, p.slope, 11),
  };
}

const DRAWN = { wide: draw(WIDE), narrow: draw(NARROW) };

function Layout({
  p,
  drawn,
  selected,
  onSelect,
}: {
  p: LayoutProps;
  drawn: ReturnType<typeof draw>;
  selected: number;
  onSelect: (rank: number) => void;
}) {
  return (
    <svg viewBox={`0 0 ${p.width} ${p.height}`} className={p.className} role="group" aria-label="OWASP LLM Top 10">
      {drawn.summits.map((s) => {
        const on = s.rank === selected;
        const label = `${s.rank}. ${OWASP[s.rank - 1]?.name}`;
        return (
          <g
            key={s.rank}
            role="button"
            tabIndex={0}
            aria-pressed={on}
            aria-label={label}
            onClick={() => onSelect(s.rank)}
            onKeyDown={(e) => {
              if (e.key === "Enter" || e.key === " ") {
                e.preventDefault();
                onSelect(s.rank);
              }
            }}
            // The first ranks stand further back and sink faster on scroll.
            className={`summit scroll-sink-${s.rank <= 3 ? "far" : s.rank <= 6 ? "mid" : "near"}`}
          >
            <path d={s.body} className={on ? "fill-white" : "summit-body fill-sign"} />
            <path d={s.shade} fill="currentColor" />
            <path d={s.ridge} fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinejoin="round" />
            <path d={`M${s.x} ${p.labels + 6}V${p.height - s.height - 5}`} stroke="currentColor" strokeWidth={on ? 2.5 : 1} />
            <text
              transform={`translate(${s.x + (p.angle === -90 ? p.font * 0.34 : 0)} ${p.labels}) rotate(${p.angle})`}
              fontSize={p.font}
              fontWeight={on ? 800 : 500}
              fill="currentColor"
            >
              {label}
            </text>
          </g>
        );
      })}
      <g className="pointer-events-none" fill="currentColor">
        <path d={drawn.slope} />
        <g transform={`translate(${p.tower.x} ${p.tower.y}) scale(${p.tower.scale})`}>
          <LookoutShape />
        </g>
      </g>
    </svg>
  );
}

/** Ten summits, one per OWASP risk. Selecting one explains it below. */
export function Horizon() {
  const [selected, setSelected] = useState(1);
  const panel = useRef<HTMLDivElement>(null);
  function select(rank: number) {
    setSelected(rank);
    // On a small screen the explanation can be below the fold.
    panel.current?.scrollIntoView({ block: "nearest" });
  }
  const risk = OWASP[selected - 1] ?? OWASP[0];

  return (
    <>
      <Layout p={WIDE} drawn={DRAWN.wide} selected={selected} onSelect={select} />
      <Layout p={NARROW} drawn={DRAWN.narrow} selected={selected} onSelect={select} />
      <div className="relative bg-ink pb-9 pt-2 text-white">
        <div className="shell grid gap-x-16 gap-y-6 md:grid-cols-[3fr_2fr]">
          <div ref={panel} aria-live="polite" className="scroll-mb-8 min-h-[172px] sm:min-h-[116px]">
            <h2 className="text-2xl font-bold text-sign">
              {selected}. {risk.name}
            </h2>
            <p className="mt-1.5 max-w-[60ch] text-lg leading-snug">{risk.summary}</p>
          </div>
          <p className="max-w-[46ch] text-[15px] leading-snug text-white/85">
            Each summit is one of the ten main risks for AI applications, ranked by OWASP in 2026.
            The highest is number 1. Their order from left to right has no meaning. Select one to
            see what it is.
          </p>
        </div>
      </div>
    </>
  );
}
