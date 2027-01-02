"""The Reader runs once, between the last critic verdict and the writer."""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any, cast
from unittest.mock import AsyncMock, MagicMock

import pytest

from mirador.exceptions import AgentError
from mirador.graph import graph as graph_module
from mirador.graph.graph import build_graph
from mirador.graph.streaming import stream_pipeline_events
from mirador.schemas.models import (
    AgentEvent,
    AgentState,
    DocumentPassage,
    FactKind,
    Recommendation,
    Severity,
    SystemDocument,
    SystemFact,
)

DOCUMENT = SystemDocument(id="d", filename="design.pdf", passage_count=1)


@pytest.fixture()
def pipeline(
    monkeypatch: pytest.MonkeyPatch, sample_threat_report: Callable[..., Any]
) -> dict[str, Any]:
    """Real graph, Reader and Writer; the other agents return ready-made results."""
    report = sample_threat_report()
    surface = report.threat_surfaces[0].model_copy(update={"severity": Severity.HIGH})

    def step(**changes: Any) -> Any:
        async def run(self: Any, state: AgentState) -> AgentState:
            return cast(AgentState, {**state, **changes})

        return run

    fact = SystemFact(kind=FactKind.GAP, quote="Nobody reads the logs.")
    monkeypatch.setattr(graph_module.MapperAgent, "run", step(system_facts=[fact]))
    monkeypatch.setattr(graph_module.PlannerAgent, "run", step())
    monkeypatch.setattr(graph_module.ResearcherAgent, "run", step())
    monkeypatch.setattr(graph_module.ModelerAgent, "run", step(threat_surfaces=[surface]))
    critic = report.critic_report.model_copy(
        update={"recommendation": Recommendation.APPROVE, "re_research_tasks": []}
    )
    monkeypatch.setattr(
        graph_module.CriticAgent, "run", step(critic_report=critic, iteration_count=1)
    )
    passage = DocumentPassage(id=1, page=2, content="Only signed-in staff reach the service.")
    monkeypatch.setattr(graph_module.DocumentStore, "search", AsyncMock(return_value=[passage]))
    monkeypatch.setattr(graph_module, "get_openai_embed_fn", lambda: AsyncMock(return_value=[0.0]))
    answers = [
        {
            "action": "conclude",
            "severity": "medium",
            "reasoning": "Staff only.",
            "facts": [{"passage": "P1", "quote": passage.content, "effect": "lowers"}],
        },
    ]
    llm = MagicMock()
    llm.ainvoke = AsyncMock(side_effect=[MagicMock(content=json.dumps(a)) for a in answers])
    monkeypatch.setattr(graph_module.ReaderAgent, "_get_llm", staticmethod(lambda: llm))
    return {"pool": MagicMock(), "surface": surface}


async def _events(pool: Any, document: SystemDocument | None) -> list[AgentEvent]:
    stream = stream_pipeline_events("A target system", pg_pool=pool, document=document)
    return [event async for event in stream]


async def test_reader_runs_before_the_writer(pipeline: dict[str, Any]) -> None:
    from mirador.memory.report_cache import get_full_report_cache

    events = await _events(pipeline["pool"], DOCUMENT)

    assert [e.agent for e in events] == [
        "pipeline",
        "planner",
        "researcher",
        "analyst",
        "critic",
        "reader",
        "writer",
        "pipeline",
    ]
    assert events[5].payload["severity_changes_count"] == 1
    assert events[5].payload["document_searches_count"] == 1
    report = get_full_report_cache().get(events[6].payload["report_id"])
    assert report is not None
    assert report.document == DOCUMENT
    assert report.threat_surfaces[0].severity is Severity.MEDIUM


async def test_a_document_without_a_weakness_gives_an_empty_report(
    pipeline: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    from mirador.export.word import report_to_word
    from mirador.memory.report_cache import get_full_report_cache

    async def no_threat(self: Any, state: AgentState) -> AgentState:
        return cast(AgentState, {**state, "threat_surfaces": []})

    monkeypatch.setattr(graph_module.ModelerAgent, "run", no_threat)
    events = await _events(pipeline["pool"], DOCUMENT)

    report = get_full_report_cache().get(events[-2].payload["report_id"])
    assert report is not None
    assert report.threat_surfaces == []
    assert report_to_word(report)


async def test_without_a_document_there_is_no_reader(pipeline: dict[str, Any]) -> None:
    events = await _events(pipeline["pool"], None)
    assert "reader" not in [e.agent for e in events]


def test_a_document_requires_the_database() -> None:
    with pytest.raises(AgentError):
        build_graph(read_document=True)
