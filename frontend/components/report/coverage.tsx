import { OWASP, owaspName } from "@/lib/owasp";

const THRESHOLD = 0.6;

/** Share of the applicable OWASP categories that the report covers. */
export function Coverage({ score, applicable = [] }: { score: number; applicable?: string[] }) {
  const counted = applicable.map(owaspName);
  const leftOut = counted.length > 0 ? OWASP.filter((c) => !counted.includes(c.name)) : [];
  const value = Math.round(Math.max(0, Math.min(1, score)) * 100);
  const target = THRESHOLD * 100;
  return (
    <div>
      <h2 className="font-bold">OWASP coverage</h2>
      <p className="text-5xl font-extrabold leading-tight tracking-tight">{value}%</p>
      <div className="relative mt-1 h-4 border-2 border-ink" aria-hidden>
        <span className="absolute inset-y-0 left-0 bg-ink" style={{ width: `${value}%` }} />
        <span className="absolute -inset-y-2 w-[3px] -translate-x-1/2 bg-sev-high" style={{ left: `${target}%` }} />
      </div>
      <p className="mt-3 text-[0.9375rem] leading-snug text-ink-soft">
        {value >= target
          ? `The critic asks for at least ${target}%.`
          : `Below the ${target}% the critic asks for: some categories may be missing.`}
      </p>
      {leftOut.length > 0 && (
        <p className="mt-2 text-[0.9375rem] leading-snug text-ink-soft">
          Not counted, judged not applicable: {leftOut.map((c) => c.name).join(", ")}.
        </p>
      )}
    </div>
  );
}
