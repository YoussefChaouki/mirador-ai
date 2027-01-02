"""Tests for the Modeler: a threat exists only when a fact shows a weakness."""

from __future__ import annotations

import json
from typing import Any, cast
from unittest.mock import AsyncMock, MagicMock

import pytest

from mirador.agents.critic import CriticAgent
from mirador.agents.modeler import ModelerAgent
from mirador.exceptions import AgentError
from mirador.schemas.models import (
    AgentState,
    FactKind,
    FindingResult,
    FocusArea,
    Priority,
    ResearchTask,
    SourceType,
    SystemFact,
    ThreatSurface,
)

OPEN_LOG = SystemFact(kind=FactKind.GAP, quote="Everyone can read the logs.", page=1)
RAW_HTML = SystemFact(kind=FactKind.GAP, quote="Answers are inserted as HTML.", page=2)
SIGN_IN = SystemFact(kind=FactKind.CONTROL, quote="Users sign in with a second factor.")
TASK = ResearchTask(
    description="Look for leaks", focus_area=FocusArea.DATA_LEAKAGE, priority=Priority.HIGH
)
PAPER = FindingResult(
    task_id=TASK.id,
    source_type=SourceType.ARXIV,
    title="Leaks in logs",
    summary="A study of secrets found in application logs.",
    relevance_score=0.8,
)
STATE = cast(
    AgentState,
    {
        "target_description": "A support chatbot.",
        "session_id": "s",
        "iteration_count": 1,
        "plan": [TASK],
        "findings": [PAPER],
        "system_facts": [OPEN_LOG, RAW_HTML, SIGN_IN],
    },
)

KEEP: dict[str, Any] = {"verdicts": []}


def _threat(name: str, facts: list[str], **extra: Any) -> dict[str, Any]:
    return {
        "name": name,
        "description": "A weakness of the system, followed by the damage it allows.",
        "owasp_category": "LLM02",
        "severity": "High",
        "weakness_facts": facts,
        "attack_vectors": ["Read the logs"],
        "mitigations": ["Restrict access"],
        **extra,
    }


async def _run(*answers: Any) -> tuple[list[ThreatSurface], list[str]]:
    replies = [MagicMock(content=a if isinstance(a, str) else json.dumps(a)) for a in answers]
    llm = MagicMock(ainvoke=AsyncMock(side_effect=replies))
    out = await ModelerAgent(llm).run(STATE)
    return out["threat_surfaces"], [c.args[0] for c in llm.ainvoke.await_args_list]


async def test_a_threat_carries_its_facts_and_sources() -> None:
    first = _threat("Logs", ["F1"], control_facts=["F3"], sources=["S1", "S9"])
    threats, prompts = await _run(
        {"threats": [first]}, {"threats": [_threat("HTML", ["F2"])]}, KEEP
    )

    logs, html = threats
    assert logs.evidence == [PAPER]
    assert not logs.found_in_document
    assert logs.document_check is not None
    assert [(q.quote, q.effect) for q in logs.document_check.quotes] == [
        (OPEN_LOG.quote, "raises"),
        (SIGN_IN.quote, "lowers"),
    ]
    assert html.found_in_document
    assert "No threat uses these facts yet: F2." in prompts[1]


async def test_a_threat_without_a_weakness_is_dropped() -> None:
    answer = {"threats": [_threat("Silence", []), _threat("?", ["F8"])]}
    threats, _ = await _run(answer, {"threats": []})
    assert threats == []


async def test_a_protection_cited_as_a_weakness_raises_nothing() -> None:
    answer = {"threats": [_threat("Typed as a control", ["F3"])]}
    threats, _ = await _run(answer, {"threats": []}, KEEP)
    assert threats[0].document_check is not None
    assert threats[0].document_check.quotes[0].effect == "neutral"


async def test_the_review_drops_and_merges() -> None:
    written = {
        "threats": [_threat("Logs", ["F1"]), _threat("Again", ["F2"]), _threat("Guess", ["F3"])]
    }
    review = {
        "verdicts": [
            {"threat": "T1", "weakness": "F1", "verdict": "keep"},
            {"threat": "T2", "weakness": "F2", "verdict": "duplicate", "same_as": "T1"},
            {"threat": "T3", "weakness": None, "verdict": "keep"},
        ]
    }
    (threat,), prompts = await _run(written, review)
    assert threat.name == "Logs"
    assert threat.document_check is not None
    assert [q.quote for q in threat.document_check.quotes] == [OPEN_LOG.quote, RAW_HTML.quote]
    assert f"Written from: {SIGN_IN.quote}" in prompts[1]


async def test_two_threats_that_repeat_each_other_do_not_both_go() -> None:
    written = {"threats": [_threat("A", ["F1"]), _threat("B", ["F2"])]}
    review = {
        "verdicts": [
            {"threat": "T1", "weakness": "F1", "verdict": "duplicate", "same_as": "T2"},
            {"threat": "T2", "weakness": "F2", "verdict": "duplicate", "same_as": "T1"},
        ]
    }
    assert len((await _run(written, review))[0]) == 1
    assert len((await _run(written, "unreadable"))[0]) == 2


async def test_an_unreadable_answer_is_asked_again_once() -> None:
    both = {"threats": [_threat("Both", ["F1", "F2"])]}
    assert len((await _run("sorry", both, KEEP))[0]) == 1
    with pytest.raises(AgentError):
        await _run("sorry", "sorry")


async def test_the_critic_lists_the_gaps_no_threat_uses() -> None:
    threats, _ = await _run({"threats": [_threat("Logs", ["F1"])]}, {"threats": []}, KEEP)
    state = cast(AgentState, {**STATE, "threat_surfaces": threats, "critic_report": None})

    report = (await CriticAgent(MagicMock()).run(state))["critic_report"]

    assert report is not None
    assert report.overall_score == 0.5
    assert report.gaps == [f"The document says, and no threat uses: {RAW_HTML.quote}"]
