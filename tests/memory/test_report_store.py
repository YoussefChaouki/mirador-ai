"""Tests for ReportStore using a mocked asyncpg pool."""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest

from mirador.exceptions import MemoryLayerError
from mirador.memory.report_store import ReportStore


@pytest.fixture()
def conn() -> AsyncMock:
    return AsyncMock()


@pytest.fixture()
def store(conn: AsyncMock) -> ReportStore:
    pool = MagicMock()
    pool.acquire.return_value.__aenter__ = AsyncMock(return_value=conn)
    pool.acquire.return_value.__aexit__ = AsyncMock(return_value=None)
    return ReportStore(pool)


async def test_a_stored_report_can_be_read_back(
    store: ReportStore, conn: AsyncMock, sample_threat_report: Callable[..., Any]
) -> None:
    report = sample_threat_report()
    await store.store(report)
    conn.fetchval.return_value = conn.execute.call_args.args[3]

    assert await store.get(report.id) == report


async def test_nul_characters_are_removed(
    store: ReportStore, conn: AsyncMock, sample_threat_report: Callable[..., Any]
) -> None:
    report = sample_threat_report()
    report.threat_surfaces[0].name = "Prompt\x00 injection"
    await store.store(report)

    saved = json.loads(conn.execute.call_args.args[3])
    assert saved["threat_surfaces"][0]["name"] == "Prompt injection"


async def test_store_failure_raises(
    store: ReportStore, conn: AsyncMock, sample_threat_report: Callable[..., Any]
) -> None:
    conn.execute.side_effect = RuntimeError("down")
    with pytest.raises(MemoryLayerError):
        await store.store(sample_threat_report())


async def test_missing_or_unreadable_report_is_none(store: ReportStore, conn: AsyncMock) -> None:
    conn.fetchval.return_value = None
    assert await store.get("x") is None
    conn.fetchval.return_value = '{"old": "format"}'
    assert await store.get("x") is None
