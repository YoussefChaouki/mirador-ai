import Link from "next/link";
import { Footer } from "@/components/footer";
import { OwnDocument } from "@/components/landing/own-document";
import { SampleReport } from "@/components/landing/sample-report";
import { Steps } from "@/components/landing/steps";
import { Nav } from "@/components/nav";
import { Horizon } from "@/components/panorama/horizon";
import { foreground } from "@/lib/engraving";

const FOREST = foreground(1440, 121, 90, 29);

export default function LandingPage() {
  return (
    <>
      <Nav />
      <main>
        <section className="overflow-hidden bg-sign">
          <div className="shell pt-8 sm:pt-12">
            <h1 className="max-w-[15ch] text-title">See what threatens your AI system</h1>
            <p className="mt-5 max-w-[52ch] text-lg leading-snug sm:text-xl">
              Describe it in plain English. In a few minutes, Mirador ranks its threats, shows the
              evidence behind each one and tells you how to reduce them.
            </p>
            <Link href="/analyze" className="signpost mt-7">
              Analyze a system
            </Link>
          </div>
          <Horizon />
        </section>

        <SampleReport />
        <OwnDocument />
        <Steps />

        <section className="overflow-hidden bg-sign">
          <div className="shell pt-14 sm:pt-20">
            <h2 className="max-w-[18ch] text-title">Look before you launch</h2>
            <p className="mt-4 max-w-[48ch] text-lg leading-snug sm:text-xl">
              Get your first threat report today. All it takes is a description of your system.
            </p>
            <Link href="/analyze" className="signpost mt-7">
              Analyze a system
            </Link>
          </div>
          <svg viewBox="0 0 1440 120" className="-mb-px mt-4 w-full min-w-[900px]" fill="currentColor" aria-hidden>
            <path d={FOREST.ground} />
            <path d={FOREST.firs.join("")} />
          </svg>
        </section>
      </main>
      <Footer />
    </>
  );
}
