"""Compare two LM Studio servers on the same model.

Server URLs come from flags or environment variables. Nothing in this file
names a machine's address. Printed lines and the result files use the server name only.

    uv run --with httpx python harness/bench.py windows
    uv run --with httpx python harness/bench.py --framework-url URL cetibox [model]
"""

from __future__ import annotations

import argparse
import json
import os
import re
import statistics
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import httpx

MODEL = "google/gemma-4-e4b"
RUNS = 5
PARALLEL = 4
SHORT_PROMPT = "Explain what udon is in about 150 words."
SHORT_MAX_TOKENS = 256
LONG_MAX_TOKENS = 128
# ~120 characters, roughly 30 tokens. 100 copies land near 3000 tokens.
FILLER_SENTENCE = (
    "A small coastal town keeps its fishing boats in a stone harbor, "
    "and the morning market sells bread, oranges, and cold tea. "
)
FILLER_REPEATS = 100
TIMEOUT = httpx.Timeout(180.0, connect=5.0)
ROOT = Path(__file__).resolve().parent.parent

WINDOWS_URL_DEFAULT = "http://127.0.0.1:9977/v1"

COMPARE_FIELDS = ("quantization", "arch", "loaded_context_length")
_URL = re.compile(r"https?://[^\s\"']+")
_IPV4 = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")


def redact(text: str) -> str:
    """Drop URLs and IPv4 addresses from text that might be saved or printed."""
    return _IPV4.sub("<ip>", _URL.sub("<server>", text))


def origin_of(base: str) -> str:
    """Drop a trailing /v1 so native /api/v0 routes hit the server root."""
    trimmed = base.rstrip("/")
    if trimmed.endswith("/v1"):
        return trimmed[: -len("/v1")]
    return trimmed


# New on each process start, so a later run does not hit the prompt cache from an earlier one.
LONG_SALT = f"{time.time_ns()}"


def long_prompt(run_index: int) -> str:
    """Build a ~3000-token prompt with a unique opening line.

    The opening line changes every run so a prefix cache cannot skip the prefill.
    """
    nonce = f"Pass {LONG_SALT} case {run_index} of the benchmark follows."
    body = FILLER_SENTENCE * FILLER_REPEATS
    return f"{nonce}\n\n{body}\n\nSummarize the notes above in about 100 words."


def percentile_summary(values: list[float | None], digits: int) -> str:
    nums = [value for value in values if value is not None]
    if not nums:
        return "n/a"
    mid = statistics.median(nums)
    return f"{mid:.{digits}f} ({min(nums):.{digits}f}-{max(nums):.{digits}f})"


def stream_chat(
    client: httpx.Client,
    base: str,
    prompt: str,
    max_tokens: int,
) -> dict:
    """Stream one chat completion and time the content deltas."""
    url = base.rstrip("/") + "/chat/completions"
    body = {
        "model": MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0,
        "max_tokens": max_tokens,
        "stream": True,
        "stream_options": {"include_usage": True},
        # The loaded model thinks by default and spends the token budget before the answer.
        "reasoning_effort": "none",
    }
    started = time.perf_counter()
    first_at: float | None = None
    last_at: float | None = None
    content_chunks = 0
    usage: dict | None = None
    with client.stream("POST", url, json=body) as response:
        if response.status_code >= 400:
            detail = response.read().decode("utf-8", "replace")[:500]
            raise RuntimeError(f"HTTP {response.status_code}: {detail}")
        for line in response.iter_lines():
            if not line or line.startswith(":"):
                continue
            if not line.startswith("data:"):
                continue
            payload = line[5:].strip()
            if payload == "[DONE]":
                break
            chunk = json.loads(payload)
            if chunk.get("usage"):
                usage = chunk["usage"]
            choices = chunk.get("choices") or []
            if not choices:
                continue
            delta = choices[0].get("delta") or {}
            content = delta.get("content") or delta.get("reasoning_content")
            if content:
                now = time.perf_counter()
                content_chunks += 1
                if first_at is None:
                    first_at = now
                last_at = now
    ended = time.perf_counter()
    if first_at is None or last_at is None:
        raise RuntimeError("stream ended with no content tokens")

    if usage and usage.get("completion_tokens"):
        completion_tokens = int(usage["completion_tokens"])
        token_source = "usage"
    else:
        completion_tokens = content_chunks
        token_source = "chunks"
    prompt_tokens = int(usage["prompt_tokens"]) if usage and usage.get("prompt_tokens") else None
    details = (usage or {}).get("completion_tokens_details") or {}
    reasoning_tokens = details.get("reasoning_tokens")

    ttft_s = first_at - started
    decode_span = last_at - first_at
    decode_tps = completion_tokens / decode_span if decode_span > 0 else None
    prompt_tps = prompt_tokens / ttft_s if prompt_tokens and ttft_s > 0 else None
    return {
        "ttft_ms": ttft_s * 1000,
        "decode_tps": decode_tps,
        "prompt_tps": prompt_tps,
        "total_s": ended - started,
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "content_chunks": content_chunks,
        "token_source": token_source,
        "decode_span_s": decode_span,
        "reasoning_tokens": reasoning_tokens,
    }


def native_chat(client: httpx.Client, base: str, prompt: str) -> dict:
    """One non-streamed call against LM Studio's /api/v0/chat/completions."""
    url = origin_of(base) + "/api/v0/chat/completions"
    body = {
        "model": MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0,
        "max_tokens": SHORT_MAX_TOKENS,
        "stream": False,
        "reasoning_effort": "none",
    }
    started = time.perf_counter()
    response = client.post(url, json=body)
    elapsed = time.perf_counter() - started
    if response.status_code >= 400:
        raise RuntimeError(f"HTTP {response.status_code}: {response.text[:500]}")
    payload = response.json()
    stats = payload.get("stats") or {}
    return {
        "total_s": elapsed,
        "stats": stats,
        "usage": payload.get("usage"),
        "tokens_per_second": stats.get("tokens_per_second"),
        "time_to_first_token": stats.get("time_to_first_token"),
    }


def load_model_info(client: httpx.Client, base: str) -> dict:
    url = origin_of(base) + "/api/v0/models"
    response = client.get(url)
    response.raise_for_status()
    payload = response.json()
    for item in payload.get("data") or []:
        if item.get("id") == MODEL:
            return item
    raise RuntimeError(f"{MODEL} is not in GET /api/v0/models")


def run_repeated(
    client: httpx.Client,
    base: str,
    name: str,
    label: str,
    prompt_for: Callable[[int], str],
    max_tokens: int,
) -> list[dict]:
    runs: list[dict] = []
    for index in range(1, RUNS + 1):
        measured = stream_chat(client, base, prompt_for(index), max_tokens)
        measured["run"] = index
        runs.append(measured)
        print(
            f"  {name} {label} {index}/{RUNS}  "
            f"ttft={measured['ttft_ms']:.0f}ms  "
            f"decode={_num(measured['decode_tps'])} tok/s  "
            f"prompt={_num(measured['prompt_tps'])} tok/s  "
            f"total={measured['total_s']:.2f}s  "
            f"prompt_tokens={measured['prompt_tokens']}  "
            f"completion_tokens={measured['completion_tokens']} "
            f"({measured['token_source']})"
            + (
                f"  WARNING reasoning_tokens={measured['reasoning_tokens']}"
                if measured.get("reasoning_tokens")
                else ""
            ),
            flush=True,
        )
    return runs


def run_parallel(client: httpx.Client, base: str, name: str) -> list[dict]:
    batches: list[dict] = []
    for index in range(1, RUNS + 1):
        wall_start = time.perf_counter()
        with ThreadPoolExecutor(max_workers=PARALLEL) as pool:
            futures = [
                pool.submit(stream_chat, client, base, SHORT_PROMPT, SHORT_MAX_TOKENS)
                for _ in range(PARALLEL)
            ]
            requests: list[dict] = []
            for slot, future in enumerate(futures, start=1):
                # A worker failure is recorded on that slot so the other three still count.
                try:
                    measured = future.result()
                except Exception as exc:  # noqa: BLE001
                    measured = {"error": redact(f"{type(exc).__name__}: {exc}")}
                measured["slot"] = slot
                requests.append(measured)
        wall_s = time.perf_counter() - wall_start
        completion_tokens = sum(item.get("completion_tokens") or 0 for item in requests)
        combined_tps = completion_tokens / wall_s if wall_s > 0 else None
        batch = {
            "run": index,
            "requests": requests,
            "wall_s": wall_s,
            "completion_tokens": completion_tokens,
            "combined_tps": combined_tps,
        }
        batches.append(batch)
        rates = ", ".join(
            _num(item.get("decode_tps")) if "error" not in item else "error"
            for item in requests
        )
        print(
            f"  {name} parallel {index}/{RUNS}  "
            f"each decode tok/s: {rates}  "
            f"combined={_num(combined_tps)} tok/s  "
            f"wall={wall_s:.2f}s  "
            f"completion_tokens={completion_tokens}",
            flush=True,
        )
    return batches


def _num(value: float | None) -> str:
    if value is None:
        return "n/a"
    return f"{value:.1f}"


def field_warnings(loaded: list[dict]) -> list[str]:
    warnings: list[str] = []
    if len(loaded) < 2:
        return warnings
    for field in COMPARE_FIELDS:
        values = {item["name"]: (item.get("model") or {}).get(field) for item in loaded}
        if len(set(values.values())) > 1:
            detail = ", ".join(f"{name}={value}" for name, value in values.items())
            warnings.append(f"{field} differs: {detail}")
    return warnings


def collect(row_runs: list[dict], key: str) -> list[float | None]:
    return [item.get(key) for item in row_runs]


def parallel_request_values(batches: list[dict], key: str) -> list[float | None]:
    values: list[float | None] = []
    for batch in batches:
        for item in batch["requests"]:
            if "error" in item:
                continue
            values.append(item.get(key))
    return values


def render_markdown(report: dict) -> str:
    lines: list[str] = []
    lines.append("# LM Studio benchmark")
    lines.append("")
    lines.append(
        f"Model `{MODEL}`. Temperature 0. `reasoning_effort` none, so the token budget is the answer "
        f"and not a thinking trace. {RUNS} counted runs per test. One warmup per server is excluded."
    )
    lines.append("")
    lines.append("Streaming metrics:")
    lines.append("")
    lines.append("- TTFT is the first content delta minus the request start, in milliseconds.")
    lines.append("- Decode tok/s is completion tokens divided by the time from the first content delta to the last.")
    lines.append("- Prompt tok/s is prompt tokens divided by TTFT. The long-prompt test is the prefill measurement.")
    lines.append("- Parallel combined tok/s is the sum of completion tokens divided by the wall clock of that batch of 4.")
    lines.append("- Completion counts come from the final usage chunk (`stream_options.include_usage`). Content chunks are the fallback.")
    lines.append("")
    lines.append(
        "The short prompt is the same text every time, including warmup, so later short runs can hit a prompt cache. "
        "Each long prompt starts with a different opening line so the prefill is not served from cache."
    )
    lines.append("")
    lines.append("## Models")
    lines.append("")
    lines.append("| Server | Hardware | Quantization | Arch | Loaded context | State |")
    lines.append("| --- | --- | --- | --- | --- | --- |")
    for server in report["servers"]:
        if server.get("skipped"):
            lines.append(
                f"| {server['name']} | {server['hardware']} | skipped | skipped | skipped | {server['skipped']} |"
            )
            continue
        model = server["model"]
        lines.append(
            f"| {server['name']} | {server['hardware']} | {model.get('quantization')} | "
            f"{model.get('arch')} | {model.get('loaded_context_length')} | {model.get('state')} |"
        )
    lines.append("")
    if report["warnings"]:
        lines.append("## Warnings")
        lines.append("")
        for warning in report["warnings"]:
            lines.append(f"- {warning}")
        lines.append("")
    lines.append("A cell is median (min-max).")
    lines.append("")
    lines.append("| Server | Test | TTFT ms | Decode tok/s | Prompt tok/s |")
    lines.append("| --- | --- | --- | --- | --- |")
    for server in report["servers"]:
        tests = server.get("tests")
        if server.get("skipped") or not tests:
            lines.append(f"| {server['name']} | all | skipped | skipped | skipped |")
            continue
        rows = (
            ("short", tests.get("short"), False),
            ("long-prompt", tests.get("long-prompt"), False),
            ("parallel (per request)", tests.get("parallel"), True),
        )
        for label, data, is_parallel in rows:
            if not data:
                lines.append(f"| {server['name']} | {label} | n/a | n/a | n/a |")
                continue
            if is_parallel:
                ttft = parallel_request_values(data, "ttft_ms")
                decode = parallel_request_values(data, "decode_tps")
                prompt = parallel_request_values(data, "prompt_tps")
            else:
                ttft = collect(data, "ttft_ms")
                decode = collect(data, "decode_tps")
                prompt = collect(data, "prompt_tps")
            lines.append(
                f"| {server['name']} | {label} | {percentile_summary(ttft, 0)} | "
                f"{percentile_summary(decode, 1)} | {percentile_summary(prompt, 1)} |"
            )
    lines.append("")
    for server in report["servers"]:
        if server.get("error"):
            lines.append(f"{server['name']} stopped early: {server['error']}")
            lines.append("")
    lines.append("## Parallel batches")
    lines.append("")
    lines.append("Each cell under a slot is that request's decode tok/s. Combined is batch throughput.")
    lines.append("")
    lines.append("| Server | Run | Slot 1 | Slot 2 | Slot 3 | Slot 4 | Combined tok/s |")
    lines.append("| --- | --- | --- | --- | --- | --- | --- |")
    for server in report["servers"]:
        tests = server.get("tests") or {}
        if not tests.get("parallel"):
            continue
        for batch in tests["parallel"]:
            slots = []
            for item in batch["requests"]:
                if "error" in item:
                    slots.append("error")
                else:
                    slots.append(_num(item.get("decode_tps")))
            while len(slots) < PARALLEL:
                slots.append("n/a")
            lines.append(
                f"| {server['name']} | {batch['run']} | {slots[0]} | {slots[1]} | "
                f"{slots[2]} | {slots[3]} | {_num(batch.get('combined_tps'))} |"
            )
        combined = [batch.get("combined_tps") for batch in tests["parallel"]]
        lines.append(
            f"| {server['name']} | median (min-max) |  |  |  |  | {percentile_summary(combined, 1)} |"
        )
    lines.append("")
    lines.append("## Native cross-check")
    lines.append("")
    lines.append(
        "One non-streamed short prompt per server on `POST /api/v0/chat/completions`. "
        "Figures are the server's own `stats` fields. LM Studio reports `time_to_first_token` in seconds."
    )
    lines.append("")
    lines.append("| Server | tokens_per_second | time_to_first_token (s) | Client total (s) |")
    lines.append("| --- | --- | --- | --- |")
    for server in report["servers"]:
        native = server.get("native")
        if server.get("skipped"):
            lines.append(f"| {server['name']} | skipped | skipped | skipped |")
            continue
        if not native:
            lines.append(f"| {server['name']} | n/a | n/a | n/a |")
            continue
        if native.get("error"):
            lines.append(f"| {server['name']} | error | error | {native['error']} |")
            continue
        lines.append(
            f"| {server['name']} | {native.get('tokens_per_second')} | "
            f"{native.get('time_to_first_token')} | {native['total_s']:.2f} |"
        )
    lines.append("")
    return "\n".join(lines)


def probe_server(client: httpx.Client, server: dict) -> dict:
    name = server["name"]
    base = server["base"]
    record = {
        "name": name,
        "hardware": server["hardware"],
        "model": None,
        "skipped": None,
        "error": None,
        "warmup": None,
        "tests": None,
        "native": None,
    }
    print(f"\n== {name}", flush=True)
    try:
        model = load_model_info(client, base)
    except (httpx.TransportError, httpx.HTTPStatusError, RuntimeError) as exc:
        record["skipped"] = redact(f"{type(exc).__name__}: {exc}")
        print(f"SKIP {name}: {record['skipped']}", flush=True)
        return record
    record["model"] = {
        "id": model.get("id"),
        "quantization": model.get("quantization"),
        "arch": model.get("arch"),
        "loaded_context_length": model.get("loaded_context_length"),
        "max_context_length": model.get("max_context_length"),
        "state": model.get("state"),
        "compatibility_type": model.get("compatibility_type"),
    }
    info = record["model"]
    print(
        f"  model {info['id']}  quant={info['quantization']}  arch={info['arch']}  "
        f"loaded_context={info['loaded_context_length']}  state={info['state']}",
        flush=True,
    )
    if info["state"] != "loaded":
        record["skipped"] = f"model state is {info['state']}"
        print(f"SKIP {name}: {record['skipped']}", flush=True)
    return record


def benchmark_server(client: httpx.Client, record: dict, base: str) -> None:
    name = record["name"]
    print(f"\n== benchmark {name}", flush=True)
    try:
        print("  warmup (not counted)", flush=True)
        record["warmup"] = stream_chat(client, base, SHORT_PROMPT, SHORT_MAX_TOKENS)
        record["tests"] = {}
        record["tests"]["short"] = run_repeated(
            client,
            base,
            name,
            "short",
            lambda _index: SHORT_PROMPT,
            SHORT_MAX_TOKENS,
        )
        record["tests"]["long-prompt"] = run_repeated(
            client,
            base,
            name,
            "long-prompt",
            long_prompt,
            LONG_MAX_TOKENS,
        )
        record["tests"]["parallel"] = run_parallel(client, base, name)
        print(f"  {name} native /api/v0/chat/completions", flush=True)
        record["native"] = native_chat(client, base, SHORT_PROMPT)
        native = record["native"]
        print(
            f"  native tokens_per_second={native.get('tokens_per_second')}  "
            f"time_to_first_token={native.get('time_to_first_token')}",
            flush=True,
        )
    except (httpx.TransportError, httpx.HTTPStatusError, RuntimeError) as exc:
        record["error"] = redact(f"{type(exc).__name__}: {exc}")
        print(f"STOP {name}: {record['error']}", flush=True)


def build_servers(windows_url: str, framework_url: str) -> tuple[dict, ...]:
    servers = [
        {
            "name": "windows",
            "base": windows_url,
            "hardware": "RTX 4070, LM Studio on this PC",
        }
    ]
    if framework_url:
        servers.append(
            {
                "name": "cetibox",
                "base": framework_url,
                "hardware": "Framework Desktop, LM Studio on Ubuntu",
            }
        )
    return tuple(servers)


def main() -> None:
    global MODEL
    parser = argparse.ArgumentParser(description="Compare LM Studio servers on one model.")
    parser.add_argument(
        "--windows-url",
        default=os.environ.get("LLM_BENCH_WINDOWS_URL", WINDOWS_URL_DEFAULT),
    )
    parser.add_argument(
        "--framework-url",
        default=os.environ.get("LLM_BENCH_FRAMEWORK_URL", ""),
    )
    parser.add_argument("server", nargs="?", choices=("windows", "cetibox"))
    parser.add_argument("model", nargs="?")
    args = parser.parse_args()
    if args.model:
        MODEL = args.model
    servers = build_servers(args.windows_url, args.framework_url)
    if args.server:
        servers = tuple(server for server in servers if server["name"] == args.server)
        if not servers:
            raise SystemExit("The Framework Desktop URL is not set. Pass --framework-url or LLM_BENCH_FRAMEWORK_URL.")
    report = {
        "model": MODEL,
        "created": datetime.now(timezone.utc).isoformat(),
        "runs": RUNS,
        "servers": [],
        "warnings": [],
    }
    with httpx.Client(timeout=TIMEOUT, trust_env=False, limits=httpx.Limits(max_connections=8)) as client:
        for server in servers:
            report["servers"].append(probe_server(client, server))
        report["warnings"] = field_warnings(
            [server for server in report["servers"] if server.get("model") and not server.get("skipped")]
        )
        for warning in report["warnings"]:
            print(f"WARNING: {warning}", flush=True)
        if not report["warnings"] and sum(1 for server in report["servers"] if not server.get("skipped")) >= 2:
            print("Model quantization, arch, and loaded context length match.", flush=True)
        for server, record in zip(servers, report["servers"], strict=True):
            if record.get("skipped"):
                continue
            benchmark_server(client, record, server["base"])

    suffix = f"-{args.server}" if args.server else ""
    if MODEL != "google/gemma-4-e4b":
        suffix += "-" + MODEL.replace("/", "-")
    raw_path = ROOT / f"raw{suffix}.json"
    md_path = ROOT / f"results{suffix}.md"
    raw_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    md_path.write_text(render_markdown(report), encoding="utf-8")
    print(f"\nWrote {md_path}")
    print(f"Wrote {raw_path}")
    print("\n" + render_markdown(report))


if __name__ == "__main__":
    main()
