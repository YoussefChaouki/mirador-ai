// OWASP Top 10 for LLM Applications, 2026. Mirrors src/mirador/owasp.py.
export const OWASP = [
  { name: "Prompt injection", summary: "Untrusted input changes what the model does. A user types it, or it hides in content the application reads, such as a web page, a document or an image." },
  { name: "Information disclosure", summary: "The application reveals personal data, credentials or private content through its answers or its logs." },
  { name: "Excessive agency", summary: "An agent holds more tools, permissions or autonomy than it needs, so a wrong or manipulated output leads to real damage." },
  { name: "Supply chain", summary: "A model, dataset, package or deployment pipeline from a third party is compromised or outdated before it reaches the application." },
  { name: "Data and model poisoning", summary: "Someone alters the training or embedding data to plant a backdoor or a bias in the model." },
  { name: "Unbounded consumption", summary: "Without limits, an attacker can slow the service down, run up its costs, or query it enough to copy the model." },
  { name: "Misinformation", summary: "A false answer looks credible and drives a decision because nobody checks it." },
  { name: "Hidden context exposure", summary: "The system prompt or tool descriptions leak, and with them secrets or rules that were meant to stay hidden." },
  { name: "Vector weaknesses", summary: "Poor access control in a vector store lets one customer read another's data, or lets poisoned documents steer the answers." },
  { name: "Improper output handling", summary: "The model's output reaches a browser, a shell or a database unchecked, where it can run as code." },
] as const;

/** "LLM03: whatever" becomes "Excessive agency". Null when no code is found. */
export function owaspName(category: string | null | undefined): string | null {
  const rank = Number(category?.match(/LLM\s*0*(\d{1,2})/i)?.[1]);
  return OWASP[rank - 1]?.name ?? null;
}
