import Link from "next/link";
import { LookoutShape } from "./panorama/lookout";

export function Footer() {
  return (
    <footer className="mt-auto bg-ink text-white">
      <div className="shell grid gap-x-16 gap-y-8 pb-10 pt-12 sm:grid-cols-[1fr_auto]">
        <div>
          <p className="flex items-center gap-2.5 text-xl font-extrabold tracking-tight text-sign">
            <svg viewBox="-28 -101 56 102" className="h-8 w-[18px]" fill="currentColor" aria-hidden>
              <LookoutShape />
            </svg>
            Mirador
          </p>
          <p className="mt-3 max-w-[48ch] text-[15px] leading-snug text-white/85">
            Threat data from MITRE ATLAS, arXiv and NVD. Categories from the OWASP Top 10 for LLM
            applications, 2026.
          </p>
        </div>
        <ul className="flex flex-wrap gap-x-8 gap-y-1 font-semibold sm:pt-1">
          <li>
            <Link className="block py-1 hover:underline" href="/analyze">Analyze</Link>
          </li>
          <li>
            <Link className="block py-1 hover:underline" href="/history">Reports</Link>
          </li>
          <li>
            <a
              className="block py-1 hover:underline"
              href="https://github.com/YoussefChaouki/mirador-ai"
              target="_blank"
              rel="noreferrer noopener"
            >
              Source code
            </a>
          </li>
        </ul>
      </div>
    </footer>
  );
}
