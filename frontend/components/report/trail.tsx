"use client";

import { useEffect, useRef, useState } from "react";
import { cn } from "@/lib/cn";

// Low ridge, repeated above each threat, 100 units wide.
const RIDGE = "L14 17L26 19L38 9L50 4L60 11L72 13L86 21L100 23";

/** Follows the reader down the report: the ground turns black behind them. */
export function Trail({ names }: { names: string[] }) {
  const fill = useRef<SVGPathElement>(null);
  const [current, setCurrent] = useState(-1);
  const count = names.length;

  useEffect(() => {
    let frame = 0;
    function update() {
      frame = 0;
      const line = window.innerHeight * 0.4;
      const boxes = [...document.querySelectorAll("[data-threat]")].map((el) => el.getBoundingClientRect());
      const index = boxes.findLastIndex((box) => box.top <= line);
      const box = boxes[index];
      const inside = box ? Math.min(1, (line - box.top) / box.height) : 0;
      const walked = box ? (index + inside) / boxes.length : 0;
      fill.current?.style.setProperty("clip-path", `inset(0 ${(1 - walked) * 100}% 0 0)`);
      setCurrent(index);
    }
    function schedule() {
      frame ||= requestAnimationFrame(update);
    }
    update();
    window.addEventListener("scroll", schedule, { passive: true });
    window.addEventListener("resize", schedule);
    return () => {
      cancelAnimationFrame(frame);
      window.removeEventListener("scroll", schedule);
      window.removeEventListener("resize", schedule);
    };
  }, []);

  const ridge = names.map((_, i) => `${i ? "" : "M0 23"}${RIDGE.replace(/L(\d+)/g, (_m, x) => `L${Number(x) + i * 100}`)}`).join("");

  return (
    <nav aria-label="Threats" className="sticky top-0 z-10 border-b-[3px] border-ink bg-sign print:hidden">
      <div className="relative h-[60px]">
        <svg viewBox={`0 0 ${count * 100} 28`} preserveAspectRatio="none" className="absolute inset-0 h-full w-full" aria-hidden>
          <path ref={fill} d={`${ridge}V28H0Z`} className="fill-ink" style={{ clipPath: "inset(0 100% 0 0)" }} />
          <path d={ridge} fill="none" stroke="currentColor" strokeWidth="2" vectorEffect="non-scaling-stroke" />
        </svg>
        <ol className="absolute inset-0 grid" style={{ gridTemplateColumns: `repeat(${count}, minmax(0, 1fr))` }}>
          {names.map((name, i) => (
            <li key={i} className="flex">
              <a
                href={`#threat-${i + 1}`}
                aria-label={`${i + 1}. ${name}`}
                aria-current={i === current ? "true" : undefined}
                className="flex flex-1 items-center justify-center pt-1"
              >
                <span
                  className={cn(
                    "flex h-8 w-8 items-center justify-center rounded-full border-[3px] border-ink pt-0.5 text-[0.9375rem] font-extrabold leading-none",
                    i < current ? "bg-ink text-sign" : i === current ? "bg-white" : "bg-sign",
                  )}
                >
                  {i + 1}
                </span>
              </a>
            </li>
          ))}
        </ol>
      </div>
    </nav>
  );
}
