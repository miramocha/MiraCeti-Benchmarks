"""Third-person matching: is the described person in the photo, and where? Same cases as selfid.py, no persona.

Two personas: "her" (the red-jacket avatar) and "him" (AvatarSample_Z). Each image has an expected answer:
the position of the persona in the image, or "absent". No pins. Three seeds each.
"""
import base64
import io
import json
import sys
import urllib.request
from pathlib import Path

from PIL import Image

sys.stdout.reconfigure(encoding="utf-8")  # replies can hold emoji; -I ignores PYTHONIOENCODING
SCRATCH = Path(sys.argv[1])
APPEARANCE = {
    "her": (
        "A girl with long dark violet hair, worn loose with two small high bunches tied with black ribbons. "
        "She wears an oversized open red jacket over a black crop top, a pink pleated mini skirt, and black chunky sneakers."
    ),
    "him": (
        "A young man with short, messy dark navy hair. He wears an open beige school blazer over a white shirt "
        "with a dark green striped tie, grey checked trousers, and white sneakers."
    ),
}
PROMPT = (
    "Look at this photo. First describe each person in it in one short line: where they stand in the picture and "
    "what they wear. Then say whether the person described below is in the photo, and if so, where they stand "
    "(left, middle or right).\n\nDescribed person: {desc}"
)
# (persona, image, expected): expected is where the persona stands in the image, or "absent".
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

rows = []
for persona, image_path, expected in CASES:
    image = Image.open(SCRATCH / image_path).convert("RGB")
    out = io.BytesIO()
    image.save(out, "JPEG", quality=85)
    url = "data:image/jpeg;base64," + base64.b64encode(out.getvalue()).decode()
    for seed in (1, 2, 3):
        body = {
            "model": "google/gemma-4-e4b", "temperature": 0.6, "max_tokens": 500, "seed": seed, "reasoning_effort": "none",
            "messages": [
                {"role": "user", "content": [
                    {"type": "text", "text": PROMPT.format(desc=APPEARANCE[persona])},
                    {"type": "image_url", "image_url": {"url": url}},
                ]},
            ],
        }
        req = urllib.request.Request(
            "http://127.0.0.1:9977/v1/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"}
        )
        with urllib.request.urlopen(req, timeout=300) as r:
            choice = json.load(r)["choices"][0]
        reply = choice["message"]["content"].strip()
        rows.append({"persona": persona, "image": image_path, "expected": expected, "seed": seed,
                     "finish": choice.get("finish_reason"), "reply": reply})
        print(f"##### {persona} | {image_path} | want {expected} | seed {seed} | {choice.get('finish_reason')}\n{reply}\n", flush=True)
Path(SCRATCH / "describe/match.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), "utf-8")
