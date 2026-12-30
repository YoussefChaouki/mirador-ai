import { SeverityMark } from "@/components/ui/summits";
import { owaspName } from "@/lib/owasp";
import { DocumentFindings } from "./document-findings";
import type { FindingResult, ThreatSurface } from "@/lib/schemas";

const SHOWN = 4;

export function Threat({ threat, number }: { threat: ThreatSurface; number: number }) {
  const category = owaspName(threat.owasp_category);
  const rest = threat.evidence.slice(SHOWN);
  return (
    <section
      id={`threat-${number}`}
      data-threat
      aria-labelledby={`threat-${number}-name`}
      className="mb-14 scroll-mt-28 border-t-[3px] border-ink pt-6"
    >
      <div className="print:break-inside-avoid">
        <h2 id={`threat-${number}-name`} className="text-section">
          {number}. {threat.name}
        </h2>
        <p className="mt-2 flex flex-wrap items-baseline gap-x-2">
          <SeverityMark severity={threat.severity} />
          <strong className="capitalize">{threat.severity}</strong>
          {category && <span className="text-ink-soft">{category}, OWASP LLM Top 10</span>}
        </p>
        <p className="mt-4 max-w-[66ch] text-lg leading-snug">{threat.description}</p>
      </div>

      {threat.document_check && (
        <DocumentFindings check={threat.document_check} severity={threat.severity} found={threat.found_in_document} />
      )}
      {threat.severity_reasoning && threat.document_check && (
        <p className="mt-4 max-w-[66ch] text-[0.9375rem] text-ink-soft">
          Before reading the document: {threat.severity_reasoning}
        </p>
      )}
      {threat.severity_reasoning && !threat.document_check && (
        <div className="mt-6 max-w-[66ch] bg-sign px-5 py-4 print:break-inside-avoid">
          <h3 className="font-bold">Why this severity</h3>
          <p className="leading-snug">{threat.severity_reasoning}</p>
        </div>
      )}

      <div className="mt-6 grid gap-x-12 gap-y-6 md:grid-cols-2">
        {threat.attack_vectors.length > 0 && <Items title="How it could happen" items={threat.attack_vectors} />}
        <Items title="How to reduce it" items={threat.mitigations} />
      </div>

      {threat.evidence.length > 0 && (
        <div className="mt-6 print:break-inside-avoid">
          <h3 className="font-bold">Evidence</h3>
          <Evidence items={threat.evidence.slice(0, SHOWN)} />
          {rest.length > 0 && (
            <details className="mt-1">
              <summary className="cursor-pointer py-2 font-semibold print:hidden">{rest.length} more</summary>
              <Evidence items={rest} />
            </details>
          )}
        </div>
      )}
    </section>
  );
}

function Items({ title, items }: { title: string; items: string[] }) {
  return (
    <div className="print:break-inside-avoid">
      <h3 className="font-bold">{title}</h3>
      <ul className="mt-1.5 list-disc space-y-1.5 pl-5 leading-snug">
        {items.map((item) => (
          <li key={item}>{item}</li>
        ))}
      </ul>
    </div>
  );
}

function Evidence({ items }: { items: FindingResult[] }) {
  return (
    <ul className="max-w-[76ch]">
      {items.map((item) => (
        <li key={item.id} className="border-b border-rule py-2 leading-snug">
          {/^https?:\/\//.test(item.url ?? "") ? (
            <a className="underline underline-offset-4 hover:decoration-2" href={item.url ?? ""} target="_blank" rel="noreferrer noopener">
              {item.title}
            </a>
          ) : (
            item.title
          )}{" "}
          {item.identifiers.length > 0 && <span className="text-ink-soft">{item.identifiers.join(", ")}</span>}
        </li>
      ))}
    </ul>
  );
}
