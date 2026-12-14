"""Two stages, sides flipped in code.

Stage 1: no persona, photo only, asked about the person in the middle; the reply is constrained by a JSON schema (LM Studio response_format):
the people toward the picture's left and right edges of her, nearest first.
Code: flip those lists into her own left and right from the renderer's facing (camera: swap; back turned: keep).
Stage 2: persona chat; the note adds what she saw in stage 1, already flipped, and the user asks who is on her
left and right. Thinking off, temperature 0.6, seeds 1-3.
"""
import argparse
import base64
import io
import json
import sys
import urllib.request
from pathlib import Path

from PIL import Image

sys.stdout.reconfigure(encoding="utf-8")
parser = argparse.ArgumentParser(formatter_class=argparse.ArgumentDefaultsHelpFormatter)
parser.add_argument("scratch", type=Path)
parser.add_argument("--base-url", default="http://127.0.0.1:9977/v1", help="OpenAI-compatible API base URL")
parser.add_argument("--model", default="google/gemma-4-e4b", help="Model id")
args = parser.parse_args()
SCRATCH = args.scratch
SYSTEM = "You are a girl with long dark violet hair, in an open red jacket and a pink skirt."
PLACE = {
    "camera": "you are in this photo, standing in the middle of the picture and facing the camera.",
    "away": "you are in this photo, standing in the middle of the picture with your back to the camera.",
}
STAGE1 = (
    "Someone stands in the middle of this picture. List the people who stand toward the picture's left edge from "
    "that middle person, and the people toward the picture's right edge, nearest first. Do not list the middle "
    "person. Give each person as a short phrase of at most eight words, such as \"boy in a grey hoodie\"."
)
SCHEMA = {
    "name": "picture_sides",
    "strict": True,
    "schema": {
        "type": "object",
        "properties": {
            "picture_left": {"type": "array", "items": {"type": "string"}},
            "picture_right": {"type": "array", "items": {"type": "string"}},
        },
        "required": ["picture_left", "picture_right"],
        "additionalProperties": False,
    },
}
STAGE2 = "Who is on your left and who is on your right in this photo?"
Z, J, C = "stage-shots-z/", "stage-shots-jackets/", "stage-shots-crowd/"
CASES = [  # (image, facing, her left, her right)
    (Z + "three-people-nopins.png", "camera", "green-jacket girl", "man in beige blazer"),
    (J + "three-people-nopins.png", "camera", "blue-jacket girl", "green-jacket girl"),
    (C + "three-people-nopins.png", "camera", "pink bunny girl", "man in beige blazer"),
    (C + "three-people-away-nopins.png", "away", "man in beige blazer", "pink bunny girl"),
    (C + "crowd-nopins.png", "camera", "pink bunny girl, then cyan boy", "man in beige blazer, then fox girl"),
]


def data_url(path: Path) -> str:
    image = Image.open(path).convert("RGB")
    image.thumbnail((1280, 1280))
    out = io.BytesIO()
    image.save(out, "JPEG", quality=85)
    return "data:image/jpeg;base64," + base64.b64encode(out.getvalue()).decode()


def chat(messages, seed, schema=None):
    body = {"model": args.model, "temperature": 0.6, "max_tokens": 1500, "seed": seed,
            "reasoning_effort": "none", "messages": messages}
    if schema:
        body["response_format"] = {"type": "json_schema", "json_schema": schema}
    req = urllib.request.Request(
        f"{args.base_url.rstrip('/')}/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=300) as r:
        return json.load(r)["choices"][0]["message"]["content"].strip()


def people(items):
    return "; ".join(items) if items else "nobody"


out_path = SCRATCH / "describe/json.jsonl"
out_path.write_text("", "utf-8")
for image_path, facing, want_left, want_right in CASES:
    note = f"(Photo note: {PLACE[facing]})"
    photo = {"type": "image_url", "image_url": {"url": data_url(SCRATCH / image_path)}}
    for seed in (1, 2, 3):
        raw = chat([{"role": "user", "content": [{"type": "text", "text": STAGE1}, photo]}], seed, SCHEMA)
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            parsed = None
        if parsed:
            pic_left, pic_right = parsed["picture_left"], parsed["picture_right"]
            her_left, her_right = (pic_right, pic_left) if facing == "camera" else (pic_left, pic_right)
            note2 = (f"(Photo note: {PLACE[facing]} You looked at the photo: on your left, {people(her_left)}; "
                     f"on your right, {people(her_right)}.)")
            reply = chat([{"role": "system", "content": SYSTEM},
                          {"role": "user", "content": [{"type": "text", "text": f"{note2}\n{STAGE2}"}, photo]}], seed)
        else:
            her_left = her_right = None
            note2 = reply = ""
        row = {"image": image_path, "facing": facing, "want_left": want_left, "want_right": want_right, "seed": seed,
               "stage1_raw": raw, "parsed": parsed, "her_left": her_left, "her_right": her_right, "note2": note2,
               "reply": reply}
        with out_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
        print(f"#{image_path.split('/')[0][12:]}/{image_path.split('/')[1][:-11]} s{seed} {facing}\n"
              f"  WANT L={want_left} | R={want_right}\n  JSON {raw}\n"
              f"  stage2: {reply.replace(chr(10), ' | ')[-260:]}\n", flush=True)
