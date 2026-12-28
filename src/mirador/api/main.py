"""FastAPI entry point for Mirador.

Endpoints
---------
* ``POST /analyze`` — run the full pipeline synchronously and return a
  :class:`ThreatReport`.
* ``GET /analyze/stream`` — SSE stream of :class:`AgentEvent` payloads
  as the pipeline progresses. Designed for the Next.js frontend.
* ``POST /documents`` — upload a document that describes the system. Its id
  can then be given to either of the two endpoints above.
* ``GET /report/{report_id}`` — fetch a previously persisted
  :class:`ThreatReportSummary` from episodic memory.
* ``GET /report/{report_id}/full`` — the complete :class:`ThreatReport`,
  with evidence and mitigations.
* ``GET /report/{report_id}/word`` — the same report as a Word document.
* ``GET /health`` — Redis + Postgres reachability probe used by Docker.

Resources (Redis client, asyncpg pool) live for the lifetime of the
ASGI app via :func:`fastapi.FastAPI` lifespan. Tests construct a fresh
app with :func:`create_app` and dependency overrides so they never
touch real infrastructure.
"""

from __future__ import annotations

import asyncio
import json
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any
from uuid import uuid4

import structlog
from fastapi import Depends, FastAPI, HTTPException, Query, Response, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from mirador.azure_identity import postgres_connect_args
from mirador.documents.parser import MAX_BYTES, read_document
from mirador.documents.store import DocumentStore
from mirador.exceptions import AgentError, DocumentError, MemoryLayerError
from mirador.export.word import report_to_word
from mirador.graph.graph import run_pipeline
from mirador.graph.streaming import stream_pipeline_events
from mirador.memory.embeddings import embed_many
from mirador.memory.episodic import EpisodicMemory
from mirador.memory.postgres import to_asyncpg_dsn
from mirador.memory.report_cache import get_full_report_cache, get_report_cache
from mirador.memory.report_store import ReportStore
from mirador.memory.working import check_redis_health
from mirador.schemas.models import (
    AgentEvent,
    AnalyzeRequest,
    FocusArea,
    Severity,
    SystemDocument,
    ThreatReport,
    ThreatReportSummary,
)
from mirador.settings import get_settings

logger = structlog.get_logger(__name__)

_HEARTBEAT_SECONDS = 15.0


# ---------------------------------------------------------------------------
# Lifespan — Redis client + asyncpg pool
# ---------------------------------------------------------------------------


@asynccontextmanager
async def _lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Open and tear down shared infra resources.

    Failures are logged but not fatal — the API stays up even when
    Redis or Postgres is unavailable so ``/health`` can report the
    issue instead of refusing connections.
    """
    redis_client: Any = None
    pg_pool: Any = None
    try:
        from redis.asyncio import Redis

        settings = get_settings()
        try:
            if settings.redis_url:
                redis_client = Redis.from_url(settings.redis_url)
        except Exception as exc:  # noqa: BLE001
            logger.warning("redis_init_failed", error=str(exc))
            redis_client = None

        try:
            import asyncpg

            pg_pool = await asyncpg.create_pool(
                dsn=to_asyncpg_dsn(settings.postgres_dsn),
                # Connect on first use, so that a database that is late or
                # restarting does not disable memory until the next restart.
                min_size=0,
                max_size=5,
                **postgres_connect_args(),
            )
        except Exception as exc:  # noqa: BLE001
            logger.warning("postgres_init_failed", error=str(exc))
            pg_pool = None

        app.state.redis_client = redis_client
        app.state.pg_pool = pg_pool
        yield
    finally:
        if redis_client is not None:
            try:
                await redis_client.aclose()
            except Exception as exc:  # noqa: BLE001
                logger.warning("redis_close_failed", error=str(exc))
        if pg_pool is not None:
            try:
                await pg_pool.close()
            except Exception as exc:  # noqa: BLE001
                logger.warning("pg_pool_close_failed", error=str(exc))


# ---------------------------------------------------------------------------
# Dependency providers — overridable in tests
# ---------------------------------------------------------------------------


async def get_redis(app_state: Any = None) -> Any:  # noqa: ANN401
    """Return the lifespan-managed Redis client (or ``None`` in tests)."""
    return None


async def get_pg_pool() -> Any:  # noqa: ANN401
    """Return the lifespan-managed asyncpg pool (or ``None`` in tests)."""
    return None


async def get_pipeline_runner() -> Any:  # noqa: ANN401
    """Return the callable used to execute the pipeline.

    Wrapped behind a dependency so tests can swap in a stub without
    monkeypatching imports.
    """
    return run_pipeline


async def get_pipeline_streamer() -> Any:  # noqa: ANN401
    """Return the async-iterator factory for SSE streaming."""
    return stream_pipeline_events


# ---------------------------------------------------------------------------
# Application factory
# ---------------------------------------------------------------------------


def create_app() -> FastAPI:
    """Build and configure the Mirador FastAPI application."""
    app = FastAPI(
        title="Mirador Threat Modelling API",
        version="0.1.0",
        lifespan=_lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:3000"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # ----- POST /documents -------------------------------------------------

    @app.post("/documents", response_model=SystemDocument, max_body_size=MAX_BYTES + 64 * 1024)
    async def upload_document(file: UploadFile, pool: Any = Depends(get_pg_pool)) -> SystemDocument:
        """Index a document that describes the system, for one day."""
        if pool is None:
            raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "database unavailable")
        # Browsers may send a path; only the name is shown and stored.
        filename = (file.filename or "document").replace("\\", "/").rsplit("/", 1)[-1][-120:]
        try:
            page_count, passages = await read_document(filename, await file.read())
            embeddings = await embed_many([f"{p.section or ''}\n{p.content}" for p in passages])
            return await DocumentStore(pool=pool).add(filename, page_count, passages, embeddings)
        except DocumentError as exc:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(exc)) from exc
        except MemoryLayerError as exc:
            logger.warning("document_upload_failed", error=str(exc))
            raise HTTPException(
                status.HTTP_503_SERVICE_UNAVAILABLE, "the document could not be indexed"
            ) from exc

    async def find_document(document_id: str | None, pool: Any) -> SystemDocument | None:
        """Load the document of a run, before any agent starts."""
        if document_id is None:
            return None
        try:
            document = await DocumentStore(pool=pool).get(document_id) if pool else None
        except MemoryLayerError as exc:
            raise HTTPException(
                status.HTTP_503_SERVICE_UNAVAILABLE, "database unavailable"
            ) from exc
        if document is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "document not found or expired")
        return document

    # ----- POST /analyze ---------------------------------------------------

    @app.post("/analyze", response_model=ThreatReport)
    async def analyze(
        request: AnalyzeRequest,
        runner: Any = Depends(get_pipeline_runner),
        pool: Any = Depends(get_pg_pool),
    ) -> ThreatReport:
        """Run the pipeline end-to-end and return the final report."""
        session_id = request.session_id or str(uuid4())
        document = await find_document(request.document_id, pool)
        try:
            return await runner(  # type: ignore[no-any-return]
                request.target_description,
                session_id=session_id,
                pg_pool=pool,
                document=document,
            )
        except AgentError as exc:
            logger.warning(
                "analyze_failed",
                session_id=session_id,
                error=str(exc),
                error_type=type(exc).__name__,
            )
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail={"error": str(exc), "error_type": type(exc).__name__},
            ) from exc

    # ----- GET /analyze/stream --------------------------------------------

    @app.get("/analyze/stream")
    async def analyze_stream(
        target_description: str = Query(..., min_length=20, max_length=2000),
        session_id: str | None = Query(default=None),
        document_id: str | None = Query(default=None),
        streamer: Any = Depends(get_pipeline_streamer),
        pool: Any = Depends(get_pg_pool),
    ) -> StreamingResponse:
        """Stream pipeline progress as Server-Sent Events."""
        resolved_id = session_id or str(uuid4())
        document = await find_document(document_id, pool)

        async def event_source() -> AsyncIterator[bytes]:
            async for event in streamer(
                target_description, session_id=resolved_id, pg_pool=pool, document=document
            ):
                yield _format_sse(event)

        return StreamingResponse(
            _with_heartbeat(event_source()),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "X-Accel-Buffering": "no",
            },
        )

    # ----- GET /report/{report_id} ----------------------------------------

    @app.get("/report/{report_id}", response_model=ThreatReportSummary)
    async def get_report(
        report_id: str,
        pool: Any = Depends(get_pg_pool),
    ) -> ThreatReportSummary:
        """Fetch a ``ThreatReportSummary`` by id.

        Resolution order:
            1. Process-local cache populated by the writer on every run —
               survives pgvector outages and missing OpenAI embeddings.
            2. Episodic memory in pgvector — the durable backing store.

        Returns 404 only when both layers miss.
        """
        cached = get_report_cache().get(report_id)
        if cached is not None:
            return cached
        if pool is not None:
            memory = EpisodicMemory(pool=pool)
            persisted = await memory.get_by_id(report_id)
            if persisted is not None:
                return persisted
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="report not found",
        )

    # ----- GET /report/{report_id}/full and /word ---------------------------

    async def full_report(report_id: str, pool: Any = Depends(get_pg_pool)) -> ThreatReport:
        report = get_full_report_cache().get(report_id)
        if report is None and pool is not None:
            report = await ReportStore(pool=pool).get(report_id)
        if report is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="full report not found",
            )
        return report

    @app.get("/report/{report_id}/full", response_model=ThreatReport)
    async def get_full_report(report: ThreatReport = Depends(full_report)) -> ThreatReport:
        """Fetch a complete report. Runs older than migration 005 have none."""
        return report

    @app.get("/report/{report_id}/word")
    def get_word_report(report: ThreatReport = Depends(full_report)) -> Response:
        """Download a complete report as a Word document."""
        return Response(
            report_to_word(report),
            media_type=("application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
            headers={
                "Content-Disposition": (
                    f'attachment; filename="mirador-report-{report.created_at:%Y-%m-%d}.docx"'
                )
            },
        )

    # ----- GET /reports ---------------------------------------------------

    @app.get("/reports", response_model=list[ThreatReportSummary])
    async def list_reports(
        limit: int = Query(default=50, ge=1, le=100),
        offset: int = Query(default=0, ge=0),
        severity: Severity | None = Query(default=None),
        focus_area: FocusArea | None = Query(default=None),
        pool: Any = Depends(get_pg_pool),
    ) -> list[ThreatReportSummary]:
        """Return persisted ThreatReportSummary entries ordered by recency.

        Empty list when memory is configured but holds no rows; ``503``
        when the pgvector pool is unavailable so the frontend can tell
        "no runs yet" apart from "backend missing".
        """
        if pool is None:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="episodic memory pool unavailable",
            )
        memory = EpisodicMemory(pool=pool)
        return await memory.list_recent(
            limit=limit,
            offset=offset,
            severity=severity,
            focus_area=focus_area,
        )

    # ----- GET /health ----------------------------------------------------

    @app.get("/health")
    async def health(
        redis_client: Any = Depends(get_redis),
        pool: Any = Depends(get_pg_pool),
    ) -> dict[str, Any]:
        """Probe Redis + Postgres reachability."""
        redis_ok = False
        if redis_client is not None:
            try:
                redis_ok = await check_redis_health(redis_client)
            except Exception as exc:  # noqa: BLE001
                logger.warning("health_redis_failed", error=str(exc))
                redis_ok = False
        pg_ok = False
        if pool is not None:
            try:
                async with pool.acquire() as conn:
                    await conn.execute("SELECT 1")
                pg_ok = True
            except Exception as exc:  # noqa: BLE001
                logger.warning("health_postgres_failed", error=str(exc))
                pg_ok = False
        redis_needed = bool(get_settings().redis_url)
        return {
            "status": "ok" if pg_ok and (redis_ok or not redis_needed) else "degraded",
            "redis": redis_ok if redis_needed else None,
            "postgres": pg_ok,
        }

    # Wire the lifespan-managed resources into the dependency overrides.
    # Default providers above return ``None`` so unit tests stay hermetic;
    # the real runtime reads from ``app.state`` populated in ``_lifespan``.
    async def _runtime_get_redis() -> Any:
        return getattr(app.state, "redis_client", None)

    async def _runtime_get_pg_pool() -> Any:
        return getattr(app.state, "pg_pool", None)

    app.dependency_overrides[get_redis] = _runtime_get_redis
    app.dependency_overrides[get_pg_pool] = _runtime_get_pg_pool

    return app


async def _with_heartbeat(
    source: AsyncIterator[bytes], interval: float = _HEARTBEAT_SECONDS
) -> AsyncIterator[bytes]:
    """Insert SSE comments while ``source`` is silent.

    A research pass can stay silent for minutes, and proxies drop idle
    connections (after four minutes on Azure Container Apps).
    """
    pending = asyncio.ensure_future(anext(source, None))
    try:
        while True:
            done, _ = await asyncio.wait({pending}, timeout=interval)
            if not done:
                yield b": keep-alive\n\n"
                continue
            chunk = pending.result()
            if chunk is None:
                return
            yield chunk
            pending = asyncio.ensure_future(anext(source, None))
    finally:
        pending.cancel()


def _format_sse(event: AgentEvent) -> bytes:
    """Encode an :class:`AgentEvent` as an SSE ``data:`` frame."""
    payload = event.model_dump(mode="json")
    return f"data: {json.dumps(payload)}\n\n".encode()


# Module-level app instance for ``uvicorn mirador.api.main:app``.
app: FastAPI = create_app()
