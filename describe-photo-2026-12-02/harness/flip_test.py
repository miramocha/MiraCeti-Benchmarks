"""Two steps, with the left/right flip done in code.

Step 1 (vision, no persona): who stands on the picture's left and right of the middle person, nearest first.
Code: map picture sides to her sides from her facing (the renderer knows it): facing the camera swaps them,
back turned keeps them.
Step 2 (persona chat): a photo note that names who is on her left and right, then "who is on your left and right?".
Seeds 1-3.
"""
import base64
import io
import json
import re
import sys
import urllib.request
from pathlib import Path

from PIL import Image

sys.stdout.reconfigure(encoding="utf-8")
SCRATCH = Path(sys.argv[1])
SYSTEM = "You are a girl with long dark violet hair, in an open red jacket and a pink skirt."
STEP1 = (
    "Someone stands in the middle of this picture. Describe, by what they wear, everyone who stands to the "
    "picture's left of that middle person, and everyone to the picture's right of them, nearest first.\n\n"
    "End with these two lines exactly (write 'nobody' if there is no one):\nPICTURE LEFT: ...\nPICTURE RIGHT: ..."
)
FACING_WORDS = {"camera": "facing the camera", "away": "with your back to the camera"}
STEP2 = "Who is on your left and who is on your right in this photo?"
Z, J, C = "stage-shots-z/", "stage-shots-jackets/", "stage-shots-crowd/"
# (image, facing, picture left of her, picture right of her)
CASES = [
    (Z + "three-people-nopins.png", "camera", "man in beige blazer", "green-jacket girl"),
    (J + "three-people-nopins.png", "camera", "green-jacket girl", "blue-jacket girl"),
    (C + "three-people-nopins.png", "camera", "man in beige blazer", "pink bunny girl"),
    (C + "three-people-away-nopins.png", "away", "man in beige blazer", "pink bunny girl"),
    (C + "crowd-nopins.png", "camera", "man in beige blazer, then fox girl", "pink bunny girl, then cyan boy"),
]


def data_url(path: Path) -> str:
    image = Image.open(path).convert("RGB")
    image.thumbnail((1280, 1280))
    out = io.BytesIO()
    image.save(out, "JPEG", quality=85)
    return "data:image/jpeg;base64," + base64.b64encode(out.getvalue()).decode()


def chat(messages, seed):
    body = {"model": "google/gemma-4-e4b", "temperature": 0.6, "max_tokens": 500, "seed": seed,
            "reasoning_effort": "none", "messages": messages}
    req = urllib.request.Request(
        "http://127.0.0.1:9977/v1/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=300) as r:
        return json.load(r)["choices"][0]["message"]["content"].strip()


def line(reply, label):
    found = re.findall(rf"{label}:\s*(.+)", reply, flags=re.I)
    return found[-1].strip(" .*") if found else "?"


out_path = SCRATCH / "describe/flip.jsonl"
out_path.write_text("", "utf-8")
for image_path, facing, want_pic_left, want_pic_right in CASES:
    photo = {"type": "image_url", "image_url": {"url": data_url(SCRATCH / image_path)}}
    for seed in (1, 2, 3):
        step1 = chat([{"role": "user", "content": [{"type": "text", "text": STEP1}, photo]}], seed)
        pic_left, pic_right = line(step1, "PICTURE LEFT"), line(step1, "PICTURE RIGHT")
        her_left, her_right = (pic_right, pic_left) if facing == "camera" else (pic_left, pic_right)
        note = (f"(Photo note: you are in this photo, standing in the middle of the picture {FACING_WORDS[facing]}. "
                f"On your left: {her_left}. On your right: {her_right}.)")
        step2 = chat([
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": [{"type": "text", "text": f"{note}\n{STEP2}"}, photo]},
        ], seed)
        row = {"image": image_path, "facing": facing, "want_pic_left": want_pic_left, "want_pic_right": want_pic_right,
               "seed": seed, "step1": step1, "pic_left": pic_left, "pic_right": pic_right, "note": note, "step2": step2}
        with out_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
        print(f"#{image_path} s{seed} {facing}\n  want L={want_pic_left} | R={want_pic_right}\n"
              f"  got  L={pic_left} | R={pic_right}\n  step2: {step2[-300:]!r}\n", flush=True)
