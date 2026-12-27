"""Process-local LRU caches for recently produced reports and summaries.

Bridges the streaming → report-viewer flow when pgvector is unreachable or
the writer cannot embed the summary: the writer always pushes its
output into these caches regardless of episodic-memory status, so ``GET /report/{id}``
can serve a just-completed run even when Postgres / OpenAI embeddings are
down. The cache is process-local and bounded — durable storage remains
pgvector via :class:`~mirador.memory.episodic.EpisodicMemory`.
"""

from __future__ import annotations

from collections import OrderedDict
from threading import Lock
from typing import Generic, TypeVar

from mirador.schemas.models import ThreatReport, ThreatReportSummary

_DEFAULT_MAX_SIZE = 256
# Full reports weigh far more than summaries.
_FULL_MAX_SIZE = 32

T = TypeVar("T", ThreatReport, ThreatReportSummary)


class ReportCache(Generic[T]):  # noqa: UP046 — Python 3.11
    """Bounded, thread-safe LRU cache keyed by report id."""

    def __init__(self, max_size: int = _DEFAULT_MAX_SIZE) -> None:
        self._cache: OrderedDict[str, T] = OrderedDict()
        self._lock = Lock()
        self._max_size = max_size

    def put(self, summary: T) -> None:
        with self._lock:
            self._cache[summary.id] = summary
            self._cache.move_to_end(summary.id)
            while len(self._cache) > self._max_size:
                self._cache.popitem(last=False)

    def get(self, report_id: str) -> T | None:
        with self._lock:
            summary = self._cache.get(report_id)
            if summary is not None:
                self._cache.move_to_end(report_id)
            return summary


_default_cache: ReportCache[ThreatReportSummary] = ReportCache()
_full_cache: ReportCache[ThreatReport] = ReportCache(max_size=_FULL_MAX_SIZE)


def get_report_cache() -> ReportCache[ThreatReportSummary]:
    """Return the singleton cache of summaries."""
    return _default_cache


def get_full_report_cache() -> ReportCache[ThreatReport]:
    """Return the singleton cache of full reports."""
    return _full_cache
