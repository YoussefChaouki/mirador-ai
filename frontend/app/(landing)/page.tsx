import Link from "next/link";
import { Footer } from "@/components/footer";
import { Benchmark } from "@/components/landing/benchmark";
import { RecordedRun } from "@/components/landing/recorded-run";
import { Nav } from "@/components/nav";
import { Horizon } from "@/components/panorama/horizon";

export default function LandingPage() {
  return (
    <>
      <Nav />
      <main>
        <section className="overflow-hidden bg-sign">
          <div className="shell pt-8 sm:pt-12">
            <h1 className="max-w-[15ch] text-title">See what threatens your AI system</h1>
            <p className="mt-5 max-w-[56ch] text-lg leading-snug sm:text-xl">
              Describe the architecture in plain English. Five agents search MITRE ATLAS, arXiv and
              NVD, then write a threat report that cites its sources.
            </p>
            <Link href="/analyze" className="signpost mt-7">
              Analyze a system
            </Link>
          </div>
          <div className="mt-8 lg:-mt-6">
            <Horizon />
          </div>
        </section>
        <div className="bg-ink pb-8 pt-1 text-white">
          <p className="shell text-[15px] sm:text-base">
            The horizon above is the OWASP LLM Top 10 for 2026. The higher the summit, the higher
            its rank.
          </p>
        </div>

        <RecordedRun />
        <Benchmark />

        <section className="shell pb-20 sm:pb-28">
          <h2 className="text-section">How it is built</h2>
          <dl className="mt-8 grid gap-x-16 gap-y-8 md:grid-cols-2">
            {PARTS.map(([name, text]) => (
              <div key={name}>
                <dt className="text-lg font-bold">{name}</dt>
                <dd className="mt-1 max-w-[58ch] text-ink-soft">{text}</dd>
              </div>
            ))}
          </dl>
          <p className="mt-10">
            <a
              className="link font-semibold"
              href="https://github.com/YoussefChaouki/mirador-ai/tree/main/docs"
              target="_blank"
              rel="noreferrer noopener"
            >
              Read the architecture notes and decision records
            </a>
          </p>
        </section>
      </main>
      <Footer />
    </>
  );
}

const PARTS = [
  [
    "Orchestration",
    "A LangGraph state machine in Python. The critic can send the work back to the researcher, three passes at most, and the loop stops when coverage no longer improves.",
  ],
  [
    "Sources",
    "Separate MCP servers for arXiv, NVD and MITRE ATLAS. A reference comes from one of them or it does not appear in the report.",
  ],
  [
    "Memory",
    "PostgreSQL with pgvector keeps past reports and a library of ATLAS and OWASP patterns. Redis holds the state of the current run.",
  ],
  [
    "Interface",
    "FastAPI streams each step to this Next.js app as it happens. Every model call can be traced in Langfuse.",
  ],
] as const;
