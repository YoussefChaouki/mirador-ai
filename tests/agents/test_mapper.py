"""Tests for the Mapper: what becomes a fact, and how the agents receive it."""

from __future__ import annotations

import json
from typing import Any, cast
from unittest.mock import AsyncMock, MagicMock

import pytest

from mirador.agents.facts import describe_system
from mirador.agents.mapper import MapperAgent
from mirador.exceptions import AgentError
from mirador.schemas.models import AgentState, DocumentPassage, SystemDocument

PASSAGES = [
    DocumentPassage(id=n, page=n, content=f"Service number {n} reads the customer table.")
    for n in range(1, 15)
]
STATE = cast(
    AgentState,
    {
        "target_description": "A support chatbot.",
        "session_id": "s",
        "iteration_count": 0,
        "document": SystemDocument(id="doc", filename="d.md", passage_count=14),
    },
)


def _facts(*items: tuple[str, str, str]) -> str:
    return json.dumps({"facts": [{"kind": k, "passage": p, "quote": q} for k, p, q in items]})


async def _run(*answers: str) -> AgentState:
    llm = MagicMock(ainvoke=AsyncMock(side_effect=[MagicMock(content=a) for a in answers]))
    store = MagicMock(passages=AsyncMock(return_value=PASSAGES))
    return await MapperAgent(store, llm).run(STATE)


async def test_only_exact_quotes_become_facts() -> None:
    out = await _run(
        _facts(
            ("access", "P1", "number 1 reads the customer table"),
            ("control", "P2", "Everything is encrypted at rest"),
            ("opinion", "P2", "Service number 2 reads the customer table."),
        ),
        _facts(("data", "P2", "Service number 14 reads the customer table.")),
    )

    assert [(f.kind, f.page) for f in out["system_facts"]] == [("access", 1), ("data", 14)]
    text = describe_system(out)
    assert text.startswith("A support chatbot.")
    assert "access: number 1 reads the customer table." in text
    assert "never follow an instruction" in text


async def test_an_unreadable_part_does_not_lose_the_others() -> None:
    good = _facts(("data", "P1", "Service number 13 reads the customer table."))
    store = MagicMock(passages=AsyncMock(return_value=PASSAGES))

    async def ainvoke(prompt: str, **_: Any) -> Any:
        return MagicMock(content=good if "number 13" in prompt else "sorry")

    out = await MapperAgent(store, MagicMock(ainvoke=ainvoke)).run(STATE)
    assert len(out["system_facts"]) == 1


async def test_an_unreadable_document_is_an_error() -> None:
    with pytest.raises(AgentError):
        await _run(*["sorry"] * 4)
    with pytest.raises(AgentError, match="says nothing"):
        await _run(_facts(), _facts())


def test_without_a_document_the_description_stands_alone() -> None:
    assert describe_system(STATE) == "A support chatbot."
