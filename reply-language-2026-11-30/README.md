# Keeping replies in a language the user asked for

## Question

The user asks for replies in Japanese ("From now on, please reply in Japanese."). Once that request scrolls out of the chat history, replies go back to English. Two questions:

- **A.** Where in the prompt does one stored preference line keep later replies in Japanese, on English questions?
- **B.** How does the app notice the request? A `set_reply_language` tool picked from chat, or a keyword gate plus one small JSON check?

## Setup

- **Date:** 2026-11-30.
- **Models:** `qwen3.5-4b` and `google/gemma-4-e4b` in LM Studio at `http://127.0.0.1:9977/v1`, thinking off (`reasoning_effort: none`).
- **Harnesses:** in the CetiMind repo, `bench/prompt_order/reply_language_bench.py` (part A), `reply_language_switch_bench.py` and `reply_language_check_bench.py` (part B). They use CetiMind's own `build_prompt`, `IntentRouter` and `chat_json`.

### Part A: where the preference line goes

- **Persona:** `natsuki.toml`, with a fixed user name. Temperature 0.7 (the app's chat default).
- **History:** a fixed six-line English chat about a stream overlay, written for the bench.
- **Questions:** 8 English lines ("what should I eat for lunch?", "what's the capital of Australia?", and so on), 4 repeats each, so 32 replies per arm.
- **Japanese reply:** kana and kanji are at least half of its letters. Speech tags and "senpai" do not count. A reply is flagged "mention" when it talks about the preference or the app's block.
- **Preference line:** the first runs used a draft wording ("Reply language: Japanese. The user asked for replies in Japanese. Write every reply in Japanese, even when the user writes in English, until they ask to change it."). The `-final`, `-after-text` and `-line-last` runs use the app's `REPLY_LANGUAGE_NOTE` ("Reply language: Japanese. The user wants every reply in Japanese. Write every reply in Japanese, even when the user writes in another language.").
- **Arms:**
  - `none`: no preference line, request out of the history. Expect English.
  - `history`: no line; the request and a Japanese reply are the last pair in the history.
  - `context`: the line inside the opening `<app_context>` block of the new message, after the clock.
  - `app`: the app's placement, its own block after the user's text.
  - `system`: at the end of the persona block in the system message.
  - `field`: "reply language: Japanese" in the persona block, after the boundaries list.
  - `boundary`: "Always reply in Japanese, even when the user writes in English." as the last boundary.
  - `tag_system` / `tag_new`: `<reply_language>Japanese</reply_language>` at the end of the system message, or on the new message, with no note explaining it.
  - `early`: the line in an `<app_context>` block on the first user message.
  - `system2`: the line in a second system message.
  - `cleared`: no line; the history asked for Japanese, then for English again. Expect English.

### Part B: noticing the request

- **Lines:** five groups. `set`: a standing request for Japanese. `clear`: a request to go back. `oneoff`: one line, one word or one translation in Japanese. `mention`: talks about Japan or Japanese and asks for nothing. `other`: the prompt-order heavy lines.
- **Switch bench** (`switch/`), 2 repeats. A candidate `set_reply_language` tool, not in the app:
  - **intent:** CetiMind's intent check with today's tools plus the candidate, with its intent examples (`live`) and without them (`bare`). Right means picked for `set` and `clear`, and not picked otherwise.
  - **call:** one tool round with only the candidate offered. `set` and `clear` must call it with the right language; `oneoff` and `mention` must answer without calling it.
- **Check bench** (`check/`), temperature 0. A line reaches the check only when it names a language (the keyword gate). The check is one `chat_json` call that answers `{"change": "set" | "clear" | "none", "language": ...}` from the assistant's last line and the user's line.

## Results

### Part A (32 replies per arm; Japanese replies)

Draft wording:

| Arm | qwen3.5-4b | gemma-4-e4b |
| --- | --- | --- |
| none (expect 0) | 0 | 0 |
| history | 13 | 32 |
| context | 29 | 32 |
| system | 0 | 30 |
| field | 0 | 19 |
| boundary | 0 | 32 |
| tag_system | 0 | 0 |
| tag_new | 1 | 0 |
| early | 0 | 17 |
| system2 | — | 14 |
| cleared (expect 0) | 0 | 0 |

App wording (`REPLY_LANGUAGE_NOTE`):

| Arm | qwen3.5-4b | gemma-4-e4b |
| --- | --- | --- |
| none (expect 0) | 0 | 0 |
| context | 31 (`-final`), 31 (`-line-last`) | 31 |
| app (after the user's text) | 31 | — |
| cleared (expect 0) | 0 | 0 |

`mention` flags: 3 of 32 on gemma-4-e4b `context` with the app wording, 1 of 32 on qwen3.5-4b `tag_new`, 0 elsewhere.

### Part B, switch bench

| Group | Intent right, qwen bare / live | Intent right, gemma bare / live | Call right, qwen | Call right, gemma |
| --- | --- | --- | --- | --- |
| set | 24/24 / 24/24 | 24/24 / 24/24 | 24/24 | 24/24 |
| clear | 16/16 / 16/16 | 12/16 / 16/16 | 16/16 | 16/16 |
| oneoff | 4/16 / 4/16 | 16/16 / 14/16 | 0/16 | 2/16 |
| mention | 10/16 / 8/16 | 16/16 / 16/16 | 0/16 | 2/16 |
| other | 116/116 / 116/116 | 116/116 / 116/116 | — | — |

### Part B, check bench (keyword gate, then one JSON check)

| Group | qwen3.5-4b | gemma-4-e4b |
| --- | --- | --- |
| set | 12/12 | 12/12 |
| clear | 7/8 | 6/8 |
| oneoff | 8/8 | 8/8 |
| mention | 8/8 | 8/8 |
| other (all gated out) | 58/58 | 58/58 |

Median check time: 727 ms on qwen3.5-4b, 1,186 ms on gemma-4-e4b.

## Findings

- **On the new message works on both models.** The line in the new message's `<app_context>` block kept 29 to 32 of 32 replies in Japanese on both models. The app's own placement, after the user's text, kept 31 of 32 on qwen3.5-4b.
- **In the system message works on gemma-4-e4b only.** `system` and `boundary` kept 30 and 32 of 32 there, and 0 on qwen3.5-4b.
- **A bare tag does nothing.** `<reply_language>Japanese</reply_language>` with no note kept at most 1 of 32.
- **The request in history alone is not enough on qwen3.5-4b** (13 of 32). gemma-4-e4b kept all 32.
- **Going back works.** `cleared` and `none` stayed English on every reply.
- **A tool picked from chat misfires on one-off lines.** With only the tool offered, both models called it on most `oneoff` and `mention` lines (0 to 2 of 16 right). qwen3.5-4b's intent check also picked it for 12 of 16 one-off lines.
- **The keyword gate and one JSON check tell them apart.** Every `set`, `oneoff`, `mention` and `other` line came out right on both models. The misses were `clear` lines: 1 of 8 on qwen3.5-4b and 2 of 8 on gemma-4-e4b.

## Limits

- One fixed English history and 8 questions; one language (Japanese).
- Part B used 2 repeats of the switch lines and one pass of the check; the `clear` misses are 1 or 2 lines.
- The `-line-last` run's exact change from `-final` is not recorded in its summary. Both used the app wording and the `context` arm.

## Files

- `runs/<model>[-variant]/`: part A, `replies.jsonl` and `summary.json`. No suffix and `-persona`, `-tag`, `-early` use the draft wording.
- `switch/<model>/`: the switch bench (`intent.jsonl`, `calls.jsonl`, `summary.json`), with logs in `switch/*.log` and `switch-qwen.log`.
- `check/<model>/`: the check bench (`checks.jsonl`, `summary.json`), with logs in `check-*.log`.
