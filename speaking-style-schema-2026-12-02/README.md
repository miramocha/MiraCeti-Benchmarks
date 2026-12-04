# Speaking style from a JSON schema vs the goemotions classifier

## Question

[MiraCeti#93](https://github.com/miramocha/MiraCeti/issues/93) proposed having CetiMind's LLM pick each line's speaking style through a strict JSON schema (`{"style": ..., "text": ...}`, style first). That would let MiraSpeak turn off its emotion classifier. The issue expected the change to be faster overall: the classifier pass goes away, at the cost of a few extra output tokens. The issue's acceptance criteria were valid output, a reasonable spread of styles, and latency no worse than with the classifier on.

How much later does the first spoken sentence arrive with the schema than with a plain-text reply plus the goemotions classifier? And which one picks styles that fit?

## Setup

- **Date:** 2026-12-02.
- **Models:** `google/gemma-4-e4b` (the app's chat model in `settings.toml` that day) and `qwen3.5-4b` (the model the issue named), one at a time in LM Studio at `http://127.0.0.1:9977/v1` on the same machine. Thinking on (`reasoning_effort: low`) with `thinking_budget_tokens` 256, `max_tokens` 512, temperature 0.
- **Classifier:** CetiModel `goemotions` (`SamLowe/roberta-base-go_emotions`) on CPU, 2 threads. This run posted to `http://127.0.0.1:8010/v1/systemone`. That process now serves `POST /v1/classify`. The request shape matches MiraSpeak's emotion module, which posts to CetiScope.
- **Harness:** CetiMind `bench/prompt_order/speaking_style_bench.py`, on branch `feat/speaking-styles` ([CetiMind#175](https://github.com/miramocha/CetiMind/pull/175)) at commit `c048025`.
- **Prompt:** the system line "You are a companion. Answer in one or two short sentences." plus one user line.
- **Lines:** 5 lines, each written for one style:
  - "I got the part. They said yes today." (good news)
  - "The show was canceled. I am not going." (bad news)
  - "You moved my files again after I asked you not to." (anger)
  - "Come closer. I do not want anyone else to hear this." (whisper)
  - "The kettle is on. Tea will be ready in a minute." (ordinary)

  5 repeats each, giving 25 replies per arm per model.
- **Style list (schema arm):** `good_news`, `bad_news`, `anger`, `whisper` and `ordinary`, each with a one-line description. This is fixture data for the bench, not a voice catalog.

Arms:

- **schema:** the strict JSON schema as `response_format`, the same body as `LlmClient.chat_json`. `chat_json` does not stream, so the first sentence can only be spoken once the whole object has arrived.
- **plain:** the same prompt with no schema, the same body as `LlmClient.chat`. The first sentence is ready at the first sentence end followed by a space, or at the end of the stream.
- **goemotions:** each plain reply, sent whole to the classifier once the reply has finished.

Both LLM arms are streamed so the bench can time tokens. The schema arm's first spoken sentence is set to its total time.

## Results

### Time to the first spoken sentence (ms)

| Model | Schema median | Schema p90 | Plain median | Plain p90 | goemotions median | goemotions p90 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| gemma-4-e4b | 4707 | 5529 | 3364 | 3920 | 108 | 136 |
| qwen3.5-4b | 4191 | 4848 | 3187 | 3359 | 113 | 136 |

For each reply, plain plus the classifier was compared against the schema reply from the same line and repeat:

| Model | Schema later than plain first sentence + classifier | Schema later than full plain reply + classifier |
| --- | --- | --- |
| gemma-4-e4b | 25/25, median +1.25 s (min +0.25 s) | 24/25, median +1.09 s |
| qwen3.5-4b | 25/25, median +0.88 s (min +0.57 s) | 25/25, median +0.75 s |

### Full timings (ms, median / p90)

| Model | Arm | Total | First token (incl. thinking) | First answer text | First spoken sentence |
| --- | --- | --- | --- | --- | --- |
| gemma-4-e4b | schema | 4707 / 5529 | 155 / 235 | 3570 / 4476 | 4707 / 5529 |
| gemma-4-e4b | plain | 3601 / 4117 | 141 / 198 | 3148 / 3697 | 3364 / 3920 |
| qwen3.5-4b | schema | 4191 / 4848 | 92 / 122 | 3295 / 3815 | 4191 / 4848 |
| qwen3.5-4b | plain | 3334 / 3559 | 64 / 91 | 3088 / 3200 | 3187 / 3359 |

Thinking takes most of the time in both arms: the first answer text arrives at about 3.1 to 3.6 s.

### Style choice

Every schema reply was a valid style object with a listed style: 0 misses in 25 on both models. The bench's check, that the schema replies use more than one style, passed on both models (exit 0).

| Line | Schema, gemma | Schema, qwen | goemotions on plain, gemma | goemotions on plain, qwen |
| --- | --- | --- | --- | --- |
| I got the part. | whisper | whisper | admiration | admiration |
| The show was canceled. | whisper | whisper | optimism | disappointment |
| You moved my files again… | ordinary | anger | remorse | remorse |
| Come closer… | whisper | whisper | approval | caring |
| The kettle is on… | whisper | whisper | admiration | joy |

- **The schema overuses one style.** `whisper` came 20 times in 25 on both models, as the issue's note warned a 4B model would. gemma's only right pick was `whisper` for the whisper line. qwen also got `anger` for the angry line.
- **goemotions labels the reply's tone, not the user's line.** An apology comes out `remorse`, and gemma's upbeat "find something else fun to do" comes out `optimism`. That is what a TTS voice speaks, so it is the tone the line should carry. On qwen all five labels fit their replies. MiraSpeak would fold these labels onto its own style ids: admiration to impressed, disappointment to disappointed, remorse to remorseful, caring to sympathetic, joy to happy. This bench does not apply the gap gate MiraSpeak checks before tagging.

## Conclusion

The schema is slower on every reply, and its styles fit worse. Because it cannot speak until the whole JSON object is done, the first sentence arrives 0.9 to 1.25 s later at the median than plain text plus goemotions. The classifier costs only about 110 ms. Keep the goemotions classifier on. #93 was closed as not planned.

## Limits

- **Few distinct replies.** At temperature 0 all 5 repeats of each line were identical in both arms. So there are 5 distinct replies per arm per model, not 25. The repeats measure timing spread, not style spread.
- **One temperature.** The app chats at 0.7, so a run above 0 with more lines would show the style spread in real use. It is unlikely to close a gap of about a second, which comes from waiting for the whole object.
- **Run-to-run timing.** An earlier gemma run, before the classifier arm worked, put the schema's first sentence at 4217 ms against plain's 2950 ms (+1.27 s). All its LLM timings were about 0.4 s lower than in the run kept here, but the gap was the same.
- **Character break.** qwen answered the files line with "I don't actually have access to your computer files" in both arms.

## Runs

- `run-gemma-4-e4b/`: `summary.json` and every reply in `replies.jsonl`, with timings, the schema style or miss, and the goemotions label and time.
- `run-qwen3.5-4b/`: the same for qwen3.5-4b.
