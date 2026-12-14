# Intent classifier training data

English lines for the embedding classifier in [MiraCeti-Benchmarks#25](https://github.com/miramocha/MiraCeti-Benchmarks/issues/25). Qwen4 and GPT-OSS each write half the lines. MiniCPM checks every line, and the writer that did not write a line checks it too. Gemma stays out of every step.

Scoring happens later, on the #25 bench. The #23 lines stay in the test file and out of training.

## Setup

Run this on ceti-box against LM Studio's local server. The script names the model on each request and never calls the load API. With just-in-time loading on, LM Studio loads that model itself. Load Qwen4, GPT-OSS 20B, and MiniCPM first anyway, and leave them loaded. The script switches models every batch, and reloading between batches is most of the runtime.

Each call asks for up to 8192 tokens. A loaded context of 16384, which is what ceti-box already uses for Qwen4, covers the prompt plus that reply. Temperature and reasoning effort are in the request, so the UI defaults for those do not apply. Leave speculative decoding off.

| Role | Model | Settings |
| --- | --- | --- |
| Writer A | Qwen4 35B-A3B (`qwen/qwen4-35b-a3b`) | temperature 0.9 |
| Writer B | GPT-OSS 20B | temperature 0.9, reasoning effort low |
| Checker, every line | MiniCPM5-15B-A2.5B (`minicpm5-15b-a2.5b`) | temperature 0 |
| Checker, Writer B lines | Qwen4 | temperature 0, reasoning effort none |
| Checker, Writer A lines | GPT-OSS 20B | temperature 0, reasoning effort low |

Pass the GPT-OSS model id from LM Studio with `--gpt`. This repo does not record it. Mistral Small 3.2 is optional, and only with `--tiebreak`, on lines where the three votes all differ. Leave that flag off unless Mistral is already loaded beside the other three.

A plain tool line or a `no_tool` line is kept when 2 of 3 votes match. The stored labels are the majority, which can differ from the batch that produced the line. Hard lines and `mixed` lines are kept only when all 3 agree. Each writer stops at half the target for a label: 150 of 300 for `no_tool`, 100 of 200 for each tool label and for `mixed`.

## Run

From the repo root, with `intent-classifier/local.toml` filled in:

```
uv run --with httpx python intent-classifier/generate.py
```

`local.toml` is gitignored. Copy `local.example.toml` and set `base_url` plus the model ids. A host with no path gets `/v1` added. Flags and `INTENT_BASE_URL`, `INTENT_GPT`, `INTENT_QWEN`, `INTENT_MINICPM`, and `INTENT_MISTRAL` override the file. The seed is 20261214. Temperature 0.9 will not replay the same text.

The script prints each model call, how long it took, and the running keep count for every label. A pass runs every waiting call for one model before it switches, so LM Studio can keep that model loaded. `reasoning_cap` in `local.toml` stops a checker that reasons for more than that many tokens before the answer. The default is 256. The script retries that call once. The same command resumes. It skips a finished batch file and ignores a leftover temp file. Stop it and start it again with the same flags.

After the run, `notes.md` has the quantization reported by LM Studio, the keep rate per label and per writer, how often each checker disagrees with the writer, and how often the tiebreaker was called. The last section counts lines in `data/train.jsonl` by writer, the per-writer cap, and how many of those lines are hard.

Spot check before any training:

```
uv run --with httpx python intent-classifier/generate.py --sample 30
```

That prints 30 kept lines, shuffled with the same seed, and rewrites `data/train.jsonl` from `data/gen/`.

`--cetiscope PATH` adds a JSONL file of redacted English lines to the holdout. Those lines are excluded from training. They are not in this repo yet.

## Data

| Path | Holds | In git |
| --- | --- | --- |
| `data/gen/` | Raw batches, including rejected lines and every vote. The runner resumes from here. | No |
| `data/train.jsonl` | Kept lines: `text`, `labels`, `lang`, `hard`, `source_model`, `checker_models`, `checker_labels`, `votes`. | After the run |
| `data/test.jsonl` | 39 English lines from the #23 bench (`id`, `text`, `lang`, `expect`, `need`). | Yes |

`need` is `any`, `all`, `either`, `none`, or `cancel`, the same fields the #23 bench uses. A picked `current_time` beside the needed tool is allowed on that bench. Read `expect` together with `need`.

Zip `data/gen/` onto the write-up when you keep a copy. Do not commit it.

## Score

From the repo root, with nomic loaded in LM Studio and `local.toml` filled in:

```
uv run --with httpx --with scikit-learn python intent-classifier/train.py
```

The script embeds every train and test line with the prefix `search_classification: `, drops a train line when its cosine similarity to an earlier train line or to any test line is above 0.95, and fits one logistic regression per label. A 10% holdout of each label picks the regularization strength and the no_tool threshold. It then repeats the fit on the Qwen lines only and the GPT-OSS lines only. `results.md` has the drops, the test scores, and the latency.

## Tests

```
python intent-classifier/test_generate.py
```

The tests cover voting, the writer half cap, resume, and normalized dedupe. They do not call a model.
