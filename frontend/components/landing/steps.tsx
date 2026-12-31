const SLOPE =
  "M0 168L60 160L96 142L166 134L224 138L270 112L330 116L388 94L444 98L500 84L566 88L622 66L690 70L742 48L800 50L833 34L880 44L936 30L1000 36";

// Each waypoint sits on the slope, in the middle of its column.
const STEPS = [
  {
    top: 134,
    name: "Describe your system",
    text: "A few sentences are enough: what it does, who can reach it, which data and tools it uses.",
  },
  {
    top: 84,
    name: "Agents investigate",
    text: "They search MITRE ATLAS, arXiv and the NVD vulnerability database. When a risk area is missing, they go back for it.",
  },
  {
    top: 34,
    name: "Share the report",
    text: "Read it online, save it as a PDF, or edit it in Word before you send it to your team or your auditor.",
  },
] as const;

export function Steps() {
  return (
    <section className="shell pb-16 sm:pb-24">
      <h2 className="text-section">From a description to a report in minutes</h2>
      <div className="relative mt-6 hidden h-[200px] md:block" aria-hidden>
        <svg viewBox="0 0 1000 200" preserveAspectRatio="none" className="h-full w-full">
          <path d={`${SLOPE}V200H0Z`} className="fill-ink" />
        </svg>
        {STEPS.map((step, i) => (
          <span
            key={step.name}
            className="absolute -ml-7 -mt-7 flex h-14 w-14 items-center justify-center rounded-full border-[3px] border-ink bg-sign pt-1 text-2xl font-extrabold"
            style={{ left: `${((i + 0.5) * 100) / 3}%`, top: `${step.top / 2}%` }}
          >
            {i + 1}
          </span>
        ))}
      </div>
      <ol className="mt-8 grid gap-x-10 gap-y-7 md:mt-0 md:grid-cols-3 md:bg-ink md:px-8 md:pb-9 md:pt-2 md:text-center md:text-white">
        {STEPS.map((step, i) => (
          <li key={step.name} className="grid grid-cols-[auto_1fr] gap-x-4 md:block">
            <span
              className="flex h-11 w-11 items-center justify-center rounded-full border-[3px] border-ink bg-sign pt-0.5 text-xl font-extrabold md:hidden"
              aria-hidden
            >
              {i + 1}
            </span>
            <div>
              <h3 className="text-xl font-bold leading-tight md:text-sign">{step.name}</h3>
              <p className="mt-1.5 leading-snug md:mx-auto md:max-w-[34ch]">{step.text}</p>
            </div>
          </li>
        ))}
      </ol>
    </section>
  );
}
