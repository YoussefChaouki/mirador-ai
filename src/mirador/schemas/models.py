"""Pydantic v2 schemas — single source of truth for all Mirador data models.

Never redefine these elsewhere; always import from this module.
"""

from datetime import UTC, datetime
from enum import StrEnum
from typing import Annotated, Any, NotRequired, TypedDict
from uuid import uuid4

from langchain_core.messages import BaseMessage
from langgraph.graph import add_messages
from pydantic import BaseModel, Field, field_validator, model_validator

# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------


class FocusArea(StrEnum):
    """Attack category targeted by a ResearchTask."""

    INJECTION = "injection"
    DATA_LEAKAGE = "data_leakage"
    SUPPLY_CHAIN = "supply_chain"
    DENIAL_OF_SERVICE = "dos"
    MODEL_EXTRACTION = "model_extraction"
    OTHER = "other"


class Priority(StrEnum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class SourceType(StrEnum):
    ARXIV = "arxiv"
    NVD = "nvd"
    ATLAS = "atlas"
    WEB = "web"


class Severity(StrEnum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class Recommendation(StrEnum):
    APPROVE = "approve"
    RE_RESEARCH = "re_research"


# ---------------------------------------------------------------------------
# Core pipeline models
# ---------------------------------------------------------------------------


class ResearchTask(BaseModel):
    """Research task produced by the Planner."""

    id: str = Field(default_factory=lambda: str(uuid4()))
    description: str = Field(min_length=10)
    focus_area: FocusArea
    priority: Priority
    search_queries: list[str] = Field(default_factory=list)
    cve_keywords: list[str] = Field(
        default_factory=list,
        description="Short searches for NVD, which wants every word in the CVE description.",
    )


class FindingResult(BaseModel):
    """Single research result returned by the Researcher."""

    id: str = Field(default_factory=lambda: str(uuid4()))
    task_id: str
    source_type: SourceType
    title: str
    summary: str = Field(min_length=20)
    relevance_score: Annotated[float, Field(ge=0.0, le=1.0)]
    url: str | None = None
    identifiers: list[str] = Field(
        default_factory=list,
        description="CVE-2024-XXXX | arxiv:2401.XXXXX | ATLAS-T0001 | OWASP-LLM01",
    )

    @field_validator("relevance_score")
    @classmethod
    def round_score(cls, v: float) -> float:
        """Round relevance score to 4 decimal places."""
        return round(v, 4)


class DocumentPassage(BaseModel):
    """Piece of a document that describes the system under analysis."""

    id: int | None = None
    page: int | None = None
    section: str | None = None
    content: str
    withheld: bool = False


class FactKind(StrEnum):
    """What a quote of the document tells about the system."""

    COMPONENT = "component"
    ACCESS = "access"
    DATA = "data"
    CONTROL = "control"
    GAP = "gap"
    NOT_IN_PLACE = "not_in_place"


class SystemFact(BaseModel):
    """One checked quote of the document, used before any threat is written."""

    kind: FactKind
    quote: str
    page: int | None = None
    section: str | None = None


class SystemDocument(BaseModel):
    """Uploaded document that describes the system under analysis."""

    id: str
    filename: str
    page_count: int | None = None
    passage_count: int
    withheld: list[DocumentPassage] = Field(
        default_factory=list,
        description="Passages that read like orders to an AI. The model never sees them.",
    )


class DocumentEffect(StrEnum):
    """What a fact in the document does to the severity of a threat."""

    RAISES = "raises"
    LOWERS = "lowers"
    NEUTRAL = "neutral"


class DocumentQuote(BaseModel):
    """Exact words of the document, checked against the source by code."""

    quote: str
    page: int | None = None
    section: str | None = None
    effect: DocumentEffect = DocumentEffect.NEUTRAL


class DocumentCheckStatus(StrEnum):
    DOCUMENTED = "documented"
    NOT_DOCUMENTED = "not_documented"
    FAILED = "failed"


class DocumentCheck(BaseModel):
    """What the Reader found about one threat in the system document."""

    status: DocumentCheckStatus
    previous_severity: Severity
    reasoning: str | None = None
    quotes: list[DocumentQuote] = Field(default_factory=list)
    missing: list[str] = Field(
        default_factory=list, description="What the document does not say and should."
    )
    searches: list[str] = Field(default_factory=list)


class ThreatSurface(BaseModel):
    """Attack surface identified by the Analyst."""

    id: str = Field(default_factory=lambda: str(uuid4()))
    name: str
    description: str = Field(min_length=30)
    severity: Severity
    attack_vectors: list[str]
    evidence: list[FindingResult] = Field(default_factory=list)
    mitigations: list[str] = Field(min_length=1)
    cvss_score: float | None = Field(default=None, ge=0.0, le=10.0)
    owasp_category: str | None = None
    severity_reasoning: str | None = None
    document_check: DocumentCheck | None = None
    found_in_document: bool = Field(
        default=False, description="Added by the Reader: the research had missed it."
    )

    @field_validator("attack_vectors", "mitigations", mode="before")
    @classmethod
    def _coerce_str_list(cls, v: Any) -> Any:
        """Tolerate LLMs that emit a single string instead of a list.

        Splits on newlines / bullets when present, otherwise wraps as a
        single-item list. Real list inputs pass through unchanged.
        """
        if isinstance(v, str):
            for sep in ("\n- ", "\n* ", "\n• ", "\n"):
                if sep in v:
                    parts = [p.strip(" \t-*•") for p in v.split(sep)]
                    return [p for p in parts if p]
            stripped = v.strip()
            return [stripped] if stripped else []
        return v

    @model_validator(mode="after")
    def require_evidence(self) -> "ThreatSurface":
        """Ensure a source backs the threat: a finding, or a quote of the user's document."""
        quoted = self.document_check is not None and self.document_check.quotes
        if not self.evidence and not (self.found_in_document and quoted):
            raise ValueError("ThreatSurface must have at least one FindingResult as evidence")
        return self


class CriticReport(BaseModel):
    """Evaluation report produced by the Critic."""

    overall_score: Annotated[float, Field(ge=0.0, le=1.0)]
    gaps: list[str]
    bias_warnings: list[str] = Field(default_factory=list)
    recommendation: Recommendation
    re_research_tasks: list[ResearchTask] = Field(default_factory=list)
    applicable_categories: list[str] = Field(
        default_factory=list, description="OWASP codes the coverage score is computed on."
    )

    @model_validator(mode="after")
    def tasks_required_for_re_research(self) -> "CriticReport":
        """Require re_research_tasks when recommendation is RE_RESEARCH."""
        if self.recommendation == Recommendation.RE_RESEARCH and not self.re_research_tasks:
            raise ValueError(
                "re_research_tasks must be non-empty when recommendation is RE_RESEARCH"
            )
        return self


class ThreatReport(BaseModel):
    """Final report produced by the Writer."""

    id: str = Field(default_factory=lambda: str(uuid4()))
    target_description: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    threat_surfaces: list[ThreatSurface] = Field(min_length=1)
    critic_report: CriticReport
    iteration_count: int = Field(ge=1, le=3)
    document: SystemDocument | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class ThreatReportSummary(BaseModel):
    """Condensed version stored in episodic memory (pgvector).

    Never store a full ThreatReport in episodic memory — always ThreatReportSummary.
    Full reports live in their own table, see ``mirador.memory.report_store``.
    """

    id: str
    session_id: str
    target_description: str
    created_at: datetime
    surface_count: int = Field(ge=0)
    severity_breakdown: dict[str, int]
    focus_areas_covered: list[FocusArea]
    top_attack_vectors: list[str] = Field(max_length=5)
    overall_critic_score: float = Field(ge=0.0, le=1.0)
    iteration_count: int


# ---------------------------------------------------------------------------
# LangGraph state
# ---------------------------------------------------------------------------


class AgentState(TypedDict):
    """Shared mutable state passed between LangGraph nodes.

    Never mutate in place — always return a new dict with updated fields.
    """

    messages: Annotated[list[BaseMessage], add_messages]
    target_description: str
    session_id: str
    plan: list[ResearchTask]
    findings: list[FindingResult]
    threat_surfaces: list[ThreatSurface]
    critic_report: CriticReport | None
    threat_report: ThreatReport | None
    iteration_count: int
    should_continue: bool
    session_start_time: float
    # Only set when the user gave a document that describes the system.
    document: NotRequired[SystemDocument]
    system_facts: NotRequired[list[SystemFact]]
    # The threats that ``critic_report`` is about: the next pass rewrites them all.
    reviewed_surfaces: NotRequired[list[ThreatSurface]]


# ---------------------------------------------------------------------------
# MCP server return types
# ---------------------------------------------------------------------------


class ArxivPaper(BaseModel):
    """Returned by arXiv MCP tools."""

    arxiv_id: str
    title: str
    authors: list[str]
    abstract: str
    published: str
    url: str
    categories: list[str]
    full_text: str | None = None


class CVEEntry(BaseModel):
    """Returned by NVD MCP tools."""

    cve_id: str
    description: str
    severity: str | None = None
    cvss_score: float | None = Field(default=None, ge=0.0, le=10.0)
    published_date: str
    last_modified_date: str
    affected_products: list[str] = Field(default_factory=list)
    references: list[str] = Field(default_factory=list)


class ATLASTechnique(BaseModel):
    """Returned by MITRE ATLAS MCP tools."""

    technique_id: str
    name: str
    description: str
    tactic: str
    subtechniques: list[str] = Field(default_factory=list)
    case_studies: list[str] = Field(default_factory=list)
    mitigations: list[str] = Field(default_factory=list)
    url: str


class MCPToolError(BaseModel):
    """Standard error format for all MCP servers."""

    error: str
    error_type: str
    retryable: bool = False


# ---------------------------------------------------------------------------
# API schemas
# ---------------------------------------------------------------------------


class AnalyzeRequest(BaseModel):
    """Body for POST /analyze."""

    target_description: str = Field(min_length=20, max_length=2000)
    session_id: str | None = None
    document_id: str | None = None


class AgentEvent(BaseModel):
    """SSE payload for /analyze/stream."""

    session_id: str
    agent: str
    event_type: str
    payload: dict[str, Any] = Field(default_factory=dict)
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))


# ---------------------------------------------------------------------------
# Semantic memory
# ---------------------------------------------------------------------------


class ThreatPattern(BaseModel):
    """Entry in the Threat Pattern Library (semantic memory).

    Ingested by scripts/ingest_patterns.py from ATLAS and OWASP.
    Read-only at runtime.
    """

    id: str = Field(default_factory=lambda: str(uuid4()))
    source_type: str
    pattern_id: str
    name: str
    pattern_text: str
    metadata: dict[str, Any] = Field(default_factory=dict)
