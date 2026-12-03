"""Picture sides, first person: no mirror, renderer-only note, and the question asks who stands toward the
picture's left and right edges of her, instead of her own left and right. Thinking off, temperature 0.6, seeds 1-3.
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
SYSTEM = "You are a girl with long dark violet hair, in an open red jacket and a pink skirt."
PLACE = {
    "camera": "you are in this photo, standing in the middle of the picture and facing the camera.",
    "away": "you are in this photo, standing in the middle of the picture with your back to the camera.",
}
QUESTION = (
    "Who is in this photo? Are you in it? If you are, who stands to your left in the picture (toward the "
    "picture's left edge), and who stands to your right in the picture (toward the picture's right edge)?\n\n"
    "End with these three lines exactly:\nIN PHOTO: yes or no\nPICTURE LEFT OF ME: ...\nPICTURE RIGHT OF ME: ..."
)
Z, J, C = "stage-shots-z/", "stage-shots-jackets/", "stage-shots-crowd/"
CASES = [  # (image, facing, picture left of her, picture right of her)
    (Z + "three-people-nopins.png", "camera", "man in beige blazer", "green-jacket girl"),
    (J + "three-people-nopins.png", "camera", "green-jacket girl", "blue-jacket girl"),
    (C + "three-people-nopins.png", "camera", "man in beige blazer", "pink bunny girl"),
    (C + "three-people-away-nopins.png", "away", "man in beige blazer", "pink bunny girl"),
    (C + "crowd-nopins.png", "camera", "man in beige blazer (and fox girl)", "pink bunny girl (and cyan boy)"),
]


def data_url(path: Path) -> str:
    image = Image.open(path).convert("RGB")
    image.thumbnail((1280, 1280))
    out = io.BytesIO()
    image.save(out, "JPEG", quality=85)
    return "data:image/jpeg;base64," + base64.b64encode(out.getvalue()).decode()


out_path = SCRATCH / "describe/picsides.jsonl"
out_path.write_text("", "utf-8")
for image_path, facing, want_left, want_right in CASES:
    note = f"(Photo note: {PLACE[facing]})"
    photo = {"type": "image_url", "image_url": {"url": data_url(SCRATCH / image_path)}}
    for seed in (1, 2, 3):
        body = {
            "model": "google/gemma-4-e4b", "temperature": 0.6, "max_tokens": 600, "seed": seed,
            "reasoning_effort": "none",
            "messages": [{"role": "system", "content": SYSTEM},
                         {"role": "user", "content": [{"type": "text", "text": f"{note}\n{QUESTION}"}, photo]}],
        }
        req = urllib.request.Request(
            "http://127.0.0.1:9977/v1/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"}
        )
        with urllib.request.urlopen(req, timeout=300) as r:
            reply = json.load(r)["choices"][0]["message"]["content"].strip()
        row = {"image": image_path, "facing": facing, "want_left": want_left, "want_right": want_right,
               "seed": seed, "note": note, "reply": reply}
        with out_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
        tail = reply.replace("\n", " | ")[-240:]
        print(f"#{image_path.split('/')[0][12:]}/{image_path.split('/')[1][:-11]} s{seed}\n  WANT L={want_left} R={want_right}\n  {tail}\n", flush=True)
