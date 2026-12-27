import Link from "next/link";
import { ReportHorizon } from "@/components/panorama/report-horizon";
import { FOCUS_LABEL, formatDate } from "@/lib/format";
import { langfuseTraceUrl } from "@/lib/langfuse";
import type { ThreatReportSummary } from "@/lib/schemas";
import { describeBreakdown } from "@/lib/severity";
import { CopyJson } from "./copy-json";
import { Coverage } from "./coverage";

export function ReportView({ report }: { report: ThreatReportSummary }) {
  const traceUrl = langfuseTraceUrl(report.id);
  const long = report.target_description.length > 160;
  const passes = report.iteration_count;

  return (
    <article>
      <header className="overflow-hidden bg-sign pt-8 sm:pt-12">
        <div className="shell">
          <p>Threat report, {formatDate(report.created_at)}</p>
          <h1
            className={
              long
                ? "mt-2 max-w-[80ch] text-xl font-bold leading-snug"
                : "mt-2 max-w-[38ch] text-[clamp(1.5rem,2.7vw,2.25rem)] font-bold leading-[1.15] tracking-[-0.015em]"
            }
          >
            {report.target_description}
          </h1>
        </div>
        <div className="shell mt-2">
          <ReportHorizon breakdown={report.severity_breakdown} />
        </div>
      </header>
      <div className="bg-ink py-4 text-white">
        <p className="shell text-lg font-bold">
          {report.surface_count} {report.surface_count === 1 ? "threat" : "threats"}:{" "}
          {describeBreakdown(report.severity_breakdown)}
        </p>
      </div>

      <div className="shell grid gap-x-20 gap-y-12 pt-12 lg:grid-cols-[1fr_300px]">
        <section>
          <h2 className="text-section">Main attack paths</h2>
          {report.top_attack_vectors.length === 0 ? (
            <p className="mt-4 text-ink-soft">The analysis recorded no attack path.</p>
          ) : (
            <ol className="mt-6">
              {report.top_attack_vectors.map((vector, i) => (
                <li key={`${i}-${vector}`} className="grid grid-cols-[40px_1fr] border-t border-rule py-5">
                  <span className="text-xl font-extrabold leading-snug">{i + 1}</span>
                  <p className="max-w-[62ch] text-lg leading-snug">{vector}</p>
                </li>
              ))}
            </ol>
          )}
          <p className="mt-2 max-w-[66ch] border-t border-rule pt-5 text-[15px] text-ink-soft">
            This page shows the saved summary. The evidence and mitigations for each threat are in
            the full report returned by the API, which is not stored.
          </p>
        </section>

        <aside className="space-y-8">
          {typeof report.overall_critic_score === "number" && <Coverage score={report.overall_critic_score} />}
          {report.focus_areas_covered.length > 0 && (
            <div>
              <h2 className="font-bold">Areas examined</h2>
              <ul className="mt-1">
                {report.focus_areas_covered.map((area) => (
                  <li key={area}>{FOCUS_LABEL[area]}</li>
                ))}
              </ul>
            </div>
          )}
          {typeof passes === "number" && passes > 0 && (
            <div>
              <h2 className="font-bold">Research passes</h2>
              <p>{passes} of 3 at most</p>
            </div>
          )}
          <div className="flex flex-col items-start gap-3">
            <Link href="/analyze" className="signpost">New analysis</Link>
            <CopyJson report={report} />
            {traceUrl && (
              <a className="link font-semibold" href={traceUrl} target="_blank" rel="noreferrer noopener">
                Open the trace in Langfuse
              </a>
            )}
          </div>
        </aside>
      </div>
    </article>
  );
}
