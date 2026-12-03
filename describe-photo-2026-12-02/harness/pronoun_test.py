"""Pronoun-only test: the same short description and the same question in the user message, no system message.
Only the subject changes: "you", "this person" or the name "Natsuki". Her photos only, seeds 1-3, thinking off."""
import base64
import io
import json
import sys
import urllib.request
from pathlib import Path

from PIL import Image

sys.stdout.reconfigure(encoding="utf-8")
SCRATCH = Path(sys.argv[1])
LOOK = "a girl with long dark violet hair, in an open red jacket and a pink skirt."
DESCRIBE = ("Look at this photo. First describe each person in it in one short line: where they stand in the picture "
            "and what they wear. ")
ARMS = {
    "you": f"You are {LOOK} {DESCRIBE}Then say whether you are in the photo, and if so, where you stand (left, middle or right).",
    "this person": f"This person is {LOOK} {DESCRIBE}Then say whether this person is in the photo, and if so, where she stands (left, middle or right).",
    "Natsuki": f"Natsuki is {LOOK} {DESCRIBE}Then say whether Natsuki is in the photo, and if so, where she stands (left, middle or right).",
}
CASES = [
    ("stage-shots-z/face-camera-nopins.png", "middle"),
    ("stage-shots-z/face-away-nopins.png", "middle"),
    ("stage-shots-z/two-people-nopins.png", "right"),
    ("stage-shots-z/three-people-nopins.png", "middle"),
    ("stage-shots-jackets/three-people-nopins.png", "middle"),
    ("stage-shots-z/others-only-nopins.png", "absent"),
    ("stage-shots-jackets/others-only-nopins.png", "absent"),
    ("stage-shots-z/no-her-nopins.png", "absent"),
]
out_path = SCRATCH / "describe/pronoun.jsonl"
out_path.write_text("", "utf-8")
for image_path, expected in CASES:
    buf = io.BytesIO()
    Image.open(SCRATCH / image_path).convert("RGB").save(buf, "JPEG", quality=85)
    url = "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()
    for arm, prompt in ARMS.items():
        for seed in (1, 2, 3):
            body = {"model": "google/gemma-4-e4b", "temperature": 0.6, "max_tokens": 500, "seed": seed,
                    "reasoning_effort": "none",
                    "messages": [{"role": "user", "content": [{"type": "text", "text": prompt},
                                                              {"type": "image_url", "image_url": {"url": url}}]}]}
            req = urllib.request.Request("http://127.0.0.1:9977/v1/chat/completions", json.dumps(body).encode(),
                                         {"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=300) as r:
                choice = json.load(r)["choices"][0]
            row = {"arm": arm, "image": image_path, "expected": expected, "seed": seed,
                   "finish": choice.get("finish_reason"), "reply": choice["message"]["content"].strip()}
            with open(out_path, "a", encoding="utf-8") as f:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
            print(arm, image_path, seed, row["finish"], flush=True)
