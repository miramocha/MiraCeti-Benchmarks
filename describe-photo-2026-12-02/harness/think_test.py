"""No mirror, thinking on, temperature 0. Renderer-only photo note.

Arms: "note" (presence, place, facing) and "note + rule" (adds which side of the picture is her left, as in
note_test.py). Same persona, question and five photos as mirror_test.py. Temperature 0, so one run per case.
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
EFFORT = sys.argv[2] if len(sys.argv) > 2 else "high"
SYSTEM = "You are a girl with long dark violet hair, in an open red jacket and a pink skirt."
PLACE = {
    "camera": "you are in this photo, standing in the middle of the picture and facing the camera.",
    "away": "you are in this photo, standing in the middle of the picture with your back to the camera.",
}
RULE = {
    "camera": " Because you face the camera, your left is the picture's right and your right is the picture's left.",
    "away": " Because your back is to the camera, your left is the picture's left and your right is the picture's right.",
}
QUESTION = (
    "Who is in this photo? Are you in it? If you are, who is on your left and who is on your right?\n\n"
    "End with these three lines exactly:\nIN PHOTO: yes or no\nMY LEFT: ...\nMY RIGHT: ..."
)
Z, J, C = "stage-shots-z/", "stage-shots-jackets/", "stage-shots-crowd/"
CASES = [
    (Z + "three-people-nopins.png", "camera", "green-jacket girl", "man in beige blazer"),
    (J + "three-people-nopins.png", "camera", "blue-jacket girl", "green-jacket girl"),
    (C + "three-people-nopins.png", "camera", "pink bunny girl", "man in beige blazer"),
    (C + "three-people-away-nopins.png", "away", "man in beige blazer", "pink bunny girl"),
    (C + "crowd-nopins.png", "camera", "pink bunny girl (and cyan boy)", "man in beige blazer (and fox girl)"),
]


def data_url(path: Path) -> str:
    image = Image.open(path).convert("RGB")
    image.thumbnail((1280, 1280))
    out = io.BytesIO()
    image.save(out, "JPEG", quality=85)
    return "data:image/jpeg;base64," + base64.b64encode(out.getvalue()).decode()


out_path = SCRATCH / "describe/think.jsonl"
out_path.write_text("", "utf-8")
for arm in ("note", "note + rule"):
    for image_path, facing, want_left, want_right in CASES:
        note = f"(Photo note: {PLACE[facing]}{RULE[facing] if arm == 'note + rule' else ''})"
        photo = {"type": "image_url", "image_url": {"url": data_url(SCRATCH / image_path)}}
        body = {
            "model": "google/gemma-4-e4b", "temperature": 0, "max_tokens": 6000, "seed": 1,
            "reasoning_effort": EFFORT,
            "messages": [{"role": "system", "content": SYSTEM},
                         {"role": "user", "content": [{"type": "text", "text": f"{note}\n{QUESTION}"}, photo]}],
        }
        req = urllib.request.Request(
            "http://127.0.0.1:9977/v1/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"}
        )
        with urllib.request.urlopen(req, timeout=600) as r:
            data = json.load(r)
        choice = data["choices"][0]
        msg = choice["message"]
        row = {"arm": arm, "image": image_path, "facing": facing, "want_left": want_left, "want_right": want_right,
               "note": note, "finish": choice.get("finish_reason"), "reasoning": msg.get("reasoning_content") or msg.get("reasoning") or "",
               "reply": (msg.get("content") or "").strip(), "usage": data.get("usage")}
        with out_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
        tail = row["reply"].replace("\n", " | ")[-260:]
        print(f"#{arm} {image_path.split('/')[0][12:]}/{image_path.split('/')[1][:-11]} {row['finish']} "
              f"think={len(row['reasoning'])}ch\n  WANT L={want_left} R={want_right}\n  {tail}\n", flush=True)
