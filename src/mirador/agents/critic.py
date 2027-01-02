"""Critic agent — evaluates threat surfaces against OWASP LLM Top 10.

Pipeline:
    1. Determine which OWASP LLM Top 10 categories are applicable to the
       current ``target_description`` via a lightweight LLM call. The
       call falls back to "all categories applicable" if the response
       cannot be parsed.
    2. Build a structured prompt that includes the threat-surface
       summary (names, descriptions, ``owasp_category``) and the
       applicable category list, then ask the LLM for a strict JSON
       :class:`CriticReport`.
    3. Parse the response, retry once on validation error, and validate
       the result against the :class:`CriticReport` schema.
    4. Recompute ``overall_score`` deterministically as the coverage
       ratio (covered applicable categories / applicable categories) —
       the LLM's arithmetic is advisory only. Uncovered categories are
       appended to ``gaps`` and, on RE_RESEARCH, each gets a targeted
       re-research task.
    5. Apply guardrails: force ``APPROVE`` when the score crosses 0.6
       *or* the loop has reached ``max_iterations`` — this mirrors the
       behaviour the :class:`ControllableCriticStub` exhibited during
       S5.T1 routing validation.

Both LLM calls are instrumented with the Langfuse callback handler so
the agent contributes the first real traces to the ``mirador/session``
hierarchy.
"""

from __future__ import annotations

import json
from typing import Any, cast

from mirador.agents.base import AgentBase
from mirador.agents.facts import describe_system
from mirador.agents.modeler import uncovered_gaps
from mirador.exceptions import AgentError
from mirador.observability.langfuse import get_langfuse_handler
from mirador.observability.usage import usage_counter
from mirador.owasp import OWASP_LLM_TOP10, owasp_codes
from mirador.schemas.models import (
    AgentState,
    CriticReport,
    FactKind,
    Priority,
    Recommendation,
    ResearchTask,
    SystemFact,
    ThreatSurface,
)
from mirador.settings import get_settings

_APPROVE_THRESHOLD = 0.6
# Deterministic-vs-LLM score divergence beyond which we log a warning.
_SCORE_DIVERGENCE_WARN = 0.05


class CriticAgent(AgentBase):
    """Scores OWASP coverage, identifies gaps, and gates the final report."""

    agent_name = "critic"

    def __init__(self, llm: Any | None = None) -> None:
        super().__init__()
        self._llm = llm
        self.last_prompts: list[str] = []  # exposed for tests / debugging

    async def run(self, state: AgentState) -> AgentState:
        """Evaluate threat surfaces and produce a :class:`CriticReport`.

        Raises:
            AgentError: When the LLM call fails or the response cannot
                be validated even after one retry.
        """
        self._log_start(state)
        if not state["threat_surfaces"] and not state.get("system_facts"):
            raise AgentError("CriticAgent requires at least one threat surface in state")

        if facts := state.get("system_facts"):
            report = _review_facts(facts, state["threat_surfaces"])
            return cast(AgentState, {**state, "critic_report": report})

        callbacks = self._callbacks(state)
        applicable = await self._select_applicable_categories(
            describe_system(state),
            callbacks=callbacks,
            iteration=state["iteration_count"],
        )
        report = await self._evaluate(
            state=state,
            applicable=applicable,
            callbacks=callbacks,
        )
        report = self._apply_deterministic_coverage(
            report,
            surfaces=state["threat_surfaces"],
            applicable=applicable,
        )
        report = self._apply_guardrails(report, state)
        surfaces = state["threat_surfaces"]
        previous, reviewed = state["critic_report"], state.get("reviewed_surfaces")
        if previous and reviewed and report.overall_score < previous.overall_score:
            # More research can also lose threats. Keep the better pass.
            self._logger.info(
                "critic_kept_previous_pass",
                score=report.overall_score,
                previous_score=previous.overall_score,
            )
            surfaces = reviewed
            report = previous.model_copy(
                update={"recommendation": Recommendation.APPROVE, "re_research_tasks": []}
            )
        return cast(
            AgentState,
            {
                **state,
                "threat_surfaces": surfaces,
                "critic_report": report,
                "reviewed_surfaces": surfaces,
            },
        )

    # ----- Langfuse ---------------------------------------------------------

    def _callbacks(self, state: AgentState) -> list[Any]:
        # Override the base helper so tests can patch the critic-local
        # ``get_langfuse_handler`` symbol (the existing critic suite does).
        session_id = state["session_id"]
        return [get_langfuse_handler(session_id), usage_counter(session_id)]

    def _config(self, callbacks: list[Any], iteration: int, step: str) -> dict[str, Any]:
        return {
            "callbacks": callbacks,
            "metadata": {
                "agent": self.agent_name,
                "iteration": iteration,
                "step": step,
            },
        }

    # ----- applicable categories -------------------------------------------

    async def _select_applicable_categories(
        self,
        target: str,
        *,
        callbacks: list[Any],
        iteration: int,
    ) -> list[str]:
        """Filter OWASP_LLM_TOP10 to categories relevant for ``target``.

        The Critic asks the LLM for a JSON list of category IDs. On any
        parse failure we fall back to "all categories apply" — a
        conservative default that keeps the evaluation strict.
        """
        prompt = _filter_prompt(target)
        self.last_prompts.append(prompt)
        llm = self._llm or self._get_llm()
        try:
            response = await llm.ainvoke(
                prompt,
                config=self._config(callbacks, iteration, "filter_categories"),
            )
        except Exception as exc:
            raise AgentError(f"Critic filter LLM call failed: {exc}") from exc

        text = str(getattr(response, "content", response)).strip()
        try:
            payload = _extract_json_array(text)
        except ValueError:
            self._logger.warning(
                "critic_filter_unparseable",
                preview=text[:120],
                fallback="all OWASP categories",
            )
            return list(OWASP_LLM_TOP10.keys())

        keys = [str(item) for item in payload if str(item) in OWASP_LLM_TOP10]
        if not keys:
            self._logger.warning("critic_filter_empty", fallback="all OWASP categories")
            return list(OWASP_LLM_TOP10.keys())
        return keys

    # ----- main evaluation --------------------------------------------------

    async def _evaluate(
        self,
        *,
        state: AgentState,
        applicable: list[str],
        callbacks: list[Any],
    ) -> CriticReport:
        prompt = _eval_prompt(
            target=describe_system(state),
            surfaces=state["threat_surfaces"],
            applicable=applicable,
        )
        self.last_prompts.append(prompt)
        llm = self._llm or self._get_llm()

        text = await self._invoke_eval(llm, prompt, callbacks, state["iteration_count"])
        first_error: str | None = None
        try:
            return _parse_critic_report(text)
        except Exception as exc:  # noqa: BLE001
            first_error = str(exc)
            self._logger.warning(
                "critic_eval_invalid_first_pass",
                error=first_error,
                action="retry_once",
            )

        retry_prompt = _retry_prompt(prompt, text, first_error or "validation failure")
        self.last_prompts.append(retry_prompt)
        retry_text = await self._invoke_eval(
            llm,
            retry_prompt,
            callbacks,
            state["iteration_count"],
        )
        try:
            return _parse_critic_report(retry_text)
        except Exception as exc:
            raise AgentError(f"Critic produced an invalid CriticReport: {exc}") from exc

    async def _invoke_eval(
        self,
        llm: Any,
        prompt: str,
        callbacks: list[Any],
        iteration: int,
    ) -> str:
        try:
            response = await llm.ainvoke(
                prompt,
                config=self._config(callbacks, iteration, "evaluate"),
            )
        except Exception as exc:
            raise AgentError(f"Critic evaluation LLM call failed: {exc}") from exc
        return str(getattr(response, "content", response)).strip()

    # ----- deterministic coverage --------------------------------------------

    def _apply_deterministic_coverage(
        self,
        report: CriticReport,
        *,
        surfaces: list[ThreatSurface],
        applicable: list[str],
    ) -> CriticReport:
        """Replace the LLM-computed score with a coverage ratio computed in code.

        The eval prompt defines ``overall_score`` as
        ``covered_categories / applicable``, but an LLM is an unreliable
        calculator and this score drives the re-research loop. Coverage is
        therefore recomputed from the surfaces' ``owasp_category`` fields:

        * ``overall_score`` ← ``len(covered & applicable) / len(applicable)``;
        * every uncovered applicable category not already mentioned in
          ``gaps`` is appended for transparency;
        * when the LLM recommended RE_RESEARCH, a synthesized task is added
          for each uncovered category whose mapped focus_area no existing
          task addresses, so the next iteration targets every gap.

        The LLM keeps qualitative ownership of ``recommendation`` and
        ``bias_warnings``; only the quantitative parts are made deterministic.
        """
        if not applicable:
            return report
        covered = covered_categories(surfaces) & set(applicable)
        coverage = round(len(covered) / len(applicable), 4)
        # Always logged — the score drives the loop, so the breakdown must
        # be observable on every pass, not only when the LLM disagreed.
        self._logger.info(
            "critic_coverage",
            computed_coverage=coverage,
            llm_score=report.overall_score,
            covered=sorted(covered),
            applicable=applicable,
            surface_owasp=[s.owasp_category for s in surfaces],
        )
        if abs(report.overall_score - coverage) > _SCORE_DIVERGENCE_WARN:
            self._logger.warning(
                "critic_score_overridden",
                llm_score=report.overall_score,
                computed_coverage=coverage,
            )

        uncovered = [c for c in applicable if c not in covered]
        # A bare code says nothing to the reader, and its number changed with the edition.
        gaps = [g for g in report.gaps if g.strip() not in OWASP_LLM_TOP10]
        for category in uncovered:
            if not any(category in gap for gap in gaps):
                gaps.append(f"{category} ({OWASP_LLM_TOP10[category].name}) not covered")

        update: dict[str, Any] = {
            "overall_score": coverage,
            "gaps": gaps,
            "applicable_categories": applicable,
        }
        if report.recommendation == Recommendation.RE_RESEARCH:
            update["re_research_tasks"] = _supplement_tasks(
                list(report.re_research_tasks),
                uncovered,
            )
        return report.model_copy(update=update)

    # ----- guardrails -------------------------------------------------------

    def _apply_guardrails(self, report: CriticReport, state: AgentState) -> CriticReport:
        """Let the measured coverage decide, not the model.

        APPROVE when searching further is pointless: coverage is sufficient, did
        not improve since the previous pass, or max_iterations is reached.
        RE_RESEARCH otherwise, also when the model was ready to approve.
        """
        max_iterations = get_settings().max_iterations
        iteration = state["iteration_count"]
        previous = state["critic_report"]
        stalled = previous is not None and report.overall_score <= previous.overall_score
        force = report.overall_score >= _APPROVE_THRESHOLD or iteration >= max_iterations or stalled
        if force and report.recommendation == Recommendation.RE_RESEARCH:
            self._logger.warning(
                "critic_force_approve",
                score=report.overall_score,
                iteration=iteration,
                max_iterations=max_iterations,
                stalled=stalled,
            )
            return report.model_copy(
                update={
                    "recommendation": Recommendation.APPROVE,
                    "re_research_tasks": [],
                },
            )
        if not force and report.recommendation != Recommendation.RE_RESEARCH:
            self._logger.warning(
                "critic_force_re_research", score=report.overall_score, iteration=iteration
            )
            covered = covered_categories(state["threat_surfaces"])
            uncovered = [c for c in report.applicable_categories if c not in covered]
            return report.model_copy(
                update={
                    "recommendation": Recommendation.RE_RESEARCH,
                    "re_research_tasks": _supplement_tasks([], uncovered),
                },
            )
        return report


# ---------------------------------------------------------------------------
# Deterministic coverage helpers
# ---------------------------------------------------------------------------


def covered_categories(surfaces: list[ThreatSurface]) -> set[str]:
    """Canonical OWASP codes referenced by the surfaces' ``owasp_category``.

    Tolerates the formats real LLMs emit: ``"LLM01"``, ``"LLM01: Prompt
    Injection"``, ``"llm 1"``. Out-of-range numbers are ignored.
    """
    out: set[str] = set()
    for surface in surfaces:
        if not surface.owasp_category:
            continue
        out.update(owasp_codes(surface.owasp_category))
    return out


def _review_facts(facts: list[SystemFact], threats: list[ThreatSurface]) -> CriticReport:
    """Review threats written from a document: did each missing protection serve?

    Scoring OWASP categories here would ask for threats the system does not have.
    """
    gaps = [f for f in facts if f.kind is FactKind.GAP]
    missed = uncovered_gaps(facts, threats)
    return CriticReport(
        overall_score=round(1 - len(missed) / len(gaps), 4) if gaps else 1.0,
        gaps=[f"The document says, and no threat uses: {f.quote}" for f in missed],
        recommendation=Recommendation.APPROVE,
    )


def count_new_threats(
    report: CriticReport, found: list[ThreatSurface], clear: set[str]
) -> CriticReport:
    """Update coverage and gaps with what the Reader found.

    ``clear`` holds the categories for which the document shows no weakness: a
    gap that was looked into is not the same as one that nobody looked at.
    """
    gaps = []
    for gap in report.gaps:
        named = owasp_codes(gap)
        if len(named) == 1 and named[0] in clear:
            name = OWASP_LLM_TOP10[named[0]].name
            gap = f"{named[0]} ({name}): no weakness found in the document"
        gaps.append(gap)
    report = report.model_copy(update={"gaps": gaps})
    new = covered_categories(found)
    if not new or not report.applicable_categories:
        return report
    # The document can show that a category applies although the critic, who only
    # knows the short description, had set it aside.
    applicable = [c for c in OWASP_LLM_TOP10 if c in new or c in report.applicable_categories]
    covered = report.overall_score * len(report.applicable_categories) + len(new)
    return report.model_copy(
        update={
            "applicable_categories": applicable,
            "overall_score": round(min(1.0, covered / len(applicable)), 4),
            "gaps": [g for g in report.gaps if not (codes := set(owasp_codes(g))) or codes - new],
        }
    )


def _supplement_tasks(
    tasks: list[ResearchTask],
    uncovered: list[str],
) -> list[ResearchTask]:
    """Ensure every uncovered category has a re-research task targeting it.

    A category counts as addressed when an existing task already carries
    its mapped focus_area (coarse but cheap — several categories share a
    focus_area, and one targeted task per area is what the Researcher can
    actually dispatch).
    """
    addressed = {t.focus_area for t in tasks}
    for category in uncovered:
        focus = OWASP_LLM_TOP10[category].focus_area
        if focus in addressed:
            continue
        addressed.add(focus)
        title = OWASP_LLM_TOP10[category].name
        tasks.append(
            ResearchTask(
                description=(f"Cover OWASP {category} ({title}) for the target architecture."),
                focus_area=focus,
                priority=Priority.HIGH,
                search_queries=[title.lower()],
            ),
        )
    return tasks


# ---------------------------------------------------------------------------
# Prompt construction
# ---------------------------------------------------------------------------


def _filter_prompt(target: str) -> str:
    catalogue = "\n".join(f"- {c.code}: {c.name} — {c.summary}" for c in OWASP_LLM_TOP10.values())
    return (
        "You are the Critic agent for an AI security threat-modelling pipeline.\n"
        "Decide which OWASP LLM Top 10 categories are APPLICABLE to the target "
        "architecture below — exclude categories that cannot plausibly affect "
        "this system (e.g. LLM09 if there is no vector store).\n\n"
        f"Target architecture:\n{target}\n\n"
        f"OWASP LLM Top 10 catalogue:\n{catalogue}\n\n"
        'Return ONLY a JSON array of category IDs, e.g. ["LLM01", "LLM02", '
        '"LLM06"]. No prose, no markdown.'
    )


def _surface_summary(surfaces: list[ThreatSurface]) -> str:
    items = []
    for s in surfaces:
        items.append(
            json.dumps(
                {
                    "name": s.name,
                    "description": s.description[:200],
                    "owasp_category": s.owasp_category,
                    "severity": s.severity.value,
                },
            ),
        )
    return "\n".join(items)


def _eval_prompt(
    *,
    target: str,
    surfaces: list[ThreatSurface],
    applicable: list[str],
) -> str:
    applicable_block = "\n".join(
        f"- {c.code}: {c.name} — {c.summary}" for c in (OWASP_LLM_TOP10[k] for k in applicable)
    )
    focus_map = ", ".join(f"{c.code}→{c.focus_area.value}" for c in OWASP_LLM_TOP10.values())
    return (
        "You are a senior AI security auditor evaluating completeness of a "
        "threat model.\n\n"
        f"Target architecture:\n{target}\n\n"
        "Threat surfaces produced by the Analyst (JSON, one per line):\n"
        f"{_surface_summary(surfaces)}\n\n"
        "Applicable OWASP LLM Top 10 categories for this target:\n"
        f"{applicable_block}\n\n"
        "Score the model: overall_score = covered_categories / "
        f"{len(applicable)}, where 'covered' means at least one threat "
        "surface explicitly addresses that OWASP category in its "
        "owasp_category field.\n"
        "If overall_score >= 0.6, recommendation MUST be 'approve'.\n"
        "If overall_score < 0.6, recommendation MUST be 're_research' and "
        "you MUST emit one ResearchTask per uncovered applicable category "
        "(at least one task).\n"
        f"Map uncovered OWASP categories to focus_area using: {focus_map}.\n\n"
        "Return ONLY a JSON object matching this schema:\n"
        "{\n"
        '  "overall_score": float in [0,1],\n'
        '  "gaps": [string, ...],\n'
        '  "bias_warnings": [string, ...],\n'
        '  "recommendation": "approve" | "re_research",\n'
        '  "re_research_tasks": [\n'
        "    {\n"
        '      "description": "<min 10 chars>",\n'
        '      "focus_area": "<one of injection|data_leakage|supply_chain|dos'
        '|model_extraction|other>",\n'
        '      "priority": "high"|"medium"|"low",\n'
        '      "search_queries": ["..."],\n'
        '      "cve_keywords": ["<1 to 3 words: a product of the target or an '
        'AI-specific flaw, never a general flaw>"]\n'
        "    }\n"
        "  ]\n"
        "}\n"
        "No prose, no markdown."
    )


def _retry_prompt(original: str, bad: str, error: str) -> str:
    return (
        "Your previous response could not be validated as a CriticReport.\n"
        f"Validation error: {error}\n\n"
        "Previous response:\n"
        f"{bad[:1500]}\n\n"
        "Re-emit a STRICTLY valid JSON object that satisfies the schema "
        "described in the original instructions below.\n"
        "Remember: re_research_tasks must be a non-empty list when "
        "recommendation is 're_research'.\n\n"
        "Original instructions:\n"
        f"{original}"
    )


# ---------------------------------------------------------------------------
# Parsing
# ---------------------------------------------------------------------------


def _parse_critic_report(text: str) -> CriticReport:
    payload = _extract_json_object(text)
    return CriticReport.model_validate(payload)


def _extract_json_object(text: str) -> dict[str, Any]:
    candidate = text.strip()
    if candidate.startswith("```"):
        lines = [ln for ln in candidate.splitlines() if not ln.strip().startswith("```")]
        candidate = "\n".join(lines)
    start = candidate.find("{")
    end = candidate.rfind("}")
    if start == -1 or end == -1 or end < start:
        raise ValueError("no JSON object found in LLM response")
    parsed = json.loads(candidate[start : end + 1])
    if not isinstance(parsed, dict):
        raise ValueError("expected JSON object, got array")
    return parsed


def _extract_json_array(text: str) -> list[Any]:
    candidate = text.strip()
    if candidate.startswith("```"):
        lines = [ln for ln in candidate.splitlines() if not ln.strip().startswith("```")]
        candidate = "\n".join(lines)
    start = candidate.find("[")
    end = candidate.rfind("]")
    if start == -1 or end == -1 or end < start:
        raise ValueError("no JSON array found in LLM response")
    parsed = json.loads(candidate[start : end + 1])
    if not isinstance(parsed, list):
        raise ValueError("expected JSON array, got object")
    return parsed
