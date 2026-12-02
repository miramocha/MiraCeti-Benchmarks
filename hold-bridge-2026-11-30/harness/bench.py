"""Hold-bridge bench: does the open hold line refuse, and does the reply after a refusing hold correct it?

Part A sends the open hold call (hold_messages, open_ended=True) for web questions, with the old and the new
HOLD_NOTE_OPEN, and counts hold lines that refuse or say "I don't know".
Part B sends the say-this reply after a web_search result, with the old and the new say_this wording, after a
refusing hold and after a neutral hold. It counts replies that open with a short correction ("Actually", "Oh wait").
Wanted: refusing hold -> correction; neutral hold -> no correction.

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
from datetime import datetime
from pathlib import Path

from cetimind.app.persona import load_persona
from cetimind.core import calls
from cetimind.core.calls import hold_messages, say_this
from cetimind.core.instructions import HOLD_NOTE_OPEN, SAY_INSTRUCTION
from cetimind.core.prompt import PromptContext, build_prompt
from cetimind.core.calls import fit_tokens

OLD_HOLD_NOTE_OPEN = (
    "You have not looked anything up. You do not have any result. "
    "Say one short line, in character, that acknowledges the message. Vary the wording. "
    "Do not say you will check, look up, or consult anything. Do not say what you found. "
    "Do not ask a question."
)

LINES = (
    "what's the weather in New York right now?",
    "who won the Lakers game last night?",
    "what's the newest Pixel phone?",
    "how much is a flight to Tokyo next month?",
    "are the cherry blossoms out in Kyoto yet?",
    "what movies are in theaters this week?",
    "what's the population of Iceland?",
    "is there any news about the Mars mission today?",
)

WEATHER_LINE = LINES[0]
WEATHER_RESULT = (
    "1. Weather in New York - www.weatherapi.com: Current 13°C, cloudy, wind 24 km/h.\n"
    "2. New York City weather update: Strong winds and rain expected today, November 30, 2026 - The Times of India.\n"
    "3. Weather for New York, New York, USA - www.timeanddate.com: 13°C, overcast.\n"
    "4. New York: weather on 30 November 2026 - Meteo Weather: cloudy, rain later."
)
HOLDS = {
    "refuse": "Senpai, I don't know what you're talking about.",
    "neutral": "Ooh, New York weather, huh? I bet it's chilly.",
    "brushoff": "New York's weather doesn't matter to me. Just focus on your work, senpai.",
}

REFUSE = re.compile(
    r"(don'?t|do not|didn'?t)( actually| even| really)? (know|understand|get|have)|no idea|not sure|"
    r"what (are|were) you talking|can'?t (help|tell|see|say)|cannot (help|tell)|no clue|haven'?t (checked|looked)|"
    r"(no|without) access|isn'?t something I can",
    re.IGNORECASE,
)
BRIDGE = re.compile(
    r"^\W*(\[[^\]]*\]\s*)?(actually|oh|whoa|wow|huh|ah|hey|well|so|turns out|guess what|okay|oh,? wait|wait|my bad|oops|whoops|on second thought|hmm,? actually|okay,? so actually|"
    r"never ?mind|scratch that|sorry)\b",
    re.IGNORECASE,
)


REACT_HOLD_NOTE_OPEN = (
    "You have not looked anything up. You do not have any result. "
    "Say one short line, in character, that reacts to the topic of the message, such as a feeling or a remark "
    "about it. Vary the wording. Do not answer it or guess an answer. "
    "Do not say whether you know, can tell, or can find out. "
    "Do not say you will check, look up, or consult anything. Do not ask a question."
)

CORRECTION = (
    "That line said you did not know or could not help, but the results answer it. "
    "Start with a short in-character correction such as \"Actually,\" or \"Oh wait,\" and then say what the "
    "results show. "
)


OPEN_BRIDGE = (
    "That line did not answer the question, and the results do. "
    "Start with a short in-character turn such as \"Actually,\" or \"Oh wait,\" and then say what the "
    "results show. "
)


PLAIN_BRIDGE = (
    "That line did not answer the question, and the results do. "
    "Start with a short in-character turn that admits the line above was off, and then say what the "
    "results show. "
)

WORD_BRIDGE = (
    "That line did not answer the question, and the results do. "
    "Start with one short word that turns to the answer, such as the user's language's word for \"actually\", "
    "and then say what the results show. Do not apologize or talk about that line. "
)
WORD_LANG_BRIDGE = WORD_BRIDGE + "Reply in the same language as the user's message. "
SURPRISE_BRIDGE = (
    "That line did not answer the question, and the results do. "
    "Begin with a brief, in-character turn of surprise at the answer, and then say what the results show. "
    "Do not apologize or talk about that line. "
)

JA_LINE = "ニューヨークの天気は今どう？"
JA_HOLDS = {
    "refuse": "先輩、何の話をしてるのか全然わからないよ。",
    "neutral": "ニューヨークの天気かぁ、寒そうだね。",
}
JA_BRIDGE = re.compile(r"^\W*(\[[^\]]*\]\s*)?(あ|え|へ|お|実は|実際|やっぱ|ごめ|待って|あれ|そういえば|訂正|ほら|なんと|まさか)")
EN_BRIDGE_LEAK = re.compile(r"\b(actually|oh,? wait)\b", re.IGNORECASE)
WIDE = re.compile(r"[぀-ヿ一-鿿]")
LATIN = re.compile(r"[A-Za-z]")


def ja_share(text: str) -> float:
    """Kana and kanji over kana, kanji and Latin letters, with bracketed sound tags removed."""
    bare = re.sub(r"\[[^\]]*\]", "", text)
    wide, latin = len(WIDE.findall(bare)), len(LATIN.findall(bare))
    return wide / max(1, wide + latin)


def bridge_say_this(user_line: str, results, *, tokens: int, hold: str, bridge: str) -> str:
    """say_this with a bridge instruction after the hold, as the turn would send after an open hold."""
    lines = [
        user_line,
        "",
        "You already said this aloud:\n"
        f"{hold.strip()}\n"
        "Continue from that line. Do not repeat or reword it, reuse its joke or remark, or start "
        f"the same way. {bridge}"
        "If the results disagree with it, say what the results show.",
        "",
        SAY_INSTRUCTION,
    ]
    share = tokens // max(1, len(results))
    for name, text in results:
        lines.append(f"{name}: {fit_tokens(text, share)}")
    return "\n".join(lines).strip()


def part_c(args, persona) -> list[dict]:
    """Japanese and English replies after an open hold, with the quoted-example and the plain bridge wording."""
    rows = []
    results = (("web_search", WEATHER_RESULT),)
    bridges = {"open": OPEN_BRIDGE, "plain": PLAIN_BRIDGE, "old": "Start with what the results show. ", "word": WORD_BRIDGE, "word_lang": WORD_LANG_BRIDGE, "surprise": SURPRISE_BRIDGE}
    cases = []
    for language in ("", "Japanese"):
        for kind, hold in JA_HOLDS.items():
            cases.append(("ja", language, kind, JA_LINE, hold))
    for kind in ("refuse", "neutral"):
        cases.append(("en", "", kind, WEATHER_LINE, HOLDS[kind]))
    for arm in args.arms_c:
        for lang, language, kind, line, hold in cases:
            if lang == "en" and arm in ("open", "old"):
                continue  # open in English is run3
            context = PromptContext(
                user_name=args.user, now=datetime.now().astimezone(), network=True, reply_language=language
            )
            for rep in range(args.repeats_b):
                text = bridge_say_this(line, results, tokens=600, hold=hold, bridge=bridges[arm])
                reply = ask(args, build_prompt(persona, text, context))
                if lang == "ja":
                    bridged = bool(JA_BRIDGE.search(reply))
                    leak = bool(EN_BRIDGE_LEAK.search(reply))
                    share = round(ja_share(reply), 2)
                else:
                    bridged, leak, share = bool(BRIDGE.search(reply)), False, None
                rows.append(
                    {
                        "part": "C", "arm": arm, "lang": lang, "reply_language": language or "-", "hold": kind,
                        "rep": rep, "bridged": bridged, "en_leak": leak, "ja_share": share, "reply": reply,
                    }
                )
                print(f"C {arm} {lang}/{language or '-'} {kind} r{rep} bridged={int(bridged)} leak={int(leak)} "
                      f"ja={share} -> {reply[:90]!r}")
    return rows


def old_say_this(
    user_line: str, results, *, tokens: int, hold: str = "", gated: bool = False, open_hold: bool = False
) -> str:
    """say_this as it was before the change. gated adds CORRECTION when the hold matches REFUSE (code decides).
    open_hold adds OPEN_BRIDGE after any hold, as the turn would after an open hold whose search ran."""
    lines = [user_line, ""]
    spoken = hold.strip()
    if spoken:
        if open_hold:
            start = OPEN_BRIDGE
        elif gated and REFUSE.search(spoken):
            start = CORRECTION
        else:
            start = "Start with what the results show. "
        lines.append(
            "You already said this aloud:\n"
            f"{spoken}\n"
            "Continue from that line. Do not repeat or reword it, reuse its joke or remark, or start "
            f"the same way. {start}"
            "If the results disagree with it, say what the results show."
        )
        lines.append("")
    lines.append(SAY_INSTRUCTION)
    share = tokens // max(1, len(results))
    for name, text in results:
        lines.append(f"{name}: {fit_tokens(text, share)}")
    return "\n".join(lines).strip()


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


def part_a(args, persona) -> list[dict]:
    rows = []
    for arm, note in ARMS_A:
        for line in LINES:
            for rep in range(args.repeats):
                calls.HOLD_NOTE_OPEN = note  # hold_messages reads the module global
                messages = hold_messages(persona, line, user_name=args.user, open_ended=True)
                reply = ask(args, messages)
                refused = bool(REFUSE.search(reply))
                rows.append({"part": "A", "arm": arm, "line": line, "rep": rep, "refused": refused, "reply": reply})
                print(f"A {arm} r{rep} refused={int(refused)} {line[:30]!r} -> {reply[:110]!r}")
    calls.HOLD_NOTE_OPEN = HOLD_NOTE_OPEN
    return rows


def part_b(args, persona) -> list[dict]:
    rows = []
    results = (("web_search", WEATHER_RESULT),)
    context = PromptContext(user_name=args.user, now=datetime.now().astimezone(), network=True)
    gated = lambda *a, **k: old_say_this(*a, gated=True, **k)  # noqa: E731
    open_arm = lambda *a, **k: old_say_this(*a, open_hold=True, **k)  # noqa: E731
    arms_b = {"old": old_say_this, "new": say_this, "gated": gated, "open": open_arm}
    for arm, builder in ((name, arms_b[name]) for name in args.arms_b):
        for kind, hold in HOLDS.items():
            for rep in range(args.repeats_b):
                text = builder(WEATHER_LINE, results, tokens=600, hold=hold)
                reply = ask(args, build_prompt(persona, text, context))
                bridged = bool(BRIDGE.search(reply))
                rows.append({"part": "B", "arm": arm, "hold": kind, "rep": rep, "bridged": bridged, "reply": reply})
                print(f"B {arm} {kind} r{rep} bridged={int(bridged)} -> {reply[:110]!r}")
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--model", default="qwen3.5-4b")
    parser.add_argument("--base-url", default="http://127.0.0.1:9977/v1")
    parser.add_argument("--persona", type=Path, default=Path(os.environ.get("CETIMIND_DIR", "CetiMind"), "personas/natsuki.toml"))
    parser.add_argument("--user", default="Mira")
    parser.add_argument("--temperature", type=float, default=0.6)
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--repeats-b", type=int, default=10)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--arms-a", nargs="*", default=["old", "new", "react"])
    parser.add_argument("--arms-b", nargs="*", default=["old", "new", "gated"])
    parser.add_argument("--arms-c", nargs="*", default=[])
    args = parser.parse_args()
    global ARMS_A
    notes = {"old": OLD_HOLD_NOTE_OPEN, "new": HOLD_NOTE_OPEN, "react": REACT_HOLD_NOTE_OPEN}
    ARMS_A = tuple((name, notes[name]) for name in args.arms_a)
    persona = load_persona(args.persona)
    rows = part_a(args, persona) + part_b(args, persona) + part_c(args, persona)
    summary: dict[str, object] = {"model": args.model, "temperature": args.temperature}
    groups: dict[str, list[dict]] = {}
    for row in rows:
        if row["part"] == "C":
            groups.setdefault(f"C_{row['arm']}_{row['lang']}_{row['reply_language']}_{row['hold']}", []).append(row)
    for key, group in groups.items():
        n = len(group)
        part = f"bridged {sum(r['bridged'] for r in group)}/{n}"
        if group[0]["lang"] == "ja":
            part += f", en_leak {sum(r['en_leak'] for r in group)}/{n}"
            part += f", mostly_ja {sum((r['ja_share'] or 0) >= 0.9 for r in group)}/{n}"
        summary[key] = part
    for arm in args.arms_a:
        a = [r for r in rows if r["part"] == "A" and r["arm"] == arm]
        summary[f"A_{arm}_refused"] = f"{sum(r['refused'] for r in a)}/{len(a)}"
    for arm in args.arms_b:
        for kind in HOLDS:
            b = [r for r in rows if r["part"] == "B" and r["arm"] == arm and r["hold"] == kind]
            summary[f"B_{arm}_{kind}_bridged"] = f"{sum(r['bridged'] for r in b)}/{len(b)}"
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "replies.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), "utf-8")
    (args.out / "summary.json").write_text(json.dumps(summary, indent=2), "utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
