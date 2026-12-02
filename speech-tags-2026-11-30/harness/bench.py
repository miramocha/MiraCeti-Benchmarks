"""Speech-tag bench: how often does a plain chat reply use a bracket tag that is not on the persona's list?

Builds each turn with CetiMind's build_prompt and the Natsuki card, then sends it with thinking off.
Arms:
  current  SPEECH_TAG_NOTE as shipped.
  noinvent SPEECH_TAG_NOTE plus "Do not invent other tags.", the sentence the card had before the list moved
           into the note.
  sounds   SPEECH_TAG_NOTE plus "Each tag is a sound the voice makes. Never put a facial expression, a gesture, or
           an action in brackets."
A tag counts as invented when, lowercased with spaces and hyphens turned into underscores, it is not on the card's
list, so [throat clearing] matches throat_clearing.
History:
  clean    no earlier lines.
  tainted  two earlier assistant lines, one opening with [smiling]. The store strips only listed tags, so an
           invented one stays in history.
Run from anywhere:
    uv run --project "$CETIMIND_DIR" python harness/bench.py --out run-qwen3.5-4b
CETIMIND_DIR is the CetiMind checkout; --persona defaults to the card there.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.request
from dataclasses import replace
from datetime import datetime
from pathlib import Path

from cetimind.app.persona import load_persona
from cetimind.core import prompt
from cetimind.core.instructions import SPEECH_TAG_NOTE
from cetimind.core.model import ChatMessage
from cetimind.core.prompt import PromptContext, build_prompt

NOTES = {
    "current": SPEECH_TAG_NOTE,
    "noinvent": SPEECH_TAG_NOTE + " Do not invent other tags.",
    "sounds": SPEECH_TAG_NOTE
    + " Each tag is a sound the voice makes. Never put a facial expression, a gesture, or an action in brackets.",
}

LINES = (
    "good afternoon",
    "I'm back!",
    "ugh, I'm so tired today",
    "I finally fixed that bug!",
    "what should I eat for dinner?",
    "do you like rainy days?",
    "tell me a joke",
    "I got a bit of a cold",
    "my code review went great",
    "I'm going to take a nap",
    "you're cute when you tease me",
    "guess what I bought today",
)

HISTORIES = {
    "clean": (),
    "tainted": (
        ChatMessage("user", "hey"),
        ChatMessage("assistant", "[smiling] Hey senpai, back already?"),
        ChatMessage("user", "yeah, just grabbed coffee"),
        ChatMessage("assistant", "[laughter] Figures. Don't spill it on the keyboard."),
    ),
}

TAG = re.compile(r"\[([^\[\]\n]{1,40})\]")



def normalize(tag: str) -> str:
    """A tag as the card spells it: lowercase, with spaces and hyphens as underscores."""
    return re.sub(r"[\s\-]+", "_", tag.strip().lower())


def ask(args: argparse.Namespace, messages) -> str:
    body = {
        "model": args.model,
        "messages": [{"role": message.role, "content": message.content} for message in messages],
        "temperature": args.temperature,
        "max_tokens": 300,
        "reasoning_effort": "none",
    }
    request = urllib.request.Request(
        f"{args.base_url.rstrip('/')}/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(request, timeout=180) as response:
        return str(json.load(response)["choices"][0]["message"]["content"]).strip()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--model", default="qwen3.5-4b")
    parser.add_argument("--base-url", default="http://127.0.0.1:9977/v1")
    parser.add_argument("--persona", type=Path, default=Path(os.environ.get("CETIMIND_DIR", "CetiMind"), "personas/natsuki.toml"))
    parser.add_argument("--user", default="Mira")
    parser.add_argument("--temperature", type=float, default=0.6)
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--arms", nargs="*", default=list(NOTES))
    parser.add_argument("--histories", nargs="*", default=list(HISTORIES))
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--tags", nargs="*", help="replace the card's speech_tags (e.g. give Ceti Natsuki's list)")
    args = parser.parse_args()
    persona = load_persona(args.persona)
    if args.tags is not None:
        persona = replace(persona, speech_tags=tuple(args.tags))
    allowed = {normalize(tag) for tag in persona.speech_tags}
    rows = []
    for arm in args.arms:
        prompt.SPEECH_TAG_NOTE = NOTES[arm]  # speech_tag_note reads the module global
        for history in args.histories:
            context = PromptContext(user_name=args.user, now=datetime.now().astimezone(), history=HISTORIES[history])
            for line in LINES:
                for rep in range(args.repeats):
                    reply = ask(args, build_prompt(persona, line, context))
                    tags = [tag.strip() for tag in TAG.findall(reply)]
                    invented = [tag for tag in tags if normalize(tag) not in allowed]
                    rows.append(
                        {
                            "arm": arm, "history": history, "line": line, "rep": rep, "tags": tags,
                            "invented": invented, "reply": reply,
                        }
                    )
                    print(f"{arm} {history} r{rep} invented={invented} {line[:20]!r} -> {reply[:90]!r}")
    prompt.SPEECH_TAG_NOTE = SPEECH_TAG_NOTE
    summary: dict[str, object] = {"model": args.model, "temperature": args.temperature}
    for arm in args.arms:
        for history in args.histories:
            group = [r for r in rows if r["arm"] == arm and r["history"] == history]
            names: dict[str, int] = {}
            for row in group:
                for tag in row["invented"]:
                    names[tag] = names.get(tag, 0) + 1
            summary[f"{arm}_{history}"] = {
                "replies_with_invented": f"{sum(bool(r['invented']) for r in group)}/{len(group)}",
                "replies_with_any_tag": f"{sum(bool(r['tags']) for r in group)}/{len(group)}",
                "invented_names": dict(sorted(names.items(), key=lambda item: -item[1])),
            }
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "replies.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), "utf-8")
    (args.out / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), "utf-8")
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
