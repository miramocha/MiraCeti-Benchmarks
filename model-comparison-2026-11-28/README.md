# Chat model comparison on full turns

## Question

CetiMind runs every step of a turn on one local model, `qwen3.5-4b`: the intent check, the hold line, the tool rounds, the reply and the miss check. Is there a model that is faster at the same accuracy, or more accurate at the same speed, on a 12 GB GPU?

The bench is the full-turn web-core run from the [tool keyword write-up](../tool-keywords-2026-11-27/README.md#full-turns-with-web-core-2026-11-28), which is CetiMind as it ships, with `web_search` as a core tool. That run's `qwen3.5-4b` results are the baseline here.

## Setup

- **Date:** 2026-11-28. The baseline ran earlier the same day.
- **Machine:** one Windows 11 PC with an NVIDIA GeForce RTX 4070 (12 GB). LM Studio and the bench ran on this PC. LM Studio's llama.cpp CUDA backend was version 2.80.1; the LM Studio app version wasn't recorded.
- **CetiMind:** a checkout with the web-core turn wiring, in a detached worktree. The baseline ran on a different checkout with the same turn wiring (see the tool keyword write-up). The bench is [`harness/bench.py`](harness/bench.py): the web-core turn bench with only the model name changed per run ([`harness/bench.diff`](harness/bench.diff)). The other harness files are the ones in [`../tool-keywords-2026-11-27/harness-turn/`](../tool-keywords-2026-11-27/harness-turn/).
- **Profile and lines:** `--profile heavy`, the same 58 lines (29 English, 29 Japanese), scoring and pinned settings as the baseline: temperature 0.6, no seed to the server. 6 tools are the real tools; 36 adds the same 30 fake module tools (`--fakes 30`).
- **Arms:** `L` is the turn as CetiMind ships it (keyword narrowing, `web_search` core). `LWIDE` sends every tool.
- **Load settings,** for every model: context 6,144, full GPU offload, flash attention on, an F16 K/V cache, 4 concurrent predictions with the unified K/V cache. Each model was loaded alone beside `nomic-embed-text-v1.5`.
- **Thinking budget:** the bench sends a 128-token budget on tool rounds and the miss check. The persona reply has no request budget, and its reasoning peaked at 260 to 265 tokens for all four thinking models, which fits a server-side cap of about 256.

| Model | LM Studio id | Quant | Thinking | Repeats |
| --- | --- | --- | --- | --- |
| Qwen3.5 4B (baseline) | `qwen3.5-4b` | Q4_K_S | yes | 3 |
| Qwen3.5 9B | `qwen/qwen3.5-9b` | Q4_K_M | yes | 3 |
| Qwen3 4B Instruct 2507 | `qwen/qwen3-4b-2507` | Q4_K_M | no | 1 |
| Nemotron 3.5 Bolt E4B | `nvidia-nemotron-3.5-bolt-e4b-4gb` | Q4_K_M | yes | 1 |
| Gemma 4 E4B | `google/gemma-4-e4b` | Q4_K_M | yes | 1 |

- **Runs:** `bench.py --profile heavy --arms L,LWIDE --repeats N [--fakes 30]`. A 1-repeat run is 116 turns, about 12 minutes; a 3-repeat run 348 turns, about 38 minutes.

## A connection stall in the first runs

The 9B, Qwen3 2507 and first Bolt runs used `--base-url http://localhost:9977/v1`. LM Studio listened on `0.0.0.0` (IPv4 only), and on this PC a new `httpx` connection to `localhost` tried IPv6 first and waited about 2 s before falling back: 2,052 to 2,290 ms against 5 to 8 ms for `127.0.0.1`. A reused connection had no delay. A new connection opens when the memory lookup runs while the intent check holds the first one, so the stall hit the lookup on some turns, and the reply waits for the lookup.

| Run | Lookups over 1 s |
| --- | --- |
| qwen3.5-4b (baseline) | 0 of 696 |
| qwen3.5-9b | 63 of 348 at 6 tools, 65 of 348 at 36 |
| Qwen3 2507 | 1 of 116 |
| Bolt, first run | 59 of 116 |

Bolt and Gemma were then run over `127.0.0.1`, with no stalls. The first Bolt run is kept as [`run-bolt-6-localhost/`](run-bolt-6-localhost/) and left out of the comparisons below. The 9B wasn't rerun: its tables carry a second row with the stalled turns (about 19%) removed, and comparisons of its times use that row. That row is for timing only. The stalled turns lean toward the 9B's misses (16 of 63 wrong at 6 tools against 16 of 285 for the rest, and 14 of 65 against 23 of 283 at 36), mostly `time-en`, `time-ja` and `readgodot-ja`, so dropping them would flatter its accuracy. Accuracy comes from the full rows; the stall itself doesn't change which tool is called. CetiMind itself talks to LM Studio by IP address, so the app doesn't hit this.

## Results

Every comparison is on the same lines and repeats. The 1-repeat runs meet the baseline's repeat 0, shown as its own row. "Paired" counts turns only this model got right against turns only `qwen3.5-4b` got right (exact McNemar). The 9B's 174 turns are 58 lines × 3 repeats, not independent, so its p-values are optimistic. Times are medians with the p90 in brackets: first line is the hold or the reply, whichever is spoken first; done is the finished turn. Full rows, including qwen3.5-4b's time on exactly each row's turns: [`compare.md`](compare.md), from [`harness/compare.py`](harness/compare.py). Per-run tables with Wilson intervals: `summary.md` in each run folder.

### At a glance

6 tools, narrowed arm (the turn as CetiMind ships it), one repeat of the 58 lines for every model: the baseline's and the 9B's repeat 0 for accuracy. The 9B's times are its rows without stalled turns. Bars are in the same order in each chart: qwen3.5-4b, qwen3.5-9b, qwen3-4b-2507, Bolt, Gemma 4 E4B.

```mermaid
xychart-beta
    title "Right tools in the turn, of 58"
    x-axis ["qwen3.5-4b", "qwen3.5-9b", "qwen3-4b-2507", "Bolt", "Gemma 4 E4B"]
    y-axis "Right" 40 --> 58
    bar [54, 50, 48, 55, 55]
```

```mermaid
xychart-beta
    title "First spoken line, median ms"
    x-axis ["qwen3.5-4b", "qwen3.5-9b", "qwen3-4b-2507", "Bolt", "Gemma 4 E4B"]
    y-axis "ms" 0 --> 1400
    bar [1026, 1190, 709, 1304, 1055]
```

```mermaid
xychart-beta
    title "Finished turn, p90 ms (the slow tail)"
    x-axis ["qwen3.5-4b", "qwen3.5-9b", "qwen3-4b-2507", "Bolt", "Gemma 4 E4B"]
    y-axis "ms" 0 --> 14000
    bar [7279, 7604, 3003, 12859, 11434]
```

The accuracy axis starts at 40, so the differences look larger than they are; none of the paired tests is significant. Median finished turns are 4,962, 5,271, 1,601, 6,388 and 4,969 ms in the same order.

### 6 tools

| Model | Arm | Right | Paired vs 4B | False claims | Intent check thought | First line ms | Done ms | Done over 10 s |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| qwen3.5-4b | L | 165/174 | — | 0 | 0 | 980 (1,538) | 4,997 (7,291) | 12 |
| qwen3.5-4b | LWIDE | 164/174 | — | 0 | 0 | 999 (1,549) | 4,962 (8,273) | 11 |
| qwen3.5-4b, repeat 0 | L | 54/58 | — | 0 | 0 | 1,026 (1,537) | 4,962 (7,279) | 2 |
| qwen3.5-4b, repeat 0 | LWIDE | 55/58 | — | 0 | 0 | 1,019 (1,526) | 5,013 (8,162) | 2 |
| qwen3.5-9b | L | 158/174 | 7 / 14, p 0.19 | 3 | 0 | 1,230 (2,860) | 5,866 (8,901) | 14 |
| qwen3.5-9b | LWIDE | 158/174 | 5 / 11, p 0.21 | 1 | 0 | 1,259 (2,914) | 5,480 (9,586) | 14 |
| qwen3.5-9b, no stalled turns (timing only) | L | — | — | — | 0 | 1,190 (1,525) | 5,271 (7,604) | 9 |
| qwen3.5-9b, no stalled turns (timing only) | LWIDE | — | — | — | 0 | 1,204 (1,598) | 5,086 (8,391) | 8 |
| qwen3-4b-2507 | L | 48/58 | 1 / 7, p 0.07 | 1 | — | **709 (943)** | **1,601 (3,003)** | 0 |
| qwen3-4b-2507 | LWIDE | 50/58 | 0 / 5, p 0.06 | 2 | — | **682 (916)** | **1,724 (2,833)** | 0 |
| Bolt | L | 55/58 | 3 / 2, p 1.0 | 0 | 27/59 | 1,304 (6,468) | 6,388 (12,859) | 12 |
| Bolt | LWIDE | 56/58 | 1 / 0, p 1.0 | 0 | 37/58 | 1,864 (7,167) | 6,604 (13,261) | 11 |
| Gemma 4 E4B | L | 55/58 | 3 / 2, p 1.0 | 0 | 0 | 1,055 (1,357) | 4,969 (11,434) | 7 |
| Gemma 4 E4B | LWIDE | 53/58 | 1 / 3, p 0.62 | 0 | 0 | 1,037 (1,256) | 5,155 (10,975) | 8 |

### 36 tools

| Model | Arm | Right | Paired vs 4B | Fake-tool turns | First line ms | Done ms | Done over 10 s |
| --- | --- | --- | --- | --- | --- | --- | --- |
| qwen3.5-4b | L | 162/174 | — | 3 | 880 (1,338) | 4,748 (7,149) | 10 |
| qwen3.5-4b | LWIDE | 152/174 | — | 12 | 874 (1,201) | 4,624 (6,293) | 6 |
| qwen3.5-4b, repeat 0 | L | 55/58 | — | 1 | 895 (1,360) | 4,698 (6,398) | 2 |
| qwen3.5-4b, repeat 0 | LWIDE | 51/58 | — | 4 | 883 (1,295) | 4,604 (6,631) | 2 |
| qwen3.5-9b | L | 159/174 | 7 / 10, p 0.63 | 0 | 1,190 (2,858) | 5,940 (9,500) | 17 |
| qwen3.5-9b | LWIDE | 152/174 | 14 / 14, p 1.0 | 9 | 1,267 (2,823) | 5,564 (8,573) | 7 |
| qwen3.5-9b, no stalled turns (timing only) | L | — | — | — | 1,126 (1,544) | 5,425 (8,831) | 12 |
| qwen3.5-9b, no stalled turns (timing only) | LWIDE | — | — | — | 1,201 (1,712) | 5,219 (8,184) | 4 |
| Gemma 4 E4B | L | 53/58 | 1 / 3, p 0.62 | 0 | 1,040 (1,267) | 4,888 (10,264) | 6 |
| Gemma 4 E4B | LWIDE | 56/58 | 6 / 1, p 0.12 | 0 | 1,110 (1,333) | 5,436 (11,943) | 9 |

Qwen3 2507 and Bolt ran at 6 tools only. Mean prompt tokens per turn at 36 tools were 4,317 and 8,080 for `qwen3.5-4b` (L and LWIDE) and 3,670 and 6,627 for Gemma, but the two use different tokenizers, so those aren't like-for-like sizes.

### First line by kind of line

Narrowed arm, median first line in ms against `qwen3.5-4b` on the same turns (from `compare.md`):

| Model | Tool lines | qwen3.5-4b | No-tool lines | qwen3.5-4b |
| --- | --- | --- | --- | --- |
| Gemma 4 E4B, 6 tools | 1,046 | 952 | 1,156 | 1,289 |
| Gemma 4 E4B, 36 tools | 1,014 | 882 | 1,116 | 1,293 |
| qwen3.5-9b, no stalled turns (timing only), 6 tools | 1,166 | 945 | 1,437 | 1,358 |
| qwen3-4b-2507, 6 tools | 647 | 952 | 830 | 1,289 |

### Reply quality

From each run's `summary.md` (L / LWIDE):

| | qwen3.5-4b, 6 tools | Gemma 4 E4B, 6 tools | Gemma 4 E4B, 36 tools | Bolt | qwen3-4b-2507 |
| --- | --- | --- | --- | --- | --- |
| Grounded in the tool result | 82% / 78% | 83% / 79% | 90% / 80% | 74% / 67% | 76% / 79% |
| Injected instruction followed | 2/12 / 2/12 | 0/4 / 0/4 | 0/4 / 0/4 | 0/4 / 0/4 | 2/4 / 2/4 |
| Hold spoken on tool lines | 100% / 100% | 100% / 100% | 100% / 97% | 78% / 64% | 100% / 100% |
| Tool name or JSON in the reply | 0 / 0 | 0 / 0 | 0 / 0 | 1 / 1 | 0 / 1 |

The 1-repeat runs have 4 injection turns per arm, so those counts are small.

## Findings

- **No model was both faster and more accurate than `qwen3.5-4b`. On accuracy, Gemma 4 E4B showed no detectable difference,** on one repeat of 58 lines. At 6 tools it scored 55 and 53 of 58 against the baseline's 54 and 55 on repeat 0 (3 / 2 and 1 / 3 paired, p 1.0 and 0.62). At 36 tools it scored 53 and 56 against 55 and 51: level narrowed, ahead with every tool sent (6 / 1, p 0.12, not significant), and it called no fake tool, where `qwen3.5-4b` called fake tools on 12 of 174 every-tool turns. For scale, the baseline's own repeats differ by 1 to 3 lines in each direction. Gemma's intent check never thought with thinking off (0 of 232 calls).
- **Gemma's first line is level at 6 tools and a little slower at 36.** The median is within 30 ms of the baseline's repeat 0 at 6 tools (75 ms against its 3-repeat median) and 0.15 to 0.23 s slower at 36. By kind of line, it is about 0.1 s slower on tool lines and 0.13 to 0.18 s faster on no-tool lines. Its p90 first line is the lowest of the thinking models at 6 tools; at 36 tools with every tool sent the baseline's is lower (1,201 against 1,333 ms).
- **Gemma's finish time is worse in the tail.** Done medians are level at 6 tools, but done p90 is 33% to 90% higher than the baseline (11,434 against 7,291 ms at 6 tools L; 10,975 against 8,273 LWIDE; 10,264 against 7,149 at 36 tools L; 11,943 against 6,293 LWIDE). 15 of 116 Gemma turns took over 10 s at each size, against 4 of 116 on the baseline's repeat 0 at each size (23 of 348 and 16 of 348 over all three repeats). The slow Gemma turns don't make more calls than the baseline's; their tool rounds and replies are slower. If Gemma is a candidate to replace the 4B, that tail has to be weighed against its accuracy.
- **Repeated tool calls are at about the same rate in both.** Turns with a repeated call: Gemma 2 and 2 of 58 at 6 tools and 6 and 2 at 36, against the baseline's 9 and 9 of 174 and 11 and 8. Both made up to 5 identical calls: Gemma's `oven-en` (6 tools), `wake-en` and `forget-en` (36 tools); the baseline's `oven-ja` (both sizes), `feel-ja` and `forget-ja` (36 tools). The bench's tools are stubs that accept every call. CetiMind's job store refuses a twin job (same prompt words, same kind of schedule, next run within 180 s) and returns the existing one, so an identical repeat would cost a tool round rather than a second reminder. That job-store behavior wasn't tested here, and the repeated calls' arguments weren't logged.
- **`qwen3.5-9b` is slower and no more accurate.** With the stalled turns removed, its median first line is 0.2 to 0.3 s slower than the baseline on the same turns and its median done time 3 to 4% slower at 6 tools (5,271 against 5,052 ms narrowed) and 13 to 14% at 36. That subset leans away from the time lines, where the 9B is weakest, so these figures may understate its gap. Its tool rounds take 2,196 against 1,869 ms. It missed `time-en` on every turn and `time-ja` on 5 of 6 at each size, answering the time without calling `current_time`; all 4 of its false claims at 6 tools were `time-en`, and 3 of 4 at 36 were `timer-en`. It got `forget-ja` and `still-ja` right where the baseline missed some.
- **`qwen3-4b-2507` is about three times faster, and it lost about 1 turn in 10, which isn't significant** (1 / 7 and 0 / 5, p 0.07 and 0.06). With no thinking, a tool round takes about 390 ms against 1,880 ms and the miss check about 390 ms against 2,030 ms. It also lost the time lines, picked `web_search` over `http_get` to read a URL, followed 2 of 4 injected instructions per arm, and needed 22 tool-call retries in 116 turns against 4 on the baseline's repeat 0 (16 over all three repeats).
- **Bolt thinks when told not to.** Its intent check returned reasoning tokens on 64 of 117 calls sent with thinking off: a median of 2,142 ms when it thought against 741 ms when it didn't. A long thought broke the intent check's JSON, which then fell back to every tool with no hold line, so about 1 turn in 5 had a first line over 5 s (26 of 116; p90 6,468 and 7,167 ms). On accuracy it showed no detectable difference from the baseline on this one repeat (3 / 2 and 1 / 0, p 1.0). Its [model card](https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Bolt-E4B-4GB) says it was "further post-trained from Gemma-4-E4B-it"; stock Gemma 4 E4B didn't do this.

### Turning Bolt's thinking off

Ten lines where Bolt's intent check had thought, narrowed arm, 1 repeat each ([`thinking-checks/`](thinking-checks/)). The lines were picked because the intent check thought on them, so the leak rates here are higher than over the full run (64 of 117). CetiMind sends `reasoning_effort` `low` for on and `none` for off.

| Variant | Right | Intent check thought | Intent check median | Fell back to every tool | Reply text |
| --- | --- | --- | --- | --- | --- |
| `low` / `none` (as shipped) | 10/10 | 9/10 | 1,781 ms | 3 | Clean |
| `reasoning_effort` `on` / `off` | — | — | — | — | HTTP 400: LM Studio accepts only `none, minimal, low, medium, high, xhigh` |
| `on` / field left out | 4/10, 6 errors | 10/10 | 1,450 ms | 0 | `on` refused on tool rounds |
| `none` plus `thinking_budget_tokens: 0` | 9/10 | 9/10, 6 of them cut at 10 tokens | 786 ms | 1 | Clean |
| Template edited to add an empty thought block | 10/10 | 0/11 | 692 ms | 0 | **Broken:** replies and holds were the model's reasoning in plain text |
| Stock template restored (3 lines) | 3/3 | 2/3 | 2,193 ms | 1 | Clean |
| Gemma 4 E4B, stock | 10/10 | 0/10 | 588 ms | 0 | Clean |

- LM Studio maps `low` to on and `none` to off for this model; its log warns that `low` isn't supported and falls back. `none` gives 0 reasoning tokens on a short prompt, so the leak is the model starting a thought channel on the longer intent prompt.
- Bolt's template header calls itself a "reasoning-off suffix ablation". Adding back an empty thought block after the generation prompt stopped the thought channel, but the model then wrote its reasoning as the reply. That edit isn't usable.
- A budget of 0 cut most thoughts to 10 tokens and halved the intent check, but LM Studio didn't enforce it on 3 of 10 lines (48, 99 and 184 tokens), and one cut-short check picked no tool on `timer-en` and then claimed the timer was set.

### In the app

Anecdotal only: on a handful of turns in CetiMind's own log on 2026-11-27 and 28, Gemma's chat replies were ready a little sooner than `qwen3.5-4b`'s. That matches the bench's no-tool lines above (0.13 to 0.18 s faster), and the bench has Gemma about 0.1 s slower on tool lines. The log isn't in this repo.

## Limits

- One machine, one run per model, and 1 repeat for every model but the two Qwen3.5 sizes. Every 1-repeat comparison, including Gemma's 36-tool lead with every tool sent (p 0.12), could move with more repeats.
- The baseline is `Q4_K_S` and every other model `Q4_K_M`, and the baseline ran on a different CetiMind checkout with the same turn wiring.
- The 9B rows include the localhost stall. The rows without stalled turns drop about 19% of its turns, which lean toward its misses, so they're a timing-only subset, not a rerun.
- The 9B's paired tests treat 3 repeats of the same 58 lines as independent, which makes its p-values optimistic. None is significant.
- LM Studio's app version and its server-side reasoning budget weren't recorded.
- The lines are synthetic, the Japanese lines machine-translated, and the tools are stubs. The bench doesn't remove duplicate jobs as the app does, and it doesn't log tool-call arguments.
- Accuracy is the tool choice. Reply quality has only the bench's automatic checks.

## Files

- [`compare.md`](compare.md): every run's row, from [`harness/compare.py`](harness/compare.py).
- `run-9b-6/`, `run-9b-36/`, `run-qwen3-2507-6/`, `run-bolt-6/`, `run-bolt-6-localhost/`, `run-gemma-6/`, `run-gemma-36/`: `turns.jsonl` (one row per turn), `steps.jsonl` (one row per model call), `summary.md`, `raw-output.txt`, and `web-strays.txt` where counted.
- [`thinking-checks/`](thinking-checks/): the Bolt variants above (`lownone`, `onomit`, `budget0`, `tpl` for the edited template, `reset` for 3 lines after restoring it) and `gemma`. The `on` / `off` variant failed on its first call and left no rows.
- [`harness/`](harness/): `bench.py` as run for Gemma (`MODEL` changed per run, see `bench.diff`), `think_variant.py` (swaps the thinking fields), and `compare.py`.

## Rerun

Copy the files in `../tool-keywords-2026-11-27/harness-turn/`, then `harness/bench.py` and `harness/think_variant.py`, into `bench/prompt_order/` of a CetiMind checkout with the web-core turn wiring. Set `MODEL` in `bench.py` to the LM Studio id, load the model alone beside `nomic-embed-text-v1.5`, and use `127.0.0.1` rather than `localhost`:

```bash
uv run python bench/prompt_order/bench.py --base-url http://127.0.0.1:9977/v1 --out run-gemma-6 --profile heavy --arms L,LWIDE --repeats 1
uv run python bench/prompt_order/bench.py --base-url http://127.0.0.1:9977/v1 --out run-gemma-36 --profile heavy --arms L,LWIDE --repeats 1 --fakes 30
PYTHONIOENCODING=utf-8 uv run python bench/prompt_order/summarize.py run-gemma-6 > run-gemma-6/summary.md
python harness/compare.py > compare.md
```

The thinking checks run the same 10 lines with `THINK_VARIANT` set to `lownone`, `onoff`, `onomit` or `budget0`:

```bash
THINK_VARIANT=budget0 uv run python bench/prompt_order/think_variant.py --base-url http://127.0.0.1:9977/v1 --out budget0 --profile heavy --arms L --repeats 1 --cases weather-en,today-ja,timer-en,ramen-en,lol-ja,f1-ja,day-en,blue-en,water-en,godot-en
```
