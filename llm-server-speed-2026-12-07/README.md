# LM Studio speed

## Question

How fast is `google/gemma-4-e4b` at Q4_K_M on an RTX 4070 compared with the same model on a Framework Desktop, and how fast are `minicpm5-15b-a2.5b`, `qwen/qwen4-35b-a3b`, and `nvidia-nemotron-3.5-bolt-e4b-4gb` on the Framework Desktop?

## Setup

- **Date:** 2026-12-07.
- **4070:** a Windows PC with an NVIDIA GeForce RTX 4070, running LM Studio. `google/gemma-4-e4b`, quantization Q4_K_M, arch `gemma4`, loaded context 6144. `minicpm5-15b-a2.5b` isn't installed on this machine.
- **Framework Desktop:** Ubuntu, LM Studio, performance mode.
  - Gemma, the same quant and arch, loaded context 32768.
  - `minicpm5-15b-a2.5b`, quantization Q4_K_M, arch `minicpm5_moe`, loaded context 32768.
  - `qwen/qwen4-35b-a3b`, quantization Q4_K_M, arch `qwen4exp`, loaded context 16384.
  - `nvidia-nemotron-3.5-bolt-e4b-4gb`, quantization Q4_K_M, arch `gemma4`, loaded context 32768.
- **Load settings read for both Gemma instances:** engine `llama.cpp`, flash attention on, 4 parallel slots, eval batch 2048, KV cache on the GPU. The GPU API (CUDA or Vulkan) and the LM Studio version weren't in that response. The other Framework Desktop models weren't queried.
- **Thinking:** off, with `reasoning_effort` set to `none`. Gemma thinks by default, and the thinking trace spends the token budget before the answer.
- **Context check:** Gemma on the Framework Desktop was also loaded at context 6144, before performance mode. That run isn't the one in the results table. Its short decode was 53.7 tok/s (53.6-54.0) and its first-token rate was 3009 tok/s (2944-3053). The balanced-mode 32768 load was 52.8 (52.4-53.3) and 2916 (2875-2987). The 6144 medians didn't all fall inside that min-max range. The raw file for the 6144 load wasn't kept.
- **Performance mode:** the Framework Desktop Gemma and MiniCPM rows replaced an earlier balanced-mode pass. Gemma short decode went from 52.8 to 55.2 tok/s and its first-token rate from 2916 to 3170. MiniCPM short decode went from 99.8 to 101.8, its first-token rate from 1819 to 1919, and its four-at-once rate from 166.4 to 196.0.

MiniCPM and Qwen4 are mixture-of-experts models, about 2.5B and 3B active parameters. Gemma and Bolt are dense E4B models. A higher decode rate here is a speed measurement, not a quality ranking.

The 4070 timings are `raw.json`. The Framework Desktop timings are `raw-cetibox.json` (Gemma), `raw-cetibox-minicpm5-15b-a2.5b.json`, `raw-cetibox-qwen-qwen4-35b-a3b.json`, and `raw-cetibox-nvidia-nemotron-3.5-bolt-e4b-4gb.json`. In those files the Framework Desktop is named `cetibox`.

## To rerun

[`harness/bench.py`](harness/bench.py) sends the requests. The Windows URL defaults to `http://127.0.0.1:9977/v1`. The Framework Desktop URL has no default. Pass `--windows-url` and `--framework-url`, or set `LLM_BENCH_WINDOWS_URL` and `LLM_BENCH_FRAMEWORK_URL`.

```
uv run --with httpx python harness/bench.py windows
uv run --with httpx python harness/bench.py --framework-url URL cetibox
uv run --with httpx python harness/bench.py --framework-url URL cetibox model-id
```

## Method

Five counted runs per test, temperature 0, streaming on. One warmup request per server is excluded. Completion and prompt token counts come from the final usage chunk (`stream_options.include_usage`).

- **Short.** The prompt is "Explain what udon is in about 150 words." That is 22 prompt tokens on Gemma and Bolt, 24 on MiniCPM, and 37 on Qwen4. `max_tokens` is 256.
- **Long prompt.** About 2600 tokens of filler, then a request for a 100-word summary. `max_tokens` is 128. Each run starts with a different opening line, and each process start uses a new salt, so the prompt cache doesn't skip the prefill. Measured prompt tokens are 2654 on both Gemma loads and on Bolt, 2645 on MiniCPM, and 2668 on Qwen4.
- **Parallel.** Four copies of the short prompt at the same time.

For each request:

- **TTFT** is the time from the request start to the first content token, in milliseconds.
- **Decode tok/s** is completion tokens divided by the time from the first content token to the last. That span covers one fewer gap than the token count, so the rate runs a little high, about 1% on a short answer. The tables use this definition, and `decode_tps` in the raw files is the same figure.
- **First-token tok/s** is prompt tokens divided by TTFT. It includes the request overhead and the first decode step. On the long prompt that rate is mostly prefill. The short prompt is too small for it to mean much.
- **Combined tok/s** is the sum of completion tokens in a parallel batch divided by the wall clock of that batch.

One extra short request per load, not streamed, went to LM Studio's native chat API. That is one request per load. The **Native cross-check** table reports that response's `tokens_per_second` and `time_to_first_token` (seconds).

A cell is the median, with the minimum and maximum in parentheses. The parallel per-request column is the exception: that range is over all 20 requests (5 batches of 4). Combined tok/s is over the 5 batches.

## Results

### Decode and first-token rate

| Load | Short TTFT ms | Short decode tok/s | Long TTFT ms | Long decode tok/s | First-token tok/s |
| --- | --- | --- | --- | --- | --- |
| 4070, Gemma | 82 (69-100) | 58.1 (50.9-58.9) | 593 (545-613) | 49.7 (48.7-53.9) | 4475 (4333-4867) |
| Framework Desktop, Gemma | 65 (52-66) | 55.2 (55.2-55.6) | 837 (821-843) | 52.2 (52.1-52.8) | 3170 (3147-3233) |
| Framework Desktop, MiniCPM | 32 (20-40) | 101.8 (101.4-101.9) | 1378 (1363-1381) | 97.3 (95.7-97.6) | 1919 (1915-1940) |
| Framework Desktop, Qwen4 | 84 (65-89) | 57.2 (56.1-57.3) | 2345 (2330-2377) | 56.5 (55.6-57.3) | 1138 (1123-1145) |
| Framework Desktop, Bolt | 55 (54-68) | 54.0 (54.0-54.1) | 839 (826-840) | 51.4 (50.7-51.5) | 3164 (3158-3214) |

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/decode-dark.svg">
  <img alt="Decode speed. 4070, Gemma: Short answer 58.1 tok/s, Long prompt 49.7 tok/s; Framework Desktop, Gemma: Short answer 55.2 tok/s, Long prompt 52.2 tok/s; Framework Desktop, MiniCPM: Short answer 101.8 tok/s, Long prompt 97.3 tok/s; Framework Desktop, Qwen4: Short answer 57.2 tok/s, Long prompt 56.5 tok/s; Framework Desktop, Bolt: Short answer 54.0 tok/s, Long prompt 51.4 tok/s." src="charts/decode-light.svg" width="680">
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/prefill-dark.svg">
  <img alt="Long-prompt first-token rate. 4070, Gemma: First-token 4475 tok/s; Framework Desktop, Gemma: First-token 3170 tok/s; Framework Desktop, MiniCPM: First-token 1919 tok/s; Framework Desktop, Qwen4: First-token 1138 tok/s; Framework Desktop, Bolt: First-token 3164 tok/s." src="charts/prefill-light.svg" width="680">
</picture>

MiniCPM on the Framework Desktop is the fastest decoder (101.8 tok/s on a short answer, 97.3 on a long one). Gemma on the 4070 is the fastest first-token rate, at 4475 tok/s. The long prompt's first token arrives at 593 ms on the 4070, 837 ms for Gemma on the Framework Desktop, 839 ms for Bolt, 1378 ms for MiniCPM, and 2345 ms for Qwen4.

Bolt matches Gemma on the Framework Desktop: short decode 54.0 against 55.2, first-token rate 3164 against 3170. Qwen4 decodes a short answer at 57.2 tok/s and its first-token rate is 1138.

Four of five long answers hit the 128-token cap on both Gemma loads. The 4070's other answer stopped at 125 tokens. One of MiniCPM's five hit the cap. The other four stopped at 91, 99, 105, and 106 tokens. Two of Qwen4's five hit the cap. One of Bolt's five hit it.

### Four short requests at once

| Load | Decode tok/s per request | Combined tok/s |
| --- | --- | --- |
| 4070, Gemma | 42.7 (41.9-47.1) | 155.9 (154.5-172.4) |
| Framework Desktop, Gemma | 43.2 (42.9-43.7) | 161.3 (160.5-162.6) |
| Framework Desktop, MiniCPM | 52.9 (51.3-56.8) | 196.0 (194.5-202.0) |
| Framework Desktop, Qwen4 | 33.5 (32.7-34.1) | 121.5 (115.2-123.9) |
| Framework Desktop, Bolt | 43.0 (42.5-43.2) | 163.7 (157.2-165.3) |

The per-request range is 20 requests. Combined tok/s is 5 batches. Each request's decode rate drops when four run together. MiniCPM finishes the batch at 196.0 tok/s combined. Bolt is 163.7, Gemma on the Framework Desktop is 161.3, Gemma on the 4070 is 155.9, and Qwen4 is 121.5.

### Native cross-check

| Load | tokens_per_second | time_to_first_token (s) |
| --- | --- | --- |
| 4070, Gemma | 57.4 | 0.057 |
| Framework Desktop, Gemma | 54.3 | 0.033 |
| Framework Desktop, MiniCPM | 100.3 | 0.013 |
| Framework Desktop, Qwen4 | 57.3 | 0.047 |
| Framework Desktop, Bolt | 53.1 | 0.035 |

Each row is one request. These match the streamed short-answer decode rates.
