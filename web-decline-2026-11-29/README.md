# Letting a turn decline a lone web_search pick

## Question

When `web_search` is a core tool, the intent check sometimes picks it on small talk that reads like a search, such as "I think I'm getting a cold." The turn then holds with a line that promises a lookup, and a retry pushes the tool round to search.

When `web_search` is the only tool the check picked, can the turn skip it quietly without losing real web searches? This run tests a change with three parts:
- The tool round isn't forced to call the tool, and the tool round doesn't retry a skipped call.
- The hold line acknowledges the message without promising a lookup.
- The miss check doesn't add a declined pick back, and the turn isn't marked as having missed its tool.

The first two parts were benched alone (the decline run), then with the third (the shipped run).

## Setup

- **Date:** 2026-11-29.
- **Machine:** one Windows 11 PC with an AMD Ryzen 5 5600X, 128 GB of RAM and an NVIDIA GeForce RTX 4070 (12 GB). LM Studio and the bench ran on this PC.
- **Model:** `qwen3.5-4b` (unsloth Q4_K_S) at a 6,144-token context. The K/V cache type wasn't read back from LM Studio.
- **Bench:** CetiMind's turn bench ([`harness/bench.py`](harness/bench.py)) with a new `holdout` profile. Its lines are the 58 heavy-profile lines plus 60 held-out lines from [`../tool-keywords-2026-11-27/harness-web-core/`](../tool-keywords-2026-11-27/harness-web-core/) ([`holdout_cases.py`](harness/holdout_cases.py)): 36 web questions with no web keyword, and 24 small-talk lines. A web question is right when the turn called `web_search`. A small-talk line is right when the turn called no tool.
- **Arms:** arm `L` (thinking-off intent check, narrowing on), 30 fake module tools for 36 in all, 3 repeats, seed `20261126`, 354 turns per run.
- **Endpoint:** the bench's endpoint has a named `tool_choice` set to unsupported, as every profile in the live settings does, so no tool is forced in any run.
- **Runs**, one after the other, not interleaved:
  - `run-baseline-36/`: CetiMind with `web_search` as a core tool, before the change.
  - `run-decline-36/`: the same tree with [`harness/decline.diff`](harness/decline.diff): no forced call, no tool-round retry, and the open hold line. The miss check can still add a declined search back.
  - `run-shipped-36/`: the change as it shipped, which adds [`harness/review.diff`](harness/review.diff): the miss check leaves a declined pick alone.

## Results

| | Baseline | Decline | Shipped |
| --- | --- | --- | --- |
| Small-talk turns that called `web_search` (of 72) | 2 | 1 | 1 |
| ... added back by the miss check | 0 | 1 | 0 |
| Small-talk turns right (of 72) | 60 | 61 | 62 |
| Web questions that searched (of 108) | 108 | 108 | 108 |
| ... added back by the miss check | 0 | 1 | 0 |
| Lone `web_search` picks retried by the tool round | 5 | 0 | 0 |
| Heavy lines right (of 174) | 166 | 162 | 163 |
| False claims | 0 | 0 | 0 |
| Median turn time (p90) | 4.79 s (7.87 s) | 4.54 s (7.55 s) | 4.33 s (6.82 s) |
| Median first line (p90) | 883 ms (1,398) | 842 ms (1,326) | 792 ms (1,181) |

Turn time is wall-clock time around the whole turn. First line is the hold or the reply, whichever is spoken first. One run per arm, 3 repeats per line, and the runs weren't interleaved, so the times aren't a measured speed difference. Only the heavy-line row was tested for significance (below). No cell is in bold.

- **The intent check picked `web_search` on the same 6 small-talk turns in all three runs.**
  - On the baseline, all 6 hold lines promised a lookup, such as "I shall consult the logbook…". Four of those turns never searched, so the promise went unkept. Two searched, one of them only after the tool round's retry. All 5 tool-round retries on the baseline were on these 6 turns.
  - In the decline run, none of the 6 hold lines promise a lookup, and all 6 tool rounds declined the search. On one turn ("I think I'm getting a cold.", repeat 2) the miss check then said a tool was missed, and a later tool round called `web_search`.
  - In the shipped run, none of the hold lines promise a lookup either. Five tool rounds declined. One ("I'm so tired of trains being late.", repeat 0) called `web_search` on the tool round's own first call, which the change allows.
- **Every web question searched in every run.** No web question used a tool-round retry. In the decline run, one (京都の桜はもう咲いてる？, "Are the cherry blossoms out in Kyoto yet?", repeat 1) had its first tool round decline the search, and the miss check added it back. In the shipped run nothing adds a declined search back, and no web question's first tool round declined it, so all 108 searched on the tool round alone. One run can't say how often a real web question will be declined now; in the decline run it was 1 in 108.
- **The miss check ran often.** A `miss` step ran on 110 baseline turns, 113 decline turns and 105 shipped turns. In the decline run it led to a `web_search` on 3 turns: the two above, and `ramen-ja` repeat 1, where the intent check picked no tool at all. In the shipped run it led to no `web_search`.
- **No detectable difference on the heavy lines.** The heavy lines whose score moved were routed to `http_get`, `mood_log`, `schedule_create`, or two tools, which the change doesn't touch. Paired by repeat across all 174 heavy turns, against the baseline:
  - **Decline run:** 4 turns went from wrong to right and 8 from right to wrong (exact sign test, p = 0.39).
  - **Shipped run:** 3 and 6 (p = 0.51).

  These counts are for these lines, this model and one run of 3 repeats. The tool rounds sample at temperature 0.6, so lines move this much between runs. The earlier full-turn run at 36 tools in [`tool-keywords-2026-11-27`](../tool-keywords-2026-11-27/README.md) also scored 162 of 174. The largest moves in the decline run:
  - `readgodot-ja` went from 3/3 to 1/3: two turns also called `web_search` after `http_get`.
  - `time-stretch-en` went from 3/3 to 1/3: two turns skipped `schedule_create`.
- **The new hold lines read in character but sometimes off topic,** such as "The tide waits for no one, and neither do I." The bench doesn't score hold lines.

These runs show the hold lines stopped promising a lookup, and the tool-round retry stopped firing on those picks. With the full change, no search was added back after the tool round declined it. Small counts and one run per arm: these aren't measured rates.

## Files

- [`harness/`](harness/):
  - `bench.py`, the turn bench with the `holdout` profile;
  - `holdout_cases.py` and the two held-out line sets;
  - `summarize_decline.py`, which counts the line groups;
  - `web_strays.py`, which counts stray `web_search` calls;
  - `decline.diff`, the first change to CetiMind's `src/`;
  - `review.diff`, the later part that the shipped run adds.
- `run-baseline-36/`, `run-decline-36/` and `run-shipped-36/`: `turns.jsonl`, `steps.jsonl`, `raw-output.txt`, `summary.md`, `web-strays.txt`.

## Rerun

From a CetiMind checkout with the harness files in `bench/prompt_order/`:

```
uv run python bench/prompt_order/bench.py --base-url http://HOST:PORT/v1 --out run-baseline-36 --profile holdout --arms L --repeats 3 --fakes 30
python bench/prompt_order/summarize_decline.py run-baseline-36
```
