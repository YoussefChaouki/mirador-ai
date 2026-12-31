import type { Metadata } from "next";
import Link from "next/link";
import { Summits, SeverityMark } from "@/components/ui/summits";
import { ApiError, listReports, type ListReportsParams } from "@/lib/api";
import { cn } from "@/lib/cn";
import { FOCUS_LABEL, formatDate } from "@/lib/format";
import {
  FocusAreaEnum,
  SeverityEnum,
  type ThreatReportSummary,
} from "@/lib/schemas";
import { SEVERITIES } from "@/lib/severity";

export const dynamic = "force-dynamic";
export const metadata: Metadata = { title: "Reports" };

const PAGE_SIZE = 50;

interface SearchParams {
  severity?: string;
  focus_area?: string;
  offset?: string;
}

function parseFilters(searchParams: SearchParams): ListReportsParams {
  const params: ListReportsParams = { limit: PAGE_SIZE, offset: 0 };
  if (searchParams.severity) {
    const sev = SeverityEnum.safeParse(searchParams.severity);
    if (sev.success) params.severity = sev.data;
  }
  if (searchParams.focus_area) {
    const fa = FocusAreaEnum.safeParse(searchParams.focus_area);
    if (fa.success) params.focus_area = fa.data;
  }
  if (searchParams.offset) {
    const n = Number.parseInt(searchParams.offset, 10);
    if (Number.isFinite(n) && n >= 0) params.offset = n;
  }
  return params;
}

interface LoadResult {
  rows: ThreatReportSummary[] | null;
  error: "unavailable" | "fetch_failed" | null;
}

async function loadReports(params: ListReportsParams): Promise<LoadResult> {
  try {
    const rows = await listReports(params);
    return { rows, error: null };
  } catch (err) {
    if (err instanceof ApiError && err.status === 503) {
      return { rows: null, error: "unavailable" };
    }
    return { rows: null, error: "fetch_failed" };
  }
}

function buildHref(filters: ListReportsParams, overrides: Partial<ListReportsParams>): string {
  const merged = { ...filters, ...overrides, limit: undefined };
  const qs = new URLSearchParams();
  if (merged.severity) qs.set("severity", merged.severity);
  if (merged.focus_area) qs.set("focus_area", merged.focus_area);
  if (merged.offset && merged.offset > 0) qs.set("offset", String(merged.offset));
  const suffix = qs.toString();
  return suffix ? `/history?${suffix}` : "/history";
}

export default async function HistoryPage({ searchParams }: { searchParams: Promise<SearchParams> }) {
  const filters = parseFilters(await searchParams);
  const { rows, error } = await loadReports(filters);
  const offset = filters.offset ?? 0;
  const filtered = Boolean(filters.severity || filters.focus_area);

  return (
    <>
      <header className="bg-sign pb-8 pt-8 sm:pt-12">
        <div className="shell">
          <h1 className="text-page">Reports</h1>
          <div className="mt-6 flex flex-wrap gap-x-14 gap-y-4">
            <FilterGroup label="Severity">
              {SEVERITIES.map((severity) => {
                const active = filters.severity === severity;
                return (
                  <FilterLink
                    key={severity}
                    active={active}
                    href={buildHref(filters, { severity: active ? undefined : severity, offset: 0 })}
                  >
                    <span className="capitalize">{severity}</span>
                  </FilterLink>
                );
              })}
            </FilterGroup>
            <FilterGroup label="Area">
              {FocusAreaEnum.options.map((area) => {
                const active = filters.focus_area === area;
                return (
                  <FilterLink
                    key={area}
                    active={active}
                    href={buildHref(filters, { focus_area: active ? undefined : area, offset: 0 })}
                  >
                    {FOCUS_LABEL[area]}
                  </FilterLink>
                );
              })}
            </FilterGroup>
          </div>
        </div>
      </header>

      <div className="shell pt-8">
        {error ? (
          <Empty title={error === "unavailable" ? "The report database is unavailable" : "The reports could not be loaded"}>
            {error === "unavailable"
              ? "The API is running but cannot reach PostgreSQL. Try again in a moment."
              : "The API did not answer. Check that it is running, then reload the page."}
          </Empty>
        ) : !rows || rows.length === 0 ? (
          filtered ? (
            <Empty title="No report matches these filters">
              <Link className="link font-semibold" href="/history">Show all reports</Link>
            </Empty>
          ) : (
            <Empty title="No report yet">
              <Link className="link font-semibold" href="/analyze">Analyze a first system</Link>
            </Empty>
          )
        ) : (
          <>
            <p className="flex flex-wrap gap-x-5 gap-y-1 pb-4 text-[15px] text-ink-soft">
              One summit per threat:
              {SEVERITIES.map((severity) => (
                <span key={severity} className="inline-flex items-baseline gap-1.5">
                  <SeverityMark severity={severity} />
                  {severity}
                </span>
              ))}
            </p>
            <ul>
              {rows.map((row) => (
                <ReportRow key={row.id} row={row} />
              ))}
            </ul>
          </>
        )}

        {rows && (offset > 0 || rows.length === PAGE_SIZE) && (
          <nav aria-label="Pages" className="flex justify-between border-t border-rule pt-5 font-semibold">
            {offset > 0 ? (
              <Link className="link" href={buildHref(filters, { offset: Math.max(0, offset - PAGE_SIZE) }) as never}>
                Newer reports
              </Link>
            ) : (
              <span />
            )}
            {rows.length === PAGE_SIZE && (
              <Link className="link" href={buildHref(filters, { offset: offset + PAGE_SIZE }) as never}>
                Older reports
              </Link>
            )}
          </nav>
        )}
      </div>
    </>
  );
}

function ReportRow({ row }: { row: ThreatReportSummary }) {
  const score = row.overall_critic_score;
  return (
    <li className="border-t border-rule">
      <Link
        href={`/reports/${encodeURIComponent(row.id)}`}
        className="group grid gap-x-8 gap-y-3 py-5 md:grid-cols-[1fr_130px_190px] md:items-center"
      >
        <span className="line-clamp-2 max-w-[70ch] text-lg font-semibold leading-snug decoration-2 underline-offset-4 group-hover:underline">
          {row.target_description}
        </span>
        <Summits breakdown={row.severity_breakdown} />
        <span className="text-[15px] leading-snug text-ink-soft">
          {formatDate(row.created_at)}
          {typeof score === "number" && <span className="block">{Math.round(score * 100)}% OWASP coverage</span>}
        </span>
      </Link>
    </li>
  );
}

function FilterGroup({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div role="group" aria-label={`Filter by ${label.toLowerCase()}`}>
      <p className="text-[15px]">{label}</p>
      <div className="flex flex-wrap gap-x-5">{children}</div>
    </div>
  );
}

function FilterLink({ active, href, children }: { active: boolean; href: string; children: React.ReactNode }) {
  return (
    <Link
      href={href as never}
      aria-current={active ? "true" : undefined}
      className={cn(
        "py-2 font-semibold underline-offset-[6px] decoration-[3px] hover:underline",
        active && "-mx-2 bg-ink px-2 text-sign",
      )}
    >
      {children}
    </Link>
  );
}

function Empty({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div className="py-10">
      <h2 className="text-section">{title}</h2>
      <p className="mt-2">{children}</p>
    </div>
  );
}
