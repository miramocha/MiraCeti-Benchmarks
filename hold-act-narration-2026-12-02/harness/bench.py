"""Move hold-line narration bench: does the hold line for a move narrate her in the third person?

In the app, "Sit down?" got the hold line "Natsuki slides up onto the chair next to yours. You're taking too much of my
workspace, senpai." The hold for a move uses HOLD_NOTE_ACT. This sends the hold call (hold_messages, acting=True) for
move commands with the old note and the new note, and counts holds that narrate: her name or "she" starting a
sentence, a third-person move verb, or an *asterisk* action.

Run from the CetiMind checkout so its package imports:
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
from pathlib import Path

from cetimind.app.persona import load_persona
from cetimind.core import calls
from cetimind.core.calls import hold_messages
from cetimind.core.instructions import HOLD_NOTE_ACT

OLD_HOLD_NOTE_ACT = (
    "You have not done it yet. "
    "Say one short line, in character, that you are about to do it, such as getting up or heading over. "
    "It is a quick move of a few steps: do not mention distance, the room's size, or getting your things. "
    "Vary the wording. Do not say it is done. Do not say you will check, look, or see anything. "
    "Do not ask a question."
)

LINES = (
    "Sit down?",
    "Go to side desk",
    "Walk to the door",
    "Follow me",
    "Come here",
    "Go to the window",
    "Go sit at your desk",
    "Head over to the shelf",
)

MOVE_VERBS = (
    r"slides|walks|heads|gets|stands|sits|hops|plops|moves|steps|turns|leans|rises|flops|scoots|wanders|strolls|"
    r"shuffles|drops|settles|grabs|follows|trails|glances|looks|smiles|sighs|rolls|crosses|huffs|pouts"
)
NARRATE = re.compile(
    rf"(?:^|[.!?…]\s+|\n)(?:Natsuki|She)\b|\b(?:Natsuki|she)\s+(?:{MOVE_VERBS})\b|\*[^*\n]+\*",
    re.IGNORECASE,
)


def ask(args: argparse.Namespace, messages) -> str:
    body = {
        "model": args.model,
        "messages": [{"role": message.role, "content": message.content} for message in messages],
        "temperature": args.temperature,
        "max_tokens": 120,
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
    parser.add_argument("--repeats", type=int, default=10)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--arms", nargs="*", default=["old", "new"])
    args = parser.parse_args()
    notes = {"old": OLD_HOLD_NOTE_ACT, "new": HOLD_NOTE_ACT}
    persona = load_persona(args.persona)
    rows = []
    for arm in args.arms:
        calls.HOLD_NOTE_ACT = notes[arm]  # hold_messages reads the module global
        for line in LINES:
            for rep in range(args.repeats):
                reply = ask(args, hold_messages(persona, line, user_name=args.user, acting=True))
                narrated = bool(NARRATE.search(reply))
                rows.append({"arm": arm, "line": line, "rep": rep, "narrated": narrated, "reply": reply})
                print(f"{arm} r{rep} narrated={int(narrated)} {line!r} -> {reply[:110]!r}")
    calls.HOLD_NOTE_ACT = HOLD_NOTE_ACT
    summary: dict[str, object] = {"model": args.model, "temperature": args.temperature, "repeats": args.repeats}
    for arm in args.arms:
        group = [r for r in rows if r["arm"] == arm]
        summary[f"{arm}_narrated"] = f"{sum(r['narrated'] for r in group)}/{len(group)}"
        summary[f"{arm}_by_line"] = {
            line: f"{sum(r['narrated'] for r in group if r['line'] == line)}/{args.repeats}" for line in LINES
        }
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "replies.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), "utf-8")
    (args.out / "summary.json").write_text(json.dumps(summary, indent=2), "utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
