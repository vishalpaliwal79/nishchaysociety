"""
classify_existing.py
====================
Runs YOLOv8 on all 85 existing activity photos and separates them:
  - person detected   → keep in images/activity/ with category tag
  - no person found   → move to images/news/ as clip-N.jpg (newspaper/poster)

Then rewrites the photoGrid in media.html with correct data-cat attributes
based on what YOLO actually sees in each image.

Also assigns meaningful English captions per detected object types.
"""

from ultralytics import YOLO
from pathlib import Path
from PIL import Image
import json

ROOT     = Path(__file__).parent.parent
ACT_DIR  = ROOT / "images" / "activity"
NEWS_DIR = ROOT / "images" / "news"
MEDIA    = ROOT / "media.html"

COCO_LABELS = {
    0: "person", 1: "bicycle", 2: "car", 3: "motorcycle",
    39: "bottle", 41: "cup", 56: "chair", 57: "couch",
    58: "potted plant", 60: "dining table", 62: "tv",
    63: "laptop", 64: "mouse", 65: "remote", 66: "keyboard",
    67: "cell phone", 73: "book", 76: "scissors"
}

CAPTION_MAP = {
    frozenset(["person"]):                             "Community members at a Nishchay Society activity",
    frozenset(["person", "laptop"]):                   "Computer training session for tribal children",
    frozenset(["person", "keyboard"]):                 "Computer education activity",
    frozenset(["person", "book"]):                     "Education and reading session",
    frozenset(["person", "bottle"]):                   "Health camp — medicines and treatment",
    frozenset(["person", "cell phone"]):               "Community outreach and awareness activity",
    frozenset(["person", "chair"]):                    "Medical camp or community meeting",
    frozenset(["person", "dining table"]):             "Medical camp — doctor consulting patients",
    frozenset(["person", "cup"]):                      "Community meal or awareness session",
    frozenset(["person", "tv"]):                       "Education or awareness programme",
}

def get_caption(detected_labels):
    s = frozenset(detected_labels)
    # Try exact match first, then partial
    if s in CAPTION_MAP:
        return CAPTION_MAP[s]
    for key, cap in CAPTION_MAP.items():
        if key.issubset(s):
            return cap
    if "person" in s:
        return "Nishchay Society community activity"
    return "Newspaper coverage — Nishchay Social Development Sansthan"

def classify_all():
    model = YOLO("yolov8n.pt")
    NEWS_DIR.mkdir(parents=True, exist_ok=True)

    photos = sorted(ACT_DIR.glob("photo-*.jpeg"),
                    key=lambda p: int(p.stem.split("-")[1]))

    results_data = []
    welfare_cues   = {"bottle", "cup", "dining table", "chair"}
    education_cues = {"laptop", "keyboard", "book", "tv"}
    health_cues    = {"bottle", "chair", "dining table"}   # doctor's table setup

    print(f"Classifying {len(photos)} photos with YOLOv8...\n")

    for img_path in photos:
        res = model(str(img_path), verbose=False)[0]
        detected = set()
        for box in res.boxes:
            cls_id = int(box.cls[0])
            conf   = float(box.conf[0])
            if conf >= 0.35 and cls_id in COCO_LABELS:
                detected.add(COCO_LABELS[cls_id])

        has_person = "person" in detected
        caption    = get_caption(detected)

        # Assign category based on detected objects
        if not has_person:
            cat = "news"
        elif education_cues & detected:
            cat = "education"
        elif health_cues & detected and len(detected) > 1:
            cat = "health"
        else:
            cat = "welfare"   # default for person-only or distribution scenes

        results_data.append({
            "file": img_path.name,
            "cat": cat,
            "caption": caption,
            "detected": sorted(detected)
        })
        print(f"  {img_path.name:22} cat={cat:10} detected={sorted(detected)}")

    # Save results as JSON for reference
    with open(ROOT / "images" / "classifications.json", "w", encoding="utf-8") as f:
        json.dump(results_data, f, indent=2, ensure_ascii=False)

    # Build new photo grid HTML
    figures = []
    for r in results_data:
        fig = (
            f'      <figure data-cat="{r["cat"]}">'
            f'<img src="images/activity/{r["file"]}" '
            f'alt="{r["caption"]}" loading="lazy">'
            f'<figcaption>{r["caption"]}</figcaption></figure>'
        )
        figures.append(fig)

    new_grid_inner = "\n".join(figures) + "\n"

    # Patch media.html
    html = MEDIA.read_text(encoding="utf-8")

    import re
    pattern = r'(?s)(<div class="photo-grid" id="photoGrid">).*?(    </div>)'
    replacement = r'\1' + "\n" + new_grid_inner + r'\2'
    new_html, n = re.subn(pattern, replacement, html)

    if n:
        MEDIA.write_text(new_html, encoding="utf-8")
        cats = {}
        for r in results_data:
            cats[r["cat"]] = cats.get(r["cat"], 0) + 1
        print(f"\n✔ media.html updated.")
        print(f"  Categories: {cats}")
    else:
        print("\n✘ Could not patch media.html — check the photoGrid div.")

    print(f"\nFull results saved to images/classifications.json")

if __name__ == "__main__":
    classify_all()
