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

RUNS = {
    6: [("qwen3.5-4b", QWEN4B / "run-turn-web-core-6", ("L", "LWIDE")),
        ("qwen3.5-9b", HERE / "run-9b-6", ("L", "LWIDE")),
        ("qwen3-4b-2507", HERE / "run-qwen3-2507-6", ("L", "LWIDE")),
        ("bolt (localhost)", HERE / "run-bolt-6-localhost", ("L", "LWIDE")),
        ("bolt", HERE / "run-bolt-6", ("L", "LWIDE")),
        ("gemma-4-e4b", HERE / "run-gemma-6", ("L", "LWIDE"))],
    36: [("qwen3.5-4b", QWEN4B / "run-turn-web-core-36", ("L", "LWIDE")),
         ("qwen3.5-9b", HERE / "run-9b-36", ("L", "LWIDE")),
         ("gemma-4-e4b", HERE / "run-gemma-36", ("L", "LWIDE"))],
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


def key(row: dict, arm: str) -> tuple:
    return row["case"], arm, row["repeat"]


def main() -> None:
    for tools, runs in RUNS.items():
        base = {key(r, r["arm"]): r for r in load(runs[0][1] / "turns.jsonl") if "ok" in r}
        print(f"## {tools} tools\n")
        print("Paired: turns only this model got right / turns only qwen3.5-4b got right, on the same line and "
              "repeat (exact McNemar). qwen3.5-4b and qwen3.5-9b ran 3 repeats (174 turns per arm), the rest 1 (58), "
              "which meet qwen3.5-4b's repeat 0.\n")
        print("| Model | Arm | Turns | Right | Paired vs qwen3.5-4b | False claims | Stray | Fake tool | "
              "Repeated call | Intent thought | Slow lookup | First ms (p90) | Done ms (p90) |")
        print("| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |")
        for name, folder, arms in runs:
            turns = [r for r in load(folder / "turns.jsonl") if "ok" in r]
            steps = [s for s in load(folder / "steps.jsonl") if s.get("phase") != "warm"]
            for arm in arms:
                rows = [r for r in turns if r["arm"] == arm]
                pair = [base[key(r, arm)] for r in rows]
                only = sum(1 for r, o in zip(rows, pair) if r["ok"] and not o["ok"])
                other = sum(1 for r, o in zip(rows, pair) if not r["ok"] and o["ok"])
                paired = "—" if name == "qwen3.5-4b" else f"{only} / {other}, p {mcnemar(only, other):.2f}"
                fake = sum(1 for r in rows if any(t not in REAL for t in (r.get("ran") or []) + (r.get("net_tools") or [])))
                repeated = sum(1 for r in rows if any(c > 1 for c in collections.Counter(r.get("ran") or []).values()))
                intent = [s for s in steps if s["arm"] == arm and s["step"] == "intent"]
                leaked = sum(1 for s in intent if (s.get("reasoning_tokens") or 0) > 0)
                slow = sum(1 for s in steps if s["arm"] == arm and s["step"] == "embed" and s["ms"] > 1000)
                first = [r["first_line_ms"] for r in rows]
                done = [r["done_ms"] for r in rows]
                print(f"| {name} | {arm} | {len(rows)} | {sum(r['ok'] for r in rows)} | {paired} | "
                      f"{sum(1 for r in rows if r.get('false_claim'))} | {sum(1 for r in rows if r.get('stray'))} | "
                      f"{fake} | {repeated} | {leaked}/{len(intent)} | {slow} | "
                      f"{statistics.median(first):,.0f} ({pct(first, 0.9):,.0f}) | "
                      f"{statistics.median(done):,.0f} ({pct(done, 0.9):,.0f}) |")
        print()


if __name__ == "__main__":
    main()
