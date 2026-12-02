# Move hold line narrating her in the third person

## Question

When a turn moves her (`go_to`, `do`, `come_here`), CetiMind speaks a short hold line while the tools run, from `HOLD_NOTE_ACT`. With the shipped note, "Sit down?" can get the hold "Natsuki shifts in her seat, then starts to slide off the cushion. You know, senpai? Don't keep me waiting all day." and "Walk to the door" can get "Natsuki gets up from her seat. You know, senpai, I was just about to wander over there." (both from `run-gemma-4-e4b/`). The first sentence is a stage direction about herself, spoken aloud and saved to memory.

How often does the move hold line narrate her, with the shipped note (`old`) and with a note that asks for first-person spoken words and rules out narration (`new`)?

## Setup

- **Date:** 2026-12-02.
- **Model:** `google/gemma-4-e4b` in LM Studio at `http://127.0.0.1:9977/v1`, the app's chat model in `settings.toml` that day. Temperature 0.6, thinking off (`reasoning_effort: none`), as the live hold call (`think_hold = "off"`). A first run on `qwen3.5-4b` is kept for reference.
- **Persona:** `natsuki.toml`, with a fixed user name.
- **Harness:** [`harness/bench.py`](harness/bench.py), which builds the hold call with CetiMind's own `hold_messages(..., acting=True)`, swapping only `HOLD_NOTE_ACT`.
- **Lines:** 8 move commands ("Sit down?", "Go to side desk", "Walk to the door", "Follow me", "Come here", "Go to the window", "Go sit at your desk", "Head over to the shelf"), 10 repeats each, per note (80 holds per arm).
- **Flag:** a hold narrates when it starts a sentence with "Natsuki" or "She", says "Natsuki"/"she" before a move verb (slides, gets, stands, walks, and similar), or has an `*asterisk*` action. Every `new` line was also read for her name, "she" or "her": none.

Notes compared:

- `old` (shipped): "Say one short line, in character, that you are about to do it, such as getting up or heading over."
- `new`: "Say one short line to them, in character and in the first person, that you are about to do it, such as saying you will get up or head over. Say only the words you speak aloud: do not describe your movements, and do not narrate yourself by name or as she."

The rest of the note (a few steps, no distance, vary the wording, not done yet, no checking, no question) is the same in both.

## Results

| Note | Narrated, gemma-4-e4b | Narrated, qwen3.5-4b |
| --- | --- | --- |
| old | 16/80 | 0/80 |
| new | 0/80 | 0/80 |

On gemma the difference is significant (Fisher's exact test, two-sided, p ≈ 1.3e-5).

| gemma-4-e4b, by line (old) | Narrated |
| --- | --- |
| Come here | 4/10 |
| Go to the window | 4/10 |
| Go sit at your desk | 3/10 |
| Sit down? | 2/10 |
| Go to side desk | 1/10 |
| Walk to the door | 1/10 |
| Head over to the shelf | 1/10 |
| Follow me | 0/10 |

| gemma-4-e4b | old | new |
| --- | --- | --- |
| Speaks in the first person ("I", "I'm", "I'll") | 71/80 | 67/80 |
| Names herself, or says she or her | 16/80 | 0/80 |
| Asks a question | 11/80 | 2/80 |
| Mean words | 9.6 | 5.9 |
| Distinct lines | 54/80 | 37/80 |

- **The leak is gemma's, and the shipped note causes it.** Asked to say she is about to get up or head over, gemma writes the move as a stage direction one hold in five: "Natsuki slides off the chair.", "Natsuki gets up from her seat.", "Natsuki stands up and moves toward you." qwen3.5-4b never did, so a qwen-only bench would have missed it.
- **The new note stops it.** 0/80 on both models, and no `new` line names her or says she or her. The `new` note forbids exactly what the flag counts (narrating herself by name or as she), so 0/80 mostly shows the model obeys the note. The flag does not score whether a line fits the command. The lines that don't start with "I" are spoken too: "Be right there, senpai."
- **The cost is variety.** The new lines are shorter (5.9 words against 9.6) and repeat more: "Be right there, senpai." came 12 times in 80, and there are 37 distinct lines against 54. They also ask fewer questions, which the note already forbids (2 against 11).

## Runs

- `run-gemma-4-e4b/`: both notes on the app's model. `summary.json` and every reply in `replies.jsonl`.
- `run-qwen3.5-4b/`: both notes on qwen3.5-4b, where neither narrated.
