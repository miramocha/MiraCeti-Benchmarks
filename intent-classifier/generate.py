"""Generate and cross-check English intent lines on a local LM Studio server.

Writers alternate. MiniCPM checks every line, and the writer that did not
write the line checks it too. A restart skips finished batch files.

    uv run --with httpx python intent-classifier/generate.py
    uv run --with httpx python intent-classifier/generate.py --sample 30

Load Qwen4, GPT-OSS 20B, and MiniCPM before the first command. The script
does not load or unload models.
"""

from __future__ import annotations

import argparse
import json
import os
import random
import re
import sys
import time
import tomllib
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

ROOT = Path(__file__).resolve().parent
GEN_DIR = ROOT / "data" / "gen"
TRAIN_PATH = ROOT / "data" / "train.jsonl"
TEST_PATH = ROOT / "data" / "test.jsonl"
NOTES_PATH = ROOT / "notes.md"
LOCAL_PATH = ROOT / "local.toml"

TOOLS = (
    "no_tool",
    "current_time",
    "schedule_create",
    "schedule_list",
    "schedule_cancel",
    "web_search",
    "http_get",
)
TOOL_SET = frozenset(TOOLS)
BATCH_LABELS = (*TOOLS, "mixed")
WRITERS = ("qwen", "gpt")
DEFAULT_TARGET = 200
DEFAULT_NO_TOOL = 300
DEFAULT_MIXED = 200
DEFAULT_BATCH = 50
DEFAULT_MAX_BATCHES = 12
DEFAULT_SEED = 20261214
MAX_TOKENS = 8192
DEFAULT_REASONING_CAP = 256
CHARS_PER_TOKEN = 4
QWEN_DEFAULT = "qwen/qwen4-35b-a3b"
MINICPM_DEFAULT = "minicpm5-15b-a2.5b"

GENERATE_PROMPT = """You are writing training data for an intent router in a voice and chat companion app.
The user talks to an AI companion named Natsuki, by voice or chat, often while streaming or
playing games. The router reads one user line and decides which tool, if any, the
companion needs before it replies.

Tools:
- current_time: the user wants the current time, date, or day.
- schedule_create: the user wants a reminder, timer, alarm, or scheduled event set up.
- schedule_list: the user wants to see or check reminders, timers, or events already set.
- schedule_cancel: the user wants to cancel, delete, stop, or clear an existing reminder,
  timer, or event.
- web_search: the user wants something looked up that needs fresh or outside facts
  (news, prices, scores, release dates, "what is X", facts the companion can't know).
- http_get: the user wants a specific URL or web page fetched or read.
- no_tool: the line is just conversation. Chat, feelings, opinions, jokes, greetings,
  reactions to a game, questions about the companion herself, or anything she can answer
  from the conversation alone.

Write {N} user lines for the label: {LABEL}

Rules:
- English only. Every object has "lang": "en". Write casual spoken English.
- Vary length (2 to 30 words), tone (tired, excited, sarcastic, polite, rambling),
  and phrasing. Include voice-transcript style lines: no punctuation, filler words
  ("uh", "like"), small mistakes.
- Avoid repeating the same verb or template. No two lines should share the first three words.
- About a quarter of the lines must be hard cases for this label:
  - For a tool label: indirect requests ("ugh I'm gonna forget the laundry in 20"),
    lines where the tool word never appears.
  - For no_tool: near misses that mention time, reminders, searching, or links but don't
    need a tool ("I always forget my reminders lol", "time flies huh", "searching for
    loot in this dungeon", "remember when you set that alarm yesterday? so funny").
- If LABEL is "mixed", write lines that need exactly two tools
  (for example "what time is it, and remind me in an hour to stretch").
- No real people's names, no personal info, no URLs except clearly fake ones like
  https://example.com/... for http_get.

Output JSON Lines only, one object per line, no commentary.
For a single label, "labels" is that one tool, such as ["web_search"] or ["no_tool"].
For mixed, "labels" lists both tools, such as ["current_time", "schedule_create"].
Never put "mixed" in "labels".
{"text": "...", "labels": ["web_search"], "lang": "en", "hard": false}
"""

CHECK_PROMPT = """You check labels for an intent router dataset. Tools and their meanings:
- current_time: the user wants the current time, date, or day.
- schedule_create: the user wants a reminder, timer, alarm, or scheduled event set up.
- schedule_list: the user wants to see or check reminders, timers, or events already set.
- schedule_cancel: the user wants to cancel, delete, stop, or clear an existing reminder,
  timer, or event.
- web_search: the user wants something looked up that needs fresh or outside facts
  (news, prices, scores, release dates, "what is X", facts the companion can't know).
- http_get: the user wants a specific URL or web page fetched or read.
- no_tool: the line is just conversation. Chat, feelings, opinions, jokes, greetings,
  reactions to a game, questions about the companion herself, or anything she can answer
  from the conversation alone.

For each JSON line below, decide which tool or tools the line truly needs. Be strict:
if the line is just talk about time, reminders, or searching without asking for an action,
the answer is no_tool. A line that needs two tools lists both. Do not answer "mixed".

Return JSON Lines only, one per input line, in the same order:
{"text": "...", "labels": ["no_tool"], "agree": true, "note": ""}
Use "agree": false and a short note when your labels differ from the input labels.

Lines:
{LINES}
"""

_PUNCT = re.compile(r"[^a-z0-9\s]+")
_SPACE = re.compile(r"\s+")
_FENCE = re.compile(r"^```[a-zA-Z0-9]*\s*|\s*```$")


class BatchFailed(Exception):
    """A writer or checker batch was still unusable after one retry."""


def normalize(text: str) -> str:
    """Lowercase, strip punctuation, and collapse whitespace."""
    return _SPACE.sub(" ", _PUNCT.sub(" ", text.lower())).strip()


def slug(model: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "-", model).strip("-")


def origin_of(base: str) -> str:
    parts = urlsplit(base)
    return urlunsplit((parts.scheme, parts.netloc, "", "", ""))


def targets_from(default: int, no_tool: int, mixed: int) -> dict[str, int]:
    table = {label: default for label in TOOLS}
    table["no_tool"] = no_tool
    table["mixed"] = mixed
    return table


def other_writer(writer: str) -> str:
    return "gpt" if writer == "qwen" else "qwen"


def writer_room(counts: dict, label: str, writer: str, targets: dict[str, int]) -> bool:
    """True when this writer may still add a kept line for this label."""
    half = targets[label] // 2
    return counts[label][writer] < half


def empty_counts() -> dict[str, dict[str, int]]:
    return {label: {writer: 0 for writer in WRITERS} for label in BATCH_LABELS}


def next_request(
    counts: dict,
    done: dict,
    targets: dict[str, int],
    max_batches: int,
    last: str | None = None,
    blocked: set[tuple[str, str]] | None = None,
) -> tuple[str, str] | None:
    """Pick the next (label, writer). Prefer the writer further below its half."""
    blocked = blocked or set()
    choice = None
    best = None
    for label in BATCH_LABELS:
        for writer in WRITERS:
            if (label, writer) in blocked:
                continue
            if done[label][writer] >= max_batches:
                continue
            if not writer_room(counts, label, writer, targets):
                continue
            half = targets[label] // 2
            deficit = half - counts[label][writer]
            key = (
                deficit,
                -done[label][writer],
                0 if writer != last else -1,
                1 if writer == "qwen" else 0,
            )
            if best is None or key > best:
                best = key
                choice = (label, writer)
    return choice


def hard_note(hard: int, kept: int) -> str | None:
    """One sentence when the hard share has left 15–35%. None inside that band."""
    if kept <= 0:
        return None
    share = hard / kept
    if share < 0.15:
        return "On this batch, make about half the lines hard cases."
    if share > 0.35:
        return "On this batch, make no more than one line in ten a hard case."
    return None


def generate_prompt(label: str, count: int, run: int, note: str | None) -> str:
    text = GENERATE_PROMPT.replace("{N}", str(count)).replace("{LABEL}", label)
    text += f"\nThis is batch {run}. Do not repeat a line from an earlier batch.\n"
    if note:
        text += note + "\n"
    return text


def check_prompt(lines: list[dict]) -> str:
    body = "\n".join(json.dumps(row, ensure_ascii=False) for row in lines)
    return CHECK_PROMPT.replace("{LINES}", body)


def strip_fences(text: str) -> str:
    body = text.strip()
    if body.startswith("```"):
        lines = body.splitlines()
        lines = lines[1:]
        if lines and lines[-1].strip().startswith("```"):
            lines = lines[:-1]
        body = "\n".join(lines).strip()
    return _FENCE.sub("", body).strip()


def parse_jsonl(text: str) -> list[dict]:
    """Parse JSON lines, a fenced block, or a JSON array."""
    body = strip_fences(text)
    if not body:
        raise ValueError("empty model output")
    rows: list[dict] = []
    for line in body.splitlines():
        line = line.strip().rstrip(",")
        if not line or line in ("[", "]"):
            continue
        rows.append(json.loads(line))
    if rows:
        return rows
    payload = json.loads(body)
    if isinstance(payload, list) and payload:
        return payload
    raise ValueError("no JSON lines")


def labels_ok(labels: object, batch: str) -> bool:
    """Writer labels match the batch shape and the tool set."""
    if not isinstance(labels, list) or not labels:
        return False
    if any(not isinstance(item, str) or item not in TOOL_SET for item in labels):
        return False
    if len(set(labels)) != len(labels):
        return False
    if batch == "mixed":
        return len(labels) == 2 and "no_tool" not in labels
    return len(labels) == 1


def loose_labels(labels: object) -> frozenset[str] | None:
    """A checker vote. None when the labels are not a legal tool set."""
    if not isinstance(labels, list) or not 1 <= len(labels) <= 2:
        return None
    if any(not isinstance(item, str) or item not in TOOL_SET for item in labels):
        return None
    if len(set(labels)) != len(labels):
        return None
    if "no_tool" in labels and len(labels) != 1:
        return None
    if len(labels) == 2 and "no_tool" in labels:
        return None
    return frozenset(labels)


def decide(
    writer_labels: list[str],
    checker_labels: list[object],
    hard: bool,
    batch: str,
    tie_labels: object | None = None,
    tie_offered: bool = False,
) -> dict:
    """Three votes. Strict lines need 3 of 3. A 1-1-1 split can take a tiebreaker."""
    votes = [frozenset(writer_labels)]
    for index, labels in enumerate(checker_labels):
        parsed = loose_labels(labels)
        votes.append(parsed if parsed is not None else frozenset({f"invalid-{index}"}))
    counts = Counter(votes)
    top, count = counts.most_common(1)[0]
    strict = hard or batch == "mixed"
    if strict:
        if count == 3:
            return {"keep": True, "labels": sorted(top), "votes": 3, "need_tie": False, "reason": ""}
        return {"keep": False, "labels": None, "votes": None, "need_tie": False, "reason": "strict"}
    if count >= 2 and not top & {f"invalid-{i}" for i in range(len(checker_labels))}:
        return {"keep": True, "labels": sorted(top), "votes": count, "need_tie": False, "reason": ""}
    if not tie_offered:
        return {"keep": False, "labels": None, "votes": None, "need_tie": True, "reason": "split"}
    tie = loose_labels(tie_labels)
    if tie is not None and counts[tie] == 1:
        return {"keep": True, "labels": sorted(tie), "votes": 2, "need_tie": False, "reason": ""}
    return {"keep": False, "labels": None, "votes": None, "need_tie": False, "reason": "tie_miss"}


def kept_label_name(labels: list[str]) -> str:
    if len(labels) == 1:
        return labels[0]
    return "mixed"


def select_train(records: list[dict], holdout: set[str], targets: dict[str, int]) -> list[dict]:
    """Kept lines, in file order, after dedupe and the per-writer half cap."""
    seen = set(holdout)
    counts = empty_counts()
    chosen = []
    for record in records:
        if not record.get("vote_keep"):
            continue
        key = normalize(record.get("text") or "")
        if not key or key in seen:
            continue
        labels = record.get("labels") or []
        if not labels:
            continue
        label = kept_label_name(labels)
        writer = record.get("writer")
        if label not in targets or writer not in WRITERS:
            continue
        if not writer_room(counts, label, writer, targets):
            continue
        seen.add(key)
        counts[label][writer] += 1
        chosen.append(record)
    return chosen


def count_selected(rows: list[dict]) -> dict[str, dict[str, int]]:
    counts = empty_counts()
    for row in rows:
        counts[kept_label_name(row["labels"])][row["writer"]] += 1
    return counts


def hard_counts(rows: list[dict]) -> dict[str, int]:
    """Hard lines in the kept set, by the label they landed under."""
    counts = {label: 0 for label in BATCH_LABELS}
    for row in rows:
        if row.get("hard"):
            counts[kept_label_name(row["labels"])] += 1
    return counts


def hard_tally(rows: list[dict], label: str) -> tuple[int, int]:
    matched = [row for row in rows if kept_label_name(row["labels"]) == label]
    hard = sum(1 for row in matched if row.get("hard"))
    return hard, len(matched)


def kept_batch_count(records: list[dict], label: str) -> int:
    """Finished batches of this requested label that kept at least one landed line."""
    seen: set[tuple[str, int]] = set()
    for record in records:
        if record.get("batch_label") != label or not record.get("vote_keep"):
            continue
        if kept_label_name(record.get("labels") or []) != label:
            continue
        seen.add((record.get("writer") or "", int(record.get("run") or 0)))
    return len(seen)


def train_row(record: dict) -> dict:
    return {
        "text": record["text"],
        "labels": record["labels"],
        "lang": "en",
        "hard": bool(record.get("hard")),
        "source_model": record["source_model"],
        "checker_models": record.get("checker_models") or [],
        "checker_labels": record.get("checker_labels") or [],
        "votes": record["votes"],
    }


def load_holdout(path: Path, extra: Path | None) -> set[str]:
    keys: set[str] = set()
    for file in (path, extra):
        if file is None or not file.exists():
            continue
        for line in file.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            text = row.get("text") or ""
            key = normalize(text)
            if key:
                keys.add(key)
    return keys


def batch_path(gen_dir: Path, model: str, label: str, run: int) -> Path:
    return gen_dir / f"{slug(model)}-{label}-{run}.jsonl"


def next_run(gen_dir: Path, model: str, label: str) -> int:
    prefix = f"{slug(model)}-{label}-"
    numbers = []
    if not gen_dir.exists():
        return 1
    for path in gen_dir.glob(f"{prefix}*.jsonl"):
        if path.name.endswith(".tmp"):
            continue
        suffix = path.name[len(prefix) : -len(".jsonl")]
        if suffix.isdigit():
            numbers.append(int(suffix))
    return max(numbers) + 1 if numbers else 1


def batches_done(gen_dir: Path, model_ids: dict[str, str]) -> dict[str, dict[str, int]]:
    done = empty_counts()
    if not gen_dir.exists():
        return done
    for writer, model in model_ids.items():
        for label in BATCH_LABELS:
            prefix = f"{slug(model)}-{label}-"
            count = 0
            for path in gen_dir.glob(f"{prefix}*.jsonl"):
                suffix = path.name[len(prefix) : -len(".jsonl")]
                if suffix.isdigit():
                    count += 1
            done[label][writer] = count
    return done


def read_batch(path: Path) -> list[dict]:
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        if "complete" in row and "text" not in row:
            continue
        rows.append(row)
    return rows


def load_records(gen_dir: Path) -> list[dict]:
    if not gen_dir.exists():
        return []
    records = []
    for path in sorted(gen_dir.glob("*.jsonl")):
        if path.name.endswith(".tmp"):
            continue
        records.extend(read_batch(path))
    return records


def ensure_dirs(*paths: Path) -> None:
    """Create each directory. A file path creates its parent."""
    for path in paths:
        directory = path if path.suffix == "" else path.parent
        directory.mkdir(parents=True, exist_ok=True)


def write_batch(path: Path, rows: list[dict], trailer: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".jsonl.tmp")
    with tmp.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
        handle.write(json.dumps(trailer) + "\n")
    tmp.replace(path)


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def reasoning_piece(delta: dict) -> str:
    for key in ("reasoning_content", "reasoning"):
        value = delta.get(key)
        if isinstance(value, str) and value:
            return value
    return ""


def reasoning_past_cap(reasoning_chars: int, content: str, cap_tokens: int) -> bool:
    """True when reasoning ran past the cap and the answer has not started."""
    if cap_tokens <= 0 or content:
        return False
    return reasoning_chars > cap_tokens * CHARS_PER_TOKEN


def chat(
    base: str,
    model: str,
    prompt: str,
    temperature: float,
    seed: int | None = None,
    reasoning: str | None = None,
    reasoning_cap: int | None = None,
) -> tuple[str, int, str]:
    import httpx

    body: dict = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": temperature,
        "max_tokens": MAX_TOKENS,
    }
    if seed is not None:
        body["seed"] = seed
    if reasoning is not None:
        body["reasoning_effort"] = reasoning
    cap = reasoning_cap or 0
    if cap > 0:
        body["stream"] = True
    url = base.rstrip("/") + "/chat/completions"
    timeout = httpx.Timeout(900.0, connect=10.0)
    try:
        with httpx.Client(timeout=timeout) as client:
            if cap > 0:
                with client.stream("POST", url, json=body) as response:
                    if response.status_code >= 400:
                        response.read()
                        raise BatchFailed(f"HTTP {response.status_code}: {response.text[:300]}")
                    return read_capped_stream(response, cap)
            response = client.post(url, json=body)
    except httpx.HTTPError as error:
        raise BatchFailed(str(error)) from error
    if response.status_code >= 400:
        raise BatchFailed(f"HTTP {response.status_code}: {response.text[:300]}")
    payload = response.json()
    choice = payload["choices"][0]
    message = choice.get("message") or {}
    content = message.get("content") or ""
    usage = payload.get("usage") or {}
    details = usage.get("completion_tokens_details") or {}
    reasoning_tokens = int(details.get("reasoning_tokens") or 0)
    finish = choice.get("finish_reason") or ""
    return content, reasoning_tokens, finish


def read_capped_stream(response, cap_tokens: int) -> tuple[str, int, str]:
    """Read a streamed reply. Stop if reasoning runs past the cap before the answer."""
    content: list[str] = []
    reasoning_chars = 0
    finish = ""
    reported = 0
    for line in response.iter_lines():
        if not line.startswith("data:"):
            continue
        data = line[5:].strip()
        if data == "[DONE]":
            break
        chunk = json.loads(data)
        choice = (chunk.get("choices") or [{}])[0]
        delta = choice.get("delta") or {}
        reasoning_chars += len(reasoning_piece(delta))
        piece = delta.get("content")
        if isinstance(piece, str):
            content.append(piece)
        if choice.get("finish_reason"):
            finish = choice["finish_reason"]
        details = ((chunk.get("usage") or {}).get("completion_tokens_details") or {})
        if details.get("reasoning_tokens"):
            reported = int(details["reasoning_tokens"])
        answer = "".join(content)
        if reasoning_past_cap(reasoning_chars, answer, cap_tokens):
            log(f"  reasoning cut at {cap_tokens} tokens")
            return answer, cap_tokens, "reasoning_cap"
    answer = "".join(content)
    tokens = reported or (reasoning_chars // CHARS_PER_TOKEN)
    return answer, tokens, finish


def log(message: str) -> None:
    print(message, flush=True)


def call_json(
    base: str,
    model: str,
    prompt: str,
    temperature: float,
    seed: int | None,
    reasoning: str | None,
    expect: int | None = None,
    reasoning_cap: int | None = None,
) -> tuple[list[dict], int]:
    last_error = "no attempt"
    for attempt in range(2):
        if attempt:
            log(f"  retry after {last_error}")
        sent = prompt
        if attempt and reasoning_cap:
            sent = prompt + "\nDo not reason. Return the JSON lines now.\n"
        try:
            content, reasoning_tokens, finish = chat(
                base, model, sent, temperature, seed, reasoning, reasoning_cap
            )
        except BatchFailed as error:
            last_error = str(error)
            continue
        try:
            if finish == "reasoning_cap":
                raise ValueError(f"reasoning cut at {reasoning_cap} tokens")
            if finish == "length":
                raise ValueError("output hit max_tokens")
            rows = parse_jsonl(content)
            if expect is not None and len(rows) != expect:
                raise ValueError(f"expected {expect} lines, got {len(rows)}")
            return rows, reasoning_tokens
        except (ValueError, json.JSONDecodeError) as error:
            last_error = str(error)
    raise BatchFailed(last_error)


def call_logged(
    base: str,
    model: str,
    prompt: str,
    temperature: float,
    seed: int | None,
    reasoning: str | None,
    role: str,
    expect: int | None = None,
    reasoning_cap: int | None = None,
) -> tuple[list[dict], int]:
    """One model call, with a start line and the elapsed time."""
    log(f"  {role} {model}")
    started = time.perf_counter()
    rows, tokens = call_json(base, model, prompt, temperature, seed, reasoning, expect, reasoning_cap)
    elapsed = time.perf_counter() - started
    reasoning_note = f", reasoning tokens {tokens}" if tokens else ""
    log(f"  {role} finished in {elapsed:.0f}s, {len(rows)} lines{reasoning_note}")
    return rows, tokens


def model_info(base: str) -> list[dict]:
    import httpx

    url = origin_of(base) + "/api/v0/models"
    try:
        with httpx.Client(timeout=httpx.Timeout(30.0, connect=10.0)) as client:
            response = client.get(url)
            response.raise_for_status()
            payload = response.json()
    except Exception:
        return []
    return list(payload.get("data") or [])


def info_line(items: list[dict], model: str) -> str:
    for item in items:
        if item.get("id") == model:
            quant = item.get("quantization") or "unknown"
            arch = item.get("arch") or "unknown"
            return f"{model}: quantization {quant}, arch {arch}"
    return f"{model}: quantization not reported"


def prepare_writer_line(row: dict, batch: str) -> dict | None:
    labels = row.get("labels")
    lang = row.get("lang", "en")
    if lang not in (None, "en") or not labels_ok(labels, batch):
        return None
    text = row.get("text")
    if not isinstance(text, str) or not text.strip():
        return None
    return {
        "text": text.strip(),
        "labels": list(labels),
        "lang": "en",
        "hard": bool(row.get("hard")),
    }


def apply_decision(record: dict, decision: dict, tie: dict | None) -> None:
    record["vote_keep"] = decision["keep"]
    record["labels"] = decision["labels"]
    record["votes"] = decision["votes"]
    record["drop_reason"] = decision["reason"]
    record["tiebreak"] = tie


def checker_pair(writer: str, model_ids: dict[str, str]) -> list[tuple[str, str | None]]:
    """MiniCPM checks every line. The other writer checks the lines it did not write."""
    if writer == "qwen":
        return [(model_ids["minicpm"], "none"), (model_ids["gpt"], "low")]
    return [(model_ids["minicpm"], "none"), (model_ids["qwen"], "none")]


def pending_writes(
    writer: str,
    counts: dict,
    done: dict,
    targets: dict[str, int],
    max_batches: int,
    blocked: set[tuple[str, str]],
    in_flight: set[tuple[str, str]],
) -> list[str]:
    """Labels this writer should generate. An unfinished batch blocks a second one."""
    labels = []
    for label in BATCH_LABELS:
        if (writer, label) in blocked or (writer, label) in in_flight:
            continue
        if done[label][writer] >= max_batches:
            continue
        if not writer_room(counts, label, writer, targets):
            continue
        labels.append(label)
    return labels


def load_batches(gen_dir: Path) -> list[dict]:
    if not gen_dir.exists():
        return []
    found = []
    for path in sorted(gen_dir.glob("*.jsonl")):
        if path.name.endswith(".tmp"):
            continue
        rows, trailer = read_saved(path)
        found.append({"path": path, "rows": rows, "trailer": trailer})
    return found


def read_saved(path: Path) -> tuple[list[dict], dict]:
    rows = []
    trailer = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        if "complete" in row and "text" not in row:
            trailer = row
            continue
        rows.append(row)
    return rows, trailer


def is_voted(record: dict) -> bool:
    if record.get("drop_reason") == "illegal_labels":
        return True
    return record.get("votes") is not None or bool(record.get("drop_reason"))


def produce_lines(
    base: str,
    label: str,
    writer: str,
    model_ids: dict[str, str],
    run: int,
    batch_size: int,
    seed: int,
    note: str | None,
) -> tuple[list[dict], dict]:
    source = model_ids[writer]
    prompt = generate_prompt(label, batch_size, run, note)
    reasoning = "low" if writer == "gpt" else None
    raw_rows, writer_reasoning = call_logged(
        base, source, prompt, 0.9, seed, reasoning, f"write {batch_size} {label}"
    )
    prepared = []
    records = []
    for row in raw_rows:
        clean = prepare_writer_line(row, label)
        record = {
            "text": (row.get("text") or "").strip() if isinstance(row.get("text"), str) else "",
            "writer_labels": row.get("labels"),
            "lang": "en",
            "hard": bool(row.get("hard")) if clean else False,
            "batch_label": label,
            "writer": writer,
            "source_model": source,
            "run": run,
            "checker_models": [],
            "checker_labels": [],
            "checks": [],
            "tiebreak": None,
            "vote_keep": False,
            "labels": None,
            "votes": None,
            "drop_reason": "",
        }
        if clean is None:
            record["drop_reason"] = "illegal_labels"
            records.append(record)
            continue
        record["text"] = clean["text"]
        record["writer_labels"] = clean["labels"]
        record["hard"] = clean["hard"]
        prepared.append(record)
        records.append(record)
    calls = [{"model": source, "role": "writer", "reasoning_tokens": writer_reasoning}]
    pair = checker_pair(writer, model_ids)
    trailer = {
        "complete": not prepared,
        "batch_label": label,
        "writer": writer,
        "source_model": source,
        "checker_models": [model for model, _effort in pair],
        "checkers_done": [],
        "run": run,
        "seed": seed,
        "calls": calls,
    }
    return records, trailer


def checkable_rows(rows: list[dict]) -> list[dict]:
    return [row for row in rows if row.get("drop_reason") != "illegal_labels" and row.get("writer_labels")]


def store_checker(rows: list[dict], parsed: list[dict], model: str) -> None:
    """Attach one checker's labels. Illegal writer lines are left out of the batch."""
    usable = checkable_rows(rows)
    for record, item in zip(usable, parsed):
        found = record.setdefault("checks_by_model", {})
        found[model] = {
            "labels": item.get("labels"),
            "agree": item.get("agree"),
            "note": item.get("note") or "",
        }


def vote_record(
    record: dict,
    writer: str,
    model_ids: dict[str, str],
    tie_labels: object | None = None,
    tie_ready: bool = False,
) -> bool:
    """Vote when both checkers are stored. A 1-1-1 split waits until the tiebreaker is ready."""
    if is_voted(record):
        return True
    models = [model for model, _effort in checker_pair(writer, model_ids)]
    found = record.get("checks_by_model") or {}
    if any(model not in found for model in models):
        return False
    label_votes = [found[model]["labels"] for model in models]
    decision = decide(record["writer_labels"], label_votes, record["hard"], record["batch_label"])
    if decision["need_tie"] and not tie_ready:
        return False
    if decision["need_tie"]:
        decision = decide(
            record["writer_labels"],
            label_votes,
            record["hard"],
            record["batch_label"],
            tie_labels,
            tie_offered=True,
        )
    apply_decision(record, decision, {"model": "tiebreak", "labels": tie_labels} if tie_labels is not None else None)
    record["checker_models"] = models
    record["checker_labels"] = label_votes
    record["checks"] = [found[model] for model in models]
    return True


def sample_rows(rows: list[dict], count: int, seed: int) -> list[dict]:
    picked = list(rows)
    random.Random(seed).shuffle(picked)
    return picked[:count]


def summarize(records: list[dict], chosen: list[dict], targets: dict[str, int]) -> dict:
    by_label: dict[str, dict[str, int]] = {}
    by_writer: dict[str, dict[str, int]] = {writer: {"generated": 0, "kept": 0} for writer in WRITERS}
    disagree: Counter[str] = Counter()
    checked: Counter[str] = Counter()
    tiebreaks = 0
    for record in records:
        label = record.get("batch_label") or ""
        cell = by_label.setdefault(label, {"generated": 0, "kept": 0})
        cell["generated"] += 1
        writer = record.get("writer")
        if writer in by_writer:
            by_writer[writer]["generated"] += 1
        if record.get("vote_keep"):
            cell["kept"] += 1
            if writer in by_writer:
                by_writer[writer]["kept"] += 1
        if record.get("tiebreak"):
            tiebreaks += 1
        writer_set = frozenset(record["writer_labels"]) if isinstance(record.get("writer_labels"), list) else None
        for model, labels in zip(record.get("checker_models") or [], record.get("checker_labels") or []):
            checked[model] += 1
            parsed = loose_labels(labels)
            if writer_set is None or parsed != writer_set:
                disagree[model] += 1
    in_train = count_selected(chosen)
    return {
        "by_label": by_label,
        "by_writer": by_writer,
        "disagree": disagree,
        "checked": checked,
        "tiebreaks": tiebreaks,
        "in_train": in_train,
        "hard_in_train": hard_counts(chosen),
        "targets": targets,
    }


def render_notes(summary: dict, info_lines: list[str], seed: int) -> str:
    lines = [
        "# Generation notes",
        "",
        f"Seed {seed}. Writer temperature 0.9. Checker temperature 0. "
        "Qwen4 checks with reasoning effort none. GPT-OSS uses reasoning effort low.",
        "",
        "## Models",
        "",
    ]
    lines.extend(f"- {item}" for item in info_lines)
    lines.extend(["", "## Keep rate by requested label", ""])
    for label in BATCH_LABELS:
        cell = summary["by_label"].get(label, {"generated": 0, "kept": 0})
        rate = cell["kept"] / cell["generated"] if cell["generated"] else 0
        lines.append(f"- {label}: kept {cell['kept']} of {cell['generated']} ({rate:.2f})")
    lines.extend(["", "## Keep rate by writer", ""])
    for writer in WRITERS:
        cell = summary["by_writer"][writer]
        rate = cell["kept"] / cell["generated"] if cell["generated"] else 0
        lines.append(f"- {writer}: kept {cell['kept']} of {cell['generated']} ({rate:.2f})")
    lines.extend(["", "## Checker disagreement", "", "A disagreement is a checker label set that differs from the writer.", ""])
    if summary["checked"]:
        for model, count in sorted(summary["checked"].items()):
            misses = summary["disagree"][model]
            lines.append(f"- {model}: disagreed on {misses} of {count}")
    else:
        lines.append("- No checker calls yet.")
    lines.extend(["", "## Tiebreaker", ""])
    lines.append(f"Mistral was called on {summary['tiebreaks']} lines.")
    lines.extend(["", "## Lines in train.jsonl", ""])
    for label in BATCH_LABELS:
        counts = summary["in_train"][label]
        target = summary["targets"][label]
        total = counts["qwen"] + counts["gpt"]
        hard = summary["hard_in_train"][label]
        lines.append(
            f"- {label}: {total} of {target} "
            f"(qwen {counts['qwen']}, gpt {counts['gpt']}, cap {target // 2}, hard {hard})"
        )
    lines.append("")
    return "\n".join(lines)


def normalize_base(url: str) -> str:
    """Use the OpenAI base. A host with no path gets /v1."""
    url = url.strip().rstrip("/")
    if not url:
        return ""
    if urlsplit(url).path in ("", "/"):
        return url + "/v1"
    return url


def load_local(path: Path) -> dict:
    """Read the gitignored local.toml. A missing file is an empty config."""
    if not path.is_file():
        return {}
    with path.open("rb") as handle:
        data = tomllib.load(handle)
    return data if isinstance(data, dict) else {}


def apply_local(args: argparse.Namespace, config: dict, env: dict[str, str] | None = None) -> None:
    """Fill empty settings from the environment, then local.toml, then built-in defaults."""
    env = os.environ if env is None else env
    models = config.get("models") if isinstance(config.get("models"), dict) else {}

    def pick(current: str | None, env_key: str, toml_value: object, fallback: str = "") -> str:
        if current:
            return str(current)
        if env.get(env_key):
            return str(env[env_key])
        if toml_value:
            return str(toml_value)
        return fallback

    args.base_url = normalize_base(pick(args.base_url, "INTENT_BASE_URL", config.get("base_url")))
    args.qwen = pick(args.qwen, "INTENT_QWEN", models.get("qwen"), QWEN_DEFAULT)
    args.gpt = pick(args.gpt, "INTENT_GPT", models.get("gpt"))
    args.minicpm = pick(args.minicpm, "INTENT_MINICPM", models.get("minicpm"), MINICPM_DEFAULT)
    args.mistral = pick(args.mistral, "INTENT_MISTRAL", models.get("mistral"))
    if getattr(args, "reasoning_cap", None) is None:
        raw_cap = config.get("reasoning_cap")
        args.reasoning_cap = int(raw_cap) if raw_cap is not None else DEFAULT_REASONING_CAP


def require_models(ids: list[str]) -> None:
    for model in ids:
        if "gemma" in model.lower():
            raise SystemExit(f"Refusing {model}. Gemma must not shape this training set.")
    if len(set(ids)) != len(ids):
        raise SystemExit("Writer and checker model ids must be different, so a model never checks its own lines.")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Generate English intent lines and cross-check the labels.")
    parser.add_argument("--config", type=Path, default=LOCAL_PATH)
    parser.add_argument("--base-url", default=None)
    parser.add_argument("--qwen", default=None)
    parser.add_argument("--gpt", default=None)
    parser.add_argument("--minicpm", default=None)
    parser.add_argument("--mistral", default=None)
    parser.add_argument("--reasoning-cap", type=int, default=None)
    parser.add_argument("--tiebreak", action="store_true")
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--batch-size", type=int, default=DEFAULT_BATCH)
    parser.add_argument("--target", type=int, default=DEFAULT_TARGET)
    parser.add_argument("--target-no-tool", type=int, default=DEFAULT_NO_TOOL)
    parser.add_argument("--target-mixed", type=int, default=DEFAULT_MIXED)
    parser.add_argument("--max-batches", type=int, default=DEFAULT_MAX_BATCHES)
    parser.add_argument("--gen-dir", type=Path, default=GEN_DIR)
    parser.add_argument("--train", type=Path, default=TRAIN_PATH)
    parser.add_argument("--test", type=Path, default=TEST_PATH)
    parser.add_argument("--cetiscope", type=Path, default=None)
    parser.add_argument("--notes", type=Path, default=NOTES_PATH)
    parser.add_argument("--sample", type=int, default=0)
    return parser


def publish(records: list[dict], holdout: set[str], targets: dict[str, int], train_path: Path) -> list[dict]:
    chosen = select_train(records, holdout, targets)
    write_jsonl(train_path, [train_row(row) for row in chosen])
    return chosen


def progress_line(counts: dict, targets: dict[str, int]) -> str:
    """One line of kept lines against each label's target."""
    parts = []
    for label in BATCH_LABELS:
        total = counts[label]["qwen"] + counts[label]["gpt"]
        parts.append(f"{label} {total}/{targets[label]}")
    return ", ".join(parts)


def print_sample(rows: list[dict], count: int, seed: int) -> None:
    for row in sample_rows(rows, count, seed):
        print(json.dumps(train_row(row), ensure_ascii=False))


def save_batch(batch: dict) -> None:
    write_batch(batch["path"], batch["rows"], batch["trailer"])


def missing_checker(batch: dict, model: str) -> bool:
    trailer = batch["trailer"]
    if trailer.get("complete"):
        return False
    if model not in (trailer.get("checker_models") or []):
        return False
    return model not in (trailer.get("checkers_done") or [])


def run_one_check(
    base: str,
    batch: dict,
    model: str,
    effort: str | None,
    failed: set[tuple[str, str]],
    reasoning_cap: int = 0,
) -> bool:
    key = (str(batch["path"]), model)
    if key in failed or not missing_checker(batch, model):
        return False
    usable = checkable_rows(batch["rows"])
    label = batch["trailer"].get("batch_label") or ""
    if not usable:
        done = batch["trailer"].setdefault("checkers_done", [])
        if model not in done:
            done.append(model)
        save_batch(batch)
        return True
    try:
        parsed, tokens = call_logged(
            base,
            model,
            check_prompt(
                [
                    {"text": row["text"], "labels": row["writer_labels"], "lang": "en", "hard": row["hard"]}
                    for row in usable
                ]
            ),
            0,
            None,
            effort,
            f"check {len(usable)} {label}",
            expect=len(usable),
            reasoning_cap=reasoning_cap,
        )
    except BatchFailed as error:
        log(f"  skipped: {error}")
        failed.add(key)
        return False
    store_checker(batch["rows"], parsed, model)
    done = batch["trailer"].setdefault("checkers_done", [])
    if model not in done:
        done.append(model)
    batch["trailer"].setdefault("calls", []).append(
        {"model": model, "role": "checker", "reasoning_tokens": tokens, "effort": effort}
    )
    save_batch(batch)
    if effort == "none" and tokens:
        log(f"  {model} still used {tokens} reasoning tokens")
    return True


def vote_open(batches: list[dict], model_ids: dict[str, str], tie_ready: bool) -> int:
    """Finish any batch whose checkers are both in. Returns how many became complete."""
    finished = 0
    for batch in batches:
        if batch["trailer"].get("complete"):
            continue
        writer = batch["trailer"].get("writer")
        if writer not in WRITERS:
            continue
        for record in checkable_rows(batch["rows"]):
            tie = record.get("tiebreak") or {}
            ready = tie_ready or bool(record.get("tiebreak"))
            vote_record(record, writer, model_ids, tie.get("labels"), ready)
        if checkable_rows(batch["rows"]) and all(is_voted(row) for row in checkable_rows(batch["rows"])):
            batch["trailer"]["complete"] = True
            finished += 1
        save_batch(batch)
    return finished


def tie_lines(batches: list[dict], model_ids: dict[str, str]) -> list[tuple[dict, dict]]:
    waiting = []
    for batch in batches:
        if batch["trailer"].get("complete"):
            continue
        writer = batch["trailer"].get("writer")
        if writer not in WRITERS:
            continue
        for record in checkable_rows(batch["rows"]):
            if is_voted(record) or record.get("tiebreak"):
                continue
            models = [model for model, _effort in checker_pair(writer, model_ids)]
            found = record.get("checks_by_model") or {}
            if any(model not in found for model in models):
                continue
            decision = decide(
                record["writer_labels"],
                [found[model]["labels"] for model in models],
                record["hard"],
                record["batch_label"],
            )
            if decision["need_tie"]:
                waiting.append((batch, record))
    return waiting


def run_pass(
    args: argparse.Namespace,
    model_ids: dict[str, str],
    holdout: set[str],
    targets: dict[str, int],
    blocked: set[tuple[str, str]],
    failed_checks: set[tuple[str, str]],
) -> bool:
    """One pass: Qwen, then GPT-OSS, then MiniCPM, then the tiebreaker. True if work was saved."""
    acted = False
    batches = load_batches(args.gen_dir)
    if vote_open(batches, model_ids, tie_ready=not args.tiebreak):
        acted = True
        batches = load_batches(args.gen_dir)
    records = load_records(args.gen_dir)
    chosen = select_train(records, holdout, targets)
    counts = count_selected(chosen)
    done = batches_done(args.gen_dir, model_ids)
    in_flight = {
        (batch["trailer"].get("writer"), batch["trailer"].get("batch_label"))
        for batch in batches
        if not batch["trailer"].get("complete")
    }
    # Qwen checks GPT's lines with reasoning off. GPT checks Qwen's lines at low effort.
    efforts = {model_ids["qwen"]: "none", model_ids["gpt"]: "low", model_ids["minicpm"]: "none"}
    for writer in ("qwen", "gpt", "minicpm"):
        model = model_ids[writer]
        checks = [batch for batch in load_batches(args.gen_dir) if missing_checker(batch, model)]
        writes = (
            pending_writes(writer, counts, done, targets, args.max_batches, blocked, in_flight)
            if writer in WRITERS
            else []
        )
        if not checks and not writes:
            continue
        if writes:
            log(f"{writer} session: {len(checks)} checks, then {len(writes)} writes")
        else:
            log(f"{writer} session: {len(checks)} checks")
        for batch in checks:
            if run_one_check(
                args.base_url,
                batch,
                model,
                efforts[model],
                failed_checks,
                args.reasoning_cap if efforts[model] == "none" else 0,
            ):
                acted = True
        for label in writes:
            note = None
            if kept_batch_count(records, label) >= 2:
                note = hard_note(*hard_tally(chosen, label))
            run = next_run(args.gen_dir, model, label)
            log(f"{label} {writer} batch {run}")
            try:
                rows, trailer = produce_lines(
                    args.base_url, label, writer, model_ids, run, args.batch_size, args.seed, note
                )
            except BatchFailed as error:
                log(f"  skipped: {error}")
                blocked.add((writer, label))
                continue
            path = batch_path(args.gen_dir, model, label, run)
            write_batch(path, rows, trailer)
            in_flight.add((writer, label))
            done[label][writer] += 1
            acted = True
            if trailer.get("complete"):
                kept = sum(1 for row in rows if row.get("vote_keep"))
                log(f"  kept {kept} of {len(rows)}; no usable lines to check")
    if args.tiebreak and args.mistral:
        waiting = tie_lines(load_batches(args.gen_dir), model_ids)
        if waiting:
            log(f"mistral session: {len(waiting)} tiebreaks")
            for batch, record in waiting:
                try:
                    parsed, tokens = call_logged(
                        args.base_url,
                        args.mistral,
                        check_prompt(
                            [
                                {
                                    "text": record["text"],
                                    "labels": record["writer_labels"],
                                    "lang": "en",
                                    "hard": record["hard"],
                                }
                            ]
                        ),
                        0,
                        None,
                        None,
                        f"tiebreak {record.get('batch_label')}",
                        expect=1,
                        reasoning_cap=args.reasoning_cap,
                    )
                except BatchFailed as error:
                    log(f"  skipped: {error}")
                    continue
                record["tiebreak"] = {"model": args.mistral, "labels": parsed[0].get("labels") if parsed else None}
                batch["trailer"].setdefault("calls", []).append(
                    {"model": args.mistral, "role": "tiebreak", "reasoning_tokens": tokens}
                )
                save_batch(batch)
                acted = True
    finished = vote_open(load_batches(args.gen_dir), model_ids, tie_ready=not args.tiebreak)
    if finished:
        acted = True
        counts = count_selected(select_train(load_records(args.gen_dir), holdout, targets))
        log("kept so far: " + progress_line(counts, targets))
    return acted


def generate(args: argparse.Namespace) -> None:
    if not args.base_url:
        raise SystemExit("Pass --base-url, set INTENT_BASE_URL, or set base_url in local.toml.")
    if not args.gpt:
        raise SystemExit("Pass --gpt, set INTENT_GPT, or set models.gpt in local.toml.")
    if args.tiebreak and not args.mistral:
        raise SystemExit("Pass --mistral, set INTENT_MISTRAL, or set models.mistral in local.toml.")
    model_ids = {"qwen": args.qwen, "gpt": args.gpt, "minicpm": args.minicpm}
    watched = [args.qwen, args.gpt, args.minicpm]
    if args.mistral:
        watched.append(args.mistral)
    require_models(watched)
    ensure_dirs(args.gen_dir, args.train, args.notes)
    targets = targets_from(args.target, args.target_no_tool, args.target_mixed)
    holdout = load_holdout(args.test, args.cetiscope)
    items = model_info(args.base_url)
    info = [info_line(items, model) for model in watched]
    log(f"server {args.base_url}")
    for line in info:
        log(f"  {line}")
    blocked: set[tuple[str, str]] = set()
    failed_checks: set[tuple[str, str]] = set()
    started_run = time.perf_counter()
    opening = select_train(load_records(args.gen_dir), holdout, targets)
    log("kept so far: " + progress_line(count_selected(opening), targets))
    log("Each pass keeps one model loaded: its checks, then its writes.")
    while True:
        if not run_pass(args, model_ids, holdout, targets, blocked, failed_checks):
            break
    records = load_records(args.gen_dir)
    chosen = publish(records, holdout, targets, args.train)
    summary = summarize(records, chosen, targets)
    ensure_dirs(args.notes)
    args.notes.write_text(render_notes(summary, info, args.seed), encoding="utf-8")
    elapsed = time.perf_counter() - started_run
    log(f"done in {elapsed / 60:.0f} min. " + progress_line(count_selected(chosen), targets))
    log(f"train {len(chosen)} lines -> {args.train}")
    log(f"notes -> {args.notes}")


def main() -> None:
    args = build_parser().parse_args()
    apply_local(args, load_local(args.config))
    if args.sample:
        ensure_dirs(args.gen_dir, args.train)
        targets = targets_from(args.target, args.target_no_tool, args.target_mixed)
        holdout = load_holdout(args.test, args.cetiscope)
        records = load_records(args.gen_dir)
        chosen = publish(records, holdout, targets, args.train)
        print_sample(chosen, args.sample, args.seed)
        return
    generate(args)


if __name__ == "__main__":
    main()
