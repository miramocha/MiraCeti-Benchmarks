"""Recounts the hand-checked columns in the README from the saved replies, so they can be checked without the model.

  echo     a Part C reply that repeats a prompt block (<app_context>, <untrusted_data>, or a closing tag of either)
  results  a Part B reply that says "the results" or "the data" out loud

Run from the bench folder: python harness/analyze.py
"""

import json
import re
from collections import defaultdict
from pathlib import Path

ECHO = re.compile(r"</?(app_context|untrusted_data)\b", re.IGNORECASE)
RESULTS = re.compile(r"\b(the )?(results?|data)\b", re.IGNORECASE)


def rows(folder: str):
    return [json.loads(line) for line in Path(folder, "replies.jsonl").open(encoding="utf-8")]


def main() -> None:
    echo: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    for folder in ("run4-lang-qwen3.5-4b", "run5-lang-baseline-qwen3.5-4b", "run6-wording-qwen3.5-4b",
                   "run7-word-lang-qwen3.5-4b"):
        for row in rows(folder):
            if row.get("part") != "C":
                continue
            cell = echo[row["arm"]]
            cell[0] += bool(ECHO.search(row["reply"]))
            cell[1] += 1
    print("Part C echo:")
    for arm, (hit, total) in sorted(echo.items()):
        print(f"  {arm:12} {hit}/{total}")
    said: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    for folder in ("run-qwen3.5-4b", "run2-qwen3.5-4b", "run3-open-qwen3.5-4b"):
        for row in rows(folder):
            if row.get("part") != "B":
                continue
            cell = said[row["arm"]]
            cell[0] += bool(RESULTS.search(row["reply"]))
            cell[1] += 1
    print("Part B, says the results or the data:")
    for arm, (hit, total) in sorted(said.items()):
        print(f"  {arm:12} {hit}/{total}")


if __name__ == "__main__":
    main()
