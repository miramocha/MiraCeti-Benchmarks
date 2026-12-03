# Classifier vs LLM for CetiMind intent and tool routing

## Question

[MiraCeti-Benchmarks#23](https://github.com/miramocha/MiraCeti-Benchmarks/issues/23): can a small classifier replace CetiMind's LLM intent check, or run before it, to decide whether a line needs a tool call and which tool? Running it first would let the classifier answer easy lines in about 40 ms instead of about 1.4 s.

## Setup

- **Date:** 2026-12-03.
- **Chat model:** `google/gemma-4-e4b` (the chat profile in `settings.toml` that day), in LM Studio at `http://127.0.0.1:9977/v1` on an RTX 4070 (12 GB). Thinking off, temperature 0, K/V cache F16.
- **Classifier:** CetiModel `intent` (the pinned DeBERTa xsmall zero-shot NLI model) on **CUDA**, after [CetiModel#7](https://github.com/miramocha/CetiModel/pull/7) merged (`main` at `658c6a9`). Its route is `POST 127.0.0.1:8010/v1/classify`, and each label is read as "The user wants to {label}". `goemotions` was loaded on CPU in the same process. Hartmann was not loaded.
- **Harness:** CetiMind `bench/prompt_order/classifier_route_bench.py` ([CetiMind#177](https://github.com/miramocha/CetiMind/pull/177)). The run used `dc6c21c` before three later fixes: binding the stop event in the load thread, writing `latency.jsonl` as one record (`42f8fc3`; this run's file was rewritten into that form), and keeping going on a failed classify call (`07c00bc`). None of them changes the numbers.
- **Seed:** 20261203 (the harness default), which sets the arm order per line.
- **Lines:** the 78 lines from `intent_bench.all_lines()` (39 English, 39 Japanese): the prompt-order cases, held-out cancel lines and near misses. They are hand-written bench lines, not real chat logs, and they carry no chat-intent labels (question, greeting, …). 3 repeats, with the arm order shuffled per line, giving 234 calls per arm.
- **Tools:** `current_time`, `schedule_create`, `schedule_list`, `schedule_cancel`, `web_search`, `http_get`.

Arms:

1. **llm:** CetiMind's `IntentRouter` with every tool. A failed check counts as wrong, and as a tool call, because the app then runs the turn with every tool.
2. **zs_nl:** zero-shot with one natural-language label per tool plus a no-tool label. The label map stays in the bench:

   | id | label sent |
   | --- | --- |
   | `no_tool` | just chat, no tool needed |
   | `current_time` | know the current time or date |
   | `schedule_create` | set a reminder, alarm, or timer |
   | `schedule_list` | see the reminders they have set |
   | `schedule_cancel` | cancel or remove a reminder |
   | `web_search` | look something up on the web |
   | `http_get` | open a specific web page link |

3. **zs_ids:** the same model, with the raw ids sent as labels.
4. **hybrid:** scored offline from the zs_nl and llm calls for the same line and repeat. The classifier's top pick stands when its top score, or the margin between its top two labels, is at or above the cutoff. Otherwise the LLM's pick stands. Cutoffs were swept from 0 to 1 in steps of 0.05. The chosen cutoff keeps the most lines while end-to-end accuracy and tool recall stay at or above the LLM's.

The fine-tuned arm was skipped for this run.

## Run it

From a CetiMind checkout, with LM Studio serving the chat model and CetiModel serving `intent`:

```text
uv run python bench/prompt_order/classifier_route_bench.py --base-url http://127.0.0.1:9977/v1 --classify-url http://127.0.0.1:8010 --model google/gemma-4-e4b --repeats 3 --seed 20261203 --load --out DIR
```

## Results

### Routing (234 calls per arm)

| Arm | Accuracy | Tool precision | Tool recall | No-tool right | Which tool right | Median ms | p90 ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| llm | **0.962** | 1.000 | 0.958 | 1.000 | 0.938 | 1379 | 1835 |
| zs_nl | 0.321 | 0.686 | 1.000 | **0.000** | 0.438 | 37 | 43 |
| zs_ids | 0.192 | 0.683 | 0.854 | 0.136 | 0.208 | 37 | 44 |

- **Accuracy by language:** llm 0.974 en, 0.949 ja; zs_nl 0.436 en, 0.205 ja; zs_ids 0.231 en, 0.154 ja.
- **The LLM's only misses** were on held-out cancel lines (`cancel_new`, 0.75). It made no false tool calls.
- **zs_nl never picks `no_tool`** (0 of 234 calls). On every no-tool and near-miss line the no-tool label scored 0.0005 to 0.02, and the line went to a tool. Its tool recall of 1.0 comes only from always picking a tool. zs_ids picked `no_tool` on 30 of 234 calls, 9 of them right (on near-miss lines).
- **Four lines need two tools** (`time-stretch` and `godot-try`, in both languages). The zero-shot arms return one label, so those 12 calls per arm are misses by design. They explain only a small part of the gap.
- **`current_time` is the default pick.** It was the top label on 43 of 78 lines in one repeat. Right and wrong picks reach the same top score (0.991), so a cutoff cannot separate them.
- **Natural-language labels beat raw ids** on accuracy (0.321 vs 0.192) and which tool (0.438 vs 0.208), but neither is close to usable.

### Hybrid

| Scope | Best cutoff | Lines the classifier keeps | Their accuracy | End-to-end accuracy | Tool recall |
| --- | --- | ---: | ---: | ---: | ---: |
| English | margin ≥ 0.90 | 7.7% | 1.000 | 0.974 (LLM 0.974) | 1.000 |
| Japanese | none | 0% | — | — | — |
| All lines | none | 0% | — | — | — |

English sweep, for reference:

| Cutoff | Metric | Kept | Accuracy of kept | End-to-end |
| ---: | --- | ---: | ---: | ---: |
| 0.80 | top score | 41% | 0.44 | 0.77 |
| 0.90 | top score | 28% | 0.55 | 0.87 |
| 0.80 | margin | 23% | 0.67 | 0.90 |
| 0.90 | margin | 8% | 1.00 | 0.97 |

The margin works better than the top score at every cutoff. At the only safe cutoff, the classifier keeps a few plain time questions in English. That saves about 1.3 s on 8% of English lines and nothing elsewhere.

The bench did not measure argument correctness with one tool schema vs every schema, because the hybrid only makes sense if the classifier keeps a real share of lines.

### Classifier latency (intent on CUDA, 78 calls)

| Case | Median ms | p90 ms |
| --- | ---: | ---: |
| intent alone | 28.7 | 40.5 |
| intent, with goemotions at the same time | 40.9 | 46.3 |
| goemotions (CPU), with intent at the same time | 79.4 | 102.1 |
| wall time for both | 79.8 | 102.5 |

On CUDA, intent takes about a sixth of the CPU baseline from CetiModel#7 (median 183.8 ms, p90 230.1 ms, CPU, 2 threads). The bench did not run intent on CPU.

### Chat reply speed with the classifier on the same GPU

8 replies idle and 8 replies while one thread sent intent calls back to back (1,413 calls during the busy replies). This is a worst case: the app sends one intent call per turn.

| | First token median | Tokens/s median |
| --- | ---: | ---: |
| idle | 113 ms | 29.2 |
| intent busy | 146 ms | 24.5 |

GPU memory in use was 10,753 of 12,282 MiB with gemma and intent loaded. Windows WDDM reports per-process memory as `[N/A]`, so the classifier's share was not measured.

## Recommendation

- **Keep the LLM intent check.** Zero-shot NLI does not work as a router for these tools: it cannot say "no tool", it leans on `current_time`, and Japanese is close to random.
- **Don't ship the hybrid.** Its only safe cutoff covers 8% of English lines.
- **If a classifier is still wanted, try the fine-tuned arm (3).** It needs labeled lines, ideally real redacted CetiMind lines with chat intents, in English and Japanese. A binary tool / no-tool model could be tried first, since that is where zero-shot fails worst.
- **GPU vs CPU for intent:** GPU is about 6× faster. A worst-case stream of calls cost about 16% of reply tokens per second, and a single call per turn costs far less. Intent on GPU is fine if a classifier is adopted. Today there is no reason to run it.

## Files

- `calls.jsonl`: one row per routing call, with the pick, whether it was right, the time, and for zero-shot every label's score.
- `latency.jsonl`: raw times for single and concurrent classifier calls.
- `load.jsonl`: the chat reply speed rows.
- `summary.json`: per-arm, per-language and per-group scores, the full hybrid sweep, latency, load.
