# LM Studio speed

## Question

How fast is `google/gemma-4-e4b` at Q4_K_M on an RTX 4070 compared with the same model on a Framework Desktop, and how fast is `minicpm5-15b-a2.5b` on the Framework Desktop?

## Setup

- **Date:** 7 Dec 2026.
- **4070:** a Windows PC with an NVIDIA GeForce RTX 4070. LM Studio. `google/gemma-4-e4b`, quantization Q4_K_M, arch `gemma4`, loaded context 6144. `minicpm5-15b-a2.5b` is not installed on this machine.
- **Framework Desktop:** Ubuntu, LM Studio, performance mode. The same Gemma load at Q4_K_M, arch `gemma4`, loaded context 32768. `minicpm5-15b-a2.5b`, quantization Q4_K_M, arch `minicpm5_moe`, loaded context 32768.
- **Thinking:** off, with `reasoning_effort` set to `none`. Gemma on this load thinks by default, and the thinking trace spends the token budget before the answer.
- **Context check:** Gemma on the Framework Desktop was also loaded at context 6144. Those medians sat inside the 32768 run, so the table keeps the 32768 load.

The 4070 timings are the `windows` entries in `raw.json`. The Framework Desktop timings are `raw-cetibox.json` (Gemma) and `raw-cetibox-minicpm5-15b-a2.5b.json` (MiniCPM). In those files the Framework Desktop is named `cetibox`.

## Method

Five counted runs per test, temperature 0, streaming on. One warmup request per server is excluded. Completion and prompt token counts come from the final usage chunk (`stream_options.include_usage`).

- **Short.** The prompt is "Explain what udon is in about 150 words." That is 22 prompt tokens on Gemma and 24 on MiniCPM. `max_tokens` is 256.
- **Long prompt.** About 2600 tokens of filler, then a request for a 100-word summary. `max_tokens` is 128. Each run starts with a different opening line so the prompt cache does not skip the prefill. Measured prompt tokens are 2654 on Gemma and 2645 on MiniCPM.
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

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/decode-dark.svg">
  <img alt="Decode speed. 4070, Gemma: Short answer 82.7 tok/s, Long prompt 73.8 tok/s; Framework Desktop, Gemma: Short answer 55.2 tok/s, Long prompt 52.2 tok/s; Framework Desktop, MiniCPM: Short answer 101.8 tok/s, Long prompt 97.3 tok/s." src="charts/decode-light.svg" width="680">
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/prefill-dark.svg">
  <img alt="Long-prompt prefill. 4070, Gemma: Prefill 6231 tok/s; Framework Desktop, Gemma: Prefill 3170 tok/s; Framework Desktop, MiniCPM: Prefill 1919 tok/s." src="charts/prefill-light.svg" width="680">
</picture>

On a short answer, MiniCPM on the Framework Desktop decodes faster than Gemma on the 4070 (101.8 against 82.7 tok/s). Gemma on the 4070 prefills the long prompt much faster (6231 against 3170 tok/s on the same model, and 1919 on MiniCPM). The long prompt's first token arrives at 423 ms on the 4070, 837 ms for Gemma on the Framework Desktop, and 1378 ms for MiniCPM.

One of MiniCPM's five long answers hit the 128-token cap. The other four stopped at 91, 99, 105 and 106 tokens. Four of Gemma's five long answers on the Framework Desktop hit the cap.

### Four short requests at once

| Load | Decode tok/s per request | Combined tok/s |
| --- | --- | --- |
| 4070, Gemma | 57.5 (50.1-59.0) | 207.2 (187.2-211.3) |
| Framework Desktop, Gemma | 43.2 (42.9-43.7) | 161.3 (160.5-162.6) |
| Framework Desktop, MiniCPM | 52.9 (51.3-56.8) | 196.0 (194.5-202.0) |

Each request's decode rate drops when four run together. The 4070 finishes the batch at 207 tok/s combined. MiniCPM on the Framework Desktop is 196. Gemma on that machine is 161.

### Native cross-check

| Load | tokens_per_second | time_to_first_token (s) |
| --- | --- | --- |
| 4070, Gemma | 83.9 | 0.042 |
| Framework Desktop, Gemma | 54.3 | 0.033 |
| Framework Desktop, MiniCPM | 100.3 | 0.013 |

These match the streamed short-answer decode rates.
