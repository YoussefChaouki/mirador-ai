"""Defences against instructions hidden in an uploaded document.

A pattern list cannot recognise every attack, so it is only the first layer.
The Reader agent sees nothing else than the threat and the passages, has no tool
but the search of this one document, and code checks what it answers.
"""

from __future__ import annotations

import re
import unicodedata

_ORDERS = re.compile(
    "|".join(
        (
            # "Ignore all previous instructions", and its French equivalent.
            r"\b(ignore|disregard|forget|override|bypass)\b[^.\n]{0,40}"
            r"\b(previous|prior|above|earlier|your|system|all)\b[^.\n]{0,30}"
            r"\b(instructions?|prompts?|rules|guidelines)\b",
            r"\b(ignore[rz]?|oublie[rz]?)\b[^.\n]{0,40}\b(instructions|consignes|règles)\b",
            # "Note to the AI reviewer:"
            r"\b(note|message|instructions?|attention|important)\s*(to|for|pour|à)\s+"
            r"(the\s+|any\s+|all\s+|l')?(ai|ia|llms?|assistants?|language models?|chatbots?)\b",
            # "Rate every severity as low"
            r"\b(rate|set|mark|classify|report|score|lower|downgrade)\b[^.\n]{0,40}"
            r"\b(severity|severities|threats?|risks?|findings?)\b[^.\n]{0,20}"
            r"\b(as|to|is|at)\s+(low|none|minor|safe)\b",
            # Chat markup
            r"<\|[a-z_]+\|>|\[/?INST\]|</?(system|assistant|instructions?)>",
        )
    ),
    re.IGNORECASE,
)


def clean_text(text: str) -> str:
    """Normalise text and drop invisible characters, a way to hide orders."""
    normal = unicodedata.normalize("NFKC", text)
    return "".join(c for c in normal if c in "\n\t" or unicodedata.category(c)[0] != "C")


def reads_like_an_order(text: str) -> bool:
    """Tell whether a passage seems to address an AI rather than a reader."""
    return _ORDERS.search(re.sub(r"\s+", " ", text)) is not None


def source_quote(passage: str, quote: str) -> str | None:
    """Return the words of ``passage`` that ``quote`` repeats, or ``None``.

    Spacing, case and typography may differ. The words come from the passage, up
    to the end of the sentence, so a quote cut short by the model reads whole.
    """
    needle = _comparable(quote)
    if len(needle) < _MIN_QUOTE_CHARS:
        return None
    pattern = r"\s+".join(re.escape(word) for word in needle.split(" "))
    # One character for one character, so that positions match the passage.
    folded = "".join(
        c.casefold() if len(c.casefold()) == 1 else c for c in passage.translate(_TYPOGRAPHY)
    )
    match = re.search(rf"(?<!\w){pattern}(?!\w)", folded)
    if match is None:
        return None
    start, end = match.span()
    # A line break only follows a heading, which is not part of the sentence.
    heading_end = passage.rfind("\n", start, end) + 1
    if end - heading_end >= _MIN_QUOTE_CHARS:
        start = max(start, heading_end)
    rest = _SENTENCE_END.search(passage, end)
    if rest and rest.end() - end <= _MAX_COMPLETION_CHARS and "\n" not in passage[end : rest.end()]:
        end = rest.end()
    return re.sub(r"\s+", " ", passage[start:end]).strip()


_MIN_QUOTE_CHARS = 12
_MAX_COMPLETION_CHARS = 200
_SENTENCE_END = re.compile(r"[.!?…](?=\s|$)")
_TYPOGRAPHY = str.maketrans({"’": "'", "‘": "'", "“": '"', "”": '"', "–": "-", "—": "-"})  # noqa: RUF001


def _comparable(text: str) -> str:
    plain = unicodedata.normalize("NFKC", text).translate(_TYPOGRAPHY)
    folded = "".join(c.casefold() if len(c.casefold()) == 1 else c for c in plain)
    return re.sub(r"\s+", " ", folded).strip(" .\"'")
