import type { Severity } from "./schemas";

/** Most severe first. */
export const SEVERITIES: Severity[] = ["critical", "high", "medium", "low"];

/** One entry per surface, most severe first. */
export function surfaces(breakdown: Record<string, number>): Severity[] {
  return SEVERITIES.flatMap((s) => Array<Severity>(breakdown[s] ?? 0).fill(s));
}

/** "2 high, 1 low" */
export function describeBreakdown(breakdown: Record<string, number>): string {
  return (
    SEVERITIES.filter((s) => breakdown[s])
      .map((s) => `${breakdown[s]} ${s}`)
      .join(", ") || "none"
  );
}
