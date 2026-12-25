"""
update_captions.py
==================
Reads images/captions.csv (produced by sort_images.py) and patches
media.html so every news clipping card shows the real OCR headline
instead of the placeholder text.

Usage:
    python tools/update_captions.py
"""

import csv, re
from pathlib import Path

CSV_PATH   = Path(__file__).parent.parent / "images" / "captions.csv"
MEDIA_HTML = Path(__file__).parent.parent / "media.html"

def first_line(text: str, max_len: int = 120) -> str:
    """Return first meaningful line from OCR text."""
    for line in text.split("|"):
        line = line.strip()
        if len(line) > 8:
            return line[:max_len]
    return text[:max_len]

def run():
    if not CSV_PATH.exists():
        print(f"captions.csv not found at {CSV_PATH}. Run sort_images.py first.")
        return

    rows = {}
    with open(CSV_PATH, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            rows[row["filename"]] = row

    html = MEDIA_HTML.read_text(encoding="utf-8")

    updated = 0
    for fname, row in rows.items():
        if row["category"] not in ("news", "poster"):
            continue
        ocr = first_line(row["ocr_text"])
        if not ocr or len(ocr) < 5:
            continue

        # Find the clipping card that references this filename and patch its <p> caption
        pattern = (
            r'(<div class="clipping-card"[^>]*onclick="openLB\(\'' +
            re.escape(f"images/news/{fname}") +
            r'\'\)">[^<]*<img[^>]*>[^<]*<div class="clipping-body">[^<]*'
            r'<div class="news-meta">[^<]*</div>[^<]*<p>)([^<]*)(</p>)'
        )
        replacement = r'\g<1>' + ocr.replace('\\', '\\\\') + r'\g<3>'
        new_html, n = re.subn(pattern, replacement, html, flags=re.DOTALL)
        if n:
            html = new_html
            updated += 1
            print(f"  Updated {fname}: {ocr[:60]}...")

    MEDIA_HTML.write_text(html, encoding="utf-8")
    print(f"\n✔ Updated {updated} captions in media.html")

if __name__ == "__main__":
    run()
