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


def contains_quote(passage: str, quote: str) -> bool:
    """Tell whether ``quote`` is in ``passage``, whatever the spacing and case."""
    needle = _comparable(quote)
    return len(needle) >= _MIN_QUOTE_CHARS and needle in _comparable(passage)


_MIN_QUOTE_CHARS = 12
_TYPOGRAPHY = str.maketrans({"’": "'", "‘": "'", "“": '"', "”": '"', "–": "-", "—": "-"})  # noqa: RUF001


def _comparable(text: str) -> str:
    plain = unicodedata.normalize("NFKC", text).translate(_TYPOGRAPHY).casefold()
    return re.sub(r"\s+", " ", plain).strip(" .\"'")
