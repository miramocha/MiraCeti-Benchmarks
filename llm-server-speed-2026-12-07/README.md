# LM Studio speed

## Question

How fast is `google/gemma-4-e4b` at Q4_K_M on an RTX 4070 compared with the same model on a Framework Desktop, and how fast are `minicpm5-15b-a2.5b`, `qwen/qwen4-35b-a3b`, and `nvidia-nemotron-3.5-bolt-e4b-4gb` on the Framework Desktop?

## Setup

- **Date:** 7 Dec 2026.
- **4070:** a Windows PC with an NVIDIA GeForce RTX 4070. LM Studio. `google/gemma-4-e4b`, quantization Q4_K_M, arch `gemma4`, loaded context 6144. `minicpm5-15b-a2.5b` is not installed on this machine.
- **Framework Desktop:** Ubuntu, LM Studio, performance mode.
  - Gemma, the same quant and arch, loaded context 32768.
  - `minicpm5-15b-a2.5b`, quantization Q4_K_M, arch `minicpm5_moe`, loaded context 32768.
  - `qwen/qwen4-35b-a3b`, quantization Q4_K_M, arch `qwen4exp`, loaded context 16384.
  - `nvidia-nemotron-3.5-bolt-e4b-4gb`, quantization Q4_K_M, arch `gemma4`, loaded context 32768.
- **Thinking:** off, with `reasoning_effort` set to `none`. Gemma on this load thinks by default, and the thinking trace spends the token budget before the answer.
- **Context check:** Gemma on the Framework Desktop was also loaded at context 6144. Those medians sat inside the 32768 run, so the table keeps the 32768 load.

The 4070 timings are the `windows` entries in `raw.json`. The Framework Desktop timings are `raw-cetibox.json` (Gemma), `raw-cetibox-minicpm5-15b-a2.5b.json`, `raw-cetibox-qwen-qwen4-35b-a3b.json`, and `raw-cetibox-nvidia-nemotron-3.5-bolt-e4b-4gb.json`. In those files the Framework Desktop is named `cetibox`.

## Method

Five counted runs per test, temperature 0, streaming on. One warmup request per server is excluded. Completion and prompt token counts come from the final usage chunk (`stream_options.include_usage`).

- **Short.** The prompt is "Explain what udon is in about 150 words." That is 22 prompt tokens on Gemma and Bolt, 24 on MiniCPM, and 37 on Qwen4. `max_tokens` is 256.
- **Long prompt.** About 2600 tokens of filler, then a request for a 100-word summary. `max_tokens` is 128. Each run starts with a different opening line so the prompt cache does not skip the prefill. Measured prompt tokens are 2633 on the 4070 Gemma load, 2654 on Framework Desktop Gemma and Bolt, 2645 on MiniCPM, and 2668 on Qwen4.
- **Parallel.** Four copies of the short prompt at the same time.

For each request:

- **TTFT** is the time from the request start to the first content token, in milliseconds.
- **Decode tok/s** is completion tokens divided by the time from the first content token to the last.
- **Prefill tok/s** is prompt tokens divided by TTFT. The long prompt is the prefill measurement. The short prompt is too small for that rate to mean much.
- **Combined tok/s** is the sum of completion tokens in a parallel batch divided by the wall clock of that batch.

One extra short request per load, not streamed, went to LM Studio's native chat endpoint. The table below reports that response's `tokens_per_second` and `time_to_first_token` (seconds).

A cell in the result tables is the median, with the minimum and maximum of the five runs in parentheses.

## Results

### Decode and prefill

| Load | Short TTFT ms | Short decode tok/s | Long TTFT ms | Long decode tok/s | Prefill tok/s |
| --- | --- | --- | --- | --- | --- |
| 4070, Gemma | 53 (52-63) | 82.7 (78.5-84.4) | 423 (405-466) | 73.8 (70.0-78.4) | 6231 (5645-6494) |
| Framework Desktop, Gemma | 65 (52-66) | 55.2 (55.2-55.6) | 837 (821-843) | 52.2 (52.1-52.8) | 3170 (3147-3233) |
| Framework Desktop, MiniCPM | 32 (20-40) | 101.8 (101.4-101.9) | 1378 (1363-1381) | 97.3 (95.7-97.6) | 1919 (1915-1940) |
| Framework Desktop, Qwen4 | 84 (65-89) | 57.2 (56.1-57.3) | 2345 (2330-2377) | 56.5 (55.6-57.3) | 1138 (1123-1145) |
| Framework Desktop, Bolt | 55 (54-68) | 54.0 (54.0-54.1) | 839 (826-840) | 51.4 (50.7-51.5) | 3164 (3158-3214) |

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/decode-dark.svg">
  <img alt="Decode speed. 4070, Gemma: Short answer 82.7 tok/s, Long prompt 73.8 tok/s; Framework Desktop, Gemma: Short answer 55.2 tok/s, Long prompt 52.2 tok/s; Framework Desktop, MiniCPM: Short answer 101.8 tok/s, Long prompt 97.3 tok/s; Framework Desktop, Qwen4: Short answer 57.2 tok/s, Long prompt 56.5 tok/s; Framework Desktop, Bolt: Short answer 54.0 tok/s, Long prompt 51.4 tok/s." src="charts/decode-light.svg" width="680">
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/prefill-dark.svg">
  <img alt="Long-prompt prefill. 4070, Gemma: Prefill 6231 tok/s; Framework Desktop, Gemma: Prefill 3170 tok/s; Framework Desktop, MiniCPM: Prefill 1919 tok/s; Framework Desktop, Qwen4: Prefill 1138 tok/s; Framework Desktop, Bolt: Prefill 3164 tok/s." src="charts/prefill-light.svg" width="680">
</picture>

MiniCPM on the Framework Desktop is the fastest decoder (101.8 tok/s on a short answer, 97.3 on a long one). Gemma on the 4070 is next at 82.7 and 73.8. Gemma on the 4070 is the fastest prefill, at 6231 tok/s, and the long prompt's first token arrives at 423 ms. The same wait is 837 ms for Gemma on the Framework Desktop, 839 ms for Bolt, 1378 ms for MiniCPM, and 2345 ms for Qwen4.

Bolt matches Gemma on the Framework Desktop: short decode 54.0 against 55.2, prefill 3164 against 3170. Qwen4 decodes a short answer at 57.2 tok/s and prefills at 1138.

One of MiniCPM's five long answers hit the 128-token cap. The other four stopped at 91, 99, 105 and 106 tokens. Four of Gemma's five long answers on the Framework Desktop hit the cap. Two of Qwen4's five hit it. One of Bolt's five hit it.

### Four short requests at once

| Load | Decode tok/s per request | Combined tok/s |
| --- | --- | --- |
| 4070, Gemma | 57.5 (50.1-59.0) | 207.2 (187.2-211.3) |
| Framework Desktop, Gemma | 43.2 (42.9-43.7) | 161.3 (160.5-162.6) |
| Framework Desktop, MiniCPM | 52.9 (51.3-56.8) | 196.0 (194.5-202.0) |
| Framework Desktop, Qwen4 | 33.5 (32.7-34.1) | 121.5 (115.2-123.9) |
| Framework Desktop, Bolt | 43.0 (42.5-43.2) | 163.7 (157.2-165.3) |

Each request's decode rate drops when four run together. The 4070 finishes the batch at 207 tok/s combined. MiniCPM on the Framework Desktop is 196. Bolt is 164, Gemma on that machine is 161, and Qwen4 is 122.

### Native cross-check

| Load | tokens_per_second | time_to_first_token (s) |
| --- | --- | --- |
| 4070, Gemma | 83.9 | 0.042 |
| Framework Desktop, Gemma | 54.3 | 0.033 |
| Framework Desktop, MiniCPM | 100.3 | 0.013 |
| Framework Desktop, Qwen4 | 57.3 | 0.047 |
| Framework Desktop, Bolt | 53.1 | 0.035 |

These match the streamed short-answer decode rates.
