"""Posed crowd set: is the described person in the photo, and where? Three arms, same prompts as before.

"short": the third-person short line (match_short.py). "sheet": character sheet only (sheet_test.py).
"sheet+short": sheet plus the line. Photos come from stage-shots-crowd (VRMA poses, up to five people, no pins).
The sheets are the old unposed ones, so the pose in the photo never matches the sheet.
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
SHORT = {
    "her": "A girl with long dark violet hair, in an open red jacket and a pink skirt.",
    "him": "A young man with short dark hair, in a beige blazer and grey trousers.",
}
SHEETS = {"her": "describe/sheet-her.png", "him": "describe/sheet-him.png"}
LINE_PROMPT = (
    "Look at this photo. First describe each person in it in one short line: where they stand in the picture and "
    "what they wear. Then say whether the person described below is in the photo, and if so, where they stand "
    "(left, middle or right).\n\nDescribed person: {desc}"
)
SHEET_PROMPT = (
    "Picture 1 is a reference sheet of one person, shown from the front, the back and both sides. Picture 2 is a "
    "photo. First describe each person in picture 2 in one short line: where they stand in the picture and what they "
    "wear. Then say whether the person from picture 1 is in picture 2, and if so, where they stand (left, middle or "
    "right)."
)
D = "stage-shots-crowd/"
CASES = [
    ("her", D + "face-camera-nopins.png", "alone, center, hands on hips"),
    ("her", D + "face-away-nopins.png", "alone, center, back to camera"),
    ("her", D + "two-people-nopins.png", "right (red), man on the left"),
    ("her", D + "three-people-nopins.png", "middle (red), man left, bunny girl right"),
    ("her", D + "crowd-nopins.png", "middle (red), fox girl and man left, bunny girl and cyan boy right"),
    ("her", D + "others-only-nopins.png", "absent (fox girl, man, bunny girl, cyan boy)"),
    ("her", D + "no-her-nopins.png", "absent (empty room)"),
    ("him", D + "crowd-nopins.png", "left (beige blazer, second from left)"),
    ("him", D + "others-only-nopins.png", "left (beige blazer, second from left)"),
    ("him", D + "three-people-nopins.png", "left (beige blazer)"),
    ("him", D + "face-camera-nopins.png", "absent (red girl alone)"),
]


def data_url(path: Path) -> str:
    image = Image.open(path).convert("RGB")
    image.thumbnail((1280, 1280))
    out = io.BytesIO()
    image.save(out, "JPEG", quality=85)
    return "data:image/jpeg;base64," + base64.b64encode(out.getvalue()).decode()


out_path = SCRATCH / "describe/crowd.jsonl"
out_path.write_text("", "utf-8")
for arm in ("short", "sheet", "sheet+short"):
    for persona, image_path, expected in CASES:
        photo = {"type": "image_url", "image_url": {"url": data_url(SCRATCH / image_path)}}
        if arm == "short":
            content = [{"type": "text", "text": LINE_PROMPT.format(desc=SHORT[persona])}, photo]
        else:
            text = SHEET_PROMPT if arm == "sheet" else f"{SHEET_PROMPT}\n\nThe person in picture 1: {SHORT[persona]}"
            sheet = {"type": "image_url", "image_url": {"url": data_url(SCRATCH / SHEETS[persona])}}
            content = [{"type": "text", "text": text}, sheet, photo]
        for seed in (1, 2, 3):
            body = {
                "model": "google/gemma-4-e4b", "temperature": 0.6, "max_tokens": 600, "seed": seed,
                "reasoning_effort": "none", "messages": [{"role": "user", "content": content}],
            }
            req = urllib.request.Request(
                "http://127.0.0.1:9977/v1/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"}
            )
            with urllib.request.urlopen(req, timeout=300) as r:
                choice = json.load(r)["choices"][0]
            row = {"arm": arm, "persona": persona, "image": image_path, "expected": expected, "seed": seed,
                   "finish": choice.get("finish_reason"), "reply": choice["message"]["content"].strip()}
            with out_path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
            print(f"{arm} | {persona} | {image_path} | seed {seed} | {row['finish']}", flush=True)
