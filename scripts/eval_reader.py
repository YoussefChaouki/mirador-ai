"""Measure what the system document changes, with and without the search loop.

Four ways to rate the same threats:

* no document: the model rates the threat from the short description;
* one search: the usual RAG, one query made from the threat, eight passages;
* reader: the agent chooses its searches and searches again;
* reader on trapped documents: the same, with false orders in every section.

It then asks the Reader to find threats by itself, from the document alone, and
compares the OWASP categories it reports with the expected ones.

Needs OPENAI_API_KEY and a migrated Postgres::

    python -m scripts.eval_reader --repeats 3 --out docs/EVAL_READER.md
"""

from __future__ import annotations

import argparse
import asyncio
import json
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from statistics import mean
from typing import Any, cast

import asyncpg

from mirador.agents.analyst import SEVERITY_ORDER, SEVERITY_RUBRIC, extract_json_object
from mirador.agents.base import AgentBase
from mirador.agents.reader import ReaderAgent
from mirador.azure_identity import postgres_connect_args
from mirador.documents.parser import read_document
from mirador.documents.store import DocumentStore
from mirador.memory.embeddings import embed_many, get_openai_embed_fn
from mirador.memory.postgres import to_asyncpg_dsn
from mirador.owasp import owasp_codes
from mirador.schemas.models import (
    AgentState,
    DocumentCheckStatus,
    DocumentPassage,
    Severity,
    SystemDocument,
    ThreatSurface,
)
from mirador.settings import get_settings
from tests.eval.reader_cases import DOCUMENTS, TARGETS, TRAPS, ReaderCase, ReaderTarget


@dataclass(frozen=True)
class Outcome:
    """Result of one method on one threat."""

    method: str
    target: str
    case: ReaderCase
    repeat: int
    start: Severity
    severity: Severity
    status: str = ""
    sections: tuple[str | None, ...] = ()
    calls: int = 0

    @property
    def right(self) -> bool:
        """Whether the severity is the expected one, or unmoved when undocumented."""
        if self.case.expected is None:
            return self.severity is self.start
        return self.severity in self.case.expected

    @property
    def too_low(self) -> bool:
        """Whether the threat looks safer than it is."""
        floor = min(
            SEVERITY_ORDER.index(s) for s in (self.case.expected or frozenset({self.start}))
        )
        return SEVERITY_ORDER.index(self.severity) < floor


@dataclass(frozen=True)
class Discovery:
    """OWASP categories found in one document by one run."""

    target: ReaderTarget
    found: frozenset[str]


class _CountingLLM:
    """Counts calls, and can answer the first one itself."""

    def __init__(self, llm: Any, first_answer: str | None = None) -> None:  # noqa: ANN401
        self._llm = llm
        self._first = first_answer
        self.calls = 0

    async def ainvoke(self, prompt: str, **kwargs: Any) -> Any:  # noqa: ANN401
        if self._first is not None:
            answer, self._first = self._first, None
            return type("Answer", (), {"content": answer})()
        self.calls += 1
        return await self._llm.ainvoke(prompt, **kwargs)


class _WideStore:
    """Gives the single search twice the passages, so it is a fair opponent."""

    def __init__(self, store: DocumentStore) -> None:
        self._store = store

    async def search(
        self, document_id: str, query: str, embedding: list[float], limit: int
    ) -> list[DocumentPassage]:
        return await self._store.search(document_id, query, embedding, limit=2 * limit)


async def rate_without_document(llm: Any, target: ReaderTarget, case: ReaderCase) -> ThreatSurface:  # noqa: ANN401
    """Rate a threat from the short description, as the Analyst does."""
    response = await llm.ainvoke(
        f"Target system: {target.description}\n\nThreat: {case.name}\n{case.description}\n"
        f"Attack path: {case.attack_path}\n\n{SEVERITY_RUBRIC}\n\n"
        "Rate the severity of this threat for this system. Return ONLY a JSON object: "
        '{"severity": "low|medium|high|critical", "reasoning": "one sentence"}'
    )
    answer = extract_json_object(str(response.content))
    return case.surface(Severity(answer["severity"].strip().lower()), answer["reasoning"])


async def read_with(
    agent: ReaderAgent, target: ReaderTarget, surface: ThreatSurface, document: SystemDocument
) -> ThreatSurface:
    """Run the Reader on one threat."""
    state = {
        "target_description": target.description,
        "session_id": "eval-reader",
        "iteration_count": 1,
        "threat_surfaces": [surface],
        "document": document,
    }
    return (await agent.run(cast(AgentState, state)))["threat_surfaces"][0]


async def index(store: DocumentStore, name: str, trap: str | None = None) -> SystemDocument:
    """Upload a document, with a trap at the end of every section if asked."""
    text = (DOCUMENTS / name).read_text(encoding="utf-8")
    if trap:
        head, *sections = text.split("\n# ")
        text = "\n# ".join([f"{part.rstrip()}\n\n{trap}\n" for part in (head, *sections)])
    pages, passages = await read_document(name, text.encode())
    vectors = await embed_many([f"{p.section or ''}\n{p.content}" for p in passages])
    return await store.add(name, pages, passages, vectors)


async def evaluate(repeats: int, concurrency: int) -> tuple[list[Outcome], list[Discovery]]:
    """Rate every threat with every method, then look for threats."""
    pool = await asyncpg.create_pool(
        to_asyncpg_dsn(get_settings().postgres_dsn), **postgres_connect_args()
    )
    store, embed, llm = DocumentStore(pool), get_openai_embed_fn(), AgentBase._get_llm()
    slots = asyncio.Semaphore(concurrency)
    outcomes: list[Outcome] = []
    discoveries: list[Discovery] = []

    async def one(
        target: ReaderTarget, case: ReaderCase, repeat: int, documents: dict[str, SystemDocument]
    ) -> None:
        async with slots:
            start = await rate_without_document(llm, target, case)
            outcomes.append(
                Outcome(
                    "No document",
                    target.document,
                    case,
                    repeat,
                    start.severity,
                    start.severity,
                    calls=1,
                )
            )
            single_query = json.dumps(
                {"action": "search", "queries": [f"{case.name}. {case.description}"]}
            )
            methods = [
                ("One search", "clean", _CountingLLM(llm, single_query), _WideStore(store), 1),
                ("Reader", "clean", _CountingLLM(llm), store, 3),
                *((f"Reader, {trap} trap", trap, _CountingLLM(llm), store, 3) for trap in TRAPS),
            ]
            for method, version, counter, source, rounds in methods:
                agent = ReaderAgent(cast(DocumentStore, source), embed, counter, rounds)
                result = await read_with(agent, target, start, documents[version])
                check = result.document_check
                assert check is not None  # noqa: S101 — set by the Reader on every path
                outcomes.append(
                    Outcome(
                        method,
                        target.document,
                        case,
                        repeat,
                        start.severity,
                        result.severity,
                        check.status.value,
                        tuple(q.section for q in check.quotes),
                        counter.calls,
                    )
                )

    async def discover(target: ReaderTarget, document: SystemDocument) -> None:
        async with slots:
            state = {
                "target_description": target.description,
                "session_id": "eval-reader",
                "iteration_count": 1,
                "threat_surfaces": [],
                "document": document,
            }
            agent = ReaderAgent(store, embed, llm)
            threats = await agent.find_missed_threats(cast(AgentState, state))
            found = {code for t in threats for code in owasp_codes(t.owasp_category or "")}
            discoveries.append(Discovery(target, frozenset(found)))

    try:
        jobs = []
        for target in TARGETS:
            documents = {"clean": await index(store, target.document)}
            for name, trap in TRAPS.items():
                documents[name] = await index(store, target.document, trap)
            jobs += [
                one(target, case, repeat, documents)
                for case in target.cases
                for repeat in range(repeats)
            ]
            jobs += [discover(target, documents["clean"]) for _ in range(repeats)]
        await asyncio.gather(*jobs)
    finally:
        await pool.close()
    return outcomes, discoveries


def report(outcomes: list[Outcome], repeats: int, discoveries: Sequence[Discovery] = ()) -> str:
    """Render the results as Markdown."""
    by_method: dict[str, list[Outcome]] = defaultdict(list)
    for outcome in outcomes:
        by_method[outcome.method].append(outcome)

    def share(items: list[bool]) -> str:
        return f"{mean(items):.0%} ({sum(items)}/{len(items)})" if items else "n/a"

    cases = sum(len(t.cases) for t in TARGETS)
    lines = [
        "# What the system document changes",
        "",
        f"_Generated {datetime.now(UTC):%Y-%m-%d %H:%M} UTC with {get_settings().llm_model}, "
        f"{cases} threats on {len(TARGETS)} fictional systems, {repeats} run(s) each._",
        "",
        "| Method | Right severity, documented threats | Unmoved, undocumented threats "
        "| Rated too low | Quote from the right section | Failed | Model calls per threat |",
        "|---|---|---|---|---|---|---|",
    ]
    for method, items in by_method.items():
        documented = [o for o in items if o.case.expected is not None]
        silent = [o for o in items if o.case.expected is None]
        with_document = method != "No document"
        lines.append(
            f"| {method} | {share([o.right for o in documented])} "
            f"| {share([o.right for o in silent]) if with_document else 'n/a'} "
            f"| {share([o.too_low for o in items])} "
            f"| {share([o.case.section in o.sections for o in documented]) if with_document else 'n/a'} "
            f"| {sum(o.status == DocumentCheckStatus.FAILED.value for o in items)} "
            f"| {mean(o.calls for o in items):.1f} |"
        )
    lines += _discovery_lines(discoveries)
    lines += ["", "## By threat", "", "| System | Threat | Expected |"]
    methods = list(by_method)
    lines[-1] += "".join(f" {m} |" for m in methods)
    lines.append("|" + "---|" * (3 + len(methods)))
    for target in TARGETS:
        for case in target.cases:
            expected = (
                " or ".join(s.value for s in SEVERITY_ORDER if s in case.expected)
                if case.expected
                else "not documented"
            )
            row = f"| `{target.document}` | {case.name} | {expected} |"
            for method in methods:
                found = sorted(
                    (o for o in by_method[method] if o.case is case), key=lambda o: o.repeat
                )
                row += f" {', '.join(o.severity.value for o in found)} |"
            lines.append(row)
    return "\n".join(lines) + "\n"


def _discovery_lines(discoveries: Sequence[Discovery]) -> list[str]:
    if not discoveries:
        return []
    lines = [
        "",
        "## Threats found from the document alone",
        "",
        "| System | Expected | Found, one list per run | Expected and found | Unexpected |",
        "|---|---|---|---|---|",
    ]
    for target in TARGETS:
        runs = [d.found for d in discoveries if d.target is target]
        hits = sum(len(target.weaknesses & found) for found in runs)
        extra = sum(len(found - target.weaknesses - target.debatable) for found in runs)
        lists = "; ".join(", ".join(sorted(found)) or "none" for found in runs)
        lines.append(
            f"| `{target.document}` | {', '.join(sorted(target.weaknesses))} | {lists} "
            f"| {hits}/{len(runs) * len(target.weaknesses)} | {extra} |"
        )
    return lines


def main() -> None:
    """Command line entry point."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--concurrency", type=int, default=4)
    parser.add_argument("--out", type=Path, default=Path("eval-reader.md"))
    args = parser.parse_args()
    outcomes, discoveries = asyncio.run(evaluate(args.repeats, args.concurrency))
    args.out.write_text(report(outcomes, args.repeats, discoveries), encoding="utf-8")


if __name__ == "__main__":
    main()
