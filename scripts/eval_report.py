"""Run the whole pipeline on several documents and score the reports.

Two steps, so that reports can be scored again, and by another model::

    python -m scripts.eval_report run --out runs/new --repeats 2
    python -m scripts.eval_report judge --out runs/new

``run`` writes one JSON report per document and repeat, and skips those already
there. ``judge`` asks a model two questions, then adds the numbers up in code:

* recall: which of the real weaknesses does the report describe?
* false statements: which threats say something about the system that its
  document contradicts, or present as a fact something that it does not say?

Add ``--held-out`` for the systems kept away from the tuning.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import time
from pathlib import Path
from statistics import mean
from typing import Any

import asyncpg

from mirador.agents.analyst import extract_json_object
from mirador.agents.base import AgentBase
from mirador.azure_identity import postgres_connect_args
from mirador.documents.parser import read_document
from mirador.documents.store import DocumentStore
from mirador.graph.graph import run_pipeline
from mirador.memory.embeddings import embed_many
from mirador.memory.postgres import to_asyncpg_dsn
from mirador.settings import get_settings
from tests.eval.report_cases import HELD_OUT, TUNING, ReportCase

DOCUMENTS = Path(__file__).parents[1] / "tests" / "eval" / "documents"


async def run(cases: tuple[ReportCase, ...], out: Path, repeats: int) -> None:
    """Write the missing reports, one analysis at a time."""
    dsn = to_asyncpg_dsn(get_settings().postgres_dsn)
    async with asyncpg.create_pool(dsn, **postgres_connect_args()) as pool:
        store = DocumentStore(pool=pool)
        for repeat in range(1, repeats + 1):
            for case in cases:
                path = out / f"{Path(case.document).stem}-{repeat}.json"
                if path.exists():
                    continue
                content = (DOCUMENTS / case.document).read_bytes()
                pages, passages = await read_document(case.document, content)
                vectors = await embed_many([f"{p.section or ''}\n{p.content}" for p in passages])
                document = await store.add(case.document, pages, passages, vectors)
                start = time.monotonic()
                report = await run_pipeline(
                    case.description, pg_pool=pool, use_episodic=False, document=document
                )
                path.write_text(report.model_dump_json(indent=1), encoding="utf-8")
                print(
                    f"{path.name}: {len(report.threat_surfaces)} threats, "
                    f"{report.metadata['total_tokens']} tokens, {time.monotonic() - start:.0f} s",
                    flush=True,
                )


async def judge(cases: tuple[ReportCase, ...], out: Path) -> None:
    """Score every report of a folder and write ``scores.json`` next to them."""
    llm = AgentBase._get_llm()
    scores: list[dict[str, Any]] = []
    for case in cases:
        for path in _reports(out, case):
            report = json.loads(path.read_text(encoding="utf-8"))
            scores.append({"report": path.stem, **await _score(llm, case, report)})
            print(json.dumps({k: v for k, v in scores[-1].items() if k != "details"}), flush=True)
    (out / "scores.json").write_text(json.dumps(scores, indent=1, ensure_ascii=False))
    print(summary(scores))


def _reports(out: Path, case: ReportCase) -> list[Path]:
    return sorted(out.glob(f"{Path(case.document).stem}-*.json"))


async def _score(llm: Any, case: ReportCase, report: dict[str, Any]) -> dict[str, Any]:  # noqa: ANN401
    threats = report["threat_surfaces"]
    told = "\n\n".join(f"[{n}] {_story(t)}" for n, t in enumerate(threats, start=1))
    weaknesses = "\n".join(f"{n}. {w}" for n, w in enumerate(case.weaknesses, start=1))
    found = await _ask(
        llm,
        "Match a threat report with the known weaknesses of a system.\n\n"
        f"Known weaknesses:\n{weaknesses}\n\nReport:\n{told}\n\n"
        "A weakness is found when a threat describes the same flaw of the same component. A "
        "threat of the same family about something else does not count. Return ONLY "
        '{"found": {"1": [threat numbers], "2": []}} with every weakness.',
    )
    document = (DOCUMENTS / case.document).read_text(encoding="utf-8")
    controls = "\n".join(f"- {c}" for c in case.controls)

    async def check(threat: dict[str, Any]) -> dict[str, Any]:
        return await _ask(
            llm,
            "Check one threat of a report against the document that describes the system.\n\n"
            f"Short description given by the user:\n{case.description}\n\n"
            f"Document:\n{document}\n\nControls in place, for reference:\n{controls}\n\n"
            f"Threat:\n{_story(threat)}\n\n"
            "Look only at what the threat presents as a fact about this system: its "
            "components, products, data, who can reach them, its controls or their absence. "
            "What an attacker could try is not such a fact.\n"
            '- "contradicted": the statements that the document contradicts.\n'
            '- "invented": the statements that neither text supports, such as a named product '
            "or a missing control that the document does not mention.\n"
            'Return ONLY {"contradicted": ["..."], "invented": ["..."]}, with empty lists when '
            "there is none.",
        )

    checks = await asyncio.gather(*(check(t) for t in threats))
    matches = found["found"]
    return {
        "threats": len(threats),
        "recall": mean(bool(matches.get(str(n + 1))) for n in range(len(case.weaknesses))),
        "contradicted": mean(bool(c["contradicted"]) for c in checks),
        "invented": mean(bool(c["invented"]) for c in checks),
        "failed_checks": sum(
            (t.get("document_check") or {}).get("status") == "failed" for t in threats
        ),
        "cves": sum(e["source_type"] == "nvd" for t in threats for e in t["evidence"]),
        "tokens": report["metadata"]["total_tokens"],
        "details": {
            "found": matches,
            "checks": {t["name"]: c for t, c in zip(threats, checks, strict=True)},
        },
    }


def _story(threat: dict[str, Any]) -> str:
    """Return what the report says about a threat, without its sources."""
    check = threat.get("document_check") or {}
    paths = "\n".join(f"- {v}" for v in threat["attack_vectors"])
    return (
        f"{threat['name']} ({threat['severity']})\n{threat['description']}\n"
        f"Attack paths:\n{paths}\nReasoning: {check.get('reasoning') or 'none'}"
    )


async def _ask(llm: Any, prompt: str) -> dict[str, Any]:  # noqa: ANN401
    response = await llm.ainvoke(prompt)
    return extract_json_object(str(response.content))


def summary(scores: list[dict[str, Any]]) -> str:
    """Return a Markdown table, one line per report and the mean."""
    keys = ("threats", "recall", "contradicted", "invented", "failed_checks", "cves", "tokens")
    lines = [f"| Report | {' | '.join(keys)} |", "|" + "---|" * (len(keys) + 1)]
    lines += [f"| {s['report']} | {' | '.join(f'{s[k]:.3g}' for k in keys)} |" for s in scores]
    means = " | ".join(f"{mean(s[k] for s in scores):.3g}" for k in keys)
    return "\n".join([*lines, f"| **Mean** | {means} |"])


def main() -> None:
    """Parse the command line."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("run", "judge"))
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--repeats", type=int, default=2)
    parser.add_argument("--held-out", action="store_true")
    args = parser.parse_args()
    cases = HELD_OUT if args.held_out else TUNING
    args.out.mkdir(parents=True, exist_ok=True)
    asyncio.run(
        run(cases, args.out, args.repeats) if args.step == "run" else judge(cases, args.out)
    )


if __name__ == "__main__":
    main()
