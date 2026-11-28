"""Phase A of the embedding bench (#13): tool retrieval with no chat model.

For every embedder, doc mode and tool count, rank the non-core tools for every line and score the top k against
the line's needed non-core tools. The core set is the four Timer tools, as in harness-web-core/, so web_search
and http_get are ranked like module tools.

    uv run --project CETIMIND python harness-embed/embed_retrieval.py --base-url http://HOST:PORT/v1 --out DIR
Writes DIR/retrieval.jsonl (one row per embedder, doc mode, tool count and line), DIR/latency.json and
DIR/summary.json.
"""

from __future__ import annotations

import argparse
import json
import os
import statistics
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

if not os.environ.get("CETIMIND_DATA_DIR"):
    os.environ["CETIMIND_DATA_DIR"] = tempfile.mkdtemp(prefix="cetimind-embed-")
sys.path.insert(0, str(Path(__file__).parent))

import embed_lines  # noqa: E402
import fake_tools  # noqa: E402
import intent_bench  # noqa: E402
from embed_index import DOC_MODES, EMBEDDERS, EmbedClient, ToolIndex, _dot  # noqa: E402
from intent_bench import LIVE_TOOLS  # noqa: E402
from tool_filter import matched  # noqa: E402
from tool_keywords import CORE_TOOLS, TOOL_KEYWORDS  # noqa: E402

SIZES = (0, 10, 30, 60)
KS = (1, 3, 5, 8)
# Lines where a keyword puts a near-topic tool in the list, or the full list picked one (README, scaling section).
WATCH = ("feel-ja", "feel-en", "drink-en", "drink-ja", "near3-en", "near0-ja", "f1-ja")


def offered(fakes: int):
    return (*LIVE_TOOLS, *fake_tools.fake_tools(fakes)) if fakes else LIVE_TOOLS


def keywords(fakes: int) -> dict:
    out = dict(TOOL_KEYWORDS)
    if fakes:
        out.update({spec.name: fake_tools.FAKE_KEYWORDS[spec.name] for spec in fake_tools.fake_tools(fakes)})
    return out


def prefix_check(client: EmbedClient) -> dict:
    """Cosine between a text with and without nomic's prefix: 1.0 would mean the server adds the prefix itself."""
    model = EMBEDDERS["nomic"].model
    out = {}
    for text in ("What time is it?", "今何時？"):
        raw, query, doc = client.embed(model, [text, "search_query: " + text, "search_document: " + text])
        out[text] = {"raw_vs_query": round(_dot(raw, query), 4), "raw_vs_document": round(_dot(raw, doc), 4)}
    return out


def run(client: EmbedClient, lines: list) -> tuple[list[dict], dict]:
    rows: list[dict] = []
    latency: dict[str, list[float]] = defaultdict(list)
    biggest = offered(SIZES[-1])
    for emb_name, embedder in EMBEDDERS.items():
        for mode in DOC_MODES:
            index = ToolIndex(client, embedder, mode, biggest)
            vecs = {}
            for line in lines:
                vec, ms = index.query(line.text)
                vecs[line.id] = vec
                if mode == DOC_MODES[0]:
                    latency[emb_name].append(ms)
            for fakes in SIZES:
                specs = offered(fakes)
                kw = keywords(fakes)
                non_core = [spec.name for spec in specs if spec.name not in CORE_TOOLS]
                for line in lines:
                    ranked = index.rank(vecs[line.id], non_core)
                    order = [name for name, _ in ranked]
                    need = sorted((line.expect - set(CORE_TOOLS)) & set(non_core))
                    hits = sorted(matched(line.text, kw) & set(non_core))
                    rows.append({
                        "embedder": emb_name,
                        "mode": mode,
                        "tools": len(specs),
                        "id": line.id,
                        "lang": line.lang,
                        "group": line.group,
                        "source": embed_lines.source(line),
                        "split": embed_lines.split(line),
                        "need": need,
                        "keyword_hits": hits,
                        "need_ranks": {name: order.index(name) + 1 for name in need},
                        "top": [[name, round(score, 4)] for name, score in ranked[:8]],
                        "top_cos": round(ranked[0][1], 4),
                    })
            print(json.dumps({"embedder": emb_name, "mode": mode, "done": True}), flush=True)
    return rows, {
        name: {"median_ms": round(statistics.median(v), 1), "p90_ms": round(sorted(v)[int(0.9 * len(v))], 1),
               "calls": len(v)}
        for name, v in latency.items()
    }


def _rate(hits: int, total: int) -> str:
    return f"{hits}/{total}"


def summarize(rows: list[dict]) -> dict:
    out: dict = {}
    groups = defaultdict(list)
    for r in rows:
        groups[(r["embedder"], r["mode"], r["tools"])].append(r)
    for (emb, mode, tools), rs in sorted(groups.items()):
        cell: dict = {}
        for k in KS:
            entry: dict = {}
            for split in ("dev", "test"):
                for lang in ("en", "ja", "all"):
                    pick = [r for r in rs if r["split"] == split and r["need"] and lang in ("all", r["lang"])]
                    topk = sum(1 for r in pick if all(rank <= k for rank in r["need_ranks"].values()))
                    union = sum(
                        1 for r in pick
                        if all(rank <= k or name in r["keyword_hits"] for name, rank in r["need_ranks"].items())
                    )
                    kw = sum(1 for r in pick if set(r["need"]) <= set(r["keyword_hits"]))
                    entry[f"{split}_{lang}"] = {
                        "complete_topk": _rate(topk, len(pick)),
                        "complete_union": _rate(union, len(pick)),
                        "complete_keywords": _rate(kw, len(pick)),
                    }
            for split in ("dev", "test"):
                pick = [r for r in rs if r["split"] == split]
                extras = [
                    len(({n for n, _ in r["top"][:k]} | set(r["keyword_hits"])) - set(r["need"])) for r in pick
                ]
                entry[f"{split}_union_extra_per_line"] = round(statistics.mean(extras), 2)
            entry["watch_union"] = {
                r["id"]: sorted({n for n, _ in r["top"][:k]} | set(r["keyword_hits"]))
                for r in rs if r["id"] in WATCH
            }
            cell[f"k{k}"] = entry
        for split in ("dev", "test"):
            tool = [r["top_cos"] for r in rs if r["split"] == split and r["need"]]
            none = [r["top_cos"] for r in rs if r["split"] == split and not r["need"]]
            cell[f"{split}_top_cos"] = {
                "need_median": round(statistics.median(tool), 4) if tool else None,
                "need_min": min(tool) if tool else None,
                "no_need_median": round(statistics.median(none), 4),
                "no_need_max": max(none),
            }
        out[f"{emb}/{mode}/{tools}"] = cell
    return out


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    lines = embed_lines.lines()
    try:
        intent_bench.check_wording(lines)
        embed_lines.check_queries(lines)
    except (intent_bench.ExampleReuseError, embed_lines.QueryReuseError) as error:
        sys.exit(str(error))
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    client = EmbedClient(args.base_url)
    try:
        prefix = prefix_check(client)
        client.embed(EMBEDDERS["e5"].model, ["warm"])
        rows, latency = run(client, lines)
    finally:
        client.close()
    with (out / "retrieval.jsonl").open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    (out / "latency.json").write_text(json.dumps(latency, indent=2), encoding="utf-8")
    summary = {"lines": len(lines), "prefix_check": prefix, "latency": latency, "cells": summarize(rows)}
    (out / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"prefix_check": prefix, "latency": latency}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
