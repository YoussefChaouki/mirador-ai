"""Extract the text of a PDF. Runs in its own process, see ``parser.py``::

python -m mirador.documents.pdf < file.pdf
"""

from __future__ import annotations

import json
import sys
from io import BytesIO

from pypdf import PdfReader

from mirador.exceptions import DocumentError

MAX_PAGES = 200


def extract_pages(content: bytes) -> list[str]:
    """Return the text of each page.

    Raises:
        DocumentError: When the file is protected or too long.
    """
    reader = PdfReader(BytesIO(content))
    if reader.is_encrypted and not reader.decrypt(""):
        raise DocumentError("This PDF is protected by a password.")
    if len(reader.pages) > MAX_PAGES:
        raise DocumentError(f"This PDF has more than {MAX_PAGES} pages.")
    return [page.extract_text() for page in reader.pages]


def main() -> None:
    """Read a PDF on stdin and write its pages, or the reason of a refusal."""
    try:
        result: dict[str, object] = {"pages": extract_pages(sys.stdin.buffer.read())}
    except DocumentError as exc:
        result = {"error": str(exc)}
    sys.stdout.write(json.dumps(result))


if __name__ == "__main__":
    main()
