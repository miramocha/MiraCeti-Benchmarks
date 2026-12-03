"""Sends stage renders to the chat model with a plain 'describe' prompt and prints the replies."""
import base64, io, json, sys, urllib.request
from pathlib import Path
from PIL import Image

SHOTS = Path(sys.argv[1])
PROMPT = "Describe this photo. Who is in it, what are they wearing, and where is each thing in the picture?"
for name, seed in (("face-image-left", 1), ("face-image-left", 2), ("face-image-left", 3)):
    image = Image.open(SHOTS / f"{name}.png").convert("RGB")
    out = io.BytesIO(); image.save(out, "JPEG", quality=85)
    body = {
        "model": "google/gemma-4-e4b", "temperature": 0.6, "max_tokens": 250, "seed": seed, "reasoning_effort": "none",
        "messages": [{"role": "user", "content": [
            {"type": "text", "text": PROMPT},
            {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + base64.b64encode(out.getvalue()).decode()}},
        ]}],
    }
    req = urllib.request.Request("http://127.0.0.1:9977/v1/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        reply = json.load(r)["choices"][0]["message"]["content"].strip()
    print(f"=== {name} ===\n{reply}\n", flush=True)
