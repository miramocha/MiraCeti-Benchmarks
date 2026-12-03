"""Stage 1 schema reliability: list everything in the photo from the picture's left edge to its right edge, as JSON.

No persona. People get fixed-choice appearance fields plus appearance_match (0-100) against a reference line (her
own short description). Objects get shape and color. Every item gets x (0-100 across the picture) and depth
(closer than / level with / farther than the people's line). Code then finds her three ways (renderer x, feature
score, appearance_match) and flips sides. Photos: the -objects renders. Thinking off, temperature 0.6, seeds 1-3.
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
REFERENCE = "A girl with long dark violet hair, in an open red jacket and a pink skirt."
COLORS = ["black", "white", "grey", "brown", "beige", "red", "orange", "yellow", "green", "teal", "blue", "purple",
          "pink", "magenta", "other", "unknown", "n/a"]
PROMPT = (
    "List every person and every object in this photo, in order from the picture's left edge to its right edge. "
    "For each, give x: its horizontal position from 0 (left edge) to 100 (right edge), and depth: whether it is "
    "closer to the camera than the line where the people stand, level with it, or farther away. Give a short label "
    "of at most six words. For people, fill the appearance fields and appearance_match: how well they match the "
    "reference person below, from 0 (not at all) to 100 (certainly the same person). For objects, fill shape and "
    "color, and use n/a for the person fields. Ignore the floor and the wall.\n\n"
    f"Reference person: {REFERENCE}"
)


def enum(*values):
    return {"type": "string", "enum": list(values)}


ITEM = {
    "type": "object",
    "properties": {
        "kind": enum("person", "object"),
        "label": {"type": "string"},
        "x": {"type": "integer", "minimum": 0, "maximum": 100},
        "depth": enum("closer", "level", "farther"),
        "facing": enum("camera", "away", "left", "right", "unknown", "n/a"),
        "hair_color": enum(*COLORS),
        "hair_length": enum("short", "shoulder", "long", "unknown", "n/a"),
        "top_color": enum(*COLORS),
        "top_type": enum("jacket", "blazer", "shirt", "dress", "hoodie", "other", "unknown", "n/a"),
        "bottom_color": enum(*COLORS),
        "bottom_type": enum("skirt", "trousers", "shorts", "dress", "other", "unknown", "n/a"),
        "appearance_match": {"type": "integer", "minimum": 0, "maximum": 100},
        "shape": enum("cube", "pyramid", "sphere", "cylinder", "cone", "torus", "other", "n/a"),
        "color": enum(*COLORS),
    },
    "required": ["kind", "label", "x", "depth", "facing", "hair_color", "hair_length", "top_color", "top_type",
                 "bottom_color", "bottom_type", "appearance_match", "shape", "color"],
    "additionalProperties": False,
}
SCHEMA = {
    "name": "scene_items",
    "strict": True,
    "schema": {"type": "object", "properties": {"items": {"type": "array", "items": ITEM, "maxItems": 14}},
               "required": ["items"], "additionalProperties": False},
}
C = "stage-shots-crowd/"
CASES = ["face-camera", "face-away", "three-people", "three-people-away", "crowd", "others-only", "no-her"]


def data_url(path: Path) -> str:
    image = Image.open(path).convert("RGB")
    out = io.BytesIO()
    image.save(out, "JPEG", quality=85)
    return "data:image/jpeg;base64," + base64.b64encode(out.getvalue()).decode()


out_path = SCRATCH / "describe/schema.jsonl"
out_path.write_text("", "utf-8")
for name in CASES:
    image_path = f"{C}{name}-objects.png"
    truth = json.loads((SCRATCH / f"{C}{name}-objects.json").read_text(encoding="utf-8"))
    photo = {"type": "image_url", "image_url": {"url": data_url(SCRATCH / image_path)}}
    for seed in (1, 2, 3):
        body = {
            "model": "google/gemma-4-e4b", "temperature": 0.6, "max_tokens": 4000, "seed": seed,
            "reasoning_effort": "none",
            "response_format": {"type": "json_schema", "json_schema": SCHEMA},
            "messages": [{"role": "user", "content": [{"type": "text", "text": PROMPT}, photo]}],
        }
        req = urllib.request.Request(
            "http://127.0.0.1:9977/v1/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"}
        )
        with urllib.request.urlopen(req, timeout=600) as r:
            choice = json.load(r)["choices"][0]
        raw = choice["message"]["content"].strip()
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            parsed = None
        row = {"name": name, "image": image_path, "seed": seed, "finish": choice.get("finish_reason"), "truth": truth,
               "raw": raw, "parsed": parsed}
        with out_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
        n = len(parsed["items"]) if parsed else "PARSE FAIL"
        print(f"{name} s{seed} {row['finish']} items={n}", flush=True)
