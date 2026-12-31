"""Durable storage of full reports, for the report page and its exports.

Separate from episodic memory on purpose: agents only ever read summaries.
"""

from __future__ import annotations

from typing import Any

import structlog

from mirador.exceptions import MemoryLayerError
from mirador.schemas.models import ThreatReport

logger = structlog.get_logger(__name__)


class ReportStore:
    """Reads and writes complete :class:`ThreatReport` objects."""

    def __init__(self, pool: Any) -> None:
        self._pool = pool

    async def store(self, report: ThreatReport) -> None:
        """Persist a report.

        Raises:
            MemoryLayerError: When the write fails.
        """
        try:
            async with self._pool.acquire() as conn:
                await conn.execute(
                    """
                    INSERT INTO threat_reports (id, created_at, report)
                    VALUES ($1, $2, $3::jsonb)
                    ON CONFLICT (id) DO UPDATE SET report = EXCLUDED.report
                    """,
                    report.id,
                    report.created_at,
                    # PostgreSQL's JSONB refuses the NUL character.
                    report.model_dump_json().replace("\\u0000", ""),
                )
        except Exception as exc:  # asyncpg.PostgresError — untyped package
            raise MemoryLayerError(f"Failed to store ThreatReport {report.id}: {exc}") from exc

    async def get(self, report_id: str) -> ThreatReport | None:
        """Return a report, or ``None`` when it is missing or unreadable."""
        try:
            async with self._pool.acquire() as conn:
                raw = await conn.fetchval(
                    "SELECT report FROM threat_reports WHERE id = $1", report_id
                )
            return ThreatReport.model_validate_json(raw) if raw is not None else None
        except Exception as exc:  # asyncpg.PostgresError — untyped package
            logger.warning("report_get_failed", error=str(exc))
            return None
