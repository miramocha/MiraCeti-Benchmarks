# Open hold line and the reply after it

## Question

When `web_search` is the only tool picked, the turn speaks an open hold line (`HOLD_NOTE_OPEN`) that may not promise a lookup. With the shipped note the hold often refuses, such as "Senpai, I don't know the weather there since I haven't checked it myself." (`run2-qwen3.5-4b/`), and the reply after it then gives the weather with no bridge. Two questions:

- **A.** How often does the open hold line refuse or say it doesn't know, with the old note, with a note that adds "Do not say you do not know, do not understand, or cannot help" (`new`), and with a note that asks for a reaction to the topic (`react`)?
- **B.** After the hold, does the reply open with a short correction ("Actually,", "Oh wait,") when the hold refused, and not when it didn't?

## Setup

- **Date:** 2026-11-30.
- **Model:** `qwen3.5-4b` in LM Studio, F16 K/V cache, at `http://127.0.0.1:9977/v1`. Temperature 0.6, thinking off (`reasoning_effort: none`), as in the live settings for the hold and reply rows.
- **Persona:** `natsuki.toml`, with a fixed user name.
- **Harness:** [`harness/bench.py`](harness/bench.py), which builds the prompts with CetiMind's own `hold_messages`, `say_this` and `build_prompt`.
- **Part A:** 8 web questions, 5 repeats each, per note (40 holds per arm). A hold is flagged when it matches the `REFUSE` pattern (don't know, can't tell, no idea, don't have, and similar).
- **Part B:** the weather question with a fixed four-line `web_search` result, after a refusing hold ("Senpai, I don't know what you're talking about.") and after a neutral hold ("Ooh, New York weather, huh? I bet it's chilly."), 10 repeats each. A reply is flagged when it opens with a correction word (`BRIDGE` pattern).
  - `old`: the shipped `say_this` ("Start with what the results show.").
  - `new`: one prompt asks the model to correct only if the hold refused.
  - `gated`: code checks the hold against `REFUSE` and adds the correction instruction only then.
  - `open`: code adds a bridge instruction after every open hold, whatever it said.
- **Runs:** `run-qwen3.5-4b/` (round 1, a narrower `REFUSE` pattern), `run2-qwen3.5-4b/` (round 2, the broader pattern), and `run3-open-qwen3.5-4b/` (Part B only, the `open` arm, with a third brush-off hold).

## Results

| Hold note | Holds flagged, round 1 | Holds flagged, round 2 |
| --- | --- | --- |
| old | 25/40 | 32/40 |
| new | 0/40 | 16/40 |
| react | — | 11/40 |

Round 1's narrow pattern missed "I can't tell you" and "I don't have", so round 1's `new` count of 0 is not a real zero.

CetiMind now ships the `new` sentence in `HOLD_NOTE_OPEN` ("Do not say you do not know, do not understand, or cannot help."). Round 2 shows that wording still refuses 16 of 40 times.

| Reply wording | Bridged after refusing hold | Bridged after neutral hold |
| --- | --- | --- |
| old | 0/10 | 0/10 |
| new (model decides) | 10/10 | 8/10 |
| gated (code decides) | 10/10 | 0/10 |
| open (always, after an open hold) | 10/10 | 9/10 |

The `open` arm (`run3-open-qwen3.5-4b/`) was an intermediate wording. Part C later showed it pulls Japanese replies into English, so the Takeaway recommends `word` instead. Its text: "That line did not answer the question, and the results do. Start with a short in-character turn such as "Actually," or "Oh wait," and then say what the results show." It also ran after a brush-off hold ("New York's weather doesn't matter to me. Just focus on your work, senpai."), where 10/10 replies bridged. The one neutral-hold miss opens with a voice tag and then "Actually,", so in practice all 30 bridged. Two of 30 replies apologise ("Sorry I made you…").

Saying "the results" or "the data" out loud is not new: the shipped `old` wording did it in 17/20 replies, and `open` in 22/30. `harness/analyze.py` recounts these from the saved replies.

How to read the bridge counts: `BRIDGE` matches a reply that opens with a correction word, but also with "oh", "so", "well", "hey", "okay" and similar, so it can count a plain opener as a bridge. `open` quotes "Actually," and "Oh wait,", which `BRIDGE` matches, so its 30/30 measures following the instruction, not how the bridge reads. `gated` is 10/10 and 0/10 by construction: code adds the instruction only when `REFUSE` matched the hold. Part B is one question with fixed holds.

- **The old open hold refuses most of the time.** Typical: "I don't know who won last night since I never follow those games anyway."
- **Neither new note stops it.** `new` moves it to "I can't tell you…" and "I don't have the score…". `react` gives more topic remarks but also brush-offs ("I don't care about movies anyway") and a few made-up answers ("they must be blooming somewhere nearby"). One run of 40 per arm can't tell `new` and `react` apart.
- **The 4B model can't follow the conditional bridge.** Asked to correct only after a refusal, it opened with "Actually," after the neutral hold 8 of 10 times.
- **A bridge decided in code works.** 10/10 after a refusal, 0/10 after a neutral hold.

## Part C: other languages

The same reply after an open hold, with the bridge always on (code decides), in Japanese (「ニューヨークの天気は今どう？」 with a Japanese refusing or neutral hold) and in English. Japanese ran with the reply language unset, as in the live settings, and set to `Japanese`. 10 repeats per cell. "In Japanese" means at least 90% of the letters are kana or kanji, with sound tags removed. "Echo" means the reply repeated a prompt block (`<app_context>`, `<untrusted_data>`).

| Bridge wording | ja, language unset: bridged / in Japanese | ja, language Japanese: bridged / in Japanese | en: bridged | Echo |
| --- | --- | --- | --- | --- |
| none (shipped) | 1/20 / 14/20 | 0/20 / 20/20 | 0/20 (Part B) | 0/40 |
| open: quotes "Actually," / "Oh wait," | 0/20 / 0/20 | 12/20 / 17/20 | 30/30 (Part B) | 0/40 |
| plain: "admits the line above was off" | 6/20 / 9/20 | 14/20 / 19/20 | most, by reading | 5/60 |
| word: "the user's language's word for "actually"" | 3/20 / 3/20 | 19/20 / 19/20 | 20/20 | 1/60 |
| word + "Reply in the same language as the user's message." | 7/20 / 7/20 | 19/20 / 19/20 | 20/20 | 0/60 |
| surprise: "a brief turn of surprise", no examples | 4/20 / 8/20 | 14/20 / 20/20 | 13/20 | 0/60 |

Japanese bridges were matched by a pattern for openers such as 実は, 実際, あ, ごめん, 待って. The pattern is loose: it counts any reply that starts with あ, え, へ or お, so "ありがとう" or "えっと" would count as a bridge. The `none` rows stay at 0 to 1 of 20, so it hasn't produced obvious errors, but it may inflate `plain` and `surprise`. The Echo column comes from `harness/analyze.py`. `plain` bridged in English in most replies by reading, although the pattern missed it, but it dwelt on the hold ("that joke was a bit of a lie") and apologised often.

- **Quoting English words pulls the reply into English.** With the reply language unset, `open` answered all 20 Japanese questions in English.
- **`word` bridges in the reply's language when the language is set.** Its Japanese replies open with 実は or 実際 (19/20) and are in Japanese (19/20). English: 20/20.
- **With the reply language unset, every bridge wording pushes Japanese replies toward English.** The shipped wording kept 14/20 in Japanese. The best bridge arm (`word` + same-language line) kept 7/20.
- Runs: `run4-lang-qwen3.5-4b/` (open, plain), `run5-lang-baseline-qwen3.5-4b/` (none), `run6-wording-qwen3.5-4b/` (word, surprise), `run7-word-lang-qwen3.5-4b/` (word + same-language line).

## Takeaway

All runs are on `qwen3.5-4b`. The app's chat model is now `gemma-4-e4b`, which behaves differently on hold lines (see the move hold-line bench), so these are qwen3.5-4b findings until rerun on gemma-4-e4b.


An open hold never has the answer, so a reply that follows it with search results is always a turn of direction. Gating the bridge in code on "the hold was open and the search ran" covers refusals, brush-offs and guesses alike, with no refusal pattern to maintain. A closed hold ("let me check") keeps the shipped wording.

The wording should not quote English words. `word` is the best tested: it works in English and in Japanese with the reply language set. With the reply language unset, a non-English user gets more English replies than today, so the bridge is not language-safe in that case.
