"use client";

import { useEffect, useState } from "react";
import type { ThreatReport, ThreatReportSummary } from "@/lib/schemas";

export function CopyJson({ report }: { report: ThreatReport | ThreatReportSummary }) {
  const [label, setLabel] = useState("Copy as JSON");

  useEffect(() => {
    if (label === "Copy as JSON") return;
    const timer = window.setTimeout(() => setLabel("Copy as JSON"), 2000);
    return () => window.clearTimeout(timer);
  }, [label]);

  async function copy() {
    try {
      await navigator.clipboard.writeText(JSON.stringify(report, null, 2));
      setLabel("Copied");
    } catch {
      setLabel("Copying is blocked by the browser");
    }
  }

  return (
    <button type="button" onClick={copy} aria-live="polite" className="link min-h-[44px] font-semibold">
      {label}
    </button>
  );
}
