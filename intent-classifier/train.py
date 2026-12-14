"""Dedupe the English intent lines and train a nomic logistic classifier.

Embeds with the `search_classification:` prefix, drops train lines whose
cosine similarity to another train line or to a test line is above 0.95,
then fits one logistic regression per label. A 10% holdout picks the
regularization strength and the no_tool threshold. The same fit is repeated
on Qwen lines only and on GPT-OSS lines only.

    uv run --with httpx --with scikit-learn python intent-classifier/train.py

The embedding model is LM Studio's nomic model. Load it before the command.
The script does not load or unload models.
"""

from __future__ import annotations

import argparse
import json
import random
import time
from collections import Counter
from pathlib import Path

import numpy as np

import generate

PREFIX = "search_classification: "
SIM_LIMIT = 0.95
HOLDOUT_FRACTION = 0.10
SEED = 20261214
EMBED_MODEL = "text-embedding-nomic-embed-text-v1.5"
CACHE_PATH = generate.ROOT / "data" / "embed-cache.npz"
RESULTS_PATH = generate.ROOT / "results.md"
CS = (0.03, 0.1, 0.3, 1.0, 3.0, 10.0, 30.0)
THRESHOLDS = tuple(step / 20 for step in range(4, 17))
TOOL_LABELS = tuple(label for label in generate.TOOLS if label != "no_tool")
# current_time beside the needed tool is allowed, matching the #23 bench.
CLOCK = frozenset({"current_time"})


def writer_name(source_model: str) -> str:
    if "qwen" in source_model:
        return "qwen"
    if "gpt" in source_model:
        return "gpt"
    return source_model


def gold_tools(labels: list[str]) -> frozenset[str]:
    if labels == ["no_tool"]:
        return frozenset()
    return frozenset(labels)


def line_right(need: str, expect: frozenset[str], picked: set[str]) -> bool:
    """Same rule as the #23 bench: any, all, either, none, or cancel."""
    if need == "none":
        return not picked
    if need == "either":
        return picked <= expect
    if need == "cancel":
        return "schedule_cancel" in picked
    if not picked <= (expect | CLOCK):
        return False
    if need == "all":
        return expect <= picked
    return bool(picked & expect)


def exact_match(gold: frozenset[str], picked: set[str]) -> bool:
    return picked == set(gold)


def decide(probs: dict[str, float], threshold: float) -> set[str]:
    """Empty when no_tool clears the threshold and beats every tool.

    Otherwise keep each tool at or above 0.5. If none do, and the top tool
    still beats no_tool, keep that one tool.
    """
    none_p = probs["no_tool"]
    tool_ps = {label: probs[label] for label in TOOL_LABELS}
    top = max(tool_ps, key=tool_ps.get)
    if none_p >= threshold and none_p >= tool_ps[top]:
        return set()
    picked = {label for label, prob in tool_ps.items() if prob >= 0.5}
    if not picked and tool_ps[top] > none_p:
        picked.add(top)
    return picked


def dedupe(
    rows: list[dict],
    vectors: np.ndarray,
    test_rows: list[dict],
    test_vectors: np.ndarray,
    limit: float = SIM_LIMIT,
) -> tuple[list[int], list[dict]]:
    """Keep the earlier line of a pair above the cosine limit.

    A train line above the limit with any test line is dropped too.
    Vectors are unit length.
    """
    kept: list[int] = []
    drops: list[dict] = []
    test_sim = vectors @ test_vectors.T
    for index, row in enumerate(rows):
        label = generate.kept_label_name(row["labels"])
        writer = writer_name(row["source_model"])
        test_hit = int(np.argmax(test_sim[index]))
        test_score = float(test_sim[index, test_hit])
        if test_score > limit:
            drops.append(
                {
                    "reason": "test",
                    "label": label,
                    "writer": writer,
                    "score": round(test_score, 4),
                    "test_id": test_rows[test_hit]["id"],
                    "text": row["text"],
                }
            )
            continue
        if kept:
            train_sim = vectors[index] @ vectors[kept].T
            train_hit = int(np.argmax(train_sim))
            train_score = float(train_sim[train_hit])
            if train_score > limit:
                drops.append(
                    {
                        "reason": "train",
                        "label": label,
                        "writer": writer,
                        "score": round(train_score, 4),
                        "other": rows[kept[train_hit]]["text"],
                        "text": row["text"],
                    }
                )
                continue
        kept.append(index)
    return kept, drops


def holdout_indices(rows: list[dict], fraction: float, seed: int) -> set[int]:
    """About `fraction` of each landed label, at least one when the label has 10 lines."""
    by_label: dict[str, list[int]] = {}
    for index, row in enumerate(rows):
        by_label.setdefault(generate.kept_label_name(row["labels"]), []).append(index)
    rng = random.Random(seed)
    held: set[int] = set()
    for indexes in by_label.values():
        order = list(indexes)
        rng.shuffle(order)
        count = round(len(order) * fraction)
        if len(order) >= 10:
            count = max(1, count)
        else:
            count = 0
        held.update(order[:count])
    return held


def label_matrix(rows: list[dict]) -> np.ndarray:
    matrix = np.zeros((len(rows), len(generate.TOOLS)), dtype=np.int8)
    index = {label: i for i, label in enumerate(generate.TOOLS)}
    for row_i, row in enumerate(rows):
        for label in gold_tools(row["labels"]):
            matrix[row_i, index[label]] = 1
        if not gold_tools(row["labels"]):
            matrix[row_i, index["no_tool"]] = 1
    return matrix


def fit_models(features: np.ndarray, targets: np.ndarray, strength: float):
    from sklearn.linear_model import LogisticRegression

    models = []
    for column in range(targets.shape[1]):
        labels = targets[:, column]
        if int(labels.min()) == int(labels.max()):
            models.append(None)
            continue
        model = LogisticRegression(alpha=1.0 / strength, max_iter=1000, solver="lbfgs")
        model.fit(features, labels)
        models.append(model)
    return models


def probabilities(models, features: np.ndarray) -> np.ndarray:
    columns = []
    for model in models:
        if model is None:
            columns.append(np.zeros(len(features)))
        else:
            columns.append(model.predict_proba(features)[:, 1])
    return np.column_stack(columns)


def probs_at(table: np.ndarray, index: int) -> dict[str, float]:
    return {label: float(table[index, col]) for col, label in enumerate(generate.TOOLS)}


def tune(train_x: np.ndarray, train_y: np.ndarray, hold_x: np.ndarray, hold_rows: list[dict]) -> dict:
    """Pick C and the no_tool threshold by exact label match on the holdout."""
    best: dict | None = None
    for strength in CS:
        models = fit_models(train_x, train_y, strength)
        table = probabilities(models, hold_x)
        for threshold in THRESHOLDS:
            hits = 0
            for index, row in enumerate(hold_rows):
                picked = decide(probs_at(table, index), threshold)
                if exact_match(gold_tools(row["labels"]), picked):
                    hits += 1
            accuracy = hits / len(hold_rows) if hold_rows else 0.0
            rank = (accuracy, -abs(threshold - 0.5), -strength)
            if best is None or rank > best["rank"]:
                best = {
                    "rank": rank,
                    "accuracy": accuracy,
                    "strength": strength,
                    "threshold": threshold,
                    "models": models,
                }
    assert best is not None
    return best


def per_label_f1(rows: list[dict], picks: list[set[str]]) -> dict[str, float]:
    scores = {}
    for label in generate.TOOLS:
        tp = fp = fn = 0
        for row, picked in zip(rows, picks, strict=True):
            gold = (row["need"] == "none") if label == "no_tool" else label in row["expect"]
            pred = (not picked) if label == "no_tool" else label in picked
            if gold and pred:
                tp += 1
            elif pred:
                fp += 1
            elif gold:
                fn += 1
        scores[label] = (2 * tp) / (2 * tp + fp + fn) if tp else 0.0
    return scores


def score_rows(rows: list[dict], picks: list[set[str]]) -> dict:
    rights = [line_right(row["need"], frozenset(row["expect"]), picked) for row, picked in zip(rows, picks, strict=True)]
    none_rows = [i for i, row in enumerate(rows) if row["need"] == "none"]
    mixed_rows = [i for i, row in enumerate(rows) if row["need"] == "all"]
    none_hit = sum(1 for i in none_rows if not picks[i])
    mixed_hit = sum(1 for i in mixed_rows if rights[i])
    return {
        "accuracy": sum(rights) / len(rights) if rights else 0.0,
        "right": sum(rights),
        "total": len(rights),
        "no_tool_recall": none_hit / len(none_rows) if none_rows else 0.0,
        "no_tool_total": len(none_rows),
        "mixed_accuracy": mixed_hit / len(mixed_rows) if mixed_rows else 0.0,
        "mixed_total": len(mixed_rows),
        "f1": per_label_f1(rows, picks),
        "misses": [
            {"id": row["id"], "need": row["need"], "expect": row["expect"], "picked": sorted(picked)}
            for row, picked, ok in zip(rows, picks, rights, strict=True)
            if not ok
        ],
    }


def predict_all(models, features: np.ndarray, threshold: float) -> list[set[str]]:
    table = probabilities(models, features)
    return [decide(probs_at(table, index), threshold) for index in range(len(features))]


def drop_summary(drops: list[dict]) -> dict:
    by_label: dict[str, int] = Counter()
    by_writer: dict[str, int] = Counter()
    by_reason: dict[str, int] = Counter()
    for drop in drops:
        by_label[drop["label"]] += 1
        by_writer[drop["writer"]] += 1
        by_reason[drop["reason"]] += 1
    return {"by_label": dict(by_label), "by_writer": dict(by_writer), "by_reason": dict(by_reason), "total": len(drops)}


def train_arm(name: str, rows: list[dict], vectors: np.ndarray, test_rows: list[dict], test_vectors: np.ndarray) -> dict:
    held = holdout_indices(rows, HOLDOUT_FRACTION, SEED)
    train_ids = [i for i in range(len(rows)) if i not in held]
    hold_ids = [i for i in range(len(rows)) if i in held]
    chosen = tune(vectors[train_ids], label_matrix([rows[i] for i in train_ids]), vectors[hold_ids], [rows[i] for i in hold_ids])
    picks = predict_all(chosen["models"], test_vectors, chosen["threshold"])
    scored = score_rows(test_rows, picks)
    return {
        "name": name,
        "train": len(train_ids),
        "holdout": len(hold_ids),
        "holdout_accuracy": chosen["accuracy"],
        "strength": chosen["strength"],
        "threshold": chosen["threshold"],
        "score": scored,
        "models": chosen["models"],
    }


def percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    rank = min(len(ordered) - 1, max(0, round((pct / 100) * (len(ordered) - 1))))
    return ordered[rank]


def render_results(kept: int, started: int, summary: dict, arms: list[dict], latency: dict) -> str:
    lines = [
        "# Intent classifier score",
        "",
        "Prefix `search_classification: ` on `text-embedding-nomic-embed-text-v1.5`. "
        f"Pairs above cosine {SIM_LIMIT} were dropped. "
        f"Seed {SEED}. A {HOLDOUT_FRACTION:.0%} holdout of each label chose logistic regularization "
        "and the no_tool threshold. Tool labels are kept at probability 0.5.",
        "",
        "## Dedupe",
        "",
        f"Kept {kept} of {started} train lines. "
        f"{summary['by_reason'].get('train', 0)} were near another train line. "
        f"{summary['by_reason'].get('test', 0)} were near a test line.",
        "",
        "Drops by label:",
        "",
    ]
    for label in generate.BATCH_LABELS:
        lines.append(f"- {label}: {summary['by_label'].get(label, 0)}")
    lines.extend(["", "Drops by writer:", ""])
    for writer in generate.WRITERS:
        lines.append(f"- {writer}: {summary['by_writer'].get(writer, 0)}")
    lines.extend(
        [
            "",
            "## Test set",
            "",
            "39 English #23 lines. CetiScope lines are not in this file. "
            "Accuracy uses the #23 rule: `either` allows an empty pick, `cancel` needs `schedule_cancel`, "
            "and `current_time` beside the needed tool is allowed. "
            "Per-label F1 treats a `none` line as `no_tool` and an `either` line as its expected tool, "
            "so an empty pick on an `either` line is accurate and still a miss for that tool's F1.",
            "",
            "Gemma 4 E4B's intent check was 96.2% on the full #23 set (English and Japanese, 3 repeats). "
            "Zero-shot NLI was 32.1% on that same set. This table is one pass over the 39 English lines.",
            "",
            "| Arm | Train lines | Holdout accuracy | C | no_tool threshold | Test accuracy | no_tool recall | Mixed accuracy |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for arm in arms:
        score = arm["score"]
        lines.append(
            f"| {arm['name']} | {arm['train']} | {arm['holdout_accuracy']:.3f} | {arm['strength']:g} | "
            f"{arm['threshold']:.2f} | {score['accuracy']:.3f} ({score['right']}/{score['total']}) | "
            f"{score['no_tool_recall']:.3f} | {score['mixed_accuracy']:.3f} ({score['mixed_total']} lines) |"
        )
    both = next(arm for arm in arms if arm["name"] == "both")
    lines.extend(["", "### Per-label F1, both writers", ""])
    for label, value in both["score"]["f1"].items():
        lines.append(f"- {label}: {value:.3f}")
    lines.extend(
        [
            "",
            "### Latency, both writers",
            "",
            f"One embedding request plus the logistic scores, per test line. "
            f"Median {latency['median']:.1f} ms, p90 {latency['p90']:.1f} ms.",
            "",
            "### Misses, both writers",
            "",
        ]
    )
    if both["score"]["misses"]:
        for miss in both["score"]["misses"]:
            lines.append(
                f"- `{miss['id']}` need {miss['need']}, expect {miss['expect'] or '[]'}, picked {miss['picked'] or '[]'}"
            )
    else:
        lines.append("- None.")
    hold = both["holdout_accuracy"]
    test = both["score"]["accuracy"]
    lines.extend(["", "### Holdout against the test set", ""])
    if test + 0.05 < hold:
        lines.append(
            f"Test accuracy {test:.3f} is more than 5 points under the holdout accuracy {hold:.3f}. "
            "The generated lines look easier than the #23 lines."
        )
    else:
        lines.append(
            f"Test accuracy {test:.3f} is within 5 points of the holdout accuracy {hold:.3f}."
        )
    lines.append("")
    return "\n".join(lines)


def load_jsonl(path: Path) -> list[dict]:
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def embed_texts(base: str, model: str, texts: list[str]) -> np.ndarray:
    import httpx

    url = base.rstrip("/") + "/embeddings"
    vectors: list[np.ndarray] = []
    timeout = httpx.Timeout(120.0, connect=10.0)
    with httpx.Client(timeout=timeout) as client:
        for start in range(0, len(texts), 32):
            batch = texts[start : start + 32]
            response = client.post(url, json={"model": model, "input": batch})
            response.raise_for_status()
            data = sorted(response.json()["data"], key=lambda item: item["index"])
            if len(data) != len(batch):
                raise RuntimeError(f"{len(data)} vectors for {len(batch)} texts")
            for item in data:
                vec = np.asarray(item["embedding"], dtype=np.float64)
                norm = float(np.linalg.norm(vec)) or 1.0
                vectors.append(vec / norm)
            print(f"embedded {min(start + 32, len(texts))}/{len(texts)}", flush=True)
    return np.stack(vectors)


def cached_embed(base: str, model: str, texts: list[str], cache: Path) -> np.ndarray:
    prefixed = [PREFIX + text for text in texts]
    stored: dict[str, np.ndarray] = {}
    if cache.is_file():
        blob = np.load(cache, allow_pickle=False)
        for text, vec in zip(blob["texts"].tolist(), blob["vectors"], strict=True):
            stored[str(text)] = vec
    missing = [text for text in prefixed if text not in stored]
    if missing:
        fresh = embed_texts(base, model, missing)
        for text, vec in zip(missing, fresh, strict=True):
            stored[text] = vec
        cache.parent.mkdir(parents=True, exist_ok=True)
        np.savez(cache, texts=np.array(list(stored)), vectors=np.stack(list(stored.values())))
    return np.stack([stored[text] for text in prefixed])


def time_lines(base: str, model: str, rows: list[dict], models, threshold: float) -> dict:
    import httpx

    url = base.rstrip("/") + "/embeddings"
    elapsed: list[float] = []
    timeout = httpx.Timeout(120.0, connect=10.0)
    with httpx.Client(timeout=timeout) as client:
        for row in rows:
            started = time.perf_counter()
            response = client.post(url, json={"model": model, "input": [PREFIX + row["text"]]})
            response.raise_for_status()
            vec = np.asarray(response.json()["data"][0]["embedding"], dtype=np.float64)
            vec = vec / (float(np.linalg.norm(vec)) or 1.0)
            decide(probs_at(probabilities(models, vec.reshape(1, -1)), 0), threshold)
            elapsed.append((time.perf_counter() - started) * 1000)
    return {"median": percentile(elapsed, 50), "p90": percentile(elapsed, 90), "n": len(elapsed)}


def run(train_rows: list[dict], train_vectors: np.ndarray, test_rows: list[dict], test_vectors: np.ndarray) -> tuple[str, list[dict]]:
    kept_ids, drops = dedupe(train_rows, train_vectors, test_rows, test_vectors)
    summary = drop_summary(drops)
    kept_rows = [train_rows[i] for i in kept_ids]
    kept_vectors = train_vectors[kept_ids]
    arms = []
    for name, predicate in (
        ("both", lambda row: True),
        ("qwen", lambda row: writer_name(row["source_model"]) == "qwen"),
        ("gpt", lambda row: writer_name(row["source_model"]) == "gpt"),
    ):
        chosen = [i for i, row in enumerate(kept_rows) if predicate(row)]
        print(f"tune {name} on {len(chosen)} lines", flush=True)
        arms.append(train_arm(name, [kept_rows[i] for i in chosen], kept_vectors[chosen], test_rows, test_vectors))
    return render_results(len(kept_rows), len(train_rows), summary, arms, {"median": 0.0, "p90": 0.0}), arms


def main() -> None:
    parser = argparse.ArgumentParser(description="Dedupe and train the English intent classifier.")
    parser.add_argument("--base-url", default=None)
    parser.add_argument("--embed-model", default=EMBED_MODEL)
    parser.add_argument("--config", type=Path, default=generate.LOCAL_PATH)
    args = parser.parse_args()
    local = generate.load_local(args.config)
    base = args.base_url or local.get("base_url") or "http://127.0.0.1:1234/v1"
    base = generate.normalize_base(base)
    train_rows = load_jsonl(generate.TRAIN_PATH)
    test_rows = load_jsonl(generate.TEST_PATH)
    texts = [row["text"] for row in train_rows] + [row["text"] for row in test_rows]
    print(f"embedding {len(texts)} lines at {base} model {args.embed_model}", flush=True)
    vectors = cached_embed(base, args.embed_model, texts, CACHE_PATH)
    train_vectors = vectors[: len(train_rows)]
    test_vectors = vectors[len(train_rows) :]
    text, arms = run(train_rows, train_vectors, test_rows, test_vectors)
    both = next(arm for arm in arms if arm["name"] == "both")
    print("timing test lines", flush=True)
    latency = time_lines(base, args.embed_model, test_rows, both["models"], both["threshold"])
    # Re-render with the measured latency. The first render used a placeholder.
    kept_ids, drops = dedupe(train_rows, train_vectors, test_rows, test_vectors)
    text = render_results(len(kept_ids), len(train_rows), drop_summary(drops), arms, latency)
    RESULTS_PATH.write_text(text, encoding="utf-8")
    print(text)
    print(f"wrote {RESULTS_PATH}", flush=True)


if __name__ == "__main__":
    main()
