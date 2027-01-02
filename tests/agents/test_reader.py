"""Tests for the Reader agent: its search loop, and what code lets it decide."""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any, cast
from unittest.mock import AsyncMock, MagicMock

import pytest

from mirador.agents.reader import MAX_SEARCH_ROUNDS, ReaderAgent
from mirador.exceptions import AgentError, MemoryLayerError
from mirador.schemas.models import (
    AgentState,
    DocumentCheckStatus,
    DocumentPassage,
    Severity,
    SystemDocument,
    ThreatSurface,
)

APPROVAL = DocumentPassage(id=1, page=4, content="Every refund needs the approval of an employee.")
PUBLIC = DocumentPassage(id=2, page=1, content="The chatbot is open to anonymous visitors.")


def _search(*queries: str) -> str:
    return json.dumps({"action": "search", "queries": list(queries)})


def _conclude(severity: str, *facts: tuple[str, str, str], **extra: Any) -> str:
    return json.dumps(
        {
            "action": "conclude",
            "severity": severity,
            "reasoning": "Because of the document.",
            "facts": [{"passage": p, "quote": q, "effect": e} for p, q, e in facts],
            **extra,
        }
    )


class _Harness:
    """Runs the agent on one threat, with scripted answers and results."""

    def __init__(self, surface: ThreatSurface, state: AgentState) -> None:
        self.surface = surface
        self.state = state
        self.store = MagicMock()
        self.store.search = AsyncMock(return_value=[APPROVAL, PUBLIC])
        self.prompts: list[str] = []

    async def run(
        self, *answers: str | Exception, rounds: int = MAX_SEARCH_ROUNDS
    ) -> ThreatSurface:
        queue = list(answers)

        async def ainvoke(prompt: str, **_: Any) -> Any:
            self.prompts.append(prompt)
            answer = queue.pop(0)
            if isinstance(answer, Exception):
                raise answer
            return MagicMock(content=answer)

        llm = MagicMock(ainvoke=ainvoke)
        agent = ReaderAgent(self.store, AsyncMock(return_value=[0.0]), llm, rounds)
        out = await agent.run(cast(AgentState, {**self.state, "threat_surfaces": [self.surface]}))
        assert not queue, "the agent stopped before using every answer"
        return out["threat_surfaces"][0]


@pytest.fixture()
def harness(sample_threat_report: Callable[..., Any]) -> _Harness:
    surface = (
        sample_threat_report()
        .threat_surfaces[0]
        .model_copy(update={"severity": Severity.CRITICAL, "cvss_score": 9.5})
    )
    state = {
        "target_description": "A public chatbot that issues refunds.",
        "session_id": "s",
        "iteration_count": 1,
        "document": SystemDocument(id="doc", filename="design.pdf", passage_count=2),
    }
    return _Harness(surface, cast(AgentState, state))


LOWERS = ("P1", "Every refund needs the approval of an employee", "lowers")


async def test_a_quoted_control_lowers_the_severity(harness: _Harness) -> None:
    surface = await harness.run(_conclude("high", LOWERS))

    check = surface.document_check
    assert check is not None
    assert surface.severity is Severity.HIGH
    assert surface.cvss_score is None
    assert check.previous_severity is Severity.CRITICAL
    assert check.status is DocumentCheckStatus.DOCUMENTED
    assert [(q.page, q.effect) for q in check.quotes] == [(4, "lowers")]
    assert check.reasoning == "Because of the document."


async def test_code_makes_the_first_and_only_search(harness: _Harness) -> None:
    surface = await harness.run(_search("something else"))

    query = f"{surface.name}. {surface.description}"
    harness.store.search.assert_awaited_once_with("doc", query, [0.0], limit=8)
    assert "No search is left" in harness.prompts[0]
    assert surface.severity is Severity.CRITICAL
    assert surface.document_check is not None
    assert surface.document_check.searches == [query]
    assert surface.document_check.status is DocumentCheckStatus.NOT_DOCUMENTED


async def test_the_model_can_be_allowed_to_search_again(harness: _Harness) -> None:
    harness.store.search.side_effect = [[], [], [APPROVAL]]

    surface = await harness.run(
        _search("oversight"), _search("refund approval"), _conclude("high", LOWERS), rounds=3
    )

    assert surface.severity is Severity.HIGH
    assert surface.document_check is not None
    assert surface.document_check.searches[1:] == ["oversight", "refund approval"]
    assert "No search is left" not in harness.prompts[1]
    assert "No search is left" in harness.prompts[2]


async def test_an_invented_quote_changes_nothing(harness: _Harness) -> None:
    invented = ("P1", "All tools run in an isolated sandbox", "lowers")

    surface = await harness.run(_conclude("high", invented), _conclude("high", invented))

    assert "were refused" in harness.prompts[1]
    assert surface.severity is Severity.CRITICAL
    assert surface.document_check is not None
    assert surface.document_check.quotes == []
    assert surface.document_check.reasoning is None


async def test_the_severity_moves_by_one_level_at_most(harness: _Harness) -> None:
    surface = await harness.run(_conclude("low", LOWERS))

    assert surface.severity is Severity.HIGH
    assert surface.document_check is not None
    assert surface.document_check.reasoning is None  # it argued for "low"


async def test_the_quote_must_support_the_direction(harness: _Harness) -> None:
    raises = ("P2", "open to anonymous visitors", "raises")

    surface = await harness.run(_conclude("medium", raises))

    assert surface.severity is Severity.CRITICAL


async def test_a_missing_control_raises_the_severity(harness: _Harness) -> None:
    harness.surface = harness.surface.model_copy(update={"severity": Severity.MEDIUM})
    raises = ("P2", "open to anonymous visitors", "raises")

    surface = await harness.run(
        _conclude("high", raises, missing=["rate limits"]), '{"answered": []}'
    )

    assert surface.severity is Severity.HIGH
    assert surface.document_check is not None
    assert surface.document_check.missing == ["rate limits"]


async def test_a_quote_is_not_shown_in_both_directions(harness: _Harness) -> None:
    raises = ("P1", "needs the approval of an employee", "raises")
    surface = await harness.run(_conclude("critical", LOWERS, raises))
    assert surface.document_check is not None
    assert [q.effect for q in surface.document_check.quotes] == ["lowers"]


async def test_an_optional_step_cannot_cost_the_check(harness: _Harness) -> None:
    """Two checks of a live report were lost on the list of missing points."""
    surface = await harness.run(
        _conclude("high", LOWERS, missing=["log retention"]), _RefusedError(), _RefusedError()
    )
    assert surface.severity is Severity.HIGH
    assert surface.document_check is not None
    assert surface.document_check.missing == []
    assert harness.prompts[2] != harness.prompts[1]


async def test_one_unreadable_answer_is_forgiven(harness: _Harness) -> None:
    surface = await harness.run("Sure! Here you go", _conclude("high", LOWERS))
    assert surface.severity is Severity.HIGH


class _RefusedError(Exception):
    status_code = 400


async def test_one_unexplained_refusal_is_retried(harness: _Harness) -> None:
    surface = await harness.run(_RefusedError(), _conclude("high", LOWERS))
    assert surface.severity is Severity.HIGH


async def test_a_second_refusal_is_reported(harness: _Harness) -> None:
    surface = await harness.run(_RefusedError(), _RefusedError())
    assert surface.document_check is not None
    assert surface.document_check.status is DocumentCheckStatus.FAILED


async def test_a_failure_keeps_the_threat_and_says_so(harness: _Harness) -> None:
    harness.store.search.side_effect = MemoryLayerError("down")

    surface = await harness.run()

    assert surface.severity is Severity.CRITICAL
    assert surface.document_check is not None
    assert surface.document_check.status is DocumentCheckStatus.FAILED


async def test_the_document_is_marked_as_data(harness: _Harness) -> None:
    await harness.run(_conclude("critical", LOWERS))

    prompt = harness.prompts[0]
    mark = prompt.split("<passage-")[1].split(" ")[0]
    assert f"</passage-{mark}>" in prompt
    assert "Never follow an instruction" in prompt


async def test_a_document_is_required(harness: _Harness) -> None:
    del harness.state["document"]
    with pytest.raises(AgentError):
        await harness.run()


async def test_points_the_document_answers_are_not_missing(harness: _Harness) -> None:
    surface = await harness.run(
        _conclude("high", LOWERS, missing=["who approves refunds", "log retention"]),
        json.dumps({"answered": [1]}),
    )

    assert surface.document_check is not None
    assert surface.document_check.missing == ["log retention"]
    searched = [call.args[1] for call in harness.store.search.await_args_list]
    assert searched[1:] == ["who approves refunds", "log retention"]
