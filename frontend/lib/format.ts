import type { FocusArea } from "./schemas";

/** "2:05" */
export function formatElapsed(ms: number): string {
  const seconds = Math.floor(Math.max(0, ms) / 1000);
  return `${Math.floor(seconds / 60)}:${(seconds % 60).toString().padStart(2, "0")}`;
}

/** "27 December 2026", in UTC so that the server and the browser agree. */
export function formatDate(iso: string): string {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return iso;
  return date.toLocaleDateString("en-GB", {
    day: "numeric",
    month: "long",
    year: "numeric",
    timeZone: "UTC",
  });
}

export const FOCUS_LABEL: Record<FocusArea, string> = {
  injection: "Injection",
  data_leakage: "Data leakage",
  supply_chain: "Supply chain",
  dos: "Denial of service",
  model_extraction: "Model extraction",
  other: "Other",
};
