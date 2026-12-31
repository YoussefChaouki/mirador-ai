import { ReportHorizon } from "@/components/panorama/report-horizon";
import { SeverityMark } from "@/components/ui/summits";

const THREATS = [
  { severity: "critical" },
  { severity: "high" },
  { severity: "high" },
  { severity: "medium" },
] as const;

const EVIDENCE = [
  ["Data from AI Services", "AML.T0085", "https://atlas.mitre.org/techniques/AML.T0085"],
  ["Exfiltration via AI Inference API", "AML.T0024", "https://atlas.mitre.org/techniques/AML.T0024"],
] as const;

/** A written example, labelled as one: it is not the output of a run. */
export function SampleReport() {
  return (
    <section className="shell py-16 sm:py-24">
      <h2 className="text-balance text-section">Know what to fix first, and why</h2>
      <p className="mt-4 max-w-[60ch] text-lg leading-snug text-ink-soft">
        Threats come ranked by severity for your system, not for systems in general. Each one says
        how an attack would unfold, how to reduce the risk, and which published source backs it.
      </p>

      <div className="mt-10 grid bg-sign lg:grid-cols-[5fr_7fr]">
        <div className="scroll-rise flex flex-col justify-between overflow-clip pt-7">
          <p className="px-6 leading-snug sm:px-9">
            <strong className="block text-lg">Example report</strong>
            Support chatbot of an online shop
          </p>
          <div className="px-3 pt-10 sm:px-6">
            <ReportHorizon threats={THREATS} compact />
          </div>
        </div>
        <div className="border-[3px] border-ink bg-white px-6 py-7 sm:px-9 sm:py-9">
          <h3 className="text-2xl font-bold leading-tight">1. One customer can read another&rsquo;s orders</h3>
          <p className="mt-2 flex flex-wrap items-baseline gap-x-2">
            <SeverityMark severity="critical" />
            <strong>Critical</strong>
            <span className="text-ink-soft">Information disclosure</span>
          </p>
          <div className="mt-4 bg-sign px-5 py-4 leading-snug">
            <h4 className="font-bold">Why this severity</h4>
            <p>
              Anyone can write to the chatbot without signing in, and its database account can read
              every order.
            </p>
          </div>
          <div className="mt-5 grid gap-x-8 gap-y-5 leading-snug sm:grid-cols-2">
            <div>
              <h4 className="font-bold">How it could happen</h4>
              <p className="mt-1">
                A visitor claims to be someone else and asks for that person&rsquo;s last delivery
                address.
              </p>
            </div>
            <div>
              <h4 className="font-bold">How to reduce it</h4>
              <p className="mt-1">
                Check the customer&rsquo;s identity outside the model, and filter orders by customer
                in the database.
              </p>
            </div>
          </div>
          <h4 className="mt-5 font-bold">Evidence</h4>
          <ul>
            {EVIDENCE.map(([name, id, url]) => (
              <li key={id} className="border-b border-rule py-2 leading-snug">
                <a className="underline underline-offset-4 hover:decoration-2" href={url} target="_blank" rel="noreferrer noopener">
                  {name}
                </a>{" "}
                <span className="text-ink-soft">MITRE ATLAS, {id}</span>
              </li>
            ))}
          </ul>
        </div>
      </div>
    </section>
  );
}
