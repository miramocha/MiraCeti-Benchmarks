"""Tables for the embedding bench (#13) from embed_bench.py runs.

    python harness-embed/summarize_embed.py OUT.json RUN_DIR [RUN_DIR ...]
Reads RUN_DIR/calls.jsonl, RUN_DIR/config.json and RUN_DIR/tokens.json (when present) and writes one JSON object
with a block per run: right checks by source and language, line-level counts, near-miss alarms, second checks,
median times, mean tokens, and exact two-sided McNemar by line against strict, expand, webexp and full. A line is right for
a variant when most of its repeats were right, as in harness/paired_lines.py. Runs still in progress are summarized from
the rows written so far, and marked partial.
"""

from __future__ import annotations

import json
import math
import statistics
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

SOURCES = ("bench", "hold", "fresh", "mod")
BASES = ("strict", "expand", "webexp", "full")


def _p(a: int, b: int) -> float:
    n, k = a + b, min(a, b)
    return 1.0 if n == 0 else round(min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2**n), 4)


def summarize(run: Path) -> dict:
    config = json.loads((run / "config.json").read_text(encoding="utf-8"))
    rows = [json.loads(line) for line in (run / "calls.jsonl").open(encoding="utf-8") if line.strip()]
    tokens = {}
    if (run / "tokens.json").exists():
        tokens = json.loads((run / "tokens.json").read_text(encoding="utf-8"))
    variants = config["variants"]
    lines_done = len({r["id"] for r in rows if r["repeat"] == max(r["repeat"] for r in rows)}) if rows else 0
    out: dict = {
        "label": "smoke" if run.name.startswith("smoke") else "gate" if "gate" in run.parent.name else "main",
        "tools": config["tools"], "repeats": config["repeats"], "lines": config["lines"], "checks": len(rows),
        "expected_checks": config["lines"] * config["repeats"] * len(variants),
        "partial": len(rows) < config["lines"] * config["repeats"] * len(variants),
        "repeats_started": (max(r["repeat"] for r in rows) + 1) if rows else 0, "lines_in_last_repeat": lines_done,
        "variants": {},
    }
    by_line: dict = defaultdict(lambda: defaultdict(list))
    for r in rows:
        by_line[r["variant"]][r["id"]].append(r["right"])
    majority = {v: {i: sum(x) * 2 > len(x) for i, x in ids.items()} for v, ids in by_line.items()}
    for v in variants:
        rs = [r for r in rows if r["variant"] == v]
        if not rs:
            continue
        cell: dict = {"right": sum(r["right"] for r in rs), "checks": len(rs)}
        for s in SOURCES:
            pick = [r for r in rs if r["source"] == s]
            cell[s] = [sum(r["right"] for r in pick), len(pick)]
        for lang in ("en", "ja"):
            pick = [r for r in rs if r["lang"] == lang]
            cell[lang] = [sum(r["right"] for r in pick), len(pick)]
        cell["lines_right"] = sum(majority[v].values())
        cell["lines"] = len(majority[v])
        cell["near_miss_alarms"] = sum(1 for r in rs if r["group"] == "near_miss" and not r["failed"] and r["picked"])
        cell["small_talk_picks"] = sum(1 for r in rs if r["need"] == "none" and not r["failed"] and r["picked"])
        cell["second_checks"] = sum(r["expanded"] for r in rs)
        cell["failed"] = sum(r["failed"] for r in rs)
        cell["median_ms"] = round(statistics.median(r["ms"] for r in rs), 1)
        embed = [r["embed_ms"] for r in rs if r["embed_ms"] is not None]
        cell["median_embed_ms"] = round(statistics.median(embed), 1) if embed else None
        sizes = [len([n for n in r["offered"] if n != "more_tools"]) for r in rs]
        cell["mean_list"] = round(statistics.mean(sizes), 2)
        if tokens:
            got = [tokens.get(",".join(r["offered"]), {}) for r in rs]
            for key in ("intent_prompt", "tools_block"):
                vals = [g.get(key) for g in got]
                cell[f"mean_{key}"] = None if any(x is None for x in vals) else round(statistics.mean(vals), 1)
        for base in BASES:
            if base == v or base not in majority:
                continue
            common = majority[v].keys() & majority[base].keys()
            a = sum(1 for i in common if majority[v][i] and not majority[base][i])
            b = sum(1 for i in common if majority[base][i] and not majority[v][i])
            cell[f"vs_{base}"] = {"only_this": a, "only_base": b, "p": _p(a, b),
                                  "won": sorted(i for i in common if majority[v][i] and not majority[base][i]),
                                  "lost": sorted(i for i in common if majority[base][i] and not majority[v][i])}
        out["variants"][v] = cell
    return out


def main() -> None:
    target = Path(sys.argv[1])
    runs = [summarize(Path(p)) for p in sys.argv[2:] if (Path(p) / "calls.jsonl").exists()]
    updated = datetime.now().astimezone().strftime("%Y-%m-%d %H:%M %Z")
    target.write_text(json.dumps({"updated": updated, "runs": runs}, indent=2, ensure_ascii=False), encoding="utf-8")
    for run in runs:
        print(run["tools"], "tools:", run["checks"], "of", run["expected_checks"], "checks")


if __name__ == "__main__":
    main()
