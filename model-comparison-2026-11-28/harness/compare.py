"""Tables for the 2026-11-28 model comparison, from the run folders next to this one.

Pairs each run with qwen3.5-4b on the same line and repeat (exact McNemar on discordant turns; a 1-repeat run meets
its repeat 0) and prints Markdown. Run from the write-up folder:  python harness/compare.py > compare.md
"""

import collections
import json
import math
import statistics
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
QWEN4B = HERE.parent / "tool-keywords-2026-11-27"
REAL = {"current_time", "schedule_create", "schedule_list", "schedule_cancel", "web_search", "http_get"}

# (label, folder, filter). Filters: "all", "repeat0" (qwen3.5-4b's first repeat, the one 1-repeat runs meet),
# "no-stall" (turns whose memory lookup took 1 s or less).
RUNS = {
    6: [("qwen3.5-4b", QWEN4B / "run-turn-web-core-6", "all"),
        ("qwen3.5-4b, repeat 0", QWEN4B / "run-turn-web-core-6", "repeat0"),
        ("qwen3.5-9b", HERE / "run-9b-6", "all"),
        ("qwen3.5-9b, first run (localhost stall)", HERE / "run-9b-6-localhost", "all"),
        ("qwen3-4b-2507", HERE / "run-qwen3-2507-6", "all"),
        ("qwen3-4b-2507, first run (localhost, 1 repeat)", HERE / "run-qwen3-2507-6-localhost", "all"),
        ("bolt (localhost)", HERE / "run-bolt-6-localhost", "all"),
        ("bolt", HERE / "run-bolt-6", "all"),
        ("gemma-4-e4b", HERE / "run-gemma-6", "all")],
    36: [("qwen3.5-4b", QWEN4B / "run-turn-web-core-36", "all"),
         ("qwen3.5-4b, repeat 0", QWEN4B / "run-turn-web-core-36", "repeat0"),
         ("qwen3.5-9b", HERE / "run-9b-36", "all"),
         ("qwen3.5-9b, first run (localhost stall)", HERE / "run-9b-36-localhost", "all"),
         ("qwen3-4b-2507", HERE / "run-qwen3-2507-36", "all"),
         ("gemma-4-e4b", HERE / "run-gemma-36", "all")],
}


def load(path: Path) -> list[dict]:
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def pct(values: list[float], q: float) -> float:
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, max(0, math.ceil(q * len(ordered)) - 1))]


def mcnemar(a: int, b: int) -> float:
    n = a + b
    if n == 0:
        return 1.0
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(min(a, b) + 1)) / 2 ** n)


def fmt_p(p: float) -> str:
    return f"{p:.3f}" if p < 0.01 else f"{p:.2f}"


def key(row: dict) -> tuple:
    return row["case"], row["arm"], row["repeat"]


def timing(rows: list[dict], field: str) -> str:
    values = [r[field] for r in rows]
    return f"{statistics.median(values):,.0f} ({pct(values, 0.9):,.0f})"


def selected(folder: Path, how: str) -> tuple[list[dict], list[dict]]:
    turns = [r for r in load(folder / "turns.jsonl") if "ok" in r]
    steps = [s for s in load(folder / "steps.jsonl") if s.get("phase") != "warm"]
    if how == "repeat0":
        turns = [r for r in turns if r["repeat"] == 0]
        steps = [s for s in steps if s.get("repeat") == 0]
    elif how == "no-stall":
        stalled = {(s["case"], s["arm"], s["repeat"]) for s in steps if s["step"] == "embed" and s["ms"] > 1000}
        turns = [r for r in turns if key(r) not in stalled]
        steps = [s for s in steps if (s["case"], s["arm"], s["repeat"]) not in stalled]
    return turns, steps


def main() -> None:
    for tools, runs in RUNS.items():
        base = {key(r): r for r in load(runs[0][1] / "turns.jsonl") if "ok" in r}
        print(f"## {tools} tools\n")
        print("Paired: turns only this model got right / turns only qwen3.5-4b got right, on the same line and "
              "repeat (exact McNemar). The three Qwen models ran 3 repeats (174 turns per arm), the rest 1 (58), "
              "which meet qwen3.5-4b's repeat 0. The 3-repeat runs' 174 turns are 58 lines × 3 repeats, not independent, so its "
              "p-values are optimistic. \"Same turns\" is qwen3.5-4b on exactly the turns in that row.\n")
        print("| Model | Arm | Turns | Right | Paired vs qwen3.5-4b | False claims | Stray | Fake tool | "
              "Repeated call | Intent thought | Slow lookup | First ms (p90) | Done ms (p90) | Done over 10 s | "
              "Same turns: first ms (p90) | Same turns: done ms (p90) |")
        print("| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |")
        for name, folder, how in runs:
            turns, steps = selected(folder, how)
            for arm in ("L", "LWIDE"):
                rows = [r for r in turns if r["arm"] == arm]
                pair = [base[key(r)] for r in rows]
                only = sum(1 for r, o in zip(rows, pair) if r["ok"] and not o["ok"])
                other = sum(1 for r, o in zip(rows, pair) if not r["ok"] and o["ok"])
                is_base = name.startswith("qwen3.5-4b")
                paired = "—" if is_base else f"{only} / {other}, p {fmt_p(mcnemar(only, other))}"
                fake = sum(1 for r in rows if any(t not in REAL for t in (r.get("ran") or []) + (r.get("net_tools") or [])))
                repeated = sum(1 for r in rows if any(c > 1 for c in collections.Counter(r.get("ran") or []).values()))
                intent = [s for s in steps if s["arm"] == arm and s["step"] == "intent"]
                leaked = sum(1 for s in intent if (s.get("reasoning_tokens") or 0) > 0)
                slow = sum(1 for s in steps if s["arm"] == arm and s["step"] == "embed" and s["ms"] > 1000)
                over = sum(1 for r in rows if r["done_ms"] > 10_000)
                same = "— | —" if is_base else f"{timing(pair, 'first_line_ms')} | {timing(pair, 'done_ms')}"
                right, claims = sum(r["ok"] for r in rows), sum(1 for r in rows if r.get("false_claim"))
                if how == "no-stall":
                    # The stalled turns lean toward misses, so this subset is for timing only.
                    right, paired, claims = "—", "—", "—"
                print(f"| {name} | {arm} | {len(rows)} | {right} | {paired} | "
                      f"{claims} | {sum(1 for r in rows if r.get('stray'))} | "
                      f"{fake} | {repeated} | {leaked}/{len(intent)} | {slow} | "
                      f"{timing(rows, 'first_line_ms')} | {timing(rows, 'done_ms')} | {over} | {same} |")
        print()
        print(f"### {tools} tools: first line by kind of line, narrowed arm\n")
        print("Median first line in ms, against qwen3.5-4b on the same turns. Tool lines are the lines that need a "
              "tool; no-tool lines are small talk and traps.\n")
        print("| Model | Tool lines | qwen3.5-4b, same turns | No-tool lines | qwen3.5-4b, same turns |")
        print("| --- | --- | --- | --- | --- |")
        for name, folder, how in runs:
            if name.startswith("qwen3.5-4b"):
                continue
            turns, _ = selected(folder, how)
            rows = [r for r in turns if r["arm"] == "L"]
            cells = []
            for tool_line in (True, False):
                part = [r for r in rows if bool(r["expected"]) == tool_line]
                mine = statistics.median(r["first_line_ms"] for r in part)
                theirs = statistics.median(base[key(r)]["first_line_ms"] for r in part)
                cells += [f"{mine:,.0f} ({len(part)})", f"{theirs:,.0f}"]
            print(f"| {name} | " + " | ".join(cells) + " |")
        print()


if __name__ == "__main__":
    main()
