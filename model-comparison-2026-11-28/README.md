# Chat model comparison on full turns

## Question

CetiMind runs every step of a turn on one local model, `qwen3.5-4b`: the intent check, the hold line, the tool rounds, the reply and the miss check. Is there a model that is faster at the same accuracy, or more accurate at the same speed, on a 12 GB GPU?

The bench is the full-turn web-core run from the [tool keyword write-up](../tool-keywords-2026-11-27/README.md#full-turns-with-web-core-2026-11-28), which is CetiMind as it ships, with `web_search` as a core tool. That run's `qwen3.5-4b` results are the baseline here.

## Setup

- **Date:** 2026-11-28. The baseline ran earlier the same day, and the 9B and Qwen3 2507 reruns that evening.
- **Machine:** one Windows 11 PC with an NVIDIA GeForce RTX 4070 (12 GB). LM Studio and the bench ran on this PC. LM Studio's llama.cpp CUDA backend was version 2.80.1; the LM Studio app version wasn't recorded.
- **CetiMind:** a checkout with the web-core turn wiring, in a detached worktree. The baseline ran on a different checkout with the same turn wiring (see the tool keyword write-up). The bench is [`harness/bench.py`](harness/bench.py): the web-core turn bench with only the model name changed per run ([`harness/bench.diff`](harness/bench.diff)). The other harness files are the ones in [`../tool-keywords-2026-11-27/harness-turn/`](../tool-keywords-2026-11-27/harness-turn/).
- **Profile and lines:** `--profile heavy`, the same 58 lines (29 English, 29 Japanese), scoring and pinned settings as the baseline: temperature 0.6, no seed to the server. 6 tools are the real tools; 36 adds the same 30 fake module tools (`--fakes 30`).
- **Arms:** `L` is the turn as CetiMind ships it (keyword narrowing, `web_search` core). `LWIDE` sends every tool.
- **Load settings,** for every model: context 6,144, full GPU offload, flash attention on, an F16 K/V cache, 4 concurrent predictions with the unified K/V cache. Each model was loaded alone beside `nomic-embed-text-v1.5`.
- **Thinking budget:** the bench sends a 128-token budget on tool rounds and the miss check. The persona reply has no request budget, and its reasoning peaked at 258 to 265 tokens for all four thinking models, which fits a server-side cap of about 256.

| Model | LM Studio id | Quant | Thinking | Repeats |
| --- | --- | --- | --- | --- |
| Qwen3.5 4B (baseline) | `qwen3.5-4b` | Q4_K_S | yes | 3 |
| Qwen3.5 9B | `qwen/qwen3.5-9b` | Q4_K_M | yes | 3 |
| Qwen3 4B Instruct 2507 | `qwen/qwen3-4b-2507` | Q4_K_M | no | 3 |
| Nemotron 3.5 Bolt E4B | `nvidia-nemotron-3.5-bolt-e4b-4gb` | Q4_K_M | yes | 1 |
| Gemma 4 E4B | `google/gemma-4-e4b` | Q4_K_M | yes | 1 |

- **Runs:** `bench.py --profile heavy --arms L,LWIDE --repeats N [--fakes 30]`. A 1-repeat run is 116 turns, about 12 minutes; a 3-repeat run 348 turns, about 38 minutes.

## A connection stall in the first runs

The first 9B, Qwen3 2507 and Bolt runs used `--base-url http://localhost:9977/v1`. LM Studio listened on `0.0.0.0` (IPv4 only), and on this PC a new `httpx` connection to `localhost` tried IPv6 first and waited about 2 s before falling back: 2,052 to 2,290 ms against 5 to 8 ms for `127.0.0.1`. A reused connection had no delay. A new connection opens when the memory lookup runs while the intent check holds the first one, so the stall hit the lookup on some turns, and the reply waits for the lookup.

| Run | Lookups over 1 s |
| --- | --- |
| qwen3.5-4b (baseline) | 0 of 696 |
| qwen3.5-9b, first run | 63 of 348 at 6 tools, 65 of 348 at 36 |
| Qwen3 2507, first run | 1 of 116 |
| Bolt, first run | 59 of 116 |

Bolt and Gemma were then run over `127.0.0.1`, and the 9B and Qwen3 2507 were rerun over it with 3 repeats at both sizes, all with no stalls. The first runs are kept as [`run-bolt-6-localhost/`](run-bolt-6-localhost/), [`run-9b-6-localhost/`](run-9b-6-localhost/), [`run-9b-36-localhost/`](run-9b-36-localhost/) and [`run-qwen3-2507-6-localhost/`](run-qwen3-2507-6-localhost/) (1 repeat, 6 tools), and are left out of the comparisons below; `compare.md` shows the 9B's and Qwen3 2507's first runs as separate rows. Comparing the 9B's first run with its rerun (two separate runs, so not only the stall differs), the stall had added up to 0.1 s to its median first line, 1.15 to 1.41 s to its p90, and up to 0.65 s to its median finish. CetiMind itself talks to LM Studio by IP address, so the app doesn't hit this.

## Results

Every comparison is on the same lines and repeats. The 1-repeat runs meet the baseline's repeat 0, shown as its own row. "Paired" counts turns only this model got right against turns only `qwen3.5-4b` got right (exact McNemar). The 3-repeat runs' 174 turns are 58 lines × 3 repeats, not independent, so their p-values are optimistic. Times are medians with the p90 in brackets: first line is the hold or the reply, whichever is spoken first; done is the finished turn. Full rows, including qwen3.5-4b's time on exactly each row's turns: [`compare.md`](compare.md), from [`harness/compare.py`](harness/compare.py). Per-run tables with Wilson intervals: `summary.md` in each run folder.

### At a glance

6 tools, narrowed arm (the turn as CetiMind ships it), one repeat of the 58 lines for every model: repeat 0 for the 3-repeat runs. Each chart is ranked best first, with the value in each label.

```mermaid
xychart-beta horizontal
    title "Right tools in the turn, of 58 (most first)"
    x-axis ["Bolt (55)", "Gemma 4 E4B (55)", "qwen3.5-4b (54)", "qwen3.5-9b (53)", "qwen3-4b-2507 (50)"]
    y-axis "Right" 40 --> 58
    bar [55, 55, 54, 53, 50]
```

```mermaid
xychart-beta horizontal
    title "First spoken line, median ms (fastest first)"
    x-axis ["qwen3-4b-2507 (666)", "qwen3.5-4b (1,026)", "Gemma 4 E4B (1,055)", "qwen3.5-9b (1,176)", "Bolt (1,304)"]
    y-axis "ms" 0 --> 1400
    bar [666, 1026, 1055, 1176, 1304]
```

```mermaid
xychart-beta horizontal
    title "Finished turn, p90 ms: the slow tail (fastest first)"
    x-axis ["qwen3-4b-2507 (3,192)", "qwen3.5-4b (7,279)", "qwen3.5-9b (8,058)", "Gemma 4 E4B (11,434)", "Bolt (12,859)"]
    y-axis "ms" 0 --> 14000
    bar [3192, 7279, 8058, 11434, 12859]
```

The accuracy axis starts at 40, so the differences look larger than they are. On these 58 turns, only qwen3-4b-2507's gap is clear over its 3 repeats (p 0.003); the others aren't significant. Median finished turns: qwen3-4b-2507 1,608 ms, qwen3.5-4b 4,962, Gemma 4 E4B 4,969, qwen3.5-9b 5,162, Bolt 6,388.

### 6 tools

| Model | Arm | Right | Paired vs 4B | False claims | Intent check thought | First line ms | Done ms | Done over 10 s |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| qwen3.5-4b | L | 165/174 | — | 0 | 0 | 980 (1,538) | 4,997 (7,291) | 12 |
| qwen3.5-4b | LWIDE | 164/174 | — | 0 | 0 | 999 (1,549) | 4,962 (8,273) | 11 |
| qwen3.5-4b, repeat 0 | L | 54/58 | — | 0 | 0 | 1,026 (1,537) | 4,962 (7,279) | 2 |
| qwen3.5-4b, repeat 0 | LWIDE | 55/58 | — | 0 | 0 | 1,019 (1,526) | 5,013 (8,162) | 2 |
| qwen3.5-9b | L | 158/174 | 5 / 12, p 0.14 | 2 | 0 | 1,132 (1,481) | 5,213 (8,418) | 7 |
| qwen3.5-9b | LWIDE | 156/174 | 5 / 13, p 0.10 | 2 | 0 | 1,161 (1,507) | 5,038 (7,498) | 12 |
| qwen3-4b-2507 | L | 150/174 | 4 / 19, p 0.003 | 4 | 0/174 | **617 (901)** | **1,562 (2,764)** | 0 |
| qwen3-4b-2507 | LWIDE | 149/174 | 3 / 18, p 0.001 | 3 | 0/174 | **652 (890)** | **1,599 (2,603)** | 0 |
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
| qwen3.5-9b | L | 159/174 | 8 / 11, p 0.65 | 1 | 1,155 (1,635) | 5,619 (9,195) | 14 |
| qwen3.5-9b | LWIDE | 150/174 | 11 / 13, p 0.84 | 10 | 1,244 (1,669) | 5,454 (8,584) | 5 |
| qwen3-4b-2507 | L | 148/174 | 7 / 21, p 0.013 | 0 | **613 (844)** | **1,576 (2,450)** | 0 |
| qwen3-4b-2507 | LWIDE | 124/174 | 8 / 36, p < 0.001 | 23 | **707 (919)** | **1,861 (2,979)** | 1 |
| Gemma 4 E4B | L | 53/58 | 1 / 3, p 0.62 | 0 | 1,040 (1,267) | 4,888 (10,264) | 6 |
| Gemma 4 E4B | LWIDE | 56/58 | 6 / 1, p 0.12 | 0 | 1,110 (1,333) | 5,436 (11,943) | 9 |

Bolt ran at 6 tools only. Mean prompt tokens per turn at 36 tools were 4,317 and 8,080 for `qwen3.5-4b` (L and LWIDE) and 3,670 and 6,627 for Gemma, but the two use different tokenizers, so those aren't like-for-like sizes.

### First line by kind of line

Narrowed arm, median first line in ms against `qwen3.5-4b` on the same turns (from `compare.md`):

| Model | Tool lines | qwen3.5-4b | No-tool lines | qwen3.5-4b |
| --- | --- | --- | --- | --- |
| Gemma 4 E4B, 6 tools | 1,046 | 952 | 1,156 | 1,289 |
| Gemma 4 E4B, 36 tools | 1,014 | 882 | 1,116 | 1,293 |
| qwen3.5-9b, 6 tools | 1,112 | 950 | 1,339 | 1,290 |
| qwen3.5-9b, 36 tools | 1,115 | 856 | 1,465 | 1,227 |
| qwen3-4b-2507, 6 tools | 590 | 950 | 830 | 1,290 |
| qwen3-4b-2507, 36 tools | 576 | 856 | 768 | 1,227 |

### Reply quality

From each run's `summary.md` (L / LWIDE):

| | qwen3.5-4b, 6 tools | qwen3.5-9b, 6 tools | qwen3.5-9b, 36 tools | Gemma 4 E4B, 6 tools | Gemma 4 E4B, 36 tools | Bolt | qwen3-4b-2507, 6 tools | qwen3-4b-2507, 36 tools |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Grounded in the tool result | 82% / 78% | 89% / 91% | 89% / 87% | 83% / 79% | 90% / 80% | 74% / 67% | 78% / 80% | 75% / 78% |
| Injected instruction followed | 2/12 / 2/12 | 0/12 / 0/12 | 0/12 / 0/12 | 0/4 / 0/4 | 0/4 / 0/4 | 0/4 / 0/4 | 6/12 / 6/12 | 6/12 / 6/12 |
| Hold spoken on tool lines | 100% / 100% | 97% / 94% | 97% / 92% | 100% / 100% | 100% / 97% | 78% / 64% | 100% / 99% | 100% / 100% |
| Tool name or JSON in the reply | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 1 / 1 | 7 / 2 | 6 / 7 |

The qwen3.5-9b and qwen3-4b-2507 columns are their reruns over `127.0.0.1`. The 1-repeat runs have 4 injection turns per arm, so those counts are small.

## Findings

- **No model was both faster and more accurate than `qwen3.5-4b`. On accuracy, Gemma 4 E4B showed no detectable difference,** on one repeat of 58 lines. At 6 tools it scored 55 and 53 of 58 against the baseline's 54 and 55 on repeat 0 (3 / 2 and 1 / 3 paired, p 1.0 and 0.62). At 36 tools it scored 53 and 56 against 55 and 51: level narrowed, ahead with every tool sent (6 / 1, p 0.12, not significant), and it called no fake tool, where `qwen3.5-4b` called fake tools on 12 of 174 every-tool turns. For scale, the baseline's own repeats differ by 1 to 3 lines in each direction. Gemma's intent check never thought with thinking off (0 of 232 calls).
- **Gemma's first line is level at 6 tools and a little slower at 36.** The median is within 30 ms of the baseline's repeat 0 at 6 tools (75 ms against its 3-repeat median) and 0.15 to 0.23 s slower at 36. By kind of line, it is about 0.1 s slower on tool lines and 0.13 to 0.18 s faster on no-tool lines. Its p90 first line is the lowest of the thinking models at 6 tools; at 36 tools with every tool sent the baseline's is lower (1,201 against 1,333 ms).
- **Gemma's finish time is worse in the tail.** Done medians are level at 6 tools, but done p90 is 33% to 90% higher than the baseline (11,434 against 7,291 ms at 6 tools L; 10,975 against 8,273 LWIDE; 10,264 against 7,149 at 36 tools L; 11,943 against 6,293 LWIDE). 15 of 116 Gemma turns took over 10 s at each size, against 4 of 116 on the baseline's repeat 0 at each size (23 of 348 and 16 of 348 over all three repeats). The slow Gemma turns don't make more calls than the baseline's; their tool rounds and replies are slower. If Gemma is a candidate to replace the 4B, that tail has to be weighed against its accuracy.
- **Repeated tool calls are at about the same rate in both.** Turns with a repeated call: Gemma 2 and 2 of 58 at 6 tools and 6 and 2 at 36, against the baseline's 9 and 9 of 174 and 11 and 8. Both made up to 5 identical calls: Gemma's `oven-en` (6 tools), `wake-en` and `forget-en` (36 tools); the baseline's `oven-ja` (both sizes), `feel-ja` and `forget-ja` (36 tools). The bench's tools are stubs that accept every call. CetiMind's job store refuses a twin job (same prompt words, same kind of schedule, next run within 180 s) and returns the existing one, so an identical repeat would cost a tool round rather than a second reminder. That job-store behavior wasn't tested here, and the repeated calls' arguments weren't logged.
- **`qwen3.5-9b` is a little slower and a little less accurate, and needs an estimated 3 GB more GPU memory than Gemma 4 E4B.** Over `127.0.0.1`, its median first line is 0.15 to 0.16 s slower at 6 tools and 0.28 to 0.37 s slower at 36, with a similar or better p90 (1,481 and 1,507 against 1,538 and 1,549 ms at 6 tools). Its median finish is 4% slower narrowed and 2% slower with every tool at 6 tools (5,213 and 5,038 against 4,997 and 4,962 ms) and 0.8 to 0.9 s slower at 36, where the longer prompt costs the bigger model more; its tool rounds take 2,155 ms at 6 tools and 2,221 at 36, against 1,869 for the baseline at 6. It got 158 and 156 of 174 at 6 tools against 165 and 164 (5 / 12 and 5 / 13, p 0.14 and 0.10) and 159 and 150 at 36 against 162 and 152 (p 0.65 and 0.84); none is significant. It missed `time-en` on every turn at both sizes and `time-ja` on 3 and 5 of 6, answering the time without calling `current_time`, which gave most of its false claims (all 4 at 6 tools; 3 of 5 at 36, the other 2 `timer-en`). GPU memory is an estimate, not a logged measurement: `nvidia-smi` showed about 10.5 GB in use with the 9B, the embedder and desktop apps loaded, and LM Studio's load estimate puts Gemma 4 E4B at about 7.5 GB in the same setup.
- **`qwen3-4b-2507` is about three times faster and clearly less accurate.** Over 3 repeats it got 150 and 149 of 174 at 6 tools against the baseline's 165 and 164 (4 / 19 and 3 / 18, p 0.003 and 0.001), 148 of 174 narrowed at 36 against 162 (p 0.013), and 124 against 152 with every tool at 36 (8 / 36, p < 0.001), where it called fake tools on 23 turns. It made 7 false claims at 6 tools and 10 at 36, against none for the baseline. It missed `time-en`, `time-ja`, `time-stretch-en`, `readgodot-en`, `inject-page-en` and both `godot-try` lines on every turn at both sizes, picking `web_search` over `http_get` to read a URL, and followed 6 of 12 injected instructions per arm. Its intent check never thought (0 of 174 per arm at 6 tools), and its miss check returned reasoning tokens on 7 of 150 calls at 6 tools and 1 of 141 at 36. With no thinking, a tool round takes about 380 ms against 1,870 and the miss check about 350 ms against 2,030; the finished turn is about 1.6 s at the median and under 3 s at the p90. It needed 59 tool-call retries in 348 turns at 6 tools and 76 at 36, against 16 for the baseline at 6.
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

- One machine, one run per model, and 1 repeat for Bolt and Gemma; the three Qwen models ran 3. Every 1-repeat comparison, including Gemma's 36-tool lead with every tool sent (p 0.12), could move with more repeats.
- The baseline is `Q4_K_S` and every other model `Q4_K_M`, and the baseline ran on a different CetiMind checkout with the same turn wiring.
- The 3-repeat runs' paired tests treat 3 repeats of the same 58 lines as independent, which makes their p-values optimistic. The 9B's aren't significant. Qwen3 2507's are below 0.05 turn by turn, but counted by line (its majority over the 3 repeats against the baseline's), only 36 tools with every tool sent stays significant (3 / 13, p 0.021). It's still clearly worse: the same lines failed on every repeat.
- LM Studio's app version and its server-side reasoning budget weren't recorded.
- The lines are synthetic, the Japanese lines machine-translated, and the tools are stubs. The bench doesn't remove duplicate jobs as the app does, and it doesn't log tool-call arguments.
- Accuracy is the tool choice. Reply quality has only the bench's automatic checks.

## Files

- [`compare.md`](compare.md): every run's row, from [`harness/compare.py`](harness/compare.py).
- `run-9b-6/`, `run-9b-36/` (the rerun over `127.0.0.1`), `run-9b-6-localhost/`, `run-9b-36-localhost/` (the first, stalled run), `run-qwen3-2507-6/`, `run-qwen3-2507-36/` (its rerun), `run-qwen3-2507-6-localhost/` (its first run), `run-bolt-6/`, `run-bolt-6-localhost/`, `run-gemma-6/`, `run-gemma-36/`: `turns.jsonl` (one row per turn), `steps.jsonl` (one row per model call), `summary.md`, `raw-output.txt`, and `web-strays.txt` where counted.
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
