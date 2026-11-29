# Letting a turn decline a lone web_search pick

## Question

CetiMind #159 made `web_search` a core tool. The intent check then picks it on some small talk about a live topic, such as "I think I'm getting a cold." CetiMind #160 proposes letting the turn drop that pick quietly.

When `web_search` is the only tool the check picked, can the turn skip it without losing real web searches? This run tests the change in CetiMind #166:
- The tool round is not forced to call the tool, and a skipped call is not retried.
- The hold line acknowledges the message without promising a lookup.

## Setup

- **Date:** 2026-11-29.
- **Machine:** one Windows 11 PC with an AMD Ryzen 5 5600X, 128 GB of RAM and an NVIDIA GeForce RTX 4070 (12 GB). LM Studio and the bench ran on this PC.
- **Model:** `qwen3.5-4b` (unsloth Q4_K_S) at a 6,144-token context. The K/V cache type wasn't read back from LM Studio.
- **Bench:** CetiMind's turn bench ([`harness/bench.py`](harness/bench.py)) with a new `holdout` profile. Its lines are the 58 heavy-profile lines plus 60 held-out lines from [`../tool-keywords-2026-11-27/harness-web-core/`](../tool-keywords-2026-11-27/harness-web-core/) ([`holdout_cases.py`](harness/holdout_cases.py)): 36 web questions with no web keyword, and 24 small-talk lines. A web question is right when the turn called `web_search`. A small-talk line is right when the turn called no tool.
- **Arms:** arm `L` (thinking-off intent check, narrowing on), 30 fake module tools for 36 in all, 3 repeats, seed `20261126`, 354 turns per run.
- **Endpoint:** the bench's endpoint has a named `tool_choice` set to unsupported, as every profile in the live settings does, so no tool is forced in either run.
- **Runs:**
  - `run-baseline-36/`: CetiMind `main` at `af5a293`.
  - `run-decline-36/`: the same tree with [`harness/decline.diff`](harness/decline.diff), CetiMind #166 at `08f59d6`.

The two runs ran one after the other, not interleaved.

#166 later added two commits from review before it merged as `02085f4`. A declined pick is no longer marked a missed tool, and the miss check no longer re-adds it. The miss check fired 0 times in both runs here, so neither commit changes these counts. They weren't benched.

## Results

| | Baseline | Decline |
| --- | --- | --- |
| Small-talk turns that called `web_search` (of 72) | 2 | 1 |
| Small-talk turns right (of 72) | 60 | 61 |
| Web questions that searched (of 108) | 108 | 108 |
| Heavy lines right (of 174) | 166 | 162 |
| Lone `web_search` picks retried | 5 | 0 |
| False claims | 0 | 0 |
| Mean turn time | 5.43 s | 5.16 s |

One run per arm, 3 repeats per line. No difference in this table is significant, so none is in bold. The small-talk and retry rows are what the change targets; the heavy-line row is noise, as the notes below explain.

- **The intent check picked `web_search` on the same 6 small-talk turns in both runs.**
  - On main, all 6 hold lines promised a lookup, such as "I shall consult the logbook…". Four of those turns never searched, so the promise went unkept. Two searched, one of them only after the retry.
  - With the change, none of the 6 hold lines promise a lookup. Five turns called no tool. One ("I think I'm getting a cold.", repeat 2) called `web_search` on the tool round's own first call.
- **No real web search was lost.** All 108 web-question turns searched in both runs. On main, 5 lone `web_search` picks needed the retry; with the change, none were retried and none were missed.
- **The heavy-line drop isn't from the change.** The 6 heavy lines whose score moved were routed to `http_get`, `mood_log`, `schedule_create`, or two tools, and the change's code path doesn't run for those. By turn, 2 moved up and 6 moved down (exact sign test, p = 0.29, not significant). The #159 full-turn run at 36 tools in [`tool-keywords-2026-11-27`](../tool-keywords-2026-11-27/README.md) also scored 162 of 174. The largest moves:
  - `readgodot-ja` went from 3/3 to 1/3: two turns also called `web_search` after `http_get`.
  - `time-stretch-en` went from 3/3 to 1/3: two turns skipped `schedule_create`.

  The tool rounds sample at temperature 0.6, so 3 repeats per line move this much between runs.
- The new hold lines read in character but sometimes off topic, such as "The tide waits for no one, and neither do I." The bench doesn't score hold lines.

Small counts and one run per arm: these show the change working on the lines it targets, not a measured rate.

## Files

- [`harness/`](harness/):
  - `bench.py`, the turn bench with the `holdout` profile;
  - `holdout_cases.py` and the two held-out line sets;
  - `summarize_160.py`, which counts the line groups;
  - `web_strays.py`, which counts stray `web_search` calls;
  - `decline.diff`, the change to CetiMind's `src/`.
- `run-baseline-36/` and `run-decline-36/`: `turns.jsonl`, `steps.jsonl`, `raw-output.txt`, `summary.md`, `web-strays.txt`.

## Rerun

From a CetiMind checkout with the harness files in `bench/prompt_order/`:

```
uv run python bench/prompt_order/bench.py --base-url http://HOST:PORT/v1 --out run-baseline-36 --profile holdout --arms L --repeats 3 --fakes 30
python bench/prompt_order/summarize_160.py run-baseline-36
```
