"use client";

import { DocumentField } from "@/components/document-field";
import type { SystemDocument } from "@/lib/schemas";
import { useRouter } from "next/navigation";
import { useRef, useState, useTransition } from "react";

const MIN_LEN = 20;
const MAX_LEN = 2000;

const EXAMPLES = [
  "RAG pipeline with arXiv tool access, retrieves papers and synthesizes summaries for downstream LLM consumption.",
  "Multi-tenant SaaS with OAuth sign-in and a shared LLM-powered support chatbot exposed to anonymous users.",
  "MCP server exposing a code-execution tool to an autonomous agent that ingests untrusted GitHub issue content.",
  "LLM-powered code-review bot that proposes patches and auto-merges on the main branch when CI passes.",
] as const;

const HINTS = [
  ["Who can reach it", "Anyone, customers, or staff behind a sign-in"],
  ["What it reads", "Uploads, web pages, a database, private documents"],
  ["What it can do", "Call tools, run code, send messages, or only answer"],
  ["What it runs on", "Model, framework, data stores, hosting"],
] as const;

export function Launcher() {
  const [value, setValue] = useState("");
  const [document, setDocument] = useState<SystemDocument | null>(null);
  const [reading, setReading] = useState(false);
  const [pending, startTransition] = useTransition();
  const router = useRouter();
  const field = useRef<HTMLTextAreaElement>(null);

  const length = value.trim().length;
  const tooShort = length < MIN_LEN;
  const tooLong = length > MAX_LEN;
  const disabled = pending || reading || tooShort || tooLong;

  function run() {
    if (disabled) return;
    const sessionId =
      typeof crypto !== "undefined" && "randomUUID" in crypto
        ? crypto.randomUUID()
        : Date.now().toString(36);
    const qs = new URLSearchParams({
      target: value.trim(),
      ...(document && { document: document.id }),
    });
    startTransition(() => router.push(`/runs/${sessionId}?${qs.toString()}`));
  }

  function pick(example: string) {
    setValue(example);
    field.current?.focus();
  }

  return (
    <>
      <section className="bg-sign pb-10 pt-8 sm:pb-14 sm:pt-12">
        <form
          className="shell grid gap-x-14 gap-y-8 lg:grid-cols-[1fr_320px]"
          onSubmit={(e) => {
            e.preventDefault();
            run();
          }}
        >
          <div>
            <h1 className="text-page">
              <label htmlFor="target">Describe your system</label>
            </h1>
            <textarea
              id="target"
              ref={field}
              value={value}
              onChange={(e) => setValue(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && (e.metaKey || e.ctrlKey)) {
                  e.preventDefault();
                  run();
                }
              }}
              aria-describedby="target-help"
              placeholder="A public support chatbot that reads order history from PostgreSQL and can issue refunds…"
              className="mt-6 block min-h-[220px] w-full resize-y border-2 border-ink bg-white p-4 text-lg leading-normal placeholder:text-ink-soft sm:p-5"
            />
            <DocumentField document={document} onChange={setDocument} onBusy={setReading} />
            <div className="mt-5 flex flex-wrap items-center gap-x-6 gap-y-3">
              <button type="submit" disabled={disabled} className="signpost">
                {pending ? "Starting…" : "Start the analysis"}
              </button>
              <p id="target-help" aria-live="polite" className="text-[15px]">
                {tooLong
                  ? `${length - MAX_LEN} characters too long`
                  : tooShort
                    ? length === 0
                      ? "One or two sentences are enough."
                      : `${MIN_LEN - length} more characters needed`
                    : "It takes a few minutes."}
              </p>
            </div>
          </div>
          <div className="lg:pt-[76px]">
            <h2 className="font-bold">Worth mentioning</h2>
            <dl className="mt-2">
              {HINTS.map(([term, text]) => (
                <div key={term} className="border-t border-ink/40 py-2.5 leading-snug">
                  <dt className="font-semibold">{term}</dt>
                  <dd>{text}</dd>
                </div>
              ))}
            </dl>
          </div>
        </form>
      </section>

      <section className="shell pt-10 sm:pt-14">
        <h2 className="text-xl font-bold">Or start from an example</h2>
        <ul className="mt-4 grid gap-x-14 md:grid-cols-2">
          {EXAMPLES.map((example) => (
            <li key={example} className="border-t border-rule">
              <button
                type="button"
                onClick={() => pick(example)}
                className="w-full py-4 text-left leading-snug decoration-2 underline-offset-4 hover:underline"
              >
                {example}
              </button>
            </li>
          ))}
        </ul>
      </section>
    </>
  );
}
