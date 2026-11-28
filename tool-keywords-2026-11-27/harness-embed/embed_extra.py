"""Extra figures for the embedding write-up (#13), from files already written by the two phases. No server needed.

    python harness-embed/embed_extra.py OUT.json
Reads run-embed-offline/retrieval.jsonl and run-embed/smoke-66/calls.jsonl (paths relative to this folder) and
writes one JSON object:

  gate               the webexp_gate rule from embed_bench.py replayed on Phase A rows (e5, name + description,
                     66 tools, test lines): web_search is dropped from the ranking as a core tool, a line is blocked
                     when a non-core keyword other than web_search matched it, and the top tool passes when it beats
                     the runner-up by the margin. Counts module lines that got their tool and no-tool lines that got
                     any tool, with and without the keyword check.
  auc                line-level AUC of top cosine for lines that need a non-core tool against lines that need no
                     tool (0.5 is no signal, below 0.5 means tool lines score lower), with the score ranges.
  unneeded           mean unneeded tools added per line by the top k, by split.
  intent_ms          median and p90 of the intent check per Phase B arm.
  embed_ms_by_call   Phase B embedding time for the first e5 call on a line against later calls on the same text.
  lines              mood_log on feel-en and feel-ja, and web_search on f1-ja, per arm and in Phase A.
"""

from __future__ import annotations

import json
import statistics
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
ARMS = ("strict", "expand", "webexp", "union_e5_k5", "union_nomic_k5", "webexp_union_e5_k5")


def _p90(values: list[float]) -> float:
    return round(sorted(values)[int(0.9 * len(values))], 1)


def _auc(pos: list[float], neg: list[float]) -> float:
    wins = sum((p > n) + 0.5 * (p == n) for p in pos for n in neg)
    return round(wins / (len(pos) * len(neg)), 3)


def gate(rows: list[dict]) -> dict:
    pick = [r for r in rows if r["embedder"] == "e5" and r["mode"] == "desc" and r["tools"] == 66
            and r["split"] == "test"]
    out = {}
    for margin in (0.01, 0.02):
        for check in (True, False):
            got = added = mods = talk = 0
            for r in pick:
                ranked = [(n, s) for n, s in r["top"] if n != "web_search"]
                hits = [h for h in r["keyword_hits"] if h != "web_search"]
                passed = (not (check and hits)) and ranked[0][1] - ranked[1][1] >= margin
                need = [n for n in r["need"] if n != "web_search"]
                if r["group"] == "module":
                    mods += 1
                    got += passed and ranked[0][0] in need
                elif r["group"] == "none":
                    talk += 1
                    added += passed
            key = f"m{round(margin * 100):02d}_" + ("keyword_check" if check else "margin_only")
            out[key] = {"module_got_tool": [got, mods], "no_tool_added": [added, talk]}
    return out


def auc(rows: list[dict]) -> dict:
    out = {}
    for emb in ("e5", "nomic"):
        for split in ("dev", "test"):
            pick = [r for r in rows if r["embedder"] == emb and r["mode"] == "desc" and r["tools"] == 66
                    and r["split"] == split]
            need = [r["top_cos"] for r in pick if r["need"]]
            none = [r["top_cos"] for r in pick if r["group"] == "none"]
            out[f"{emb}_{split}"] = {"auc_need_tool": _auc(need, none), "need_min": min(need), "need_max": max(need),
                                     "no_tool_min": min(none), "no_tool_max": max(none)}
    return out


def unneeded(rows: list[dict]) -> dict:
    out = {}
    for split in ("dev", "test"):
        pick = [r for r in rows if r["embedder"] == "e5" and r["mode"] == "desc" and r["tools"] == 66
                and r["split"] == split]
        for k in (5, 8):
            extra = [len([n for n, _ in r["top"][:k] if n not in r["need"]])
                     for r in pick]
            out[f"{split}_k{k}"] = round(statistics.mean(extra), 2)
    return out


def phase_b(calls: list[dict]) -> tuple[dict, dict, dict]:
    ms = defaultdict(list)
    for r in calls:
        ms[r["variant"]].append(r["ms"])
    intent = {v: {"median": round(statistics.median(x), 1), "p90": _p90(x)} for v, x in ms.items()}
    seen: set = set()
    first, later = [], []
    for r in calls:
        if r["embed_ms"] is None or "nomic" in r["variant"]:
            continue
        (later if r["id"] in seen else first).append(r["embed_ms"])
        seen.add(r["id"])
    embed = {"e5_first_call": {"median": round(statistics.median(first), 1), "p90": _p90(first), "calls": len(first)},
             "e5_later_calls": {"median": round(statistics.median(later), 1), "p90": _p90(later),
                                "calls": len(later)}}
    lines = {}
    for i in ("feel-en", "feel-ja", "f1-ja"):
        tool = "web_search" if i == "f1-ja" else "mood_log"
        lines[i] = {r["variant"]: {"offered": tool in r["offered"], "picked": r["picked"], "right": r["right"]}
                    for r in calls if r["id"] == i and r["variant"] in ARMS}
    return intent, embed, lines


def main() -> None:
    rows = [json.loads(x) for x in (HERE / "run-embed-offline/retrieval.jsonl").open(encoding="utf-8") if x.strip()]
    calls = [json.loads(x) for x in (HERE / "run-embed/smoke-66/calls.jsonl").open(encoding="utf-8") if x.strip()]
    intent, embed, lines = phase_b(calls)
    for r in rows:
        if r["id"] == "f1-ja" and r["mode"] == "desc" and r["tools"] == 66 and r["embedder"] in ("e5", "nomic"):
            names = [n for n, _ in r["top"]]
            rank = names.index("web_search") + 1 if "web_search" in names else None
            cos = dict(r["top"]).get("web_search")
            lines["f1-ja"][f"phase_a_{r['embedder']}"] = {"web_search_rank": rank, "web_search_cos": cos,
                                                         "top": r["top"][:3]}
    out = {"gate": gate(rows), "auc": auc(rows), "unneeded": unneeded(rows), "intent_ms": intent,
           "embed_ms_by_call": embed, "lines": lines}
    text = json.dumps(out, indent=2, ensure_ascii=False)
    Path(sys.argv[1]).write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
