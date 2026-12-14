"""Vote, quota, resume, and dedupe tests. No model server."""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import generate  # noqa: E402


def record(
    text: str,
    labels: list[str],
    writer: str = "qwen",
    hard: bool = False,
    batch: str | None = None,
    run: int = 1,
    keep: bool = True,
) -> dict:
    return {
        "text": text,
        "labels": labels,
        "writer_labels": labels,
        "writer": writer,
        "hard": hard,
        "batch_label": batch or labels[0],
        "run": run,
        "vote_keep": keep,
        "source_model": "writer-model",
        "checker_models": ["mini", "other"],
        "checker_labels": [labels, labels],
        "votes": 3,
    }


class VoteTests(unittest.TestCase):
    def test_majority_relabels(self) -> None:
        decision = generate.decide(
            ["web_search"],
            [["no_tool"], ["no_tool"]],
            hard=False,
            batch="web_search",
        )
        self.assertEqual(decision["labels"], ["no_tool"])
        self.assertEqual(decision["votes"], 2)
        self.assertFalse(decision["need_tie"])

    def test_two_of_three_keeps_writer(self) -> None:
        decision = generate.decide(
            ["schedule_create"],
            [["schedule_create"], ["no_tool"]],
            hard=False,
            batch="schedule_create",
        )
        self.assertTrue(decision["keep"])
        self.assertEqual(decision["votes"], 2)
        self.assertFalse(decision["need_tie"])

    def test_hard_and_mixed_need_three(self) -> None:
        split = generate.decide(
            ["schedule_create"],
            [["schedule_create"], ["no_tool"]],
            hard=True,
            batch="schedule_create",
        )
        self.assertFalse(split["keep"])
        self.assertFalse(split["need_tie"])
        mixed = generate.decide(
            ["current_time", "schedule_create"],
            [["current_time", "schedule_create"], ["current_time"]],
            hard=False,
            batch="mixed",
        )
        self.assertFalse(mixed["keep"])
        agreed = generate.decide(
            ["current_time", "schedule_create"],
            [["schedule_create", "current_time"], ["current_time", "schedule_create"]],
            hard=False,
            batch="mixed",
        )
        self.assertTrue(agreed["keep"])
        self.assertEqual(agreed["votes"], 3)
        self.assertEqual(agreed["labels"], ["current_time", "schedule_create"])

    def test_split_uses_tiebreaker_only_when_offered(self) -> None:
        waiting = generate.decide(
            ["web_search"],
            [["no_tool"], ["schedule_list"]],
            hard=False,
            batch="web_search",
        )
        self.assertTrue(waiting["need_tie"])
        matched = generate.decide(
            ["web_search"],
            [["no_tool"], ["schedule_list"]],
            hard=False,
            batch="web_search",
            tie_labels=["no_tool"],
            tie_offered=True,
        )
        self.assertEqual(matched["labels"], ["no_tool"])
        self.assertEqual(matched["votes"], 2)
        missed = generate.decide(
            ["web_search"],
            [["no_tool"], ["schedule_list"]],
            hard=False,
            batch="web_search",
            tie_labels=["http_get"],
            tie_offered=True,
        )
        self.assertFalse(missed["keep"])
        self.assertEqual(missed["reason"], "tie_miss")

    def test_illegal_writer_labels(self) -> None:
        self.assertFalse(generate.labels_ok(["mixed"], "mixed"))
        self.assertFalse(generate.labels_ok(["web_search", "current_time"], "web_search"))
        self.assertTrue(generate.labels_ok(["web_search", "current_time"], "mixed"))
        self.assertFalse(generate.labels_ok(["no_tool", "web_search"], "mixed"))
        self.assertIsNone(generate.prepare_writer_line({"text": "hi", "labels": ["mixed"], "lang": "ja"}, "no_tool"))
        self.assertIsNone(generate.prepare_writer_line({"text": "  ", "labels": ["no_tool"]}, "no_tool"))


class QuotaTests(unittest.TestCase):
    def _filled(self) -> tuple[dict, dict, dict]:
        targets = generate.targets_from(4, 4, 4)
        counts = generate.empty_counts()
        done = generate.empty_counts()
        for label in generate.BATCH_LABELS:
            for writer in generate.WRITERS:
                counts[label][writer] = targets[label] // 2
        return targets, counts, done

    def test_writer_behind_is_requested(self) -> None:
        targets, counts, done = self._filled()
        counts["no_tool"]["gpt"] = 0
        self.assertEqual(
            generate.next_request(counts, done, targets, max_batches=12),
            ("no_tool", "gpt"),
        )

    def test_stops_at_half_and_at_batch_cap(self) -> None:
        targets, counts, done = self._filled()
        self.assertIsNone(generate.next_request(counts, done, targets, max_batches=12))
        counts["web_search"]["qwen"] = 0
        counts["web_search"]["gpt"] = 0
        done["web_search"]["qwen"] = 12
        done["web_search"]["gpt"] = 12
        self.assertIsNone(generate.next_request(counts, done, targets, max_batches=12))
        done["web_search"]["gpt"] = 0
        self.assertEqual(
            generate.next_request(counts, done, targets, max_batches=12, blocked={("web_search", "qwen")}),
            ("web_search", "gpt"),
        )

    def test_alternates_when_tied(self) -> None:
        targets = generate.targets_from(200, 300, 200)
        counts = generate.empty_counts()
        done = generate.empty_counts()
        first = generate.next_request(counts, done, targets, max_batches=12)
        self.assertEqual(first, ("no_tool", "qwen"))
        second = generate.next_request(counts, done, targets, max_batches=12, last="qwen")
        self.assertEqual(second[1], "gpt")

    def test_select_caps_dedupes_and_holds_out(self) -> None:
        targets = generate.targets_from(4, 4, 4)
        rows = [
            record("What time is it right now?", ["current_time"]),
            record("Remind me, please!", ["schedule_create"]),
            record("Remind me please", ["schedule_create"]),
            record("hello there", ["no_tool"], writer="qwen"),
            record("hello there friend", ["no_tool"], writer="qwen"),
            record("a third no tool line", ["no_tool"], writer="qwen"),
            record("gpt chat line", ["no_tool"], writer="gpt"),
            record("search that", ["web_search"], writer="qwen"),
        ]
        rows[5]["labels"] = ["no_tool"]
        holdout = {generate.normalize("What time is it, right now?")}
        chosen = generate.select_train(rows, holdout, targets)
        texts = [row["text"] for row in chosen]
        self.assertNotIn("What time is it right now?", texts)
        self.assertEqual(texts.count("Remind me, please!"), 1)
        no_tool = [row for row in chosen if row["labels"] == ["no_tool"]]
        self.assertEqual(sum(1 for row in no_tool if row["writer"] == "qwen"), 2)
        self.assertEqual(sum(1 for row in no_tool if row["writer"] == "gpt"), 1)


class ResumeTests(unittest.TestCase):
    def test_ensure_dirs_creates_missing_output_dirs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "fresh"
            gen = root / "data" / "gen"
            train = root / "data" / "train.jsonl"
            notes = root / "out" / "notes.md"
            generate.ensure_dirs(gen, train, notes)
            self.assertTrue(gen.is_dir())
            self.assertTrue(train.parent.is_dir())
            self.assertTrue(notes.parent.is_dir())
            generate.ensure_dirs(gen, train, notes)

    def test_finished_file_advances_run_and_tmp_is_ignored(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            gen = Path(tmp)
            path = generate.batch_path(gen, "qwen/qwen4-35b-a3b", "no_tool", 1)
            generate.write_batch(path, [record("hi", ["no_tool"])], {"complete": True, "batch_label": "no_tool"})
            leftover = gen / "qwen-qwen4-35b-a3b-no_tool-2.jsonl.tmp"
            leftover.write_text("{not json", encoding="utf-8")
            self.assertEqual(generate.next_run(gen, "qwen/qwen4-35b-a3b", "no_tool"), 2)
            done = generate.batches_done(gen, {"qwen": "qwen/qwen4-35b-a3b", "gpt": "gpt-oss"})
            self.assertEqual(done["no_tool"]["qwen"], 1)
            self.assertEqual(done["no_tool"]["gpt"], 0)
            loaded = generate.load_records(gen)
            self.assertEqual(len(loaded), 1)
            self.assertNotIn("complete", loaded[0])

    def test_normalize_and_fences(self) -> None:
        self.assertEqual(generate.normalize("Hello,  World!"), "hello world")
        self.assertEqual(generate.normalize("in 20 minutes."), generate.normalize("In 20 minutes"))
        parsed = generate.parse_jsonl('```json\n{"text": "hi", "labels": ["no_tool"]}\n```')
        self.assertEqual(parsed[0]["text"], "hi")

    def test_hard_note_band(self) -> None:
        self.assertIsNone(generate.hard_note(20, 100))
        self.assertIn("half", generate.hard_note(14, 100) or "")
        self.assertIn("one line in ten", generate.hard_note(36, 100) or "")
        self.assertEqual(generate.kept_batch_count([
            record("a", ["no_tool"], run=1),
            record("b", ["no_tool"], run=1),
            record("c", ["no_tool"], run=2),
        ], "no_tool"), 2)


class LocalConfigTests(unittest.TestCase):
    def test_toml_fills_empty_settings_and_adds_v1(self) -> None:
        args = argparse.Namespace(base_url=None, qwen=None, gpt=None, minicpm=None, mistral=None)
        config = {
            "base_url": "http://192.168.0.2:9977",
            "models": {
                "qwen": "qwen/qwen4-35b-a3b",
                "gpt": "openai/gpt-oss-20b",
                "minicpm": "minicpm5-15b-a2.5b",
                "mistral": "mistralai/mistral-small-3.2",
            },
        }
        generate.apply_local(args, config, env={})
        self.assertEqual(args.base_url, "http://192.168.0.2:9977/v1")
        self.assertEqual(args.gpt, "openai/gpt-oss-20b")
        self.assertEqual(args.mistral, "mistralai/mistral-small-3.2")
        self.assertEqual(args.reasoning_cap, 256)

    def test_reasoning_cap_stops_before_the_answer(self) -> None:
        self.assertFalse(generate.reasoning_past_cap(100, "", 256))
        self.assertTrue(generate.reasoning_past_cap(256 * 4 + 1, "", 256))
        self.assertFalse(generate.reasoning_past_cap(5000, '{"text": "hi"}', 256))
        self.assertFalse(generate.reasoning_past_cap(5000, "", 0))

    def test_flag_and_env_override_toml(self) -> None:
        args = argparse.Namespace(
            base_url="http://10.0.0.1:1/v1",
            qwen=None,
            gpt="flag-gpt",
            minicpm=None,
            mistral=None,
        )
        config = {"base_url": "http://192.168.0.2:9977", "models": {"gpt": "toml-gpt", "qwen": "toml-qwen"}}
        generate.apply_local(args, config, env={"INTENT_QWEN": "env-qwen"})
        self.assertEqual(args.base_url, "http://10.0.0.1:1/v1")
        self.assertEqual(args.gpt, "flag-gpt")
        self.assertEqual(args.qwen, "env-qwen")

    def test_one_model_does_its_checks_before_the_next_write(self) -> None:
        ids = {"qwen": "qwen/qwen4", "gpt": "openai/gpt-oss-20b", "minicpm": "minicpm"}
        self.assertEqual(
            [model for model, _effort in generate.checker_pair("qwen", ids)],
            ["minicpm", "openai/gpt-oss-20b"],
        )
        self.assertEqual(
            [model for model, _effort in generate.checker_pair("gpt", ids)],
            ["minicpm", "qwen/qwen4"],
        )
        targets = generate.targets_from(4, 4, 4)
        counts = generate.empty_counts()
        done = generate.empty_counts()
        self.assertIn("no_tool", generate.pending_writes("qwen", counts, done, targets, 12, set(), set()))
        self.assertEqual(
            generate.pending_writes("qwen", counts, done, targets, 12, set(), {("qwen", "no_tool")}),
            [label for label in generate.BATCH_LABELS if label != "no_tool"],
        )

    def test_notes_name_the_writer_cap_and_hard_count(self) -> None:
        summary = {
            "by_label": {},
            "by_writer": {writer: {"generated": 0, "kept": 0} for writer in generate.WRITERS},
            "disagree": {},
            "checked": {},
            "tiebreaks": 0,
            "in_train": generate.empty_counts(),
            "hard_in_train": {label: 0 for label in generate.BATCH_LABELS},
            "targets": generate.targets_from(200, 300, 200),
        }
        summary["in_train"]["no_tool"]["qwen"] = 150
        summary["in_train"]["no_tool"]["gpt"] = 150
        summary["hard_in_train"]["no_tool"] = 32
        summary["in_train"]["mixed"]["qwen"] = 94
        summary["in_train"]["mixed"]["gpt"] = 100
        summary["hard_in_train"]["mixed"] = 38
        text = generate.render_notes(summary, [], 1)
        self.assertIn("no_tool: 300 of 300 (qwen 150, gpt 150, cap 150, hard 32)", text)
        self.assertIn("mixed: 194 of 200 (qwen 94, gpt 100, cap 100, hard 38)", text)
        self.assertNotIn("half ", text)

    def test_progress_line_names_every_label(self) -> None:
        counts = generate.empty_counts()
        counts["no_tool"]["qwen"] = 10
        counts["web_search"]["gpt"] = 4
        targets = generate.targets_from(200, 300, 200)
        line = generate.progress_line(counts, targets)
        self.assertIn("no_tool 10/300", line)
        self.assertIn("web_search 4/200", line)
        self.assertIn("mixed 0/200", line)

    def test_load_local_reads_file_and_missing_is_empty(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "local.toml"
            path.write_text('base_url = "http://127.0.0.1:9"\n[models]\ngpt = "openai/gpt-oss-20b"\n', encoding="utf-8")
            loaded = generate.load_local(path)
            self.assertEqual(loaded["models"]["gpt"], "openai/gpt-oss-20b")
            self.assertEqual(generate.load_local(Path(tmp) / "missing.toml"), {})


class HoldoutFileTests(unittest.TestCase):
    def test_english_bench_lines(self) -> None:
        rows = []
        for line in generate.TEST_PATH.read_text(encoding="utf-8").splitlines():
            rows.append(json.loads(line))
        self.assertEqual(len(rows), 39)
        self.assertTrue(all(row["lang"] == "en" for row in rows))
        self.assertTrue(all(set(row) >= {"id", "text", "lang", "expect", "need"} for row in rows))
        by_id = {row["id"]: row for row in rows}
        self.assertEqual(by_id["forgetful-en"]["need"], "either")
        self.assertEqual(by_id["forgetful-en"]["expect"], ["schedule_list"])
        self.assertEqual(by_id["time-stretch-en"]["need"], "all")
        self.assertEqual(by_id["cancel-en"]["need"], "cancel")
        self.assertNotIn("labels", rows[0])

    def test_prompt_is_english_only(self) -> None:
        prompt = generate.generate_prompt("web_search", 50, 1, None)
        self.assertIn("English only", prompt)
        self.assertNotIn("half Japanese", prompt)
        self.assertIn("batch 1", prompt)

    def test_refuses_gemma_and_shared_ids(self) -> None:
        with self.assertRaises(SystemExit):
            generate.require_models(["qwen/qwen4-35b-a3b", "google/gemma-4-e4b", "minicpm"])
        with self.assertRaises(SystemExit):
            generate.require_models(["same", "same", "mini"])


if __name__ == "__main__":
    unittest.main()
