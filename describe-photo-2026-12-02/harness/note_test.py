"""First person with a deterministic photo note, as the renderer could send it (like CetiLens's "(Photo note: ...)").

The note says whether she is in the photo and, if so, where she stands, which way she faces, and which side of the
picture is her left. The model only has to describe the others and answer. Persona: the short line as a system
message. No sheet. Seeds 1-3.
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
NOTES = {
    "camera": "(Photo note: you are in this photo, standing in the middle of the picture and facing the camera. "
              "Because you face the camera, your left is the picture's right and your right is the picture's left.)",
    "away": "(Photo note: you are in this photo, standing in the middle of the picture with your back to the camera. "
            "Because your back is to the camera, your left is the picture's left and your right is the picture's right.)",
    None: "(Photo note: you are not in this photo.)",
}
QUESTION = (
    "Who is in this photo? Are you in it? If you are, who is on your left and who is on your right?\n\n"
    "End with these three lines exactly:\nIN PHOTO: yes or no\nMY LEFT: ...\nMY RIGHT: ..."
)
Z, J, C = "stage-shots-z/", "stage-shots-jackets/", "stage-shots-crowd/"
# (image, her facing or None when absent, want her left, want her right)
CASES = [
    (Z + "face-camera-nopins.png", "camera", "nobody", "nobody"),
    (Z + "face-away-nopins.png", "away", "nobody", "nobody"),
    (Z + "three-people-nopins.png", "camera", "green-jacket girl", "man in beige blazer"),
    (J + "three-people-nopins.png", "camera", "blue-jacket girl", "green-jacket girl"),
    (C + "three-people-nopins.png", "camera", "pink bunny girl", "man in beige blazer"),
    (C + "three-people-away-nopins.png", "away", "man in beige blazer", "pink bunny girl"),
    (C + "crowd-nopins.png", "camera", "pink bunny girl (and cyan boy)", "man in beige blazer (and fox girl)"),
    (Z + "others-only-nopins.png", None, "-", "-"),
    (J + "others-only-nopins.png", None, "-", "-"),
    (C + "others-only-nopins.png", None, "-", "-"),
    (Z + "no-her-nopins.png", None, "-", "-"),
    (C + "no-her-nopins.png", None, "-", "-"),
]


def data_url(path: Path) -> str:
    image = Image.open(path).convert("RGB")
    image.thumbnail((1280, 1280))
    out = io.BytesIO()
    image.save(out, "JPEG", quality=85)
    return "data:image/jpeg;base64," + base64.b64encode(out.getvalue()).decode()


out_path = SCRATCH / "describe/note.jsonl"
out_path.write_text("", "utf-8")
for image_path, facing, want_left, want_right in CASES:
    text = f"{NOTES[facing]}\n{QUESTION}"
    content = [{"type": "text", "text": text}, {"type": "image_url", "image_url": {"url": data_url(SCRATCH / image_path)}}]
    for seed in (1, 2, 3):
        body = {
            "model": "google/gemma-4-e4b", "temperature": 0.6, "max_tokens": 600, "seed": seed, "reasoning_effort": "none",
            "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": content}],
        }
        req = urllib.request.Request(
            "http://127.0.0.1:9977/v1/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"}
        )
        with urllib.request.urlopen(req, timeout=300) as r:
            choice = json.load(r)["choices"][0]
        row = {"image": image_path, "facing": facing, "want_left": want_left, "want_right": want_right, "seed": seed,
               "note": NOTES[facing], "finish": choice.get("finish_reason"), "reply": choice["message"]["content"].strip()}
        with out_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
        print(f"{image_path} | seed {seed} | {row['finish']}", flush=True)
