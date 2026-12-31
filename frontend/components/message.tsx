/** Full-page notice: nothing found, or something failed. */
export function Message({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section className="bg-sign py-14 sm:py-20">
      <div className="shell">
        <h1 className="text-page">{title}</h1>
        <div className="mt-4 max-w-[60ch] text-lg leading-snug">{children}</div>
      </div>
    </section>
  );
}
