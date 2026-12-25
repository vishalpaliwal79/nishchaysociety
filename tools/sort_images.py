"""
Nishchay Society — Image Sorter & OCR Tool
==========================================
What it does:
  1. Runs YOLOv8 on every image in INPUT_DIR.
     - Images where 'person' is detected  → copied to output/activity/
     - Images with no person (likely newspaper clippings / posters) → output/news/
  2. Runs Tesseract OCR on every news/clipping image to extract Hindi+English text.
  3. Writes a summary CSV  → output/captions.csv  with columns:
        filename | category | ocr_text
  4. Automatically renames files:
        activity images → photo-1.jpeg, photo-2.jpeg …
        news images     → clip-1.jpg,   clip-2.jpg …  (posters: poster-1.jpg …)

Usage:
    python tools/sort_images.py

Requirements:
    pip install ultralytics pillow pytesseract
    Tesseract OCR binary must be installed and on PATH
    (or set TESSERACT_CMD below to its full path)
"""

import os, shutil, csv, re
from pathlib import Path

# ── CONFIG ──────────────────────────────────────────────────────────────────
INPUT_DIR   = Path(__file__).parent.parent / "images" / "unsorted"   # drop all source images here
OUT_ACT     = Path(__file__).parent.parent / "images" / "activity"
OUT_NEWS    = Path(__file__).parent.parent / "images" / "news"
CSV_OUT     = Path(__file__).parent.parent / "images" / "captions.csv"

# Tesseract path — update if yours is different
TESSERACT_CMD = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

# YOLOv8 model (downloads ~6 MB on first run)
YOLO_MODEL  = "yolov8n.pt"

# If an image has a person detected with confidence >= this, it's an activity photo
PERSON_CONF_THRESHOLD = 0.40

# OCR languages: "hin+eng" if Hindi lang data installed, else just "eng"
OCR_LANG = "hin+eng"
# ────────────────────────────────────────────────────────────────────────────

import pytesseract
from PIL import Image

# Point pytesseract at Tesseract binary
if os.path.exists(TESSERACT_CMD):
    pytesseract.pytesseract.tesseract_cmd = TESSERACT_CMD
else:
    # Try common alternate path
    alt = r"C:\Users\paliw\AppData\Local\Programs\Tesseract-OCR\tesseract.exe"
    if os.path.exists(alt):
        pytesseract.pytesseract.tesseract_cmd = alt
    # else rely on PATH

from ultralytics import YOLO

def clean_ocr(text: str) -> str:
    """Remove junk characters, collapse whitespace."""
    text = re.sub(r'[^\u0900-\u097Fa-zA-Z0-9 .,\-:|()\n]', ' ', text)
    text = re.sub(r'[ \t]+', ' ', text)
    text = re.sub(r'\n+', ' | ', text)
    return text.strip()[:300]   # keep first 300 chars for caption

def sort_and_ocr():
    OUT_ACT.mkdir(parents=True, exist_ok=True)
    OUT_NEWS.mkdir(parents=True, exist_ok=True)

    if not INPUT_DIR.exists():
        INPUT_DIR.mkdir(parents=True)
        print(f"Created input folder: {INPUT_DIR}")
        print("Drop your source images there and run this script again.")
        return

    exts = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
    images = [f for f in INPUT_DIR.iterdir() if f.suffix.lower() in exts]

    if not images:
        print(f"No images found in {INPUT_DIR}. Add images and retry.")
        return

    print(f"Loading YOLOv8 model...")
    model = YOLO(YOLO_MODEL)

    activity_files = []
    news_files     = []
    poster_files   = []

    print(f"\nProcessing {len(images)} images...\n")

    for img_path in sorted(images):
        results = model(str(img_path), verbose=False)[0]
        # Check if any 'person' class (class 0 in COCO) detected above threshold
        has_person = False
        for box in results.boxes:
            if int(box.cls[0]) == 0 and float(box.conf[0]) >= PERSON_CONF_THRESHOLD:
                has_person = True
                break

        if has_person:
            activity_files.append(img_path)
            tag = "activity"
        else:
            # Distinguish poster (taller/square) vs newspaper (wider aspect)
            with Image.open(img_path) as im:
                w, h = im.size
            if h >= w * 0.85:   # roughly portrait or square → poster
                poster_files.append(img_path)
                tag = "poster"
            else:
                news_files.append(img_path)
                tag = "news"

        print(f"  [{tag:8}] {img_path.name}")

    # ── Rename and copy activity photos ──
    print(f"\nCopying {len(activity_files)} activity photos...")
    act_counter = len(list(OUT_ACT.glob("photo-*"))) + 1
    act_map = {}
    for src in sorted(activity_files, key=lambda p: p.name):
        dest_name = f"photo-{act_counter}{src.suffix.lower()}"
        dest = OUT_ACT / dest_name
        shutil.copy2(src, dest)
        act_map[dest_name] = src.name
        act_counter += 1

    # ── Rename, copy and OCR news clippings ──
    print(f"Copying & OCR-ing {len(news_files)} news clippings...")
    news_counter = len(list(OUT_NEWS.glob("clip-*"))) + 1
    rows = []

    for src in sorted(news_files, key=lambda p: p.name):
        dest_name = f"clip-{news_counter}.jpg"
        dest = OUT_NEWS / dest_name

        # Convert to JPEG if needed
        with Image.open(src) as im:
            rgb = im.convert("RGB")
            rgb.save(dest, "JPEG", quality=88)

        # OCR
        try:
            raw = pytesseract.image_to_string(dest, lang=OCR_LANG)
        except Exception:
            try:
                raw = pytesseract.image_to_string(dest, lang="eng")
            except Exception as e:
                raw = f"[OCR failed: {e}]"

        caption = clean_ocr(raw)
        rows.append({"filename": dest_name, "category": "news", "ocr_text": caption})
        print(f"  [clip-{news_counter}] {src.name[:40]}...")
        print(f"           OCR: {caption[:80]}...")
        news_counter += 1

    # ── Rename and copy posters ──
    print(f"Copying {len(poster_files)} posters...")
    poster_counter = len(list(OUT_NEWS.glob("poster-*"))) + 1
    for src in sorted(poster_files, key=lambda p: p.name):
        dest_name = f"poster-{poster_counter}.jpg"
        dest = OUT_NEWS / dest_name
        with Image.open(src) as im:
            im.convert("RGB").save(dest, "JPEG", quality=88)

        try:
            raw = pytesseract.image_to_string(dest, lang=OCR_LANG)
        except Exception:
            raw = ""
        caption = clean_ocr(raw)
        rows.append({"filename": dest_name, "category": "poster", "ocr_text": caption})
        poster_counter += 1

    # ── Add activity rows (no OCR needed) ──
    for dest_name, orig_name in act_map.items():
        rows.append({"filename": dest_name, "category": "activity", "ocr_text": orig_name})

    # ── Write CSV ──
    with open(CSV_OUT, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["filename", "category", "ocr_text"])
        writer.writeheader()
        writer.writerows(rows)

    print(f"\n✔ Done!")
    print(f"  Activity photos : {len(activity_files)}  → images/activity/")
    print(f"  News clippings  : {len(news_files)}  → images/news/")
    print(f"  Posters         : {len(poster_files)}  → images/news/")
    print(f"  CSV summary     : {CSV_OUT}")
    print(f"\nNext: run  python tools/update_captions.py  to auto-fill media.html captions.")

if __name__ == "__main__":
    sort_and_ocr()
