"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { cn } from "@/lib/cn";
import { LookoutShape } from "./panorama/lookout";

const LINKS = [
  { href: "/analyze", label: "Analyze", under: ["/analyze", "/runs"] },
  { href: "/history", label: "Reports", under: ["/history", "/reports"] },
] as const;

export function Nav() {
  const pathname = usePathname();

  return (
    <header className="bg-sign">
      <nav aria-label="Main" className="shell flex h-[72px] items-center gap-5 sm:gap-8">
        <Link href="/" className="mr-auto flex items-center gap-2.5 text-[1.375rem] font-extrabold tracking-tight">
          <svg viewBox="-28 -101 56 102" className="h-9 w-5" fill="currentColor" aria-hidden>
            <LookoutShape />
          </svg>
          Mirador
        </Link>
        {LINKS.map(({ href, label, under }) => {
          const current = under.some((path) => pathname.startsWith(path));
          return (
            <Link
              key={href}
              href={href}
              aria-current={current ? "page" : undefined}
              className={cn(
                "py-2.5 font-semibold decoration-[3px] underline-offset-[7px] hover:underline",
                current && "underline",
              )}
            >
              {label}
            </Link>
          );
        })}
        <a
          href="https://github.com/YoussefChaouki/mirador-ai"
          target="_blank"
          rel="noreferrer noopener"
          className="hidden py-2.5 font-semibold decoration-[3px] underline-offset-[7px] hover:underline min-[380px]:block"
        >
          GitHub
        </a>
      </nav>
    </header>
  );
}
