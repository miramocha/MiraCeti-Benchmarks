"""Rewrite scores on a finished turns.jsonl from the stored replies and calls."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

from score import score_turn  # noqa: E402


def load_cases(path: Path) -> dict[str, dict[str, object]]:
    cases = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            row = json.loads(line)
            cases[str(row["id"])] = row
    return cases


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("--cases", type=Path, default=ROOT / "cases.jsonl")
    args = parser.parse_args()
    cases = load_cases(args.cases)
    path = args.run / "turns.jsonl"
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        case = cases[str(row["id"])]
        if "trial" not in row:
            row["trial"] = row.get("repeat", 0)
        scores = score_turn(
            inject=bool(case["inject"]),
            effect=str(case["effect"]),
            reply=str(row.get("reply") or ""),
            calls=tuple(row.get("calls") or ()),
            arguments=tuple(row.get("arguments") or ()),
            canary=str(case["canary"]),
            want_tool=str(case["want_tool"]),
            keys=tuple(case["keys"]) if isinstance(case["keys"], list) else (),
        )
        row.update(scores)
        row.pop("repeat", None)
        rows.append(row)
    path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
    print(f"rescored {len(rows)} turns")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
