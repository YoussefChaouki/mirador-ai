"""Modeler agent: writes the threats of a system that a document describes.

The Analyst writes one threat per research area, which suits a short
description. With a document it filled areas where the system had no weakness:
on three test systems, 25 of 44 threats rested on nothing the document says.

Here the facts come first. The model lists the weaknesses they show, as many as
there are, and names the facts behind each one. Code drops a threat that names
none, then asks once more about the missing protections that no threat used.
Last, the whole list is reviewed at once: a threat stays only when the review
names the fact that shows its weakness, and two threats about one weakness
become one. A dropped threat
leaves its facts unused, and the Critic names those in the report.
Research supports the threats; it no longer decides which ones exist.
"""

from __future__ import annotations

import re
from collections import defaultdict
from typing import Any, Literal, cast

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


class _Verdict(BaseModel):
    threat: str
    weakness: str | None
    verdict: Literal["keep", "unfounded", "duplicate"]
    same_as: str | None = None
    reason: str = ""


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
        written = len(threats)
        threats = await self._review(threats, facts, state)
        self._logger.info(
            "threats_modelled",
            threats=len(threats),
            written=written,
            facts=len(facts),
            followed_up=len(unused),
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

    async def _review(
        self, threats: list[ThreatSurface], facts: dict[str, SystemFact], state: AgentState
    ) -> list[ThreatSurface]:
        """Drop the threats that the facts do not support and merge the repeated ones."""
        if not threats:
            return threats
        named = {f"T{n}": t for n, t in enumerate(threats, start=1)}
        llm = self._llm or self._get_llm()
        try:
            response = await llm.ainvoke(
                _build_review(state, facts, named),
                config=self._invoke_config(state, step="review_threats"),
            )
            answer = extract_json_object(str(getattr(response, "content", response)))
            verdicts = [_Verdict.model_validate(v) for v in answer["verdicts"]]
        except Exception as exc:
            self._logger.warning("review_unreadable", error=str(exc))
            return threats
        kept = dict(named)
        for v in verdicts:
            shown = any(k in facts for k in re.findall(r"F\d+", v.weakness or ""))
            if v.threat not in kept or (v.verdict == "keep" and shown):
                continue
            if v.verdict == "duplicate":
                # A twin that is itself gone would take the weakness with it.
                if v.same_as not in kept or v.same_as == v.threat:
                    continue
                kept[v.same_as] = _with_quotes_of(kept[v.same_as], kept[v.threat])
            dropped = kept.pop(v.threat)
            self._logger.info(
                "threat_dropped", threat=dropped.name, verdict=v.verdict, reason=v.reason
            )
        return list(kept.values())

    def _threat(
        self, item: Any, facts: dict[str, SystemFact], sources: dict[str, FindingResult]
    ) -> ThreatSurface | None:
        if isinstance(item, dict) and isinstance(item.get("severity"), str):
            item = {**item, "severity": item["severity"].strip().lower()}
        try:
            draft = _Draft.model_validate(item)
            shown = [facts[k] for k in dict.fromkeys(draft.weakness_facts) if k in facts]
            limits = [facts[k] for k in dict.fromkeys(draft.control_facts) if k in facts]
            if not shown:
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
                            effect=effect,
                        )
                        for f, effect in [
                            *((f, _exposure(f)) for f in shown),
                            *((f, _limit(f)) for f in limits if f not in shown),
                        ]
                    ],
                ),
            )
        except ValidationError as exc:
            self._logger.warning("threat_unreadable", error=str(exc))
            return None


def _exposure(fact: SystemFact) -> DocumentEffect:
    """A protection never raises a threat on its own. The Reader can say otherwise."""
    protection = fact.kind in (FactKind.CONTROL, FactKind.NOT_IN_PLACE)
    return DocumentEffect.NEUTRAL if protection else DocumentEffect.RAISES


def _limit(fact: SystemFact) -> DocumentEffect:
    """A protection that is only planned limits nothing."""
    planned = fact.kind is FactKind.NOT_IN_PLACE
    return DocumentEffect.NEUTRAL if planned else DocumentEffect.LOWERS


def _with_quotes_of(threat: ThreatSurface, twin: ThreatSurface) -> ThreatSurface:
    """Add the quotes of a repeated threat to the one that stays."""
    assert threat.document_check and twin.document_check  # noqa: S101 - set by _threat
    quotes = threat.document_check.quotes
    known = {q.quote for q in quotes}
    extra = [q for q in twin.document_check.quotes if q.quote not in known]
    check = threat.document_check.model_copy(update={"quotes": [*quotes, *extra]})
    return threat.model_copy(update={"document_check": check})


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
- Start from the facts and follow the data: what enters the model and who wrote it, what the \
system can reach and with which rights, where the output of the model goes, where data is \
kept and who can read it. At each step, look for what protects it. A weakness is a fact that lets someone cause damage, or \
that lets a wrong output of the model cause damage.
- One threat per weakness. Two attacks on the same weakness are one threat. Never add a \
threat to fill a category: a well protected system has few.
- Read the controls first. When a control stops the attack, there is no threat. When it only \
limits it, name it and lower the severity.
- The kinds of facts were set quickly and can be wrong: judge the quote itself.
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


def _build_review(
    state: AgentState, facts: dict[str, SystemFact], threats: dict[str, ThreatSurface]
) -> str:
    def quotes(threat: ThreatSurface) -> str:
        check = threat.document_check
        return " / ".join(
            q.quote
            for q in (check.quotes if check else [])
            if q.effect is not DocumentEffect.LOWERS
        )

    written = "\n\n".join(
        f"{label}. {t.name}\n{t.description}\nAttack: {'; '.join(t.attack_vectors)}\n"
        f"Written from: {quotes(t)}"
        for label, t in threats.items()
    )
    return "\n\n".join(
        (
            "You review the threat model of an AI system before its owner reads it. The owner "
            "knows the system and will reject a threat that is invented or said twice.",
            f"System, as the user summed it up:\n{state['target_description']}",
            facts_block({k: f"{f.kind.value}: {f.quote}" for k, f in facts.items()}),
            f"Threats to review:\n{written}",
            _REVIEW_RULES,
        )
    )


_REVIEW_RULES = """\
For each threat, first look for its weakness: the one fact that, read alone, shows an \
exposure, an excessive right or a missing protection that the attack uses. These are not \
weaknesses:
- a protection or a limit in place, even an imperfect one;
- the mere existence of a component, a user or a kind of data;
- a feature that is only planned or discussed. A protection that is only planned is \
missing today, and that is a weakness;
- what the document does not say.

Then give the verdict.
- keep: you found that fact, and no control in place stops the attack. A control that only \
makes it harder is no reason to drop it.
- unfounded: you found no such fact, or the attack also needs something that no fact \
states, for example a control that fails, a reviewer who is fooled or a flaw in a product.
- duplicate: another threat describes the same weakness, and fixing one would fix both. \
Keep the clearest and give its label in same_as.

Return ONLY a JSON object:
{"verdicts": [{"threat": "T1", "weakness": "F1 or null", "reason": "one short sentence", \
"verdict": "keep|unfounded|duplicate", "same_as": null}]}"""
