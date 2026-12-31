// Draws a summit the way an engraver would: an outline, a spur running down
// from the top, and tapered cuts on the shaded side. Everything is seeded, so
// the server and the browser produce the same paths.

export interface Summit {
  x: number;
  /** Height above the base line, in drawing units. */
  height: number;
}

export interface EngravedSummit {
  /** Closed shape, filled with the paper colour to hide what stands behind. */
  body: string;
  /** Open line of the two ridges. */
  ridge: string;
  /** Filled cuts of the shaded side. */
  shade: string;
}

type Point = [x: number, y: number];

function random(seed: number): () => number {
  let s = (seed * 2654435761) >>> 0 || 1;
  return () => {
    s ^= s << 13;
    s ^= s >>> 17;
    s ^= s << 5;
    s >>>= 0;
    return s / 4294967296;
  };
}

const at = ([x, y]: Point) => `${x.toFixed(1)} ${y.toFixed(1)}`;
const line = (points: Point[]) => `M${points.map(at).join("L")}`;

/** Horizontal position of a descending line at height `y`. */
function xAt(points: Point[], y: number): number {
  for (let i = 1; i < points.length; i++) {
    const [x1, y1] = points[i - 1] as Point;
    const [x2, y2] = points[i] as Point;
    if (y <= y2) return x1 + ((x2 - x1) * (y - y1)) / (y2 - y1 || 1);
  }
  return (points[points.length - 1] as Point)[0];
}

function descend(
  from: Point,
  base: number,
  drift: number,
  wobble: number,
  step: number,
  next: () => number,
): Point[] {
  const points: Point[] = [from];
  let [x, y] = from;
  while (y < base) {
    const dy = Math.min(step * (0.5 + next()), base - y);
    // Alternate steep and flat stretches so the slope reads as rock.
    const pitch = points.length % 2 ? 1 + wobble : 1 - wobble;
    x += drift * dy * pitch * (0.75 + next() * 0.5);
    y += dy;
    points.push([x, y]);
    if (dy < 0.5) break;
  }
  return points;
}

export function engrave(
  { x, height }: Summit,
  seed: number,
  base: number,
  { spread = 0.8, cut = 6 }: { spread?: number; cut?: number } = {},
): EngravedSummit {
  const next = random(seed + 7);
  const top: Point = [x, base - height];
  const step = Math.max(6, height / 11);
  const left = descend(top, base, -spread * (0.9 + next() * 0.3), 0.45, step, next);
  const right = descend(top, base, spread * (0.9 + next() * 0.3), 0.45, step, next);
  const spur = descend(top, base, spread * 0.1, 3.4, step * 1.3, next);

  let shade = "";
  for (let y = top[1] + 3; y < base; y += cut * (0.85 + next() * 0.3)) {
    const start = xAt(spur, y);
    const end = xAt(right, y);
    const room = end - start;
    if (room < 2) continue;
    const reach = room * (0.55 + next() * 0.4);
    const fall = reach * 0.42;
    const thick = cut * (0.62 + next() * 0.25);
    shade += `M${at([start, y])}L${at([start + reach, y + fall])}L${at([xAt(spur, y + thick), y + thick])}Z`;
  }
  // A few light cuts under the sunlit ridge.
  for (let y = top[1] + height * 0.14; y < base; y += cut * (2.2 + next() * 2)) {
    const start = xAt(left, y);
    const reach = (xAt(spur, y) - start) * (0.12 + next() * 0.24);
    shade += `M${at([start, y])}L${at([start + reach, y + reach * 0.75])}L${at([start, y + 1.6])}Z`;
  }

  const ridge = [...left].reverse().concat(right.slice(1));
  return { body: `${line(ridge)}Z`, ridge: line(ridge), shade };
}

export interface Foreground {
  ground: string;
  /** Firs in small groups, from left to right, so that a gust can cross them. */
  firs: string[];
}

const FIRS_PER_GROUP = 5;

/** Near slope with firs, closed along the bottom edge. */
export function foreground(width: number, bottom: number, height: number, seed: number): Foreground {
  const next = random(seed);
  const line: Point[] = [[-20, bottom]];
  const trees: string[] = [];
  let x = -8;
  while (x < width + 12) {
    const t = x / width;
    // High on the left, where the lookout stands, falling away to the right.
    const ground = bottom - height * (0.2 + 0.8 * Math.max(0, 1 - t * 2.1) ** 1.4 + 0.1 * Math.sin(t * 9));
    const w = 5 + next() * 7;
    const h = next() < 0.22 ? 2 : 10 + next() * 20;
    line.push([x, ground]);
    trees.push(
      `M${at([x - 1, ground + 4])}L${at([x, ground])}L${at([x + w * 0.32, ground - h * 0.45])}L${at([x + w * 0.24, ground - h * 0.45])}L${at([x + w / 2, ground - h])}L${at([x + w * 0.76, ground - h * 0.45])}L${at([x + w * 0.68, ground - h * 0.45])}L${at([x + w, ground])}L${at([x + w + 1, ground + 4])}Z`,
    );
    x += w * 0.9;
  }
  line.push([width + 20, bottom]);
  const firs: string[] = [];
  for (let i = 0; i < trees.length; i += FIRS_PER_GROUP) firs.push(trees.slice(i, i + FIRS_PER_GROUP).join(""));
  return { ground: `M${line.map(at).join("L")}Z`, firs };
}
