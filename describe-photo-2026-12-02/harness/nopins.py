"""Same describe prompt on the no-pin renders: six views, three seeds each, 600 tokens so replies are not cut."""
import base64, io, json, sys, urllib.request
from pathlib import Path
from PIL import Image

SHOTS = Path(sys.argv[1])
PROMPT = "Describe this photo. Who is in it, what are they wearing, and where is each thing in the picture?"
rows = []
for name in ("face-camera", "face-away", "face-image-left", "face-image-right", "two-people", "three-people"):
    image = Image.open(SHOTS / f"{name}-nopins.png").convert("RGB")
    out = io.BytesIO(); image.save(out, "JPEG", quality=85)
    url = "data:image/jpeg;base64," + base64.b64encode(out.getvalue()).decode()
    for seed in (1, 2, 3):
        body = {
            "model": "google/gemma-4-e4b", "temperature": 0.6, "max_tokens": 600, "seed": seed, "reasoning_effort": "none",
            "messages": [{"role": "user", "content": [{"type": "text", "text": PROMPT}, {"type": "image_url", "image_url": {"url": url}}]}],
        }
        req = urllib.request.Request("http://127.0.0.1:9977/v1/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=300) as r:
            choice = json.load(r)["choices"][0]
        rows.append({"view": name, "seed": seed, "finish": choice.get("finish_reason"), "reply": choice["message"]["content"].strip()})
        print(f"{name} seed {seed}: {choice.get('finish_reason')} {len(rows[-1]['reply'])} chars", flush=True)
Path("nopins.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), "utf-8")
