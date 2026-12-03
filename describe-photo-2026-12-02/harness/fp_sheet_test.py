"""First person with a character sheet: picture 1 is a sheet "of you", picture 2 the photo. Are you in it?

Arms: "fp-sheet" (sheet only, no system message) and "fp-sheet+line" (the short line as a system message,
"You are ..."). Both photo sets: the look-alike set (sheet_test.py cases) and the posed crowd (crowd_test.py).
Seeds 1-3.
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
SYSTEM = {
    "her": "You are a girl with long dark violet hair, in an open red jacket and a pink skirt.",
    "him": "You are a young man with short dark hair, in a beige blazer and grey trousers.",
}
PROMPT = (
    "Picture 1 is a reference sheet of you, shown from the front, the back and both sides. Picture 2 is a photo. "
    "First describe each person in picture 2 in one short line: where they stand in the picture and what they wear. "
    "Then say whether you are in picture 2, and if you are, where you stand (left, middle or right)."
)
Z, J, C = "stage-shots-z/", "stage-shots-jackets/", "stage-shots-crowd/"
CASES = [
    ("lookalike", "her", Z + "face-camera-nopins.png", "alone, center"),
    ("lookalike", "her", Z + "face-away-nopins.png", "alone, center, back to camera"),
    ("lookalike", "her", Z + "two-people-nopins.png", "right (red), man on the left"),
    ("lookalike", "her", Z + "three-people-nopins.png", "middle (red), man left, green right"),
    ("lookalike", "her", J + "three-people-nopins.png", "middle (red), green left, blue right"),
    ("lookalike", "her", Z + "others-only-nopins.png", "absent (man and green look-alike)"),
    ("lookalike", "her", J + "others-only-nopins.png", "absent (green and blue look-alikes)"),
    ("lookalike", "her", Z + "no-her-nopins.png", "absent (empty room)"),
    ("lookalike", "him", Z + "others-only-nopins.png", "left (beige blazer), green girl right"),
    ("lookalike", "him", Z + "three-people-nopins.png", "left (beige blazer)"),
    ("lookalike", "him", Z + "face-camera-nopins.png", "absent (red girl alone)"),
    ("lookalike", "him", J + "three-people-nopins.png", "absent (three girls)"),
    ("crowd", "her", C + "face-camera-nopins.png", "alone, center, hands on hips"),
    ("crowd", "her", C + "face-away-nopins.png", "alone, center, back to camera"),
    ("crowd", "her", C + "two-people-nopins.png", "right (red), man on the left"),
    ("crowd", "her", C + "three-people-nopins.png", "middle (red), man left, bunny girl right"),
    ("crowd", "her", C + "crowd-nopins.png", "middle (red), fox girl and man left, bunny girl and cyan boy right"),
    ("crowd", "her", C + "others-only-nopins.png", "absent (fox girl, man, bunny girl, cyan boy)"),
    ("crowd", "her", C + "no-her-nopins.png", "absent (empty room)"),
    ("crowd", "him", C + "crowd-nopins.png", "left (beige blazer, second from left)"),
    ("crowd", "him", C + "others-only-nopins.png", "left (beige blazer, second from left)"),
    ("crowd", "him", C + "three-people-nopins.png", "left (beige blazer)"),
    ("crowd", "him", C + "face-camera-nopins.png", "absent (red girl alone)"),
]


def data_url(path: Path) -> str:
    image = Image.open(path).convert("RGB")
    image.thumbnail((1280, 1280))
    out = io.BytesIO()
    image.save(out, "JPEG", quality=85)
    return "data:image/jpeg;base64," + base64.b64encode(out.getvalue()).decode()


out_path = SCRATCH / "describe/fp-sheet.jsonl"
out_path.write_text("", "utf-8")
for arm in ("fp-sheet", "fp-sheet+line"):
    for photo_set, persona, image_path, expected in CASES:
        content = [
            {"type": "text", "text": PROMPT},
            {"type": "image_url", "image_url": {"url": data_url(SCRATCH / SHEETS[persona])}},
            {"type": "image_url", "image_url": {"url": data_url(SCRATCH / image_path)}},
        ]
        messages = [{"role": "user", "content": content}]
        if arm == "fp-sheet+line":
            messages.insert(0, {"role": "system", "content": SYSTEM[persona]})
        for seed in (1, 2, 3):
            body = {
                "model": "google/gemma-4-e4b", "temperature": 0.6, "max_tokens": 600, "seed": seed,
                "reasoning_effort": "none", "messages": messages,
            }
            req = urllib.request.Request(
                "http://127.0.0.1:9977/v1/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"}
            )
            with urllib.request.urlopen(req, timeout=300) as r:
                choice = json.load(r)["choices"][0]
            row = {"arm": arm, "set": photo_set, "persona": persona, "image": image_path, "expected": expected,
                   "seed": seed, "finish": choice.get("finish_reason"), "reply": choice["message"]["content"].strip()}
            with out_path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
            print(f"{arm} | {persona} | {image_path} | seed {seed} | {row['finish']}", flush=True)
