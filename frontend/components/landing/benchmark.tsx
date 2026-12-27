const ROWS = [
  ["Expected threats found, checked by hand", "84%", "76–96%"],
  ["Expected OWASP categories found", "73%", "96%"],
  ["Threats that cite a source", "All", "None"],
  ["Time per analysis, roughly", "4 min", "2 s"],
] as const;

export function Benchmark() {
  return (
    <section className="shell grid gap-x-16 gap-y-8 pb-16 sm:pb-24 lg:grid-cols-[5fr_7fr]">
      <div>
        <h2 className="text-section">It does not find more threats than one good prompt</h2>
        <p className="mt-4 max-w-[52ch] text-ink-soft">
          I measured it on five architectures, three runs each. What Mirador adds is the evidence: a
          source behind each threat, a severity argued from who can reach the system, and
          mitigations. How useful that evidence is still has to be measured.
        </p>
        <p className="mt-4">
          <a
            className="link font-semibold"
            href="https://github.com/YoussefChaouki/mirador-ai/blob/main/docs/EVAL_RESULTS.md"
            target="_blank"
            rel="noreferrer noopener"
          >
            Method, full results and limits
          </a>
        </p>
      </div>
      <table className="w-full self-start text-left">
        <caption className="sr-only">Mirador against a single prompt, December 2026, gpt-6-luna</caption>
        <thead>
          <tr className="border-b-[3px] border-ink align-bottom">
            <th scope="col" className="pb-2 font-normal text-ink-soft">
              December 2026, gpt-6-luna
            </th>
            <th scope="col" className="px-3 pb-2 font-bold">Mirador</th>
            <th scope="col" className="pb-2 font-bold">Single prompt</th>
          </tr>
        </thead>
        <tbody>
          {ROWS.map(([label, ours, theirs]) => (
            <tr key={label} className="border-b border-rule">
              <th scope="row" className="py-4 pr-2 font-normal leading-snug">{label}</th>
              <td className="whitespace-nowrap px-3 py-4 text-lg font-bold leading-tight sm:text-2xl">{ours}</td>
              <td className="whitespace-nowrap py-4 text-lg leading-tight sm:text-2xl">{theirs}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}
