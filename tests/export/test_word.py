"""Tests for the Word export."""

from __future__ import annotations

from collections.abc import Callable
from io import BytesIO
from typing import Any

from docx import Document

from mirador.export.word import report_to_word
from mirador.schemas.models import Severity


def _open(content: bytes) -> Any:
    return Document(BytesIO(content))


def _text(doc: Any) -> str:
    return "\n".join(p.text for p in doc.paragraphs)


def test_export_contains_every_surface_with_its_details(
    sample_threat_report: Callable[..., Any],
) -> None:
    report = sample_threat_report()
    doc = _open(report_to_word(report))
    text = _text(doc)

    assert report.target_description in text
    for surface in report.threat_surfaces:
        assert surface.name in text
        assert surface.description in text
        assert all(m in text for m in surface.mitigations)
        assert all(f.title in text for f in surface.evidence)
    assert len(doc.tables[0].rows) == len(report.threat_surfaces) + 1


def test_most_severe_surface_comes_first(sample_threat_report: Callable[..., Any]) -> None:
    report = sample_threat_report()
    first, second, *_ = report.threat_surfaces
    first.severity, second.severity = Severity.LOW, Severity.CRITICAL

    doc = _open(report_to_word(report))

    assert doc.tables[0].rows[1].cells[0].text == f"1. {second.name}"


def test_only_web_addresses_become_links(sample_threat_report: Callable[..., Any]) -> None:
    report = sample_threat_report()
    good, bad = report.threat_surfaces[0], report.threat_surfaces[1]
    good.evidence[0].url = "https://arxiv.org/abs/2401.17606"
    bad.evidence[0].url = "file:///etc/passwd"

    doc = _open(report_to_word(report))

    links = {rel.target_ref for rel in doc.part.rels.values() if rel.is_external}
    assert "https://arxiv.org/abs/2401.17606" in links
    assert "file:///etc/passwd" not in links


def test_forbidden_characters_do_not_break_the_file(
    sample_threat_report: Callable[..., Any],
) -> None:
    report = sample_threat_report()
    report.threat_surfaces[0].name = "Prompt\x00 injection\x0b"

    assert "Prompt injection" in _text(_open(report_to_word(report)))
