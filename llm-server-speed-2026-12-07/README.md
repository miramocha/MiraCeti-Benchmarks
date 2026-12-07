# LM Studio speed

## Question

How fast is `google/gemma-4-e4b` at Q4_K_M on an RTX 4070 compared with the same model on a Framework Desktop, and how fast is `minicpm5-15b-a2.5b` on the Framework Desktop?

## Setup

- **Date:** 7 Dec 2026.
- **4070:** a Windows PC with an NVIDIA GeForce RTX 4070. LM Studio. `google/gemma-4-e4b`, quantization Q4_K_M, arch `gemma4`, loaded context 6144. `minicpm5-15b-a2.5b` is not installed on this machine.
- **Framework Desktop:** Ubuntu, LM Studio. The same Gemma load at Q4_K_M, arch `gemma4`, loaded context 32768. `minicpm5-15b-a2.5b`, quantization Q4_K_M, arch `minicpm5_moe`, loaded context 32768.
- **Thinking:** off, with `reasoning_effort` set to `none`. Gemma on this load thinks by default, and the thinking trace spends the token budget before the answer.
- **Context check:** Gemma on the Framework Desktop was also loaded at context 6144. Those medians sat inside the 32768 run, so the table keeps the 32768 load.

The raw timings are `raw.json` (both Gemma loads) and `raw-cetibox-minicpm5-15b-a2.5b.json` (MiniCPM). In those files the Framework Desktop is named `cetibox`.

## Method

Five counted runs per test, temperature 0, streaming on. One warmup request per server is excluded. Completion and prompt token counts come from the final usage chunk (`stream_options.include_usage`).

- **Short.** The prompt is "Explain what udon is in about 150 words." That is 22 prompt tokens on Gemma and 24 on MiniCPM. `max_tokens` is 256.
- **Long prompt.** About 2600 tokens of filler, then a request for a 100-word summary. `max_tokens` is 128. Each run starts with a different opening line so the prompt cache does not skip the prefill. Measured prompt tokens are 2633 on Gemma and 2636 on MiniCPM.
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
| Framework Desktop, Gemma | 66 (60-70) | 52.8 (52.4-53.3) | 903 (882-916) | 51.1 (50.6-51.9) | 2916 (2875-2987) |
| Framework Desktop, MiniCPM | 39 (23-45) | 99.8 (99.7-100.1) | 1449 (1435-1695) | 93.9 (90.0-95.4) | 1819 (1555-1837) |

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/decode-dark.svg">
  <img alt="Decode speed. 4070, Gemma: Short answer 82.7 tok/s, Long prompt 73.8 tok/s; Framework Desktop, Gemma: Short answer 52.8 tok/s, Long prompt 51.1 tok/s; Framework Desktop, MiniCPM: Short answer 99.8 tok/s, Long prompt 93.9 tok/s." src="charts/decode-light.svg" width="680">
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/prefill-dark.svg">
  <img alt="Long-prompt prefill. 4070, Gemma: Prefill 6231 tok/s; Framework Desktop, Gemma: Prefill 2916 tok/s; Framework Desktop, MiniCPM: Prefill 1819 tok/s." src="charts/prefill-light.svg" width="680">
</picture>

On a short answer, MiniCPM on the Framework Desktop decodes faster than Gemma on the 4070 (99.8 against 82.7 tok/s). Gemma on the 4070 still prefills the long prompt much faster (6231 against 2916 tok/s on the same model, and 1819 on MiniCPM). The long prompt's first token arrives at 423 ms on the 4070, 903 ms for Gemma on the Framework Desktop, and 1449 ms for MiniCPM.

Two of MiniCPM's five long answers hit the 128-token cap. The other three stopped at 66, 73 and 83 tokens.

### Four short requests at once

| Load | Decode tok/s per request | Combined tok/s |
| --- | --- | --- |
| 4070, Gemma | 57.5 (50.1-59.0) | 207.2 (187.2-211.3) |
| Framework Desktop, Gemma | 40.7 (39.9-41.3) | 153.9 (151.2-156.2) |
| Framework Desktop, MiniCPM | 45.2 (42.8-47.4) | 166.4 (162.5-168.5) |

Each request's decode rate drops when four run together. The 4070 still finishes the batch fastest, at 207 tok/s combined. MiniCPM's combined rate (166) stays a little above Gemma on the same machine (154).

### Native cross-check

| Load | tokens_per_second | time_to_first_token (s) |
| --- | --- | --- |
| 4070, Gemma | 83.9 | 0.042 |
| Framework Desktop, Gemma | 54.3 | 0.035 |
| Framework Desktop, MiniCPM | 97.7 | 0.014 |

These match the streamed short-answer decode rates.
