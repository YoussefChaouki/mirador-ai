"""Word export of a report.

Every style comes from ``template.docx``: open it in Word and change its styles,
header or footer to restyle the export without touching this code.
"""

from __future__ import annotations

import re
from importlib.resources import files
from io import BytesIO

from docx import Document
from docx.document import Document as WordDocument
from docx.opc.constants import RELATIONSHIP_TYPE
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm
from docx.text.paragraph import Paragraph

from mirador.owasp import OWASP_LLM_TOP10, owasp_codes
from mirador.schemas.models import (
    DocumentCheck,
    DocumentCheckStatus,
    DocumentEffect,
    FindingResult,
    Severity,
    SystemDocument,
    ThreatReport,
    ThreatSurface,
)

_SEVERITY_ORDER = list(Severity)  # most severe first
_EFFECTS = {
    DocumentEffect.RAISES: "raises the severity",
    DocumentEffect.LOWERS: "lowers the severity",
    DocumentEffect.NEUTRAL: "for context",
}
_OVERVIEW_WIDTHS = (Cm(8), Cm(2.4), Cm(6))
# Characters that XML forbids, which a model or a source can still emit.
_FORBIDDEN = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]")


def report_to_word(report: ThreatReport) -> bytes:
    """Render a report as a ``.docx`` file."""
    template = files("mirador.export").joinpath("template.docx").read_bytes()
    doc = Document(BytesIO(template))
    doc.core_properties.title = "Threat report"
    doc.core_properties.author = "Mirador"

    surfaces = sorted(report.threat_surfaces, key=lambda s: _SEVERITY_ORDER.index(s.severity))

    doc.add_paragraph("Threat report", style="Title")
    doc.add_paragraph(_clean(report.target_description), style="Subtitle")
    date = f"{report.created_at.day} {report.created_at:%B %Y}"
    doc.add_paragraph(
        f"{date}. {len(surfaces)} {'threat' if len(surfaces) == 1 else 'threats'}. "
        f"{_coverage(report)}".rstrip()
    )
    applicable = report.critic_report.applicable_categories
    left_out = [c.name for c in OWASP_LLM_TOP10.values() if c.code not in applicable]
    if applicable and left_out:
        doc.add_paragraph(f"Not counted, judged not applicable: {', '.join(left_out)}.")
    if report.document:
        _document(doc, report.document)
    if surfaces:
        _overview(doc, surfaces)
    else:
        doc.add_paragraph("No weakness was found. This does not prove that the system is safe.")
    for number, surface in enumerate(surfaces, start=1):
        _surface(doc, number, surface)
    if report.critic_report.gaps:
        doc.add_heading("What the analysis may have missed", level=1)
        _bullets(doc, report.critic_report.gaps)

    out = BytesIO()
    doc.save(out)
    return out.getvalue()


def _coverage(report: ThreatReport) -> str:
    critic = report.critic_report
    if not report.threat_surfaces:
        return ""
    share = f"{int(critic.overall_score * 100 + 0.5)}%"
    if report.document and not critic.applicable_categories:
        return f"{share} of the weak points noted in the document are behind a threat."
    return f"OWASP coverage: {share}."


def _document(doc: WordDocument, document: SystemDocument) -> None:
    doc.add_paragraph(_clean(f"Checked against {document.filename}."))
    if document.withheld:
        pages = sorted({p.page for p in document.withheld if p.page})
        where = f" (page {', '.join(map(str, pages))})" if pages else ""
        doc.add_paragraph(
            f"Warning: this document contains text that reads like orders to an AI{where}. "
            "The analysis did not use it."
        )


def _overview(doc: WordDocument, surfaces: list[ThreatSurface]) -> None:
    table = doc.add_table(rows=1, cols=3, style="Mirador Table")
    for cell, text in zip(table.rows[0].cells, ("Threat", "Severity", "OWASP"), strict=True):
        cell.text = text
    for number, surface in enumerate(surfaces, start=1):
        cells = table.add_row().cells
        cells[0].text = f"{number}. {_clean(surface.name)}"
        cells[1].text = surface.severity.value.capitalize()
        cells[2].text = _owasp(surface)
    table.autofit = False
    for column, width in zip(table.columns, _OVERVIEW_WIDTHS, strict=True):
        column.width = width
        for cell in column.cells:
            cell.width = width


def _surface(doc: WordDocument, number: int, surface: ThreatSurface) -> None:
    doc.add_heading(f"{number}. {_clean(surface.name)}", level=1)
    line = doc.add_paragraph()
    line.add_run(f"{surface.severity.value.capitalize()} severity").bold = True
    if owasp := _owasp(surface):
        line.add_run(f"  {owasp}")
    doc.add_paragraph(_clean(surface.description))
    if surface.document_check:
        _document_check(doc, surface, surface.document_check)
    if surface.severity_reasoning:
        checked = surface.document_check is not None
        doc.add_heading("Before reading the document" if checked else "Why this severity", level=2)
        doc.add_paragraph(_clean(surface.severity_reasoning))
    if surface.attack_vectors:
        doc.add_heading("Attack paths", level=2)
        _bullets(doc, surface.attack_vectors)
    doc.add_heading("Mitigations", level=2)
    _bullets(doc, surface.mitigations)
    if surface.evidence:
        doc.add_heading("Evidence", level=2)
    for finding in surface.evidence:
        _evidence(doc.add_paragraph(style="List Bullet"), finding)


def _document_check(doc: WordDocument, surface: ThreatSurface, check: DocumentCheck) -> None:
    doc.add_heading("What your document says", level=2)
    doc.add_paragraph(_clean(document_verdict(surface, check)))
    for quote in check.quotes:
        place = f"page {quote.page}" if quote.page else quote.section
        note = ", ".join(part for part in (_EFFECTS[quote.effect], place) if part)
        doc.add_paragraph(_clean(f"“{quote.quote}” ({note})"), style="List Bullet")
    if check.missing:
        doc.add_paragraph("Not in the document:")
        _bullets(doc, check.missing)


def document_verdict(surface: ThreatSurface, check: DocumentCheck) -> str:
    """Say in a sentence or two what the document changed."""
    if check.status is DocumentCheckStatus.FAILED:
        return "This threat could not be checked against the document."
    if check.status is DocumentCheckStatus.NOT_DOCUMENTED:
        return "The document says nothing usable about this threat, so its severity is unchanged."
    before, after = check.previous_severity, surface.severity
    change = (
        f"Severity changed from {before.value} to {after.value}."
        if after is not before
        else f"Severity kept at {after.value}."
    )
    return f"{change} {check.reasoning or ''}".strip()


def _bullets(doc: WordDocument, items: list[str]) -> None:
    for item in items:
        doc.add_paragraph(_clean(item), style="List Bullet")


def _evidence(paragraph: Paragraph, finding: FindingResult) -> None:
    title = _clean(finding.title)
    if finding.url and finding.url.startswith(("https://", "http://")):
        _link(paragraph, title, _clean(finding.url))
    else:
        paragraph.add_run(title)
    if finding.identifiers:
        paragraph.add_run(f" ({_clean(', '.join(finding.identifiers))})")


def _link(paragraph: Paragraph, text: str, url: str) -> None:
    """Append a hyperlink, which python-docx cannot create by itself."""
    link = OxmlElement("w:hyperlink")
    link.set(
        qn("r:id"), paragraph.part.relate_to(url, RELATIONSHIP_TYPE.HYPERLINK, is_external=True)
    )
    run = paragraph.add_run(text)
    run.underline = True
    link.append(run._r)
    paragraph._p.append(link)


def _owasp(surface: ThreatSurface) -> str:
    codes = owasp_codes(surface.owasp_category or "")
    return ", ".join(f"{code} {OWASP_LLM_TOP10[code].name}" for code in codes)


def _clean(text: str) -> str:
    return _FORBIDDEN.sub("", text)
