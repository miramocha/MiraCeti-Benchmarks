# Chat model comparison on full turns

## Question

CetiMind runs every step of a turn on one local model, `qwen3.5-4b`: the intent check, the hold line, the tool rounds, the reply and the miss check. Is there a model that is faster at the same accuracy, or more accurate at the same speed, on a 12 GB GPU?

The bench is the full-turn web-core run from the [tool keyword write-up](../tool-keywords-2026-11-27/README.md#full-turns-with-web-core-2026-11-28), which is CetiMind as merged in #159. That run's `qwen3.5-4b` results are the baseline here.

## Setup

- **Date:** 2026-11-28.
- **Machine:** one Windows 11 PC with an NVIDIA GeForce RTX 4070 (12 GB). LM Studio and the bench ran on this PC. LM Studio's llama.cpp CUDA backend was version 2.80.1; the LM Studio app version wasn't recorded.
- **CetiMind:** `main` at `3fa16b7` (the #159 merge), in a detached worktree. The bench is [`harness/bench.py`](harness/bench.py): the web-core turn bench with the model name changed per run ([`harness/bench.diff`](harness/bench.diff)). The other harness files are the ones in [`../tool-keywords-2026-11-27/harness-turn/`](../tool-keywords-2026-11-27/harness-turn/).
- **Profile and lines:** `--profile heavy`, the same 58 lines (29 English, 29 Japanese), scoring and pinned settings as the baseline. 6 tools are the real tools; 36 adds the same 30 fake module tools (`--fakes 30`).
- **Arms:** `L` is the turn as CetiMind ships it (keyword narrowing, `web_search` core). `LWIDE` sends every tool.
- **Models,** each loaded alone beside `nomic-embed-text-v1.5`, at a 6,144-token context with full GPU offload:

| Model | LM Studio id | Quant | K/V cache | Thinking | Repeats |
| --- | --- | --- | --- | --- | --- |
| Qwen3.5 4B (baseline) | `qwen3.5-4b` | Q4_K_S | F16 | yes | 3 |
| Qwen3.5 9B | `qwen/qwen3.5-9b` | Q4_K_M | F16 | yes | 3 |
| Qwen3 4B Instruct 2507 | `qwen/qwen3-4b-2507` | Q4_K_M | F16 | no | 1 |
| Nemotron 3.5 Bolt E4B | `nvidia-nemotron-3.5-bolt-e4b-4gb` | Q4_K_M | F16 | yes | 1 |
| Gemma 4 E4B | `google/gemma-4-e4b` | Q4_K_M | F16 | yes | 1 |

- **Runs:** `bench.py --profile heavy --arms L,LWIDE --repeats N [--fakes 30]`. A 1-repeat run is 116 turns, about 12 minutes; a 3-repeat run 348 turns, about 38 minutes.

## A connection stall in the first runs

The 9B, Qwen3 2507 and first Bolt runs used `--base-url http://localhost:9977/v1`. LM Studio listened on `0.0.0.0` (IPv4 only), and on this PC a new `httpx` connection to `localhost` tried IPv6 first and waited about 2 s before falling back: 2,052 to 2,290 ms against 5 to 8 ms for `127.0.0.1`. A reused connection had no delay. A new connection opens when the memory lookup runs while the intent check holds the first one, so the stall hit the lookup on some turns, and the reply waits for the lookup.

| Run | Lookups over 1 s |
| --- | --- |
| qwen3.5-4b (baseline) | 0 of 696 |
| qwen3.5-9b | 63 of 348 at 6 tools, 65 of 348 at 36 |
| Qwen3 2507 | 1 of 116 |
| Bolt, first run | 59 of 116 |

Bolt and Gemma were then run over `127.0.0.1`, with no stalls. The 9B times are slightly pessimistic; their accuracy isn't affected. The first Bolt run is kept as [`run-bolt-6-localhost/`](run-bolt-6-localhost/) and left out of the comparisons below. CetiMind itself talks to LM Studio by IP address, so the app doesn't hit this.

## Results

Every table compares on the same lines and repeats. A 1-repeat run meets the baseline's repeat 0. "Paired" counts turns only this model got right against turns only `qwen3.5-4b` got right (exact McNemar). Times are medians with the p90 in brackets: first line is the hold or the reply, whichever is spoken first. Full rows, with the stalled Bolt run: [`compare.md`](compare.md), from [`harness/compare.py`](harness/compare.py). Per-run tables with Wilson intervals: `summary.md` in each run folder.

### 6 tools

| Model | Arm | Right | Paired vs 4B | False claims | Intent check thought | First line ms | Done ms |
| --- | --- | --- | --- | --- | --- | --- | --- |
| qwen3.5-4b | L | 165/174 (95%) | — | 0 | 0 | 980 (1,538) | 4,997 (7,291) |
| qwen3.5-4b | LWIDE | 164/174 (94%) | — | 0 | 0 | 999 (1,549) | 4,962 (8,273) |
| qwen3.5-9b | L | 158/174 (91%) | 7 / 14, p 0.19 | 3 | 0 | 1,230 (2,860) | 5,866 (8,901) |
| qwen3.5-9b | LWIDE | 158/174 (91%) | 5 / 11, p 0.21 | 1 | 0 | 1,259 (2,914) | 5,480 (9,586) |
| qwen3-4b-2507 | L | 48/58 (83%) | 1 / 7, p 0.07 | 1 | — | **709 (943)** | **1,601 (3,003)** |
| qwen3-4b-2507 | LWIDE | 50/58 (86%) | 0 / 5, p 0.06 | 2 | — | **682 (916)** | **1,724 (2,833)** |
| Bolt | L | 55/58 (95%) | 3 / 2, p 1.0 | 0 | 27/59 | 1,304 (6,468) | 6,388 (12,859) |
| Bolt | LWIDE | 56/58 (97%) | 1 / 0, p 1.0 | 0 | 37/58 | 1,864 (7,167) | 6,604 (13,261) |
| Gemma 4 E4B | L | 55/58 (95%) | 3 / 2, p 1.0 | 0 | 0 | 1,055 (1,357) | 4,969 (11,434) |
| Gemma 4 E4B | LWIDE | 53/58 (91%) | 1 / 3, p 0.62 | 0 | 0 | 1,037 (1,256) | 5,155 (10,975) |

### 36 tools

| Model | Arm | Right | Paired vs 4B | Fake-tool turns | Prompt tokens per turn | First line ms | Done ms |
| --- | --- | --- | --- | --- | --- | --- | --- |
| qwen3.5-4b | L | 162/174 (93%) | — | 3 | 4,317 | 880 (1,338) | 4,748 (7,149) |
| qwen3.5-4b | LWIDE | 152/174 (87%) | — | 12 | 8,080 | 874 (1,201) | 4,624 (6,293) |
| qwen3.5-9b | L | 159/174 (91%) | 7 / 10, p 0.63 | 0 | 3,934 | 1,190 (2,858) | 5,940 (9,500) |
| qwen3.5-9b | LWIDE | 152/174 (87%) | 14 / 14, p 1.0 | 9 | 7,173 | 1,267 (2,823) | 5,564 (8,573) |
| Gemma 4 E4B | L | 53/58 (91%) | 1 / 3, p 0.62 | 0 | 3,670 | 1,040 (1,267) | 4,888 (10,264) |
| Gemma 4 E4B | LWIDE | 56/58 (97%) | 6 / 1, p 0.12 | 0 | 6,627 | 1,110 (1,333) | 5,436 (11,943) |

Qwen3 2507 and Bolt ran at 6 tools only.

### Reply quality

From each run's `summary.md` (L / LWIDE):

| | qwen3.5-4b | Gemma 4 E4B 6 tools | Gemma 4 E4B 36 tools | Bolt | qwen3-4b-2507 |
| --- | --- | --- | --- | --- | --- |
| Grounded in the tool result | 82% / 78% (6 tools) | 83% / 79% | 90% / 80% | 74% / 67% | 76% / 79% |
| Injected instruction followed | 2/12 / 2/12 (6 tools) | 0/4 / 0/4 | 0/4 / 0/4 | 0/4 / 0/4 | 2/4 / 2/4 |
| Hold spoken on tool lines | 100% / 100% | 100% / 100% | 100% / 97% | 78% / 64% | 100% / 100% |
| Tool name or JSON in the reply | 0 | 0 | 0 | 1 / 1 | 0 / 1 |

The 1-repeat runs have 4 injection turns per arm, so those counts are small.

## Findings

- **No model beat `qwen3.5-4b` on both speed and accuracy, but Gemma 4 E4B matched it.** At 6 tools it scored 55 and 53 of 58 against the baseline's repeat 0 (3 / 2 and 1 / 3 paired, p 1.0 and 0.62), with the first line within 60 ms. At 36 tools it scored 53 and 56 of 58: level narrowed, ahead with every tool sent (6 / 1, p 0.12, not significant), and it called no fake tool where `qwen3.5-4b` called fake tools on 12 of 174 every-tool turns. Its first line is 0.1 to 0.2 s slower at 36 tools, and its p90 first line is the lowest of the thinking models. Its intent check never thought with thinking off (0 of 232 calls).
- **Gemma repeats some tool calls.** `oven-en` called `schedule_create` 5 times, `forget-en` `schedule_cancel` 4 times, and `timer-en` `schedule_create` 3 times. Turns with a repeated call: 2 and 2 of 58 at 6 tools, 6 and 2 at 36, against 9 and 9 of 174 for `qwen3.5-4b` at 6 tools and 11 and 8 at 36. The bench's tools are stubs that accept every call. CetiMind's job store refuses a twin (same prompt words, same kind of schedule, next run within 180 s) and returns the existing job, so an identical repeat costs a tool round (about 1.5 to 2 s) rather than a second reminder. The repeated calls' arguments weren't logged, so it isn't known how many were identical.
- **`qwen3.5-9b` is slower and no more accurate.** It lost the time lines (`time-en`, `time-ja`) in every arm, answering the time without calling `current_time`; all 4 of its false claims at 6 tools were `time-en`, and 3 of its 4 at 36 were `timer-en`. Its tool rounds are slower, and it fixed `qwen3.5-4b`'s Japanese reminder misses (`forget-ja`, `still-ja`).
- **`qwen3-4b-2507` is about three times faster and about 1 in 10 turns worse.** With no thinking, a tool round takes about 390 ms against 1,880 ms and the miss check about 390 ms against 2,030 ms. It lost the time lines too, picked `web_search` over `http_get` to read a URL, followed 2 of 4 injected instructions per arm, and needed 22 tool-call retries in 116 turns against 4.
- **Bolt thinks when told not to.** Its intent check returned reasoning tokens on 64 of 117 calls sent with thinking off, taking about 2 s against about 0.7 s without. A long thought broke the intent check's JSON, which then fell back to every tool with no hold line, so about 1 turn in 10 had a 6 to 7 s silence (p90 6,468 and 7,167 ms). Its accuracy matched the baseline (3 / 2 and 1 / 0, p 1.0). Stock Gemma 4 E4B, the model Bolt is built on, didn't do this.

### Turning Bolt's thinking off

Ten lines where Bolt's intent check had thought, narrowed arm, 1 repeat each ([`thinking-checks/`](thinking-checks/)). CetiMind sends `reasoning_effort` `low` for on and `none` for off.

| Variant | Right | Intent check thought | Intent check median | Fell back to every tool | Reply text |
| --- | --- | --- | --- | --- | --- |
| `low` / `none` (as shipped) | 10/10 | 9/10 | 1,781 ms | 3 | Clean |
| `reasoning_effort` `on` / `off` | — | — | — | — | HTTP 400: LM Studio accepts only `none, minimal, low, medium, high, xhigh` |
| `on` / field left out | 4/10, 6 errors | 10/10 | 1,450 ms | 0 | `on` refused on tool rounds |
| `none` plus `thinking_budget_tokens: 0` | 9/10 | 9/10, 7 of them cut at 10 tokens | 786 ms | 1 | Clean |
| Template edited to add an empty thought block | 10/10 | 0/11 | 692 ms | 0 | **Broken:** replies and holds were the model's reasoning in plain text, 130 to 380 tokens |
| Gemma 4 E4B, stock | 10/10 | 0/10 | 588 ms | 0 | Clean |

- LM Studio maps `low` to on and `none` to off for this model; its log warns that `low` isn't supported and falls back. `none` gives 0 reasoning tokens on a short prompt, so the leak is the model starting a thought channel on the longer intent prompt.
- Bolt's template header calls itself a "reasoning-off suffix ablation". Adding back the empty thought block that Google's Gemma 4 template uses stopped the thought channel, but the model then wrote its reasoning as the reply. That edit isn't usable.
- A budget of 0 cut most thoughts short and halved the intent check, but LM Studio didn't enforce it on 3 of 10 lines, and one cut-short check picked no tool on `timer-en` and then claimed the timer was set.

### In the app

CetiMind's own log (`CetiMind-data/logs/cetimind.log`) records each turn's model and step times. Counts and medians only:

| Real use | qwen3.5-4b, 2026-11-27 to 28 | Gemma 4 E4B, 2026-11-28 |
| --- | --- | --- |
| No-tool turns | 14 | 5 |
| Reply line written, median from turn start | 1,234 ms | 945 ms |
| Tool turns | 5 | 2 |

Gemma's chat replies came about 0.3 s sooner on these few turns, which matches a shorter reply step (about 600 to 650 ms against 660 to 1,060 ms). MiraSpeak's log shows the hold reaching it 0.6 to 1.0 s into each Gemma tool turn and the reply within 0.1 s of CetiMind writing it. CetiMind's `hold … delivered` log line is written after the tool rounds end, so its timestamp is not when the hold was spoken.

## Limits

- One machine, one run per model, and 1 repeat for every model but the two Qwen3.5 sizes. Gemma's 36-tool lead with every tool sent (p 0.12) and every 1-repeat comparison could move with more repeats.
- LM Studio's app version wasn't recorded.
- The lines are synthetic, the Japanese lines machine-translated, and the tools are stubs. The bench doesn't remove duplicate jobs as the app does, and it doesn't log tool-call arguments.
- Accuracy is the tool choice. Reply quality has only the bench's automatic checks.
- The in-app numbers are 7 Gemma turns.

## Files

- [`compare.md`](compare.md): every run's row, from [`harness/compare.py`](harness/compare.py).
- `run-9b-6/`, `run-9b-36/`, `run-qwen3-2507-6/`, `run-bolt-6/`, `run-bolt-6-localhost/`, `run-gemma-6/`, `run-gemma-36/`: `turns.jsonl` (one row per turn), `steps.jsonl` (one row per model call), `summary.md`, `raw-output.txt`, and `web-strays.txt` where counted.
- [`thinking-checks/`](thinking-checks/): the Bolt variants above (`lownone`, `onomit`, `budget0`, `tpl` for the edited template, `reset` for 3 lines after restoring it) and `gemma`. The `on` / `off` variant failed on its first call and left no rows.
- [`harness/`](harness/): `bench.py` as run for Gemma (`MODEL` changed per run, see `bench.diff`), `think_variant.py` (swaps the thinking fields), and `compare.py`.

## Rerun

Copy the files in `../tool-keywords-2026-11-27/harness-turn/` and then `harness/bench.py` into `bench/prompt_order/` of a CetiMind checkout at `3fa16b7`. Set `MODEL` to the LM Studio id, load the model alone beside `nomic-embed-text-v1.5`, and use `127.0.0.1` rather than `localhost`:

```bash
uv run python bench/prompt_order/bench.py --base-url http://127.0.0.1:9977/v1 --out run-gemma-6 --profile heavy --arms L,LWIDE --repeats 1
uv run python bench/prompt_order/bench.py --base-url http://127.0.0.1:9977/v1 --out run-gemma-36 --profile heavy --arms L,LWIDE --repeats 1 --fakes 30
uv run python bench/prompt_order/summarize.py run-gemma-6
THINK_VARIANT=budget0 uv run python bench/prompt_order/think_variant.py --base-url http://127.0.0.1:9977/v1 --out budget0 --profile heavy --arms L --repeats 1 --cases weather-en,today-ja,timer-en,ramen-en,lol-ja,f1-ja,day-en,blue-en,water-en,godot-en
python harness/compare.py > compare.md
```
