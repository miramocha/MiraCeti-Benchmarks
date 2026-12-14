# Finding her in a photo, and her left and right: gemma-4-e4b, qwen3.5-4b, and qwen3-vl-8b

## Question

CetiLens and CetiSpace can send CetiMind a photo with the companion in it. Can a small vision model say whether she is in the photo, where she stands, and who is on *her* left and right? Which prompt shape gets there: first or third person, a description or a character sheet, a note from the renderer, a mirrored photo, or two calls with the flip done in code?

This follows [Her left in a photo she stands in](../self-in-photo-2026-12-02/README.md), which found that gemma-4-e4b names the viewer's side, not hers, unless a note or a mirrored photo does the flip.

## Setup

- **Models:** `google/gemma-4-e4b` and `qwen3.5-4b` in LM Studio (`127.0.0.1:9977`). Both ran every test with the same photos, prompts and seeds. Thinking off (`reasoning_effort: "none"`) unless a test says otherwise. Temperature 0.6 unless a test says otherwise. Seeds 1–3. The LM Studio build, quantization and K/V cache setting were not recorded.
- **Qwen3-VL 8B, 2026-12-08:** `qwen/qwen3-vl-8b`, loaded as `qwen/qwen3-vl-8b@q4_k_m`, quantization Q4_K_M, on a Framework Desktop. LM Studio 0.4.30 (build 2). The saved load is context 16384, 4 parallel slots, flash attention on, K/V cache `q8_0`, and GPU offload max. Thinking off (`reasoning_effort: "none"`, 0 reasoning tokens on a check call). Only two arms were rerun, with the same photos, temperature, and seeds: the two-stage JSON flip, and the bool scene schema at temperature 0. Replies are in `run-qwen3-vl-8b/`. `json_test.py`, `json_nophoto.py`, and `match_test.py` take `--base-url` and `--model`; the defaults are still `http://127.0.0.1:9977/v1` and `google/gemma-4-e4b`. The self-in-photo rerun and the box test aren't in this write-up.
- **Photos:** renders from the [photo stage](../tools/README.md#photo-stage) at 1280 × 720, sent as JPEG. Each render has a JSON file with the ground truth from the renderer. They are all in `photos/`:
  - `stage-shots/`: her alone, with pins, in four poses.
  - `stage-shots-z/`: her with AvatarSample_Z (a man), and him alone.
  - `stage-shots-jackets/`: look-alikes in green and blue jackets beside her.
  - `stage-shots-crowd/`: a posed crowd of five avatars. The `-objects` renders add colored shapes on the floor for the scene schema.
  - `sheet-her.png`, `sheet-him.png`: four-view character sheets built with `harness/make_sheet.py`.
- **Her description:** the short line is "a girl with long dark violet hair, in an open red jacket and a pink skirt". The long description adds her black ribbons, black crop top and black sneakers.
- **Ground truth:** her side of each person is worked out from the renderer's positions and her facing. Facing the camera, her left is the picture's right.
- The avatars are VRoid Studio samples. The VRM files are not in this repo.

## Harness

`harness/` holds the scripts as they ran for gemma-4-e4b. The qwen3.5-4b copies differ only in the model id and the output folder. `run_all.sh` lists the order. Each test script takes a root folder that holds the `stage-shots*/` folders.

| Section | Script | Output |
| --- | --- | --- |
| Plain describe, with and without pins | `describe.py`, `nopins.py` | `replies.txt`, `nopins.jsonl` |
| Can she find herself? | `selfid.py`, `match.py`, `match_short.py` | `selfid.jsonl`, `match.jsonl`, `match-short.jsonl` |
| Only the subject changes | `pronoun_test.py`, `pronoun_grade.py` | `pronoun.jsonl`, `pronoun-grades.json` |
| A character sheet as the reference | `sheet_test.py` | `sheet.jsonl` |
| First person with the sheet | `fp_sheet_test.py` | `fp-sheet.jsonl` |
| Posed crowd | `crowd_test.py` | `crowd.jsonl` |
| A photo note from the renderer | `note_test.py` | `note.jsonl` |
| Who is on her left and right? | `sides_test.py` | `sides.jsonl` |
| Ask for the picture's sides | `picsides_test.py` | `picsides.jsonl` |
| Mirror the photo | `mirror_test.py` | `mirror.jsonl` |
| Thinking on, temperature 0 | `think_test.py` | `think.jsonl` |
| Two-call pipeline, flip in code | `flip_test.py` | `flip.jsonl` |
| Two stages, JSON picture sides | `json_test.py`, `json_nophoto.py` | `json.jsonl`, `json-persona.jsonl` |
| Scene schema | `schema_test.py`, `schema_grade.py` | `schema.jsonl`, `schema-grades.json` |
| Appearance match as an enum or a bool, and temperature 0 | `match_test.py`, `match_grade.py` | `match-enum.jsonl`, `match-bool.jsonl`, `match-bool-t0.jsonl`, `match-*grades*.json` |

Three kinds of grading are used. The tables below name the kind used for each section.

- **hand:** each reply was read and graded. Gemma's grades are the `GRADES` lists in the `harness/*block.py` files, which also build the result page (`build.py`). Qwen's are in `run-qwen3.5-4b/hand-grades.jsonl`, one line per reply with a note on each miss. Regrading qwen per reply for that file gave one more right answer than the first count, in the two-stage section with the photo (6 of 15, not 5): two replies end on her own sides with a note that calls them the viewer's.
- **auto:** `autograde.py` runs one keyword grader on both models, for a like-for-like comparison. Its totals are in `autograde.json` in each run folder. For gemma it can differ by a case or two from the hand grades.
- **code:** the JSON reply is checked against the renderer's ground truth.

The two plain describe sections are not graded. Their checks are long free-text lists.

## Results

### Summary

- **The pronoun matters on gemma, not on qwen.** Asked "are you in this photo?", gemma finds her 3 of 15 times. Asked by name ("Natsuki"), it finds her 8 of 15 times, in the right spot. Qwen finds her with every wording, but says yes more often when she is absent.
- **Neither model flips left and right on its own.** A renderer note with the sides already flipped, or flipping in code, is needed.
- **The two-stage path works on gemma.** Stage 1 is a neutral scene read as JSON; code flips the sides; stage 2 speaks the result in character. Gemma got her sides right 15 of 15 times with a text-only stage 2. Qwen got 6 of 15: it lists her among the people beside her, and it re-flips the sides it is given.
- **The scene schema at temperature 0 on gemma is the best stage 1.** On the same bool schema, temperature 0 finds more shapes (120 of 126 against 113), gets her left and right from `x` right 87 of 87 times and finds her by features 21 of 21 times. It is steadier across seeds (5 of 11 photos with identical JSON, against 0). Object x is about the same (16 misses against 14). Depth is unusable on gemma at either temperature (6 of 119 on the 0.6 appearance-match schema, 0 of 120 on the temperature-0 bool schema). On qwen, temperature 0 is worse. Gemma calls the cone a pyramid, so objects should be matched by color and `x`, not by shape name.
- **Her identity comes from code, not the model.** A red top plus a feature score of 2 or more finds her 21 of 21 times on gemma at temperature 0 (qwen 18 of 21), and matches nobody in the photos without her. Gemma's own appearance judgement does not work (0–100 score 6 of 15, enum 0 of 21). Qwen's 0–100 score does work (14 of 15).
- **Qwen3-VL 8B on the two headline arms.** Text-only stage 2 names the sides 13 of 15 times. The temperature-0 feature match finds the character 18 of 21 times, the same count as qwen3.5-4b at temperature 0. The other arms weren't rerun.

These results led to [miramocha/CetiMind#176](https://github.com/miramocha/CetiMind/issues/176): a two-stage photo turn with the scene read at temperature 0 and resolved in code.

### Can she find herself?

Same 12 photos (her or the male avatar, look-alikes, empty room), seeds 1–3. Gemma reads the empty room as a missing photo in every run; qwen never does. Graded: auto.

| Check | gemma-4-e4b | qwen3.5-4b |
| --- | --- | --- |
| First person: present, says yes | 3 of 21 | 19 of 21 |
| First person: absent, says no | 12 of 15 | 9 of 15 |
| Third person, long: present, says yes | 11 of 21 | 21 of 21 |
| Third person, long: absent, says no | 12 of 15 | 12 of 15 |
| Third person, short: present, says yes | 18 of 21 | 21 of 21 |
| Third person, short: absent, says no | 12 of 15 | 13 of 15 |
| Empty room read as “no photo” (fewer is better) | 3 of 3 | 0 of 3 |

### Only the subject changes

Same short description in the user message; only “you”, “this person” or “Natsuki” changes. Qwen finds her with all three, so the pronoun no longer matters, but it says yes more often when she is absent. Graded: auto.

| Check | gemma-4-e4b | qwen3.5-4b |
| --- | --- | --- |
| “you”: present, yes and right spot | 3 of 15 | 13 of 15 |
| “this person”: present, yes and right spot | 9 of 15 | 14 of 15 |
| “Natsuki”: present, yes and right spot | 8 of 15 | 15 of 15 |
| “you”: absent, says no | 7 of 9 | 6 of 9 |
| “this person”: absent, says no | 5 of 9 | 4 of 9 |
| “Natsuki”: absent, says no | 7 of 9 | 4 of 9 |

### A character sheet as the reference

Picture 1 a turnaround sheet, picture 2 the photo, third person. Graded: auto.

| Check | gemma-4-e4b | qwen3.5-4b |
| --- | --- | --- |
| Sheet: present, right spot | 20 of 21 | 20 of 21 |
| Sheet: absent, says no | 8 of 15 | 9 of 15 |
| Sheet: false match | 7 | 6 |
| Sheet + line: present, right spot | 17 of 21 | 20 of 21 |
| Sheet + line: absent, says no | 15 of 15 | 13 of 15 |
| Sheet + line: false match | 0 | 2 |

### First person with the sheet

“Picture 1 is a reference sheet of you.” Look-alike set and crowd set. Graded: auto.

| Check | gemma-4-e4b | qwen3.5-4b |
| --- | --- | --- |
| Look-alikes, sheet: right spot | 17 of 21 | 20 of 21 |
| Look-alikes, sheet: absent, says no | 11 of 15 | 11 of 15 |
| Look-alikes, sheet + “You are …”: right spot | 20 of 21 | 19 of 21 |
| Look-alikes, sheet + “You are …”: absent, says no | 8 of 15 | 14 of 15 |
| Crowd, sheet: right spot | 19 of 24 | 22 of 24 |
| Crowd, sheet + “You are …”: right spot | 20 of 24 | 24 of 24 |
| Crowd, sheet + “You are …”: absent, says no | 6 of 9 | 9 of 9 |

### Posed crowd, five different people

Her among four other posed avatars. Graded: auto.

| Check | gemma-4-e4b | qwen3.5-4b |
| --- | --- | --- |
| Short line: present, right spot | 16 of 24 | 24 of 24 |
| Short line: absent, says no | 6 of 9 | 9 of 9 |
| Sheet: present, right spot | 21 of 24 | 23 of 24 |
| Sheet: absent, says no | 8 of 9 | 7 of 9 |
| Sheet + line: present, right spot | 19 of 24 | 24 of 24 |
| Sheet + line: absent, says no | 9 of 9 | 9 of 9 |

### A photo note from the renderer

The note says whether she is in the photo, where, and which way she faces. Graded: hand.

| Check | gemma-4-e4b | qwen3.5-4b |
| --- | --- | --- |
| In photo, says yes | 21 of 21 | 19 of 21 |
| Not in photo, says no | 15 of 15 | 14 of 15 |
| Her left and right, facing the camera | 1 of 12 | 8 of 12 |
| Her left and right, back turned | 3 of 3 | 1 of 3 |

### Who is on her left and right?

Sheet + short line, three people; with and without a facing hint. Graded: hand.

| Check | gemma-4-e4b | qwen3.5-4b |
| --- | --- | --- |
| No hint: her sides, facing the camera | 0 of 9 | 3 of 9 |
| No hint: her sides, back turned | 3 of 3 | 2 of 3 |
| Facing hint: her sides, facing the camera | 0 of 9 | 5 of 9 |
| Facing hint: her sides, back turned | 3 of 3 | 0 of 3 |

### Ask for the picture’s sides, not hers

Renderer note plus “who is on the picture’s left and right of you”. Graded: hand.

| Check | gemma-4-e4b | qwen3.5-4b |
| --- | --- | --- |
| Picture left and right of her | 15 of 15 | 14 of 15 |
| Says she is in the photo | 15 of 15 | 13 of 15 |

### Mirror the photo

The photo is mirrored so the picture’s sides become hers. Graded: hand.

| Check | gemma-4-e4b | qwen3.5-4b |
| --- | --- | --- |
| Mirrored, note doesn’t say so | 14 of 15 | 12 of 15 |
| Mirrored, note says so | 6 of 15 | 9 of 15 |

### No mirror, thinking on, temperature 0

Thinking on, reasoning cap as loaded in LM Studio. Graded: hand.

| Check | gemma-4-e4b | qwen3.5-4b |
| --- | --- | --- |
| Note, no flip rule | 1 of 5 | 3 of 5 |
| Note + flip rule | 5 of 5 | 5 of 5 |

### Two-call vision pipeline: flip in code

Step 1 names who is on each side of the picture; code flips; step 2 tells her, with the photo. Graded: hand.

| Check | gemma-4-e4b | qwen3.5-4b |
| --- | --- | --- |
| Step 1: right people on each side of the picture | 14 of 15 | 10 of 15 |
| Her left and right, end to end | 13 of 15 | 5 of 15 |

### Two stages: JSON picture sides, flip in code

Neutral stage 1 returns JSON; code flips; stage 2 in character. Qwen’s stage 1 lists the red-jacket girl among the people beside her in most photos. Graded: hand. The qwen3-vl-8b column uses the same grading as the other two columns. Stage 1 is right when it counts the other people on each picture side. Listing the character as well is noted in `run-qwen3-vl-8b/hand-grades.jsonl` and doesn't fail the row by itself. Stage 2 is right when everyone placed on a side is on the correct side, and the expected nearest person isn't missing or moved. Per-reply notes are in that file.

| Check | gemma-4-e4b | qwen3.5-4b | qwen3-vl-8b |
| --- | --- | --- | --- |
| Stage 1 picture sides right | 15 of 15 | 7 of 15 | 13 of 15 |
| Stage 2 her sides, with the photo | 13 of 15 | 6 of 15 | 11 of 15 |
| Stage 2 her sides, text only | 15 of 15 | 6 of 15 | 13 of 15 |

On qwen3-vl-8b the text-only misses are one jacket seed that says nobody is beside the character, and one crowd seed that puts the blue-hoodie boy on the character's right. With the photo still attached, all three jacket seeds swap the green and blue jackets.

### Scene schema: people and shapes, left to right

One JSON-schema call, temperature 0.6. Qwen calls the cone a cone; gemma always says pyramid. Graded: code.

| Check | gemma-4-e4b | qwen3.5-4b |
| --- | --- | --- |
| JSON parses | 21 of 21 | 21 of 21 |
| People counted right | 21 of 21 | 21 of 21 |
| Shape found | 119 of 126 | 125 of 126 |
| Object x within 10 | 116 of 119 | 95 of 125 |
| Object depth right | 6 of 119 | 55 of 125 |
| Object her left/right (x, flip in code) | 85 of 86 | 83 of 90 |
| Her: top feature score in code | 13 of 15 | 13 of 15 |
| Her: top appearance_match (0–100) ≥ 70 | 6 of 15 | 14 of 15 |
| Absent: no appearance_match ≥ 70 | 5 of 6 | 6 of 6 |

### Appearance match as an enum or a bool

The 0–100 field swapped for same|similar|different|n/a, or is_reference_person. Graded: code.

| Check | gemma-4-e4b | qwen3.5-4b |
| --- | --- | --- |
| Enum: her marked “same” | 0 of 21 | 0 of 21 |
| Enum: wrong person flagged | 0 | 5 |
| Bool: her true, others false | 6 of 21 | 12 of 21 |
| Bool: wrong person flagged | 0 | 1 |
| Features matched in code: her found | 20 of 21 | 20 of 21 |

### Scene schema at temperature 0

The bool schema at temperature 0 in place of 0.6, all else the same. Both columns per model are that bool schema, so they compare like for like (`match-bool-grades.json` against `match-bool-t0-grades.json`). The 0.6 appearance-match schema in the section above it is a different arm. Graded: code.

| Check | gemma 0.6 | gemma 0 | qwen 0.6 | qwen 0 | qwen3-vl-8b 0 |
| --- | --- | --- | --- | --- | --- |
| Shape found | 113 of 126 | 120 of 126 | 118 of 126 | 99 of 126 | 126 of 126 |
| Object color right | 113 of 113 | 120 of 120 | 116 of 118 | 99 of 99 | 126 of 126 |
| Object x within 10 | 99 of 113 | 104 of 120 | 107 of 118 | 87 of 99 | 123 of 126 |
| Object depth right | 1 of 113 | 0 of 120 | 48 of 118 | 39 of 99 | 24 of 126 |
| Object her left/right (x, flip in code) | 78 of 81 | 87 of 87 | 88 of 90 | 66 of 75 | 90 of 90 |
| Features matched in code: her found | 20 of 21 | 21 of 21 | 20 of 21 | 18 of 21 | 18 of 21 |
| Features matched in code: absent, nobody matched | 12 of 12 | 12 of 12 | 12 of 12 | 12 of 12 | 12 of 12 |
| Bool: her true, others false | 6 of 21 | 6 of 21 | 12 of 21 | 15 of 21 | 18 of 21 |
| Bool: wrong person flagged | 0 | 0 | 1 | 6 | 12 |
| Same JSON for seeds 1–3 | 0 of 11 | 5 of 11 | 0 of 11 | 11 of 11 | 7 of 11 |

On gemma, temperature 0 finds more shapes, gets every side right and finds her every time. Object x is about the same (14 misses at 0.6, 16 at 0), and depth stays unusable. On qwen, temperature 0 is worse on almost every check. Qwen3-VL 8B at temperature 0 finds every shape, and every left/right from `x` is right. Its three feature-match misses are `jackets/three-people`, all three seeds. There the labels name the jacket colors, and all three people are recorded as a black shirt. The feature match requires `top_color` red, so the person in the middle scores 2.0 and isn't matched. The bool marks every person in the jacket photos as the reference person (12 wrong-person flags). Object checks are `match-bool-t0-grades.json` (the seven shape photos). The feature and bool rows are `match-grades-bool-t0.json` (all eleven photos).

## Notes

- The feature match (`match_grade.py`) scores hair color, hair length, top color, top type, bottom color and bottom type against her outfit. A red top adds the most (1.5), and a match also requires it. Without the red-top rule, a green-jacket look-alike scored 2.5 and was matched.
- A cone and a pyramid look alike in a small render. The page treats that as a naming overlap, not a miss.
- Run on 2026-12-02. The qwen3-vl-8b rerun is 2026-12-08, from `describe-photo-2026-12-02`:

```
python harness/json_test.py photos --model qwen/qwen3-vl-8b
python harness/match_test.py photos bool 0 --model qwen/qwen3-vl-8b
```

`json_test.py` writes `photos/describe/json.jsonl`. `match_test.py` writes `photos/describe/match-bool-t0.jsonl`. Move both into `run-qwen3-vl-8b/`, then run the rest from that folder:

```
cd run-qwen3-vl-8b
python ../harness/json_nophoto.py --model qwen/qwen3-vl-8b
python ../harness/match_grade.py bool-t0
python ../harness/schema_grade.py match-bool-t0.jsonl
```

`json_nophoto.py` reads `json.jsonl` in the current directory and writes the text-only stage 2 replies into the `reply_nophoto` field of that same file. The graders read the current directory.
