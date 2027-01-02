import Link from "next/link";
import { ReportHorizon, type HorizonThreat } from "@/components/panorama/report-horizon";
import { wordReportUrl } from "@/lib/api";
import { FOCUS_LABEL, formatDate } from "@/lib/format";
import { langfuseTraceUrl } from "@/lib/langfuse";
import type { ThreatReport, ThreatReportSummary } from "@/lib/schemas";
import { SEVERITIES, describeBreakdown, surfaces } from "@/lib/severity";
import { CopyJson } from "./copy-json";
import { Coverage, DocumentCoverage } from "./coverage";
import { Withheld } from "./document-findings";
import { PdfButton } from "./pdf-button";
import { Threat } from "./threat";
import { Trail } from "./trail";

export function ReportView({ report, full }: { report: ThreatReportSummary; full: ThreatReport | null }) {
  const traceUrl = langfuseTraceUrl(report.id);
  const long = report.target_description.length > 160;
  const passes = report.iteration_count;
  const threats = [...(full?.threat_surfaces ?? [])].sort(
    (a, b) => SEVERITIES.indexOf(a.severity) - SEVERITIES.indexOf(b.severity),
  );
  const horizon: HorizonThreat[] = full
    ? threats
    : surfaces(report.severity_breakdown).map((severity) => ({ severity }));
  const gaps = full?.critic_report.gaps ?? [];

  return (
    <article>
      <header className="overflow-clip bg-sign pt-8 sm:pt-12">
        <div className="shell">
          <p>
            Threat report, {formatDate(report.created_at)}
            {full?.document && <>, checked against {full.document.filename}</>}
          </p>
          <h1
            className={
              long
                ? "mt-2 max-w-[80ch] text-xl font-bold leading-snug"
                : "mt-2 max-w-[38ch] text-[clamp(1.5rem,2.7vw,2.25rem)] font-bold leading-[1.15] tracking-[-0.015em]"
            }
          >
            {report.target_description}
          </h1>
          <div className="mt-3 flex flex-wrap gap-x-6 print:hidden">
            <PdfButton />
            {full && (
              <a className="link py-2.5 font-semibold" href={wordReportUrl(report.id)} download>
                Download for Word
              </a>
            )}
          </div>
        </div>
        {horizon.length > 0 ? (
          <div className="shell mt-4">
            <ReportHorizon threats={horizon} />
          </div>
        ) : (
          <div className="h-8" />
        )}
      </header>
      <div className="bg-ink pb-6 pt-4 text-white">
        <div className="shell">
          {threats.length > 0 && (
            <ol
              className="mb-5 grid gap-y-1.5 text-[0.9375rem] leading-tight lg:grid-cols-[var(--columns)] lg:text-center"
              style={{ "--columns": `repeat(${threats.length}, minmax(0, 1fr))` } as React.CSSProperties}
            >
              {threats.map((threat, i) => (
                <li key={threat.id} className="lg:px-2">
                  <a href={`#threat-${i + 1}`} className="font-semibold underline-offset-4 hover:underline">
                    {i + 1}. {threat.name}
                  </a>
                </li>
              ))}
            </ol>
          )}
          <p className="text-lg font-bold">
            {report.surface_count === 0
              ? "No threat"
              : `${report.surface_count} ${report.surface_count === 1 ? "threat" : "threats"}: ${describeBreakdown(report.severity_breakdown)}`}
          </p>
          {report.surface_count > 0 && <p className="text-[0.9375rem] text-white/85">
            One summit per threat, from the most severe to the least. The higher the summit, the
            more severe the threat.{full && <span className="print:hidden"> Select one to read about it.</span>}
          </p>}
        </div>
      </div>
      {threats.length > 0 && <Trail names={threats.map((t) => t.name)} />}

      <div className="shell grid gap-x-20 gap-y-12 pt-12 lg:grid-cols-[1fr_270px] print:block">
        <section>
          {full ? (
            <>
              {full.document && <Withheld document={full.document} />}
              {threats.length === 0 && (
                <p className="mb-14 max-w-[66ch] text-lg leading-snug">
                  No weakness was found. This does not prove that the system is safe.
                </p>
              )}
              {threats.map((threat, i) => (
                <Threat key={threat.id} threat={threat} number={i + 1} />
              ))}
              {gaps.length > 0 && (
                <div className="border-t-[3px] border-ink pt-6 print:break-inside-avoid">
                  <h2 className="text-section">What the analysis may have missed</h2>
                  <ul className="mt-4 list-disc space-y-1.5 pl-5">
                    {gaps.map((gap) => (
                      <li key={gap}>{gap}</li>
                    ))}
                  </ul>
                </div>
              )}
            </>
          ) : (
            <SavedSummary vectors={report.top_attack_vectors} />
          )}
        </section>

        <aside className="space-y-8 print:mt-10 print:grid print:grid-cols-3 print:gap-x-10 print:space-y-0 print:break-inside-avoid">
          {report.surface_count > 0 && typeof report.overall_critic_score === "number" &&
            (full?.document && full.critic_report.applicable_categories.length === 0 ? (
              <DocumentCoverage score={report.overall_critic_score} />
            ) : (
              <Coverage score={report.overall_critic_score} applicable={full?.critic_report.applicable_categories} />
            ))}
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
          <div className="flex flex-col items-start gap-3 print:hidden">
            <Link href="/analyze" className="signpost">New analysis</Link>
            <CopyJson report={full ?? report} />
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

/** Runs made before full reports were kept only have their attack paths. */
function SavedSummary({ vectors }: { vectors: string[] }) {
  return (
    <>
      <h2 className="text-section">Main attack paths</h2>
      <ul className="mt-6">
        {vectors.map((vector) => (
          <li key={vector} className="max-w-[66ch] border-t border-rule py-5 text-lg leading-snug">
            {vector}
          </li>
        ))}
      </ul>
      <p className="max-w-[66ch] border-t border-rule pt-5 text-[0.9375rem] text-ink-soft">
        Only a summary was kept for this analysis. Run it again to get each threat with its
        evidence and mitigations.
      </p>
    </>
  );
}
