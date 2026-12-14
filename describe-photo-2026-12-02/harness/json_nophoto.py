"""Stage 2 again without the photo: same flipped notes as json.jsonl, text only. Seeds 1-3, thinking off."""
import argparse
import json
import sys
import urllib.request
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
parser = argparse.ArgumentParser(formatter_class=argparse.ArgumentDefaultsHelpFormatter)
parser.add_argument("--base-url", default="http://127.0.0.1:9977/v1", help="OpenAI-compatible API base URL")
parser.add_argument("--model", default="google/gemma-4-e4b", help="Model id")
args = parser.parse_args()
SYSTEM = "You are a girl with long dark violet hair, in an open red jacket and a pink skirt."
STAGE2 = "Who is on your left and who is on your right in this photo?"
rows = [json.loads(line) for line in open("json.jsonl", encoding="utf-8")]
out = []
for row in rows:
    body = {"model": args.model, "temperature": 0.6, "max_tokens": 400, "seed": row["seed"],
            "reasoning_effort": "none",
            "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": f"{row['note2']}\n{STAGE2}"}]}
    req = urllib.request.Request(f"{args.base_url.rstrip('/')}/chat/completions", json.dumps(body).encode(),
                                 {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        reply = json.load(r)["choices"][0]["message"]["content"].strip()
    out.append({**row, "reply_nophoto": reply})
    print(f"{row['image'].split('/')[1][:-11]} s{row['seed']} L={row['her_left']} R={row['her_right']}\n  {reply.replace(chr(10), ' | ')[-220:]}\n")
Path("json.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in out), "utf-8")
