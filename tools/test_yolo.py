from ultralytics import YOLO
from pathlib import Path

model = YOLO("yolov8n.pt")
img_dir = Path(r"c:\Users\paliw\Desktop\ngo\images\activity")
imgs = sorted(img_dir.glob("photo-*.jpeg"))[:8]

person_count = 0
no_person = 0
for img in imgs:
    results = model(str(img), verbose=False)[0]
    has_person = any(int(b.cls[0]) == 0 and float(b.conf[0]) >= 0.4 for b in results.boxes)
    tag = "PERSON" if has_person else "no-person"
    print(f"  {img.name:22} -> {tag}")
    if has_person:
        person_count += 1
    else:
        no_person += 1

print(f"\nResult: {person_count} activity | {no_person} non-person out of {len(imgs)} tested")
