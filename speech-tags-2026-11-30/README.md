# Invented speech tags in chat replies

## Question

The persona card lists five speech tags (`[laughter]`, `[coughing]`, `[throat_clearing]`, `[breathing]`, `[sighing]`), and the prompt says to use only those. Replies have started to use other bracketed tags again, such as `[smiling]`. How often does that happen, and does any prompt wording or earlier history change it?

## Setup

- **Date:** 2026-11-30.
- **Model:** `qwen3.5-4b` in LM Studio, F16 K/V cache, at `http://127.0.0.1:9977/v1`. Temperature 0.6, thinking off (`reasoning_effort: none`), as in the live settings.
- **Persona:** `natsuki.toml`, with a fixed user name.
- **Harness:** [`harness/bench.py`](harness/bench.py). Each turn is built with CetiMind's `build_prompt`: a plain chat turn with no tools. 12 small-talk lines, 5 repeats each, so 60 replies per cell. A reply counts as invented when it has a bracketed tag that is not on the card's list. The saved runs compared tags lowercased only; the harness now also treats spaces and hyphens as underscores, so `[throat clearing]` matches `throat_clearing`. Recounting the saved replies that way changes no cell.
- **Arms**, all variations of the `SPEECH_TAG_NOTE` line in the system message:
  - `current`: as shipped. "Use only these speech tags, and put each tag before the punctuation of that sentence: …"
  - `noinvent`: adds "Do not invent other tags." The card had "Do not invent tags." for a day. It was then removed, out of concern that naming the thing to avoid would prime it (the pink elephant effect). No bench of that change was found in this repo or in CetiMind.
  - `sounds`: adds "Each tag is a sound the voice makes. Never put a facial expression, a gesture, or an action in brackets."
- **History:**
  - `clean`: no earlier lines.
  - `tainted`: two earlier assistant lines, one opening with `[smiling]`. CetiMind strips only listed tags before storing a reply and before putting it back into history, so an invented tag stays there.
- **Runs:** `run-qwen3.5-4b/` (current, noinvent) and `run-sounds-qwen3.5-4b/` (sounds).

## Results

| Note | Clean history | Tainted history |
| --- | --- | --- |
| current | 14/60 | 41/60 |
| noinvent | 16/60 | 41/60 |
| sounds | 15/60 | 37/60 |

Every reply in every cell used at least one tag.

- **Adding "Do not invent" back doesn't help.** 16/60 against 14/60 with clean history is within noise, so this run neither confirms nor rules out a pink elephant effect. Either way, the sentence isn't worth adding back.
- **About 1 reply in 4 invents a tag with clean history, and the wording doesn't change that.** The most common are `[smiling]`, `[smile]`, `[smug]`, `[smug grin]` and `[exhausted sigh]`.
- **History with an invented tag roughly triples the rate.** The `tainted` arm adds two earlier lines and the invented tag at once, so this run can't separate "any history" from "an invented tag in history". A history arm with the same two lines using only listed tags would. With `[smiling]` two lines back, 37 to 41 of 60 replies invent one, mostly by copying `[smiling]` (21 to 26 times per cell).
- **This loop can happen in the app.** Stored lines keep unlisted tags, so one invented tag can seed the next.

## Persona or model?

The same bench with Ceti (`ceti.toml`: "Warm, brief, and direct."), `current` note only. Ceti's card has no speech tags, so it ran once with Natsuki's five tags added (`--tags`) and once as is. Runs: `run-ceti-tags-qwen3.5-4b/`, `run-ceti-notags-qwen3.5-4b/`.

| | Natsuki, clean | Ceti with tags, clean | Ceti with tags, tainted | Ceti, no tags |
| --- | --- | --- | --- | --- |
| Replies with an invented tag | 14/60 | 24/60 | 10/60 | 0/60 |
| Replies with any tag | 60/60 | 55/60 | 43/60 | 0/60 |

Invented tags, clean history:

- **Natsuki:** smiling 6, smile 3, exhausted sigh 2, smug 2, laughing 1, smug smirk 1.
- **Ceti:** smile 8, smiling 7, greeting 2, exhausted sigh 2, laughing 2, and one each of exhaustion, heavy breathing, soft chuckle, deep breath.

- **The invented words are mostly the same for both cards.** `[smile]`/`[smiling]`, `[exhausted sigh]` and `[laughing]` lead for both. Smug variants show up for Natsuki on clean history and for Ceti only on the "tease me" line in tainted history. That points to the model, not the persona, as the source of the words.
- **The tainted history works differently for Ceti.** It invented fewer tags (10/60) and used fewer tags overall. The tainted lines are written in Natsuki's voice ("senpai"), which probably clashes with Ceti's card, so this cell says little about Ceti.
- **No tag list, no brackets.** Ceti as is wrote no bracket in 60 replies. Invented tags only come with a tag note, so aliases only matter for a card that lists tags.

## Takeaway

All runs are on `qwen3.5-4b`; the app's chat model is now `gemma-4-e4b`, so these are qwen3.5-4b findings until rerun.


A prompt line won't hold this on a 4B model. The fix belongs in code. Remove bracketed tags that aren't on the card's list from each reply before it is shown, spoken and stored. Also remove them from history when the prompt is built, so old lines can't seed new ones.
