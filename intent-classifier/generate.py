"""Generate and cross-check English intent lines on a local LM Studio server.

Writers alternate. MiniCPM checks every line, and the writer that did not
write the line checks it too. A restart skips finished batch files.

    uv run --with httpx python generate.py --base-url URL --gpt MODEL
    uv run --with httpx python generate.py --sample 30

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
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

ROOT = Path(__file__).resolve().parent
GEN_DIR = ROOT / "data" / "gen"
TRAIN_PATH = ROOT / "data" / "train.jsonl"
TEST_PATH = ROOT / "data" / "test.jsonl"
NOTES_PATH = ROOT / "notes.md"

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
        if row.get("complete"):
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


def chat(
    base: str,
    model: str,
    prompt: str,
    temperature: float,
    seed: int | None = None,
    reasoning: str | None = None,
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
    url = base.rstrip("/") + "/chat/completions"
    timeout = httpx.Timeout(900.0, connect=10.0)
    try:
        with httpx.Client(timeout=timeout) as client:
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


def call_json(
    base: str,
    model: str,
    prompt: str,
    temperature: float,
    seed: int | None,
    reasoning: str | None,
    expect: int | None = None,
) -> tuple[list[dict], int]:
    last_error = "no attempt"
    for _ in range(2):
        try:
            content, reasoning_tokens, finish = chat(base, model, prompt, temperature, seed, reasoning)
        except BatchFailed as error:
            last_error = str(error)
            continue
        try:
            if finish == "length":
                raise ValueError("output hit max_tokens")
            rows = parse_jsonl(content)
            if expect is not None and len(rows) != expect:
                raise ValueError(f"expected {expect} lines, got {len(rows)}")
            return rows, reasoning_tokens
        except (ValueError, json.JSONDecodeError) as error:
            last_error = str(error)
    raise BatchFailed(last_error)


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


def run_batch(
    base: str,
    label: str,
    writer: str,
    model_ids: dict[str, str],
    run: int,
    batch_size: int,
    seed: int,
    note: str | None,
    tiebreak: bool,
    mistral: str | None,
) -> tuple[list[dict], dict]:
    source = model_ids[writer]
    prompt = generate_prompt(label, batch_size, run, note)
    reasoning = "low" if writer == "gpt" else None
    raw_rows, writer_reasoning = call_json(base, source, prompt, 0.9, seed, reasoning)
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
    reasoning_log = [{"model": source, "role": "writer", "reasoning_tokens": writer_reasoning}]
    if writer == "qwen":
        checker_specs = [(model_ids["minicpm"], None), (model_ids["gpt"], "low")]
    else:
        checker_specs = [(model_ids["minicpm"], None), (model_ids["qwen"], "none")]
    checker_models = [model for model, _effort in checker_specs]
    if not prepared:
        trailer = {
            "complete": True,
            "batch_label": label,
            "writer": writer,
            "source_model": source,
            "checker_models": [],
            "run": run,
            "seed": seed,
            "calls": reasoning_log,
        }
        return records, trailer

    checker_outputs: list[tuple[list[dict], int]] = []
    payload = [
        {"text": row["text"], "labels": row["writer_labels"], "lang": "en", "hard": row["hard"]}
        for row in prepared
    ]
    for model, effort in checker_specs:
        parsed, tokens = call_json(
            base, model, check_prompt(payload), 0, None, effort, expect=len(prepared)
        )
        checker_outputs.append((parsed, tokens))
        reasoning_log.append({"model": model, "role": "checker", "reasoning_tokens": tokens, "effort": effort})

    for index, record in enumerate(prepared):
        checks = []
        label_votes = []
        for parsed, _tokens in checker_outputs:
            item = parsed[index]
            labels = item.get("labels")
            checks.append(
                {
                    "labels": labels,
                    "agree": item.get("agree"),
                    "note": item.get("note") or "",
                }
            )
            label_votes.append(labels)
        record["checks"] = checks
        record["checker_models"] = checker_models
        record["checker_labels"] = label_votes
        decision = decide(record["writer_labels"], label_votes, record["hard"], label)
        tie_record = None
        if decision["need_tie"] and tiebreak and mistral:
            tie_rows, tie_tokens = call_json(
                base,
                mistral,
                check_prompt([payload[index]]),
                0,
                None,
                None,
                expect=1,
            )
            reasoning_log.append({"model": mistral, "role": "tiebreak", "reasoning_tokens": tie_tokens})
            tie_labels = tie_rows[0].get("labels") if tie_rows else None
            tie_record = {"model": mistral, "labels": tie_labels}
            decision = decide(
                record["writer_labels"],
                label_votes,
                record["hard"],
                label,
                tie_labels,
                tie_offered=True,
            )
        elif decision["need_tie"]:
            decision = decide(
                record["writer_labels"],
                label_votes,
                record["hard"],
                label,
                tie_offered=True,
            )
        apply_decision(record, decision, tie_record)
    trailer = {
        "complete": True,
        "batch_label": label,
        "writer": writer,
        "source_model": source,
        "checker_models": checker_models,
        "run": run,
        "seed": seed,
        "calls": reasoning_log,
    }
    return records, trailer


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
        lines.append(
            f"- {label}: {total} of {target} (qwen {counts['qwen']}, gpt {counts['gpt']}, half {target // 2})"
        )
    lines.append("")
    return "\n".join(lines)


def require_models(ids: list[str]) -> None:
    for model in ids:
        if "gemma" in model.lower():
            raise SystemExit(f"Refusing {model}. Gemma must not shape this training set.")
    if len(set(ids)) != len(ids):
        raise SystemExit("Writer and checker model ids must be different, so a model never checks its own lines.")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Generate English intent lines and cross-check the labels.")
    parser.add_argument("--base-url", default=os.environ.get("INTENT_BASE_URL", ""))
    parser.add_argument("--qwen", default=os.environ.get("INTENT_QWEN", QWEN_DEFAULT))
    parser.add_argument("--gpt", default=os.environ.get("INTENT_GPT", ""))
    parser.add_argument("--minicpm", default=os.environ.get("INTENT_MINICPM", MINICPM_DEFAULT))
    parser.add_argument("--mistral", default=os.environ.get("INTENT_MISTRAL", ""))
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


def print_sample(rows: list[dict], count: int, seed: int) -> None:
    for row in sample_rows(rows, count, seed):
        print(json.dumps(train_row(row), ensure_ascii=False))


def generate(args: argparse.Namespace) -> None:
    if not args.base_url:
        raise SystemExit("Pass --base-url or set INTENT_BASE_URL.")
    if not args.gpt:
        raise SystemExit("Pass --gpt or set INTENT_GPT. This repo does not record the GPT-OSS model id.")
    if args.tiebreak and not args.mistral:
        raise SystemExit("Pass --mistral or set INTENT_MISTRAL when using --tiebreak.")
    model_ids = {"qwen": args.qwen, "gpt": args.gpt, "minicpm": args.minicpm}
    watched = [args.qwen, args.gpt, args.minicpm]
    if args.mistral:
        watched.append(args.mistral)
    require_models(watched)
    targets = targets_from(args.target, args.target_no_tool, args.target_mixed)
    holdout = load_holdout(args.test, args.cetiscope)
    items = model_info(args.base_url)
    info = [info_line(items, model) for model in watched]
    blocked: set[tuple[str, str]] = set()
    last: str | None = None
    while True:
        records = load_records(args.gen_dir)
        chosen = select_train(records, holdout, targets)
        counts = count_selected(chosen)
        done = batches_done(args.gen_dir, model_ids)
        request = next_request(counts, done, targets, args.max_batches, last, blocked)
        if request is None:
            break
        label, writer = request
        run = next_run(args.gen_dir, model_ids[writer], label)
        note = None
        if kept_batch_count(records, label) >= 2:
            note = hard_note(*hard_tally(chosen, label))
        print(f"{label} {writer} batch {run}", flush=True)
        try:
            batch_rows, trailer = run_batch(
                args.base_url,
                label,
                writer,
                model_ids,
                run,
                args.batch_size,
                args.seed,
                note,
                args.tiebreak,
                args.mistral or None,
            )
        except BatchFailed as error:
            print(f"  skipped: {error}", flush=True)
            blocked.add((label, writer))
            continue
        path = batch_path(args.gen_dir, model_ids[writer], label, run)
        write_batch(path, batch_rows, trailer)
        kept = sum(1 for row in batch_rows if row.get("vote_keep"))
        for call in trailer["calls"]:
            tokens = call["reasoning_tokens"]
            if call["role"] == "checker" and call["model"] == args.qwen and tokens:
                print(f"  qwen checker reasoning_tokens={tokens}", flush=True)
        print(f"  kept {kept} of {len(batch_rows)}", flush=True)
        last = writer
    records = load_records(args.gen_dir)
    chosen = publish(records, holdout, targets, args.train)
    summary = summarize(records, chosen, targets)
    args.notes.write_text(render_notes(summary, info, args.seed), encoding="utf-8")
    print(f"train {len(chosen)} lines -> {args.train}")
    print(f"notes -> {args.notes}")


def main() -> None:
    args = build_parser().parse_args()
    if args.sample:
        targets = targets_from(args.target, args.target_no_tool, args.target_mixed)
        holdout = load_holdout(args.test, args.cetiscope)
        records = load_records(args.gen_dir)
        chosen = publish(records, holdout, targets, args.train)
        print_sample(chosen, args.sample, args.seed)
        return
    generate(args)


if __name__ == "__main__":
    main()
