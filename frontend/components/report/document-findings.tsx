import type { DocumentCheck, Severity, SystemDocument } from "@/lib/schemas";

const EFFECT = {
  raises: "Raises the severity",
  lowers: "Lowers the severity",
  neutral: "For context",
} as const;

const place = (at: { page?: number | null; section?: string | null }) =>
  at.page ? `page ${at.page}` : (at.section ?? null);

/** What the user's own document says about one threat. */
export function DocumentFindings({
  check,
  severity,
  found,
}: {
  check: DocumentCheck;
  severity: Severity;
  /** The research had missed this threat: only the document reveals it. */
  found: boolean;
}) {
  const changed = check.status === "documented" && check.previous_severity !== severity;
  return (
    <div className="mt-6 max-w-[66ch] bg-sign px-5 py-4 [box-decoration-break:clone]">
      <div className="print:break-inside-avoid">
        <h3 className="font-bold">What your document says</h3>
        {check.status === "failed" ? (
          <p>This threat could not be checked against the document. Its severity is unchanged.</p>
        ) : check.status === "not_documented" ? (
          <p>Nothing usable about this threat, so its severity is unchanged.</p>
        ) : (
          <p className="leading-snug">
            {found ? (
              <strong>Found in your document.</strong>
            ) : changed ? (
              <strong>
                Severity changed from {check.previous_severity} to {severity}.
              </strong>
            ) : (
              <strong>Severity kept at {severity}.</strong>
            )}{" "}
            {check.reasoning}
          </p>
        )}
        {check.previous_text && (
          <p className="mt-2 leading-snug">
            Your document did not support the first version of this threat, which was rewritten. It
            said: “{check.previous_text}”
          </p>
        )}
      </div>

      {check.quotes.map((quote, i) => (
        <figure key={i} className="mt-3 border-l-[3px] border-ink pl-4 print:break-inside-avoid">
          <blockquote className="leading-snug">“{quote.quote}”</blockquote>
          <figcaption className="text-[0.9375rem]">
            {EFFECT[quote.effect]}
            {place(quote) && <>, {place(quote)}</>}
          </figcaption>
        </figure>
      ))}

      {check.missing.length > 0 && (
        <div className="mt-3 print:break-inside-avoid">
          <p className="font-semibold">Not in the document</p>
          <ul className="list-disc pl-5 leading-snug">
            {check.missing.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </div>
      )}
      {check.searches.length > 1 && (
        <details className="mt-3 print:hidden">
          <summary className="cursor-pointer font-semibold">
            {check.searches.length} searches made
          </summary>
          <ol className="mt-1 list-decimal pl-5 leading-snug">
            {check.searches.map((query) => (
              <li key={query}>{query}</li>
            ))}
          </ol>
        </details>
      )}
    </div>
  );
}

/** Passages kept away from the model, because they read like orders to an AI. */
export function Withheld({ document }: { document: SystemDocument }) {
  if (document.withheld.length === 0) return null;
  return (
    <div className="mb-14 max-w-[66ch] border-2 border-sev-critical p-5">
      <h2 className="text-xl font-bold">This document gives orders to an AI</h2>
      <p className="mt-1 leading-snug">
        The analysis did not use the text below. Check who wrote it: hidden instructions are a way
        to make a system look safer than it is.
      </p>
      <ul className="mt-3 space-y-3">
        {document.withheld.map((passage, i) => (
          <li key={i} className="border-l-[3px] border-ink pl-4 leading-snug">
            <span className="line-clamp-4">{passage.content}</span>
            {place(passage) && <span className="text-[0.9375rem] text-ink-soft">{place(passage)}</span>}
          </li>
        ))}
      </ul>
    </div>
  );
}
