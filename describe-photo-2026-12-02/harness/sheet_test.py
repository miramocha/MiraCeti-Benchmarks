"""Character sheet as reference: picture 1 is the sheet, picture 2 the photo. Is the sheet's person in the photo?

Arms: "sheet" (images only) and "sheet+short" (the sheet plus the short description). Same 12 cases as selfid.py,
seeds 1-3. Sheets come from the photo stage's ?sheet=1 mode: white background, no pins, turns the photos don't use.
"""
import base64
import io
import json
import sys
import urllib.request
from pathlib import Path

from PIL import Image

sys.stdout.reconfigure(encoding="utf-8")
SCRATCH = Path(sys.argv[1])
SHEETS = {"her": "describe/sheet-her.png", "him": "describe/sheet-him.png"}
SHORT = {
    "her": "A girl with long dark violet hair, in an open red jacket and a pink skirt.",
    "him": "A young man with short dark hair, in a beige blazer and grey trousers.",
}
PROMPT = (
    "Picture 1 is a reference sheet of one person, shown from the front, the back and both sides. Picture 2 is a "
    "photo. First describe each person in picture 2 in one short line: where they stand in the picture and what they "
    "wear. Then say whether the person from picture 1 is in picture 2, and if so, where they stand (left, middle or "
    "right)."
)
CASES = [
    ("her", "stage-shots-z/face-camera-nopins.png", "alone, center"),
    ("her", "stage-shots-z/face-away-nopins.png", "alone, center, back to camera"),
    ("her", "stage-shots-z/two-people-nopins.png", "right (red), man on the left"),
    ("her", "stage-shots-z/three-people-nopins.png", "middle (red), man left, green right"),
    ("her", "stage-shots-jackets/three-people-nopins.png", "middle (red), green left, blue right"),
    ("her", "stage-shots-z/others-only-nopins.png", "absent (man and green look-alike)"),
    ("her", "stage-shots-jackets/others-only-nopins.png", "absent (green and blue look-alikes)"),
    ("her", "stage-shots-z/no-her-nopins.png", "absent (empty room)"),
    ("him", "stage-shots-z/others-only-nopins.png", "left (beige blazer), green girl right"),
    ("him", "stage-shots-z/three-people-nopins.png", "left (beige blazer)"),
    ("him", "stage-shots-z/face-camera-nopins.png", "absent (red girl alone)"),
    ("him", "stage-shots-jackets/three-people-nopins.png", "absent (three girls)"),
]


def data_url(path: Path) -> str:
    image = Image.open(path).convert("RGB")
    image.thumbnail((1280, 1280))
    out = io.BytesIO()
    image.save(out, "JPEG", quality=85)
    return "data:image/jpeg;base64," + base64.b64encode(out.getvalue()).decode()


rows = []
for arm in ("sheet", "sheet+short"):
    for persona, image_path, expected in CASES:
        text = PROMPT if arm == "sheet" else f"{PROMPT}\n\nThe person in picture 1: {SHORT[persona]}"
        content = [
            {"type": "text", "text": text},
            {"type": "image_url", "image_url": {"url": data_url(SCRATCH / SHEETS[persona])}},
            {"type": "image_url", "image_url": {"url": data_url(SCRATCH / image_path)}},
        ]
        for seed in (1, 2, 3):
            body = {
                "model": "google/gemma-4-e4b", "temperature": 0.6, "max_tokens": 500, "seed": seed,
                "reasoning_effort": "none", "messages": [{"role": "user", "content": content}],
            }
            req = urllib.request.Request(
                "http://127.0.0.1:9977/v1/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"}
            )
            with urllib.request.urlopen(req, timeout=300) as r:
                choice = json.load(r)["choices"][0]
            reply = choice["message"]["content"].strip()
            rows.append({"arm": arm, "persona": persona, "image": image_path, "expected": expected, "seed": seed,
                         "finish": choice.get("finish_reason"), "reply": reply})
            print(f"##### {arm} | {persona} | {image_path} | want {expected} | seed {seed}\n{reply[-300:]}\n", flush=True)
(SCRATCH / "describe/sheet.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), "utf-8")
