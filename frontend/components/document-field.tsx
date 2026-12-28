"use client";

import { useRef, useState } from "react";
import { ApiError, uploadDocument } from "@/lib/api";
import type { SystemDocument } from "@/lib/schemas";

const MAX_BYTES = 10 * 1024 * 1024;

type Status = { kind: "empty" } | { kind: "sending"; name: string } | { kind: "error"; message: string };

interface Props {
  document: SystemDocument | null;
  onChange: (document: SystemDocument | null) => void;
  onBusy: (busy: boolean) => void;
}

/** Optional document that describes the system. It is sent as soon as it is chosen. */
export function DocumentField({ document, onChange, onBusy }: Props) {
  const [status, setStatus] = useState<Status>({ kind: "empty" });
  const input = useRef<HTMLInputElement>(null);
  const request = useRef<AbortController | null>(null);

  async function send(file: File) {
    request.current?.abort();
    onChange(null);
    if (file.size > MAX_BYTES) {
      setStatus({ kind: "error", message: "This file is larger than 10 MB." });
      return;
    }
    const current = new AbortController();
    request.current = current;
    setStatus({ kind: "sending", name: file.name });
    onBusy(true);
    try {
      onChange(await uploadDocument(file, current.signal));
      setStatus({ kind: "empty" });
    } catch (err) {
      if (current.signal.aborted) return; // replaced or cancelled by the user
      setStatus({
        kind: "error",
        message: err instanceof ApiError ? err.message : "The API could not be reached.",
      });
    }
    onBusy(false);
  }

  function clear() {
    request.current?.abort();
    onChange(null);
    onBusy(false);
    setStatus({ kind: "empty" });
    input.current?.focus();
  }

  const name = document?.filename ?? (status.kind === "sending" ? status.name : null);

  return (
    <div
      className="mt-4 border-2 border-dashed border-ink p-4"
      onDragOver={(e) => e.preventDefault()}
      onDrop={(e) => {
        e.preventDefault();
        const file = e.dataTransfer.files[0];
        if (file) void send(file);
      }}
    >
      <input
        ref={input}
        id="document"
        type="file"
        accept=".pdf,.md,.markdown,.txt"
        className="peer sr-only"
        aria-describedby="document-help"
        onChange={(e) => {
          const file = e.target.files?.[0];
          e.target.value = ""; // so that the same file can be chosen again
          if (file) void send(file);
        }}
      />
      <div className="flex flex-wrap items-baseline justify-between gap-x-6 gap-y-1 peer-focus-visible:outline peer-focus-visible:outline-[3px] peer-focus-visible:outline-offset-4">
        {name ? (
          <>
            <p className="min-w-0 break-words font-semibold">{name}</p>
            <button type="button" onClick={clear} className="link font-semibold">
              {document ? "Remove" : "Cancel"}
            </button>
          </>
        ) : (
          <label htmlFor="document" className="link cursor-pointer font-semibold">
            Add a document about your system
          </label>
        )}
      </div>
      <p id="document-help" aria-live="polite" className="mt-1.5 max-w-[66ch] text-[15px] leading-snug">
        {document ? (
          <Ready document={document} />
        ) : status.kind === "sending" ? (
          "Reading the document…"
        ) : status.kind === "error" ? (
          <strong>{status.message}</strong>
        ) : (
          "Optional: an architecture note or a security policy, as PDF, Markdown or text. Each severity is then checked against it, with the page. The file can be used for 24 hours, and the quotes stay in the report."
        )}
      </p>
    </div>
  );
}

function Ready({ document }: { document: SystemDocument }) {
  const pages = document.page_count;
  return (
    <>
      {pages ? `${pages} ${pages === 1 ? "page" : "pages"} read. ` : "Document read. "}
      {document.withheld.length > 0
        ? "Part of it reads like orders to an AI. The analysis will leave it out, and the report will show it."
        : "Each severity will be checked against it."}
    </>
  );
}
