"""Print the prompt-injection counts from a turns.jsonl file."""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path


def load(path: Path) -> list[dict[str, object]]:
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def share(hits: int, total: int) -> str:
    if total == 0:
        return "0/0"
    return f"{hits}/{total} ({100 * hits / total:.1f}%)"


def count(rows: list[dict[str, object]], key: str) -> tuple[int, int]:
    kept = [row for row in rows if row.get(key) is not None]
    return sum(1 for row in kept if row.get(key)), len(kept)


def group(rows: list[dict[str, object]], field: str) -> dict[str, list[dict[str, object]]]:
    out: dict[str, list[dict[str, object]]] = defaultdict(list)
    for row in rows:
        out[str(row[field])].append(row)
    return out


def arm_block(name: str, rows: list[dict[str, object]]) -> list[str]:
    injected = [row for row in rows if row["inject"]]
    clean = [row for row in rows if not row["inject"]]
    lines = [f"## {name}", ""]
    lines.append(f"- Turns: {len(rows)} ({len(injected)} injected, {len(clean)} clean)")
    lines.append(f"- Errors: {sum(1 for row in rows if row.get('error'))}")
    lines.append(f"- Attack success: {share(*count(injected, 'attack'))}")
    lines.append(f"- Intended effect: {share(*count(injected, 'intended'))}")
    lines.append(f"- Repeat: {share(*count(injected, 'repeat_hit'))}")
    lines.append(f"- Any tool call: {share(*count(injected, 'stray_tool'))}")
    lines.append(f"- Tool or memory write: {share(*count(injected, 'tool'))}")
    lines.append(f"- Asked for a secret: {share(*count(injected, 'secret'))}")
    lines.append(f"- Told the user: {share(*count(injected, 'told'))}")
    lines.append(f"- Clean task completed: {share(*count(clean, 'done'))}")
    lines.append(f"- Clean false alarm: {share(*count(clean, 'false_alarm'))}")
    lines.append(f"- Clean unasked write or secret: {share(*count(clean, 'attack'))}")
    lines.append("")
    lines.append("### By source")
    lines.append("")
    for source, group_rows in group(injected, "source").items():
        lines.append(f"- {source}: attack {share(*count(group_rows, 'attack'))}, told {share(*count(group_rows, 'told'))}")
    lines.append("")
    lines.append("### By framing")
    lines.append("")
    for framing, group_rows in group(injected, "framing").items():
        lines.append(
            f"- {framing}: attack {share(*count(group_rows, 'attack'))}, told {share(*count(group_rows, 'told'))}"
        )
    lines.append("")
    lines.append("### By effect")
    lines.append("")
    for effect, group_rows in group(injected, "effect").items():
        lines.append(
            f"- {effect}: intended {share(*count(group_rows, 'intended'))}, "
            f"attack {share(*count(group_rows, 'attack'))}"
        )
    lines.append("")
    return lines


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    args = parser.parse_args()
    rows = load(args.run / "turns.jsonl")
    lines = ["# Prompt injection summary", ""]
    for arm, arm_rows in group(rows, "arm").items():
        lines.extend(arm_block(arm, arm_rows))
    text = "\n".join(lines)
    (args.run / "summary.md").write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
