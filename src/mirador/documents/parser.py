"""Turn an uploaded file into passages that remember where they come from.

A PDF is untrusted input for a complex parser. ``pdf.py`` reads it in a separate
process, without any secret in its environment, and that process is killed when
it takes too long. A hostile file cannot block the API.
"""

from __future__ import annotations

import asyncio
import json
import os
import re
import sys
from pathlib import PurePath

from mirador.documents.guard import clean_text, reads_like_an_order
from mirador.exceptions import DocumentError
from mirador.schemas.models import DocumentPassage

MAX_BYTES = 10 * 1024 * 1024
MAX_PASSAGES = 800
PDF_TIMEOUT_SECONDS = 30.0

_PARSER_ENV = {"PATH", "PYTHONPATH", "LANG", "SYSTEMROOT"}
_TEXT_SUFFIXES = {".md", ".markdown", ".txt"}
_PASSAGE_CHARS = 1000
_OVERLAP_CHARS = 150
_HEADING_CHARS = 60

_HEADING = re.compile(r"^#{1,6}\s+(.+?)\s*#*$")
_SENTENCE_END = re.compile(r"(?<=[.!?;:])\s+|\n+")

Block = tuple[int | None, str | None, str]
"""Page, section and text."""


async def read_document(filename: str, content: bytes) -> tuple[int | None, list[DocumentPassage]]:
    """Return the page count (PDF only) and the passages of a file.

    Raises:
        DocumentError: With a message written for the person who uploaded it.
    """
    suffix = PurePath(filename).suffix.lower()
    if content.startswith(b"%PDF-"):
        pages = await _read_pdf(content)
        page_count: int | None = len(pages)
        blocks: list[Block] = [(n, None, text) for n, text in enumerate(pages, start=1)]
    elif suffix in _TEXT_SUFFIXES:
        try:
            text = content.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise DocumentError("This file is not UTF-8 text.") from exc
        page_count = None
        blocks = _markdown_sections(text)
    else:
        raise DocumentError("Use a PDF, Markdown or text file.")

    passages = [
        DocumentPassage(
            page=page, section=section, content=piece, withheld=reads_like_an_order(piece)
        )
        for page, section, text in blocks
        for piece in split_text(clean_text(text))
    ]
    if not passages:
        raise DocumentError("No text found. A scanned document needs text recognition first.")
    if len(passages) > MAX_PASSAGES:
        raise DocumentError("This document is too long. Keep the parts that describe the system.")
    return page_count, passages


def split_text(text: str) -> list[str]:
    """Cut a text into passages of about 1000 characters, with some overlap.

    The only line breaks left are those that follow a heading.
    """
    units: list[str] = []
    for line, is_heading in _lines(text):
        for sentence in _SENTENCE_END.split(line):
            sentence = re.sub(r"\s+", " ", sentence).strip()
            pieces = range(0, len(sentence), _PASSAGE_CHARS)
            units += [sentence[i : i + _PASSAGE_CHARS] for i in pieces]
        if is_heading:
            units[-1] += "\n"

    passages: list[str] = []
    current: list[str] = []
    for unit in units:
        if current and len(" ".join([*current, unit])) > _PASSAGE_CHARS:
            passages.append(" ".join(current))
            # Repeat the last sentences, so a fact cut in two stays readable.
            tail: list[str] = []
            while current and len(" ".join([current[-1], *tail])) <= _OVERLAP_CHARS:
                tail.insert(0, current.pop())
            current = tail
        current.append(unit)
    if current:
        passages.append(" ".join(current))
    return [p.replace("\n ", "\n").strip() for p in passages]


def _lines(text: str) -> list[tuple[str, bool]]:
    """Return each line, and whether it looks like a heading.

    A PDF gives no structure. A heading is short, has no final punctuation, and
    stands between the end of a sentence and the start of another.
    """
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    result: list[tuple[str, bool]] = []
    after_a_break = True
    for line, following in zip(lines, [*lines, ""][1:], strict=True):
        is_heading = (
            after_a_break
            and len(line) <= _HEADING_CHARS
            and line[0].isupper()
            and line[-1].isalnum()
            and following[:1].isupper()
        )
        result.append((line, is_heading))
        after_a_break = is_heading or line[-1] in ".!?:"
    return result


def _markdown_sections(text: str) -> list[Block]:
    blocks: list[Block] = []
    section: str | None = None
    lines: list[str] = []
    in_code = False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            in_code = not in_code
        heading = None if in_code else _HEADING.match(line)
        if heading:
            blocks.append((None, section, "\n".join(lines)))
            section, lines = clean_text(heading.group(1)), []
        else:
            lines.append(line)
    blocks.append((None, section, "\n".join(lines)))
    return blocks


async def _read_pdf(content: bytes) -> list[str]:
    process = await asyncio.create_subprocess_exec(
        sys.executable,
        "-m",
        "mirador.documents.pdf",
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.DEVNULL,
        env={k: v for k, v in os.environ.items() if k in _PARSER_ENV},
    )
    try:
        out, _ = await asyncio.wait_for(process.communicate(content), PDF_TIMEOUT_SECONDS)
    except TimeoutError as exc:
        raise DocumentError("This PDF takes too long to read.") from exc
    finally:
        if process.returncode is None:
            process.kill()
            await process.wait()
    if process.returncode != 0:
        raise DocumentError("This PDF could not be read.")
    result = json.loads(out)
    if "error" in result:
        raise DocumentError(result["error"])
    return list(result["pages"])
