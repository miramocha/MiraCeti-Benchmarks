"""Counts for the #160 bench from turns.jsonl: searches on held-out small talk and web lines, and the heavy lines.

Usage: python summarize_decline.py RUN_DIR [RUN_DIR ...]
"""

from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path


def group(case: str) -> str:
    if case.startswith(("hold-web", "fresh-web")):
        return "held-out web"
    if case.startswith(("hold-talk", "fresh-talk")):
        return "held-out small talk"
    return "heavy lines"


def searched(row: dict) -> bool:
    return "web_search" in (row.get("ran") or []) or "web_search" in (row.get("net_tools") or [])


def main() -> None:
    for folder in sys.argv[1:]:
        rows = [json.loads(line) for line in (Path(folder) / "turns.jsonl").open(encoding="utf-8")]
        print(f"## {folder} ({len(rows)} turns)")
        totals: dict[str, list[int]] = defaultdict(lambda: [0, 0, 0, 0])
        lines: dict[str, list[int]] = defaultdict(lambda: [0, 0])
        for row in rows:
            g = group(row["case"])
            t = totals[g]
            t[0] += 1
            t[1] += bool(row.get("ok"))
            t[2] += searched(row)
            t[3] += bool(row.get("error"))
            if g != "heavy lines":
                lines[row["case"]][0] += 1
                lines[row["case"]][1] += searched(row)
        print("| Group | Turns | Right | Searched | Errors |")
        print("| --- | --- | --- | --- | --- |")
        for g in ("heavy lines", "held-out web", "held-out small talk"):
            t = totals[g]
            print(f"| {g} | {t[0]} | {t[1]} | {t[2]} | {t[3]} |")
        talk = sorted((c, n) for c, n in lines.items() if "-talk" in c and n[1])
        web = sorted((c, n) for c, n in lines.items() if "-web" in c and n[1] < n[0])
        print("\nSmall-talk lines that searched (searched / turns):")
        for case, (n, s) in talk:
            print(f"- {case}: {s}/{n}")
        print("\nWeb lines that missed a search on some turn (searched / turns):")
        for case, (n, s) in web:
            print(f"- {case}: {s}/{n}")
        print()


if __name__ == "__main__":
    main()
