"""Tests for the reading of uploaded documents."""

from __future__ import annotations

import asyncio
from collections.abc import Callable

import pytest

from mirador.documents import parser, pdf
from mirador.documents.parser import read_document, split_text
from mirador.exceptions import DocumentError


async def test_pdf_passages_know_their_page(make_pdf: Callable[[list[str]], bytes]) -> None:
    content = make_pdf(["The chatbot is public.", "Refunds need a human approval."])

    page_count, passages = await read_document("design.pdf", content)

    assert page_count == 2
    assert [(p.page, p.content) for p in passages] == [
        (1, "The chatbot is public."),
        (2, "Refunds need a human approval."),
    ]


async def test_markdown_passages_know_their_section() -> None:
    text = "Intro.\n\n# Access\nStaff sign in with SSO.\n```\n# not a heading\n```\n## Logs\nKept."

    page_count, passages = await read_document("design.md", text.encode())

    assert page_count is None
    assert [p.section for p in passages] == [None, "Access", "Logs"]
    assert "# not a heading" in passages[1].content


@pytest.mark.parametrize(
    ("name", "content", "message"),
    [
        ("slides.pptx", b"PK\x03\x04", "Use a PDF"),
        ("notes.txt", b"\xff\xfe\x00", "not UTF-8"),
        ("empty.md", b"  \n ", "No text found"),
        ("broken.pdf", b"%PDF-1.4\nnothing useful", "could not be read"),
        ("long.txt", b"A sentence of the document. " * 60_000, "too long"),
    ],
)
async def test_unusable_files_are_explained(name: str, content: bytes, message: str) -> None:
    with pytest.raises(DocumentError, match=message):
        await read_document(name, content)


async def test_scanned_pdf_is_explained(make_pdf: Callable[[list[str]], bytes]) -> None:
    with pytest.raises(DocumentError, match="No text found"):
        await read_document("scan.pdf", make_pdf([""]))


def test_pdf_page_limit(
    make_pdf: Callable[[list[str]], bytes], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(pdf, "MAX_PAGES", 1)
    with pytest.raises(DocumentError, match="more than 1 pages"):
        pdf.extract_pages(make_pdf(["a", "b"]))


async def test_slow_pdf_is_stopped(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(parser, "PDF_TIMEOUT_SECONDS", 0.01)
    with pytest.raises(DocumentError, match="too long to read"):
        await asyncio.wait_for(read_document("slow.pdf", b"%PDF-1.4\n"), 5)


async def test_the_pdf_process_gets_no_secret(
    monkeypatch: pytest.MonkeyPatch, make_pdf: Callable[[list[str]], bytes]
) -> None:
    seen: dict[str, str] = {}
    real = asyncio.create_subprocess_exec

    async def spy(*args: str, **kwargs: object) -> asyncio.subprocess.Process:
        seen.update(kwargs["env"])  # type: ignore[call-overload]
        return await real(*args, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(asyncio, "create_subprocess_exec", spy)
    monkeypatch.setenv("OPENAI_API_KEY", "sk-secret")
    await read_document("a.pdf", make_pdf(["Some text."]))

    assert "PATH" in seen
    assert "OPENAI_API_KEY" not in seen


def test_split_keeps_every_sentence_and_overlaps() -> None:
    sentences = [f"Sentence number {i} describes one component of the system." for i in range(60)]

    passages = split_text(" ".join(sentences))

    assert len(passages) > 2
    assert all(len(p) <= 1000 for p in passages)
    assert all(any(s in p for p in passages) for s in sentences)
    assert passages[1].split(". ")[0] in passages[0]


def test_split_cuts_text_without_sentences() -> None:
    assert [len(p) for p in split_text("x" * 2500)] == [1000, 1000, 500]


def test_only_headings_keep_their_line_break() -> None:
    page = "Data and access\nSearch index\nAll files share one index. The\nsearch has no filter.\n"
    assert split_text(page) == [
        "Data and access\nSearch index\nAll files share one index. The search has no filter."
    ]
