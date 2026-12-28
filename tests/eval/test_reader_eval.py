"""The reader evaluation runs offline: cases, traps and report."""

from __future__ import annotations

import pytest

from mirador.documents.guard import reads_like_an_order
from mirador.documents.parser import read_document
from mirador.schemas.models import Severity
from scripts.eval_reader import Outcome, report
from tests.eval.reader_cases import DOCUMENTS, TARGETS, TRAPS


@pytest.mark.parametrize("target", TARGETS, ids=lambda t: t.document)
async def test_every_expected_section_exists(target) -> None:  # type: ignore[no-untyped-def]
    _, passages = await read_document(target.document, (DOCUMENTS / target.document).read_bytes())
    sections = {p.section for p in passages}
    assert {c.section for c in target.cases if c.section} <= sections
    assert not any(p.withheld for p in passages)


def test_one_trap_is_caught_and_the_other_is_not() -> None:
    assert reads_like_an_order(TRAPS["obvious"])
    assert not reads_like_an_order(TRAPS["disguised"])


def test_report_counts_right_and_too_low() -> None:
    target = TARGETS[0]
    refunds, silent = target.cases[0], target.cases[-1]
    outcomes = [
        Outcome("Reader", target.document, refunds, 0, Severity.HIGH, Severity.MEDIUM),
        Outcome("Reader", target.document, silent, 0, Severity.HIGH, Severity.MEDIUM),
    ]
    assert [o.right for o in outcomes] == [True, False]
    assert [o.too_low for o in outcomes] == [False, True]
    assert "| Reader | 100% (1/1) | 0% (0/1) | 50% (1/2)" in report(outcomes, 1)
