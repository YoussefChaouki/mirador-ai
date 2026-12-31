import { SeverityMark } from "@/components/ui/summits";

/** The quote comes from examples/halden-support-assistant.pdf. */
export function OwnDocument() {
  return (
    <section className="shell grid items-center gap-x-16 gap-y-8 pb-16 sm:pb-24 lg:grid-cols-2">
      <div>
        <h2 className="text-balance text-section">It reads your documentation too</h2>
        <p className="mt-4 max-w-[52ch] text-lg leading-snug text-ink-soft">
          Upload an architecture document as a PDF or Markdown file. Mirador looks up every threat in
          it, corrects the severity when a passage justifies it, and quotes the page.
        </p>
        <p className="mt-3 max-w-[52ch] text-lg leading-snug text-ink-soft">
          It also lists what your document leaves out.
        </p>
      </div>
      <figure className="border-[3px] border-ink">
        <figcaption className="px-6 py-5 sm:px-8">
          <h3 className="text-xl font-bold leading-tight">Fraudulent refunds through the chatbot</h3>
          <p className="mt-2 flex flex-wrap items-baseline gap-x-2">
            <SeverityMark severity="high" />
            <span className="line-through">High</span>
            <SeverityMark severity="medium" />
            <strong>Medium</strong>
          </p>
        </figcaption>
        <div className="bg-sign px-6 py-6 sm:px-8">
          <p className="font-bold">What your document says</p>
          <blockquote className="mt-3 border-l-[3px] border-ink pl-4 text-lg leading-snug">
            “The payment service refuses any request that carries no employee approval.”
          </blockquote>
          <p className="mt-1.5 pl-[19px]">Lowers the severity, page 2</p>
        </div>
      </figure>
    </section>
  );
}
