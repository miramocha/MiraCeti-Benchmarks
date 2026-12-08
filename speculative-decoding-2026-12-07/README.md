# Speculative decoding

## Question

Does speculative decoding make `qwen/qwen4-35b-a3b` faster on ceti-box, for one request and for four at once?

## Setup

- **Date:** 2026-12-07.
- **Machine:** ceti-box, Ubuntu, power profile `performance`. LM Studio 0.4.30+2. `lms --version` prints `CLI commit: f2451dc`. The server is the one already listening for the app.
- **Engine:** `llama.cpp-linux-x86_64-vulkan-avx2` 2.86.1, selected. Vulkan device: AMD Radeon 8060S Graphics (RADV STRIX_HALO). `llama-server --help` lists `--spec-type` values that include `draft-mtp` and `draft-simple`.
- **Target:** `qwen/qwen4-35b-a3b`, quantization Q4_K_M, arch `qwen4exp`, file `lmstudio-community/Qwen4-35B-A3B-GGUF/Qwen4-35B-A3B-Q4_K_M.gguf`. Loaded context 16384.
- **Load settings held constant:** GPU offload `max`, 4 parallel slots, flash attention on, K and V cache `q8_0`, unified KV cache, eval batch 2048, ubatch 512, reasoning budget 512. Those are the saved load settings. The only difference between runs is the speculative flags below.
- **Thinking:** off, with `reasoning_effort` set to `none`.

`lms load --help` has these speculative flags and no others: `--speculative-draft-mtp`, `--no-speculative-draft-mtp`, `--speculative-draft-simple`, `--speculative-draft-model`, `--speculative-draft-max-tokens`, `--speculative-draft-min-tokens`, `--speculative-draft-min-continue-probability`.

Passing only `--speculative-draft-mtp` made llama-server start with `--spec-type draft-mtp --spec-draft-n-max 3 --spec-draft-n-min 0 --spec-draft-p-min 0`. The log line is `creating MTP draft context against the target model`. The GGUF metadata for this file has `supportsMtp: true` and `nextnPredictLayers: 1`. The same metadata field is false for every other model installed here: `google/gemma-4-e4b`, `qwen3.5-4b`, `qwen/qwen3-vl-8b`, `minicpm5-15b-a2.5b`, `nvidia-nemotron-3.5-bolt-e4b`, `nvidia-nemotron-3.5-bolt-e4b-4gb`, and the nomic embed model. Vulkan llama.cpp on this machine runs MTP for Qwen4, and the other installed models have no MTP head to run.

## Draft model

There is no smaller Qwen4 GGUF to download. Hugging Face search on this date shows Qwen4 as `Qwen/Qwen4-35B-A3B` only. `lmstudio-community` and `ggml-org` publish that 35B model, not a 0.6B, 1.7B, 4B, or 9B Qwen4. Nothing over 2 GB was downloaded.

The model's `model.yaml` lists one drafter, `radixark/qwen4-35b-a3b-dflash2`, from `RadixArk/Qwen4-35B-A3B-Dflash2`. Its `engines` list is `splash` only. That repo is `model.safetensors`, not a GGUF. `lms load` has no DFlash flag, so that drafter was not loaded.

The only installed model whose draft-vocab prefix hashes match Qwen4 exactly (248,320 tokens, 129 hashes) is `qwen3.5-4b`. LM Studio accepted it as a draft. That is Qwen3.5, not Qwen4. It was already on disk.

- **Repo:** `lmstudio-community/Qwen3.5-4B-GGUF`
- **File:** `Qwen3.5-4B-Q4_K_M.gguf`
- **Load:** `--speculative-draft-simple --speculative-draft-model qwen3.5-4b`, which llama-server received as `--spec-type draft-simple --spec-draft-model` that file.

## Method

Same prompts as [llm-server-speed-2026-12-07](../llm-server-speed-2026-12-07/README.md). Three counted runs per test, temperature 0, streaming on. One warmup short request per load is excluded. Token counts come from the final usage chunk.

- **Short.** "Explain what udon is in about 150 words." `max_tokens` 256. This is the single-request decode rate.
- **Long prompt.** About 2,668 prompt tokens, then a 100-word summary. `max_tokens` 128. Each run starts with a different opening line. This row is time to first token.
- **Parallel.** Four copies of the short prompt at once. Combined tok/s is the sum of completion tokens divided by the wall clock of the batch.

Decode tok/s is completion tokens divided by the time from the first content token to the last. A cell is the median, with the minimum and maximum in parentheses.

Draft acceptance is llama-server's `draft acceptance` line: accepted draft tokens divided by generated draft tokens. The streaming API does not return that count. The lines are in `acceptance.json`. Parallel lines are in completion order inside each batch, so the parallel median is over the 12 requests and is not paired with a slot.

## Results

| Load | Short decode tok/s | Long TTFT ms | Parallel combined tok/s |
| --- | --- | --- | --- |
| No speculative decoding | 56.4 (55.7-56.8) | 2336 (2324-2347) | 118.3 (115.6-119.7) |
| MTP, built into the Qwen4 GGUF | 59.9 (53.9-60.0) | 2532 (2530-2545) | 82.7 (82.3-86.7) |
| Draft `qwen3.5-4b` Q4_K_M | 21.9 (20.3-24.3) | 3502 (3499-3515) | 29.9 (27.9-30.6) |

Against the no-spec load:

| Load | Short decode | Long TTFT | Parallel combined |
| --- | --- | --- | --- |
| MTP | 1.06x | 1.08x slower | 0.70x |
| Draft `qwen3.5-4b` | 0.39x | 1.50x slower | 0.25x |

MTP's short-decode median is 59.9 tok/s against 56.4. One of the three MTP runs was 53.9 tok/s, below the no-spec range of 55.7 to 56.8. That is not a clear single-request win, so Gemma was not re-run. `google/gemma-4-e4b` has no drafter in its `model.yaml` and `supportsMtp` is false. The smallest same-generation Gemma 4 GGUF at Q4_K_M on the Hub is `lmstudio-community/gemma-4-E2B-it-GGUF`, file `gemma-4-E2B-it-Q4_K_M.gguf` (3.43 GB). It is not installed, and it was not downloaded.

Four requests at once are slower with either speculative setup. MTP drops combined throughput from 118.3 to 82.7 tok/s. The Qwen3.5 draft drops it to 29.9. CetiMind runs up to 4 requests at once, so the no-spec load is the one that matches that workload.

### Draft acceptance

| Load | Short | Long prompt | Parallel (12 requests) |
| --- | --- | --- | --- |
| MTP | 0.333 (0.274-0.347) | 0.319 (0.308-0.788) | 0.348 (0.290-0.380) |
| Draft `qwen3.5-4b` | 0.448 (0.366-0.534) | 0.551 (0.410-0.979) | 0.435 (0.381-0.490) |

The one MTP long run at 0.788 acceptance (mean accepted length 3.34) decoded at 93.6 tok/s. The other two long MTP runs were 55.2 and 56.6 tok/s, in line with the no-spec long decode of 55.5 (55.2-55.9). The high acceptance did not show up on the short prompts or on the parallel batches.

The native non-streamed short request, one per load, reported `tokens_per_second` 56.7 with no spec, 62.2 with MTP, and 20.8 with the Qwen3.5 draft. That MTP request's log line is 95 accepted of 258 generated (0.368). The Qwen3.5 draft's native request is 80 of 195 (0.410).

Raw timings: `raw/baseline.json`, `raw/mtp.json`, `raw/draft-qwen35-4b.json`.

## Default

The saved load config for `qwen/qwen4-35b-a3b` was not edited. It still has no speculative fields. After the measurements, the model was loaded again with the same context, parallel, and GPU flags and without `--speculative-draft-mtp` or `--speculative-draft-simple`. The running llama-server command has no `--spec-type`.

That is the faster setup for four requests at once, and it is the default.

To turn a speculative load back on, unload and load with one of these. The rest of the saved settings stay as they are.

```
lms load qwen/qwen4-35b-a3b -y --gpu max -c 16384 --parallel 4 --speculative-draft-mtp
```

```
lms load qwen/qwen4-35b-a3b -y --gpu max -c 16384 --parallel 4 --speculative-draft-simple --speculative-draft-model qwen3.5-4b
```

To return to the default, unload and load without those speculative flags. Nothing in the saved config has to be reverted.
