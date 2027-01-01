"""Dedupe, the #23 scoring rule, and a tiny separable fit. No embedding server."""

from __future__ import annotations

import math
import unittest

import numpy as np

import generate
import train


def unit(values: list[float]) -> np.ndarray:
    vec = np.asarray(values, dtype=np.float64)
    return vec / np.linalg.norm(vec)


def row(text: str, labels: list[str], source: str = "qwen/qwen4-35b-a3b") -> dict:
    return {"text": text, "labels": labels, "source_model": source}


class RuleTests(unittest.TestCase):
    def test_bench_rule(self) -> None:
        expect = frozenset({"schedule_create"})
        self.assertTrue(train.line_right("any", expect, {"schedule_create"}))
        self.assertTrue(train.line_right("any", expect, {"schedule_create", "current_time"}))
        self.assertFalse(train.line_right("any", expect, {"schedule_create", "web_search"}))
        self.assertTrue(train.line_right("all", frozenset({"current_time", "schedule_create"}), {"current_time", "schedule_create"}))
        self.assertFalse(train.line_right("all", frozenset({"current_time", "schedule_create"}), {"current_time"}))
        self.assertTrue(train.line_right("either", frozenset({"schedule_list"}), set()))
        self.assertTrue(train.line_right("either", frozenset({"schedule_list"}), {"schedule_list"}))
        self.assertFalse(train.line_right("either", frozenset({"schedule_list"}), {"schedule_list", "current_time"}))
        self.assertTrue(train.line_right("none", frozenset(), set()))
        self.assertFalse(train.line_right("none", frozenset(), {"web_search"}))
        self.assertTrue(train.line_right("cancel", frozenset({"schedule_cancel"}), {"schedule_cancel", "current_time"}))
        self.assertFalse(train.line_right("cancel", frozenset({"schedule_cancel"}), set()))

    def test_no_tool_threshold_can_clear_a_weak_tool(self) -> None:
        probs = {label: 0.1 for label in generate.TOOLS}
        probs["no_tool"] = 0.7
        probs["web_search"] = 0.4
        self.assertEqual(train.decide(probs, 0.6), set())
        probs["web_search"] = 0.8
        self.assertEqual(train.decide(probs, 0.9), {"web_search"})
        probs["no_tool"] = 0.2
        probs["web_search"] = 0.4
        self.assertEqual(train.decide(probs, 0.6), {"web_search"})


class DedupeTests(unittest.TestCase):
    def test_drops_near_train_and_test_lines(self) -> None:
        tilt = math.sqrt(1 - 0.96**2)
        rows = [
            row("keep", ["no_tool"]),
            row("near-keep", ["web_search"], "openai/gpt-oss-20b"),
            row("near-test", ["current_time"]),
            row("far", ["http_get"]),
        ]
        vectors = np.stack(
            [
                unit([1.0, 0.0, 0.0]),
                unit([0.96, tilt, 0.0]),
                unit([0.0, 1.0, 0.0]),
                unit([0.0, 0.0, 1.0]),
            ]
        )
        test_rows = [{"id": "time-en", "text": "time"}]
        test_vectors = np.stack([unit([0.0, 0.96, tilt])])
        kept, drops = train.dedupe(rows, vectors, test_rows, test_vectors)
        self.assertEqual(kept, [0, 3])
        self.assertEqual([drop["reason"] for drop in drops], ["train", "test"])
        self.assertEqual(drops[0]["writer"], "gpt")
        self.assertEqual(drops[1]["test_id"], "time-en")
        summary = train.drop_summary(drops)
        self.assertEqual(summary["by_writer"]["gpt"], 1)
        self.assertEqual(summary["by_writer"]["qwen"], 1)
        self.assertEqual(summary["by_label"]["web_search"], 1)


class FitTests(unittest.TestCase):
    def test_holdout_takes_about_a_tenth_of_each_label(self) -> None:
        rows = [row(f"n{i}", ["no_tool"]) for i in range(20)]
        rows += [row(f"t{i}", ["current_time"]) for i in range(20)]
        held = train.holdout_indices(rows, 0.1, train.SEED)
        self.assertEqual(len(held), 4)

    def test_separable_lines_tune_to_a_perfect_holdout(self) -> None:
        rows = []
        vectors = []
        for i in range(20):
            rows.append(row(f"chat {i}", ["no_tool"]))
            vectors.append(unit([1.0, 0.0]))
            rows.append(row(f"time {i}", ["current_time"], "openai/gpt-oss-20b"))
            vectors.append(unit([0.0, 1.0]))
        matrix = np.stack(vectors)
        held = train.holdout_indices(rows, 0.1, train.SEED)
        train_ids = [i for i in range(len(rows)) if i not in held]
        hold_ids = [i for i in range(len(rows)) if i in held]
        chosen = train.tune(
            matrix[train_ids],
            train.label_matrix([rows[i] for i in train_ids]),
            matrix[hold_ids],
            [rows[i] for i in hold_ids],
        )
        self.assertEqual(chosen["accuracy"], 1.0)
        picks = train.predict_all(chosen["models"], matrix[hold_ids], chosen["threshold"])
        for index, pick in zip(hold_ids, picks, strict=True):
            self.assertEqual(pick, set(train.gold_tools(rows[index]["labels"])))


if __name__ == "__main__":
    unittest.main()
