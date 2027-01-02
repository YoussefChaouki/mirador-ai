"""Modeler agent: writes the threats of a system that a document describes.

The Analyst writes one threat per research area, which suits a short
description. With a document it filled areas where the system had no weakness:
on three test systems, 25 of 44 threats rested on nothing the document says.

Here the facts come first. The model lists the weaknesses they show, as many as
there are, and names the facts behind each one. Code drops a threat that names
none, then asks once more about the missing protections that no threat used.
Research supports the threats; it no longer decides which ones exist.
"""

from __future__ import annotations

from collections import defaultdict
from typing import Any, cast

from pydantic import BaseModel, Field, ValidationError

from mirador.agents.analyst import SEVERITY_ORDER, SEVERITY_RUBRIC, extract_json_object
from mirador.agents.base import AgentBase
from mirador.agents.facts import FACT_KINDS, facts_block
from mirador.exceptions import AgentError
from mirador.owasp import OWASP_LLM_TOP10, owasp_codes
from mirador.schemas.models import (
    AgentState,
    DocumentCheck,
    DocumentCheckStatus,
    DocumentEffect,
    DocumentQuote,
    FactKind,
    FindingResult,
    Severity,
    SystemFact,
    ThreatSurface,
)

_SOURCES_PER_AREA = 6
_SUMMARY_CHARS = 250

_EFFECTS = {
    FactKind.CONTROL: DocumentEffect.LOWERS,
    FactKind.NOT_IN_PLACE: DocumentEffect.NEUTRAL,
}


class _Draft(BaseModel):
    name: str
    description: str
    severity: Severity
    severity_reasoning: str = ""
    owasp_category: str | None = None
    weakness_facts: list[str] = Field(min_length=1)
    control_facts: list[str] = Field(default_factory=list)
    attack_vectors: list[str]
    mitigations: list[str]
    sources: list[str] = Field(default_factory=list)


class ModelerAgent(AgentBase):
    """Turns the facts of the document into threats, each tied to its facts."""

    agent_name = "modeler"

    def __init__(self, llm: Any | None = None) -> None:
        super().__init__()
        self._llm = llm

    async def run(self, state: AgentState) -> AgentState:
        """Return the state with ``threat_surfaces``.

        Raises:
            AgentError: When the answer of the model stays unreadable.
        """
        self._log_start(state)
        facts = {f"F{n}": f for n, f in enumerate(state.get("system_facts") or [], start=1)}
        sources = _strongest_sources(state)
        threats = await self._ask(_build_prompt(state, facts, sources), facts, sources, state)

        unused = {k: f for k, f in facts.items() if f in uncovered_gaps(facts.values(), threats)}
        if unused:
            prompt = _build_follow_up(state, facts, sources, threats, unused)
            try:
                threats += await self._ask(prompt, facts, sources, state)
            except AgentError as exc:
                self._logger.warning("follow_up_unreadable", error=str(exc))
        self._logger.info(
            "threats_modelled", threats=len(threats), facts=len(facts), followed_up=len(unused)
        )
        threats.sort(key=lambda t: -SEVERITY_ORDER.index(t.severity))
        return cast(AgentState, {**state, "threat_surfaces": threats})

    async def _ask(
        self,
        prompt: str,
        facts: dict[str, SystemFact],
        sources: dict[str, FindingResult],
        state: AgentState,
    ) -> list[ThreatSurface]:
        llm = self._llm or self._get_llm()
        config = self._invoke_config(state, step="model_threats")
        error = ""
        for _ in range(2):
            try:
                response = await llm.ainvoke(f"{prompt}{error}", config=config)
                answer = extract_json_object(str(getattr(response, "content", response)))
                return [t for d in answer["threats"] if (t := self._threat(d, facts, sources))]
            except Exception as exc:
                error = "\n\nYour last answer could not be read. Return the JSON object only."
                last = exc
        raise AgentError(f"The threats could not be read: {last}") from last

    def _threat(
        self, item: Any, facts: dict[str, SystemFact], sources: dict[str, FindingResult]
    ) -> ThreatSurface | None:
        if isinstance(item, dict) and isinstance(item.get("severity"), str):
            item = {**item, "severity": item["severity"].strip().lower()}
        try:
            draft = _Draft.model_validate(item)
            shown = [facts[k] for k in dict.fromkeys(draft.weakness_facts) if k in facts]
            limits = [facts[k] for k in dict.fromkeys(draft.control_facts) if k in facts]
            if all(f.kind in _EFFECTS for f in shown):
                self._logger.info("threat_without_weakness", threat=draft.name)
                return None
            evidence = [sources[k] for k in dict.fromkeys(draft.sources) if k in sources]
            codes = owasp_codes(draft.owasp_category or "")
            return ThreatSurface(
                name=draft.name,
                description=draft.description,
                severity=draft.severity,
                severity_reasoning=draft.severity_reasoning or None,
                attack_vectors=draft.attack_vectors,
                mitigations=draft.mitigations,
                owasp_category=codes[0] if codes else None,
                evidence=evidence,
                found_in_document=not evidence,
                document_check=DocumentCheck(
                    status=DocumentCheckStatus.DOCUMENTED,
                    previous_severity=draft.severity,
                    reasoning=draft.severity_reasoning or None,
                    quotes=[
                        DocumentQuote(
                            quote=f.quote,
                            page=f.page,
                            section=f.section,
                            effect=_EFFECTS.get(f.kind, DocumentEffect.RAISES),
                        )
                        for f in [*shown, *(f for f in limits if f not in shown)]
                    ],
                ),
            )
        except ValidationError as exc:
            self._logger.warning("threat_unreadable", error=str(exc))
            return None


def uncovered_gaps(facts: Any, threats: list[ThreatSurface]) -> list[SystemFact]:  # noqa: ANN401
    """Return the missing protections of the document that no threat quotes."""
    used = {q.quote for t in threats if t.document_check for q in t.document_check.quotes}
    return [f for f in facts if f.kind is FactKind.GAP and f.quote not in used]


def _strongest_sources(state: AgentState) -> dict[str, FindingResult]:
    """Number the best findings of each research area."""
    area_of = {t.id: t.focus_area for t in state["plan"]}
    areas: dict[Any, list[FindingResult]] = defaultdict(list)
    for finding in sorted(state["findings"], key=lambda f: f.relevance_score, reverse=True):
        areas[area_of.get(finding.task_id)].append(finding)
    best = [f for findings in areas.values() for f in findings[:_SOURCES_PER_AREA]]
    return {f"S{n}": f for n, f in enumerate(best, start=1)}


def _context(
    state: AgentState, facts: dict[str, SystemFact], sources: dict[str, FindingResult]
) -> tuple[str, ...]:
    return (
        "You write the threat model of an AI system.",
        f"System, as the user summed it up:\n{state['target_description']}",
        facts_block({k: f"{f.kind.value}: {f.quote}" for k, f in facts.items()}),
        "Kinds of facts:\n" + "\n".join(f"- {k.value}: {m}" for k, m in FACT_KINDS.items()),
        "Published research, to support a threat and never to invent one:\n"
        + "\n".join(
            f"{k} [{s.source_type.value}] {s.title}: {s.summary[:_SUMMARY_CHARS]}"
            for k, s in sources.items()
        ),
        "OWASP LLM Top 10 categories:\n"
        + "\n".join(f"- {c.code}: {c.name}. {c.summary}" for c in OWASP_LLM_TOP10.values()),
        SEVERITY_RUBRIC,
    )


_RULES = """\
- Start from the facts. Look at each data flow and each access: who can reach what, with \
which rights, and what protects it. A weakness is a fact that lets someone cause damage, or \
that lets a wrong output of the model cause damage.
- One threat per weakness. Two attacks on the same weakness are one threat. Never add a \
threat to fill a category: a well protected system has few.
- Read the controls first. When a control stops the attack, there is no threat. When it only \
limits it, name it and lower the severity.
- State as true only what the facts state. When the document is silent about a protection, \
do not say that it is missing, and do not build a threat on that silence.
- An attack path must be possible for a person who has the access described in the facts.
- sources: only research about the same attack. Leave it empty when none fits.

Return ONLY a JSON object:
{"threats": [{"name": "what can go wrong, in a short title", "description": "two sentences: \
the weakness, then the damage", "owasp_category": "LLM01", "severity": \
"low|medium|high|critical", "severity_reasoning": "one sentence for the owner of the system", \
"weakness_facts": ["F1"], "control_facts": ["F2"], "attack_vectors": ["..."], \
"mitigations": ["..."], "sources": ["S1"]}]}"""


def _build_prompt(
    state: AgentState, facts: dict[str, SystemFact], sources: dict[str, FindingResult]
) -> str:
    return "\n\n".join(
        (
            *_context(state, facts, sources),
            "List the threats that the facts show for this system.",
            _RULES,
        )
    )


def _build_follow_up(
    state: AgentState,
    facts: dict[str, SystemFact],
    sources: dict[str, FindingResult],
    threats: list[ThreatSurface],
    unused: dict[str, SystemFact],
) -> str:
    written = "\n".join(f"- {t.name}: {t.description}" for t in threats) or "- none"
    return "\n\n".join(
        (
            *_context(state, facts, sources),
            f"Threats already written:\n{written}",
            f"No threat uses these facts yet: {', '.join(unused)}. For each, decide whether it "
            "shows a weakness that the threats above do not describe. Return those new threats "
            'only, or {"threats": []}.',
            _RULES,
        )
    )
