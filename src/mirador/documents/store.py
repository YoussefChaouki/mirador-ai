"""Storage and search of system documents in Postgres."""

from __future__ import annotations

import re
from typing import Any
from uuid import uuid4

import structlog

from mirador.exceptions import MemoryLayerError
from mirador.schemas.models import DocumentPassage, SystemDocument

logger = structlog.get_logger(__name__)

RETENTION_HOURS = 24

# Reciprocal rank fusion: a passage scores by its rank in each of two lists, one
# by meaning and one by words. Words catch names such as "Okta" or "VPN".
_SEARCH = """
WITH by_meaning AS (
    SELECT id, ROW_NUMBER() OVER (ORDER BY embedding <=> $2::vector) AS rank
    FROM system_document_passages
    WHERE document_id = $1 AND NOT withheld
    ORDER BY rank LIMIT 20
), by_words AS (
    SELECT id, ROW_NUMBER() OVER (ORDER BY ts_rank_cd(search, query) DESC) AS rank
    FROM system_document_passages, to_tsquery('simple', $3) AS query
    WHERE document_id = $1 AND NOT withheld AND search @@ query
    ORDER BY rank LIMIT 20
)
SELECT p.id, p.page, p.section, p.content, p.withheld
FROM system_document_passages p
LEFT JOIN by_meaning m ON m.id = p.id
LEFT JOIN by_words w ON w.id = p.id
WHERE m.id IS NOT NULL OR w.id IS NOT NULL
ORDER BY COALESCE(1.0 / (60 + m.rank), 0) + COALESCE(1.0 / (60 + w.rank), 0) DESC, p.id
LIMIT $4
"""


class DocumentStore:
    """Keeps the passages of each uploaded document for a day."""

    def __init__(self, pool: Any) -> None:
        self._pool = pool

    async def add(
        self,
        filename: str,
        page_count: int | None,
        passages: list[DocumentPassage],
        embeddings: list[list[float]],
    ) -> SystemDocument:
        """Save a document and delete the expired ones.

        Raises:
            MemoryLayerError: When the database refuses the write.
        """
        document_id = str(uuid4())
        rows = [
            (document_id, p.page, p.section, p.content, p.withheld, str(vector))
            for p, vector in zip(passages, embeddings, strict=True)
        ]
        try:
            async with self._pool.acquire() as conn, conn.transaction():
                await conn.execute(
                    "DELETE FROM system_documents"
                    " WHERE created_at < NOW() - make_interval(hours => $1)",
                    RETENTION_HOURS,
                )
                await conn.execute(
                    "INSERT INTO system_documents (id, filename, page_count) VALUES ($1, $2, $3)",
                    document_id,
                    filename,
                    page_count,
                )
                await conn.executemany(
                    "INSERT INTO system_document_passages"
                    " (document_id, page, section, content, withheld, embedding)"
                    " VALUES ($1, $2, $3, $4, $5, $6::vector)",
                    rows,
                )
        except Exception as exc:  # asyncpg.PostgresError — untyped package
            raise MemoryLayerError(f"could not store the document: {exc}") from exc
        return SystemDocument(
            id=document_id,
            filename=filename,
            page_count=page_count,
            passage_count=len(passages),
            withheld=[p for p in passages if p.withheld],
        )

    async def get(self, document_id: str) -> SystemDocument | None:
        """Return a document, or ``None`` once it has expired."""
        try:
            async with self._pool.acquire() as conn:
                row = await conn.fetchrow(
                    "SELECT id, filename, page_count, (SELECT COUNT(*) FROM"
                    " system_document_passages WHERE document_id = $1) AS passage_count"
                    " FROM system_documents"
                    " WHERE id = $1 AND created_at >= NOW() - make_interval(hours => $2)",
                    document_id,
                    RETENTION_HOURS,
                )
                if row is None:
                    return None
                withheld = await conn.fetch(
                    "SELECT id, page, section, content, withheld FROM system_document_passages"
                    " WHERE document_id = $1 AND withheld ORDER BY id",
                    document_id,
                )
        except Exception as exc:
            raise MemoryLayerError(f"could not read the document: {exc}") from exc
        return SystemDocument(**dict(row), withheld=[DocumentPassage(**dict(p)) for p in withheld])

    async def passages(self, document_id: str) -> list[DocumentPassage]:
        """Return every passage the model may see, in the order of the document."""
        try:
            async with self._pool.acquire() as conn:
                rows = await conn.fetch(
                    "SELECT id, page, section, content, withheld FROM system_document_passages"
                    " WHERE document_id = $1 AND NOT withheld ORDER BY id",
                    document_id,
                )
        except Exception as exc:
            raise MemoryLayerError(f"could not read the document: {exc}") from exc
        return [DocumentPassage(**dict(row)) for row in rows]

    async def search(
        self, document_id: str, query: str, embedding: list[float], limit: int = 5
    ) -> list[DocumentPassage]:
        """Return the passages of one document closest to a question.

        Raises:
            MemoryLayerError: When the search fails. An empty result must mean
                that the document says nothing, not that the database is down.
        """
        words = " | ".join(re.findall(r"\w{3,}", query.lower()))
        try:
            async with self._pool.acquire() as conn:
                rows = await conn.fetch(_SEARCH, document_id, str(embedding), words, limit)
        except Exception as exc:
            raise MemoryLayerError(f"document search failed: {exc}") from exc
        return [DocumentPassage(**dict(row)) for row in rows]
