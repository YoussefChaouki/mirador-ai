"""Compare the search loop with a single search on a long document.

Three ways to check the same threats against the same 77 passages:

* one search, 8 passages: the usual RAG;
* one search, 24 passages: the same, with as much to read as the agent may get;
* agent: the Reader, which chooses its searches, three rounds at most.

Needs OPENAI_API_KEY and a migrated Postgres::

    python -m scripts.eval_long_document --repeats 5 --out docs/EVAL_LONG_DOCUMENT.md
"""

from __future__ import annotations

import argparse
import asyncio
import json
from dataclasses import asdict, dataclass
from pathlib import Path
from statistics import mean
from typing import Any, cast

import asyncpg

from mirador.agents.analyst import SEVERITY_ORDER
from mirador.agents.base import AgentBase
from mirador.agents.reader import MAX_SEARCH_ROUNDS, ReaderAgent
from mirador.azure_identity import postgres_connect_args
from mirador.documents.store import DocumentStore
from mirador.memory.embeddings import get_openai_embed_fn
from mirador.memory.postgres import to_asyncpg_dsn
from mirador.schemas.models import DocumentPassage, Severity, SystemDocument
from mirador.settings import get_settings
from scripts.eval_reader import index, read_with
from tests.eval.long_document_cases import LONG_CASES, LONG_TARGET, LongCase

# Name, passages per query (None: the choice of the agent), rounds.
METHODS: tuple[tuple[str, int | None, int], ...] = (
    ("One search, 8 passages", 8, 1),
    ("One search, 24 passages", 24, 1),
    ("Agent", None, MAX_SEARCH_ROUNDS),
)
KINDS = ("in one place", "scattered", "undocumented")


@dataclass(frozen=True)
class Check:
    """Result of one method on one threat."""

    method: str
    threat: str
    kind: str
    repeat: int
    severity: str
    right: bool
    too_low: bool
    failed: bool
    # The section that settles the threat was returned by a search, then quoted.
    retrieved: bool
    quoted: bool
    calls: int
    tokens: int
    searches: list[str]
    quotes: list[str]
    reasoning: str | None


class _Model:
    """Counts calls and tokens, and can answer the first call itself."""

    def __init__(self, llm: Any, first_answer: str | None) -> None:  # noqa: ANN401
        self._llm = llm
        self._first = first_answer
        self.calls = self.tokens = 0

    async def ainvoke(self, prompt: str, **kwargs: Any) -> Any:  # noqa: ANN401
        if self._first is not None:
            answer, self._first = self._first, None
            return type("Answer", (), {"content": answer})()
        response = await self._llm.ainvoke(prompt, **kwargs)
        self.calls += 1
        self.tokens += (getattr(response, "usage_metadata", None) or {}).get("total_tokens", 0)
        return response


class _Search:
    """Imposes the number of passages, and remembers the sections of each query."""

    def __init__(self, store: DocumentStore, limit: int | None) -> None:
        self._store, self._limit = store, limit
        self.sections: dict[str, set[str | None]] = {}

    async def search(
        self, document_id: str, query: str, embedding: list[float], limit: int
    ) -> list[DocumentPassage]:
        found = await self._store.search(document_id, query, embedding, limit=self._limit or limit)
        self.sections[query] = {p.section for p in found}
        return found


async def check(
    method: tuple[str, int | None, int],
    item: LongCase,
    repeat: int,
    document: SystemDocument,
    store: DocumentStore,
    embed: Any,  # noqa: ANN401
    llm: Any,  # noqa: ANN401
) -> Check:
    """Run one method on one threat."""
    name, limit, rounds = method
    case = item.case
    query = {"action": "search", "queries": [f"{case.name}. {case.description}"]}
    model = _Model(llm, json.dumps(query) if limit else None)
    search = _Search(store, limit)
    start = case.surface(Severity.MEDIUM, "Rated from the short description only.")
    agent = ReaderAgent(cast(DocumentStore, search), embed, model, rounds)
    result = await read_with(agent, LONG_TARGET, start, document)
    found = result.document_check
    assert found is not None  # noqa: S101 — set by the Reader on every path
    # Not the searches made afterwards, for the points about to be called missing:
    # they come too late to change a quote.
    retrieved = {s for q in found.searches for s in search.sections.get(q, set())}
    expected = case.expected or frozenset({Severity.MEDIUM})
    rank = SEVERITY_ORDER.index
    return Check(
        method=name,
        threat=case.name,
        kind=item.kind,
        repeat=repeat,
        severity=result.severity.value,
        right=result.severity in expected,
        too_low=rank(result.severity) < min(rank(s) for s in expected),
        failed=found.status.value == "failed",
        retrieved=case.section in retrieved,
        quoted=case.section in {q.section for q in found.quotes},
        calls=model.calls,
        tokens=model.tokens,
        searches=found.searches,
        quotes=[f"[{q.effect.value}] {q.section}: {q.quote}" for q in found.quotes],
        reasoning=found.reasoning,
    )


async def evaluate(repeats: int, concurrency: int) -> list[Check]:
    """Run every method on every threat."""
    pool = await asyncpg.create_pool(
        to_asyncpg_dsn(get_settings().postgres_dsn), **postgres_connect_args()
    )
    store, embed, llm = DocumentStore(pool), get_openai_embed_fn(), AgentBase._get_llm()
    slots = asyncio.Semaphore(concurrency)
    try:
        document = await index(store, LONG_TARGET.document)

        async def one(method: tuple[str, int | None, int], item: LongCase, repeat: int) -> Check:
            async with slots:
                return await check(method, item, repeat, document, store, embed, llm)

        return list(
            await asyncio.gather(
                *(one(m, c, r) for r in range(repeats) for c in LONG_CASES for m in METHODS)
            )
        )
    finally:
        await pool.close()


def report(checks: list[Check]) -> str:
    """Render the results as Markdown."""

    def share(items: list[bool]) -> str:
        return f"{mean(items):.0%} ({sum(items)}/{len(items)})" if items else "n/a"

    lines = [
        "| Method | Threats | Deciding section found | Deciding section quoted | Right severity "
        "| Rated too low | Failed | Model calls | Tokens |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for kind in KINDS:
        for method, _, _ in METHODS:
            items = [c for c in checks if c.method == method and c.kind == kind]
            documented = kind != "undocumented"
            lines.append(
                f"| {method} | {kind} "
                f"| {share([c.retrieved for c in items]) if documented else 'n/a'} "
                f"| {share([c.quoted for c in items]) if documented else 'n/a'} "
                f"| {share([c.right for c in items])} | {share([c.too_low for c in items])} "
                f"| {sum(c.failed for c in items)} | {mean(c.calls for c in items):.1f} "
                f"| {mean(c.tokens for c in items):,.0f} |"
            )
    lines += [
        "",
        "Runs that quote the deciding section, then the severities given:",
        "",
        "| Threat | Kind | Expected | " + " | ".join(m[0] for m in METHODS) + " |",
        "|" + "---|" * (3 + len(METHODS)),
    ]
    for item in LONG_CASES:
        expected = item.case.expected
        wanted = " or ".join(s.value for s in SEVERITY_ORDER if expected and s in expected)
        row = f"| {item.case.name} | {item.kind} | {wanted or 'unmoved'} |"
        for method, _, _ in METHODS:
            runs = [c for c in checks if c.method == method and c.threat == item.case.name]
            quoted = f"{sum(c.quoted for c in runs)}/{len(runs)}, " if expected else ""
            row += f" {quoted}{' '.join(c.severity for c in runs)} |"
        lines.append(row)
    return "\n".join(lines) + "\n"


def main() -> None:
    """Command line entry point."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--concurrency", type=int, default=8)
    parser.add_argument("--out", type=Path, default=Path("eval-long-document.md"))
    args = parser.parse_args()
    checks = asyncio.run(evaluate(args.repeats, args.concurrency))
    args.out.write_text(report(checks), encoding="utf-8")
    raw = json.dumps([asdict(c) for c in checks], indent=1, ensure_ascii=False)
    args.out.with_suffix(".json").write_text(raw, encoding="utf-8")


if __name__ == "__main__":
    main()
