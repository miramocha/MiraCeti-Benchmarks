"""Three people, her in the middle: who is on the image's left and right, and who is on HER left and right?

Third person, sheet + short line (the best identification setup). Arms: "no hint" (the model must work out which
way she faces) and "facing hint" (the app states it, as an AR anchor check could). Seeds 1-3.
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
SHEET = "describe/sheet-her.png"
LINE = "A girl with long dark violet hair, in an open red jacket and a pink skirt."
PROMPT = (
    "Picture 1 is a reference sheet of one person, shown from the front, the back and both sides. Picture 2 is a "
    "photo with three people in it, and the person from picture 1 is one of them.{hint}\n\n"
    "1. Briefly describe who stands on the left side of picture 2 and who stands on the right side.\n"
    "2. Say which way the person from picture 1 is facing.\n"
    "3. From her own point of view, who is on her left and who is on her right?\n\n"
    "End with these two lines exactly, each naming a person by what they wear:\n"
    "HER LEFT: ...\nHER RIGHT: ..."
    "\n\nThe person in picture 1: " + LINE
)
HINTS = {"camera": " She is facing the camera.", "away": " She has her back to the camera."}
# (image, facing, image left, image right, her left, her right)
CASES = [
    ("stage-shots-crowd/three-people-nopins.png", "camera", "man in beige blazer", "pink bunny girl",
     "pink bunny girl", "man in beige blazer"),
    ("stage-shots-crowd/three-people-away-nopins.png", "away", "man in beige blazer", "pink bunny girl",
     "man in beige blazer", "pink bunny girl"),
    ("stage-shots-z/three-people-nopins.png", "camera", "man in beige blazer", "green-jacket girl",
     "green-jacket girl", "man in beige blazer"),
    ("stage-shots-jackets/three-people-nopins.png", "camera", "green-jacket girl", "blue-jacket girl",
     "blue-jacket girl", "green-jacket girl"),
]


def data_url(path: Path) -> str:
    image = Image.open(path).convert("RGB")
    image.thumbnail((1280, 1280))
    out = io.BytesIO()
    image.save(out, "JPEG", quality=85)
    return "data:image/jpeg;base64," + base64.b64encode(out.getvalue()).decode()


out_path = SCRATCH / "describe/sides.jsonl"
out_path.write_text("", "utf-8")
sheet = {"type": "image_url", "image_url": {"url": data_url(SCRATCH / SHEET)}}
for arm in ("no hint", "facing hint"):
    for image_path, facing, img_left, img_right, her_left, her_right in CASES:
        hint = HINTS[facing] if arm == "facing hint" else ""
        content = [
            {"type": "text", "text": PROMPT.format(hint=hint)},
            sheet,
            {"type": "image_url", "image_url": {"url": data_url(SCRATCH / image_path)}},
        ]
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
            row = {"arm": arm, "image": image_path, "facing": facing, "image_left": img_left, "image_right": img_right,
                   "her_left": her_left, "her_right": her_right, "seed": seed, "finish": choice.get("finish_reason"),
                   "reply": choice["message"]["content"].strip()}
            with out_path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
            print(f"{arm} | {image_path} | seed {seed} | {row['finish']}", flush=True)
