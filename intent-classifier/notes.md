# Generation notes

Seed 20261214. Writer temperature 0.9. Checker temperature 0. Qwen4 checks with reasoning effort none. GPT-OSS uses reasoning effort low.

## Models

- qwen/qwen4-35b-a3b: quantization Q4_K_M, arch qwen4exp
- openai/gpt-oss-20b: quantization MXFP4, arch gpt-oss
- minicpm5-15b-a2.5b: quantization Q4_K_M, arch minicpm5_moe
- mistralai/mistral-small-3.2: quantization Q4_K_M, arch llama

## Keep rate by requested label

- no_tool: kept 315 of 315 (1.00)
- current_time: kept 253 of 262 (0.97)
- schedule_create: kept 206 of 206 (1.00)
- schedule_list: kept 206 of 206 (1.00)
- schedule_cancel: kept 210 of 210 (1.00)
- web_search: kept 215 of 216 (1.00)
- http_get: kept 204 of 204 (1.00)
- mixed: kept 199 of 256 (0.78)

## Keep rate by writer

- qwen: kept 850 of 917 (0.93)
- gpt: kept 958 of 958 (1.00)

## Checker disagreement

A disagreement is a checker label set that differs from the writer.

- minicpm5-15b-a2.5b: disagreed on 3 of 1818
- openai/gpt-oss-20b: disagreed on 50 of 860
- qwen/qwen4-35b-a3b: disagreed on 10 of 958

## Tiebreaker

Mistral was called on 0 lines.

## Lines in train.jsonl

- no_tool: 300 of 300 (qwen 150, gpt 150, cap 150, hard 32)
- current_time: 200 of 200 (qwen 100, gpt 100, cap 100, hard 34)
- schedule_create: 200 of 200 (qwen 100, gpt 100, cap 100, hard 50)
- schedule_list: 200 of 200 (qwen 100, gpt 100, cap 100, hard 51)
- schedule_cancel: 200 of 200 (qwen 100, gpt 100, cap 100, hard 40)
- web_search: 200 of 200 (qwen 100, gpt 100, cap 100, hard 28)
- http_get: 200 of 200 (qwen 100, gpt 100, cap 100, hard 24)
- mixed: 194 of 200 (qwen 94, gpt 100, cap 100, hard 38)
