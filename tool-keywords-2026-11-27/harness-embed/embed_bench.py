"""Phase B of the embedding bench (#13): the live intent check on keyword, embedding and union lists.

Same call as tool_keyword_bench.py: CetiMind's IntentRouter, qwen3.5-4b, thinking off, temperature 0, the live
intent examples. The core set is the four Timer tools, except the webexp arms, which add web_search as CetiMind
ships it (#159). Variants, interleaved per line and repeat:

  full                   every tool
  strict                 core tools plus keyword matches
  expand                 strict plus more_tools; picking it reruns the check on the full list
  webexp                 web core plus keyword matches plus more_tools (what CetiMind ships)
  union_{emb}_k{k}       strict plus the embedder's top k non-core tools
  embed_{emb}_k{k}       core tools plus the top k, no keywords
  webexp_union_{emb}_k{k} webexp plus the top k tools outside web core

emb is e5 or nomic (with prefixes), always with the name + description doc text, which Phase A chose. Lists keep
offered order, so the core tools stay first. Each check embeds its line once, and that call's time is recorded as
embed_ms, apart from the intent check's ms.

    uv run --project CETIMIND python harness-embed/embed_bench.py --base-url http://HOST:PORT/v1 --out DIR
        [--fakes 10|30|60] [--variants ...] [--repeats 5]
Writes DIR/calls.jsonl (one row per check) and DIR/tokens.json (server prompt tokens per distinct list).
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import os
import random
import sys
import tempfile
import time
from pathlib import Path

if not os.environ.get("CETIMIND_DATA_DIR"):
    os.environ["CETIMIND_DATA_DIR"] = tempfile.mkdtemp(prefix="cetimind-embed-")
sys.path.insert(0, str(Path(__file__).parent))

import embed_lines  # noqa: E402
import fake_tools  # noqa: E402
import heavy  # noqa: E402
import intent_bench  # noqa: E402
import tool_keyword_bench as tkb  # noqa: E402
from embed_index import EMBEDDERS, EmbedClient, ToolIndex  # noqa: E402
from intent_bench import CAPS, LIVE_TOOLS, MODEL, right  # noqa: E402
from tool_filter import MORE_TOOLS, narrow  # noqa: E402
from tool_keywords import CORE_TOOLS  # noqa: E402

from cetimind.app.router import FailedRoute, RouteTurn  # noqa: E402
from cetimind.core.calls import task_messages, wire_messages  # noqa: E402
from cetimind.core.instructions import INTENT_INSTRUCTION  # noqa: E402
from cetimind.app.intent import _intent_data  # noqa: E402
from cetimind.llm.client import _function_tool  # noqa: E402

WEB_CORE = (*CORE_TOOLS, "web_search")
DEFAULT = (
    "full,strict,expand,webexp,union_e5_k3,union_e5_k5,union_e5_k8,union_nomic_k5,embed_e5_k5,webexp_union_e5_k5"
)
SMALL = "full,strict,expand,webexp,union_e5_k1,union_nomic_k1,embed_e5_k1,webexp_union_e5_k1"


def parse(name: str) -> tuple[str, str | None, int]:
    """(kind, embedder, k) for a variant name. A gate arm (m02) carries its margin in hundredths as k."""
    parts = name.split("_")
    if parts[-1][:1] in ("k", "m") and parts[-1][1:].isdigit():
        return "_".join(parts[:-2]), parts[-2], int(parts[-1][1:])
    return name, None, 0


def gate(line: str, ranked: list[tuple[str, float]], margin: float, offered: tuple) -> list[str]:
    """The webexp_gate pick: the top tool alone, and only when no non-core keyword matched the line and its cosine
    beats the second tool's by at least margin. Added 2026-11-28 after the smoke run showed the union's top k pulling
    near-topic module tools into small talk; margin 0.02 is the one the dev lines pick in Phase A."""
    hits = {spec.name for spec in narrow(line, offered, core=WEB_CORE, keywords=tkb.KEYWORDS)} - set(WEB_CORE)
    if hits or len(ranked) < 2 or ranked[0][1] - ranked[1][1] < margin:
        return []
    return [ranked[0][0]]


def lists_for(kind: str, line: str, top: list[str], offered: tuple) -> tuple:
    """The first list for a variant, given the embedder's top names (already cut to k)."""
    names_of = lambda specs: {spec.name for spec in specs}  # noqa: E731
    if kind == "full":
        return offered
    if kind in ("strict", "expand", "union"):
        base = names_of(narrow(line, offered, keywords=tkb.KEYWORDS))
        keep = base | set(top) if kind == "union" else base
        specs = tuple(spec for spec in offered if spec.name in keep)
        return (*specs, MORE_TOOLS) if kind == "expand" else specs
    if kind == "embed":
        keep = set(CORE_TOOLS) | set(top)
        return tuple(spec for spec in offered if spec.name in keep)
    if kind in ("webexp", "webexp_union", "webexp_gate"):
        keep = names_of(narrow(line, offered, core=WEB_CORE, keywords=tkb.KEYWORDS))
        if kind != "webexp":
            keep |= set(top)
        specs = tuple(spec for spec in offered if spec.name in keep)
        return (*specs, MORE_TOOLS) if len(specs) < len(offered) else specs
    raise ValueError(kind)


def run_live(client, embed: EmbedClient, lines, offered, variants, out: Path, repeats: int, seed: int) -> list[dict]:
    from cetimind.app.intent import IntentRouter

    router = IntentRouter(client)
    parsed = {name: parse(name) for name in variants}
    indexes = {emb: ToolIndex(embed, EMBEDDERS[emb], "desc", offered) for _, emb, _ in parsed.values() if emb}
    last = {lang: heavy.HISTORY[lang][-1][1] for lang in ("en", "ja")}
    client.chat([{"role": "user", "content": "hi"}], think=False)
    started = time.perf_counter()
    rows: list[dict] = []
    with (out / "calls.jsonl").open("w", encoding="utf-8") as handle:
        for repeat in range(repeats):
            rng = random.Random(seed + repeat)
            for line in lines:
                order = list(variants)
                rng.shuffle(order)
                for name in order:
                    kind, emb, k = parsed[name]
                    top: list[str] = []
                    embed_ms = None
                    if emb:
                        core = WEB_CORE if kind in ("webexp_union", "webexp_gate") else CORE_TOOLS
                        index = indexes[emb]
                        vec, embed_ms = index.query(line.text)
                        candidates = [spec.name for spec in offered if spec.name not in core]
                        ranked = index.rank(vec, candidates)
                        if kind == "webexp_gate":
                            top = gate(line.text, ranked, k / 100, offered)
                        else:
                            top = [n for n, _ in ranked[:k]]
                    specs = lists_for(kind, line.text, top, offered)
                    turn = RouteTurn(line.text, last[line.lang], specs, False, None)
                    t0 = time.perf_counter()
                    chosen = router.decide(turn)
                    first = set() if isinstance(chosen, FailedRoute) else {spec.name for spec in chosen}
                    expanded = MORE_TOOLS.name in first
                    if expanded:
                        chosen = router.decide(dataclasses.replace(turn, tools=offered))
                    ms = (time.perf_counter() - t0) * 1000
                    failed = isinstance(chosen, FailedRoute)
                    picked = None if failed else {spec.name for spec in chosen}
                    row = {
                        "variant": name, "repeat": repeat, "id": line.id, "lang": line.lang, "line": line.text,
                        "group": line.group, "source": embed_lines.source(line), "split": embed_lines.split(line),
                        "need": line.need, "expect": sorted(line.expect), "top": top,
                        "offered": [s.name for s in specs], "picked": None if picked is None else sorted(picked),
                        "expanded": expanded, "failed": failed, "right": right(line, picked),
                        "ms": round(ms, 1), "embed_ms": None if embed_ms is None else round(embed_ms, 1),
                    }
                    rows.append(row)
                    handle.write(json.dumps(row, ensure_ascii=False) + "\n")
                    handle.flush()
            print(json.dumps({"repeat": repeat, "elapsed_s": round(time.perf_counter() - started)}), flush=True)
    return rows


def count_tokens(client, rows: list[dict], offered) -> dict:
    """Server prompt tokens for every distinct first list: the intent prompt on an empty line, and the tools block
    on a one-word chat less the same chat with no tools."""
    by_name = {spec.name: spec for spec in (*offered, MORE_TOOLS)}
    base_msgs = [{"role": "user", "content": "hi"}]
    base = tkb._real_tokens(client, base_msgs)
    table = {}
    for names in sorted({tuple(r["offered"]) for r in rows}, key=len):
        specs = tuple(by_name[n] for n in names)
        tools = tuple(s for s in specs if s.name != MORE_TOOLS.name)
        intent_msgs = wire_messages(
            task_messages(INTENT_INSTRUCTION, _intent_data(RouteTurn("hi", "", specs, False, None)))
        )
        table[",".join(names)] = {
            "intent_prompt": tkb._count(client, list(intent_msgs)),
            "tools_block": tkb._minus(tkb._count(client, base_msgs, [_function_tool(s) for s in tools]), base),
        }
    return table


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    parser.add_argument("--base-url", required=True)
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--seed", type=int, default=20261126)
    parser.add_argument("--fakes", type=int, default=0)
    parser.add_argument("--variants", default="")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    offered = LIVE_TOOLS
    if args.fakes:
        offered = (*LIVE_TOOLS, *fake_tools.fake_tools(args.fakes))
        tkb.KEYWORDS.update({spec.name: fake_tools.FAKE_KEYWORDS[spec.name] for spec in offered[len(LIVE_TOOLS):]})
    variants = [v for v in (args.variants or (DEFAULT if args.fakes else SMALL)).split(",") if v]
    lines = embed_lines.lines()
    try:
        intent_bench.check_wording(lines)
        tkb.check_keywords(lines)
        embed_lines.check_queries(lines)
    except (intent_bench.ExampleReuseError, tkb.KeywordReuseError, embed_lines.QueryReuseError) as error:
        sys.exit(str(error))
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "config.json").write_text(json.dumps({
        "tools": len(offered), "fakes": args.fakes, "variants": variants, "repeats": args.repeats,
        "seed": args.seed, "lines": len(lines), "model": MODEL,
    }, indent=2), encoding="utf-8")
    from cetimind.llm.client import LlmClient

    client = LlmClient(args.base_url, MODEL, "unused", max_tokens=2048, capabilities=CAPS)
    embed = EmbedClient(args.base_url)
    try:
        rows = run_live(client, embed, lines, offered, variants, out, args.repeats, args.seed)
        tokens = count_tokens(client, rows, offered)
        (out / "tokens.json").write_text(json.dumps(tokens, indent=2), encoding="utf-8")
    finally:
        client.close()
        embed.close()


if __name__ == "__main__":
    main()
