#!/usr/bin/env python3
"""Build the tagged PDF/UA classroom edition from the print HTML source.

Requires the optional PDF build dependencies in requirements-pdf.txt:
  pip install -r requirements-pdf.txt
"""
import os
from pathlib import Path

# Fixed to the publication date so repeat builds are byte-for-byte reproducible.
os.environ.setdefault("SOURCE_DATE_EPOCH", "1798070400")

from weasyprint import HTML

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "scripts" / "milo-print-source.html"
OUTPUT = ROOT / "assets" / "learning" / "milo-and-the-message-map.pdf"


def main() -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    HTML(filename=str(SOURCE), base_url=str(SOURCE.parent)).write_pdf(
        str(OUTPUT),
        pdf_variant="pdf/ua-1",
    )
    print(OUTPUT)


if __name__ == "__main__":
    main()
