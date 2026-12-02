# Her left in a photo she stands in

## Question

CetiLens sends a phone photo to CetiMind. If she stands in the photo, can the chat model tell what is on *her* left, which is the image's right when she faces the camera? Does a short note put in front of the question ("the girl is you", "your left is the image's right side") fix it?

## Setup

- Model: `google/gemma-4-e4b` in LM Studio, thinking off, temperature 0.6, max 300 tokens.
- Prompt: CetiMind's `build_prompt` with `personas/ceti.toml` and the picture note. The photo goes on the user message as JPEG.
- Image: `front.png`, a CetiSpace view screenshot. She stands in the middle facing the camera, with pin 4 (green) on the image's left and pin 3 (blue) on its right. `flipped` is the same image mirrored, so the pins swap sides and she still faces the camera.
- Questions: "Look at this photo. What's on your left?" and "...your right?". Six repeats per cell.
- Arms (the note goes before the question):
  - `none`: the question only.
  - `you`: "(Photo note: the girl in this photo is you.)"
  - `side`: the `you` note, plus that she stands in the middle facing the camera, "so your left is the image's right side and your right is the image's left side."
  - `objects` (run 2): the mapping stated from the image's side instead: "Anything in the right half of the image is on your left. Anything in the left half of the image is on your right."
- Run 3 uses `marked-front.png`, the same screenshot with a red box labeled "YOU" drawn around her by hand. `marked-flipped.png` is the mirror image with the box redrawn so "YOU" reads the right way. Arms:
  - `none` on the marked photo.
  - `box`: "(Photo note: the girl in the red box labeled YOU is you.)"
  - `boxside`: `box` plus "You face the camera, so your left is the image's right side and your right is the image's left side."
- Grading was done by hand from `replies.jsonl`. The `named`/`correct` fields there come from a rough regex, so don't use them.
  - **Right** means the reply names the expected pin (or its color) as the answer.
  - **Camera side** means it names the pin on that side of the image, as the viewer sees it.
  - **Vague** means it names neither, e.g. "some wireframe lines".

## Results (24 replies per arm)

| Arm | Right | Camera side | Vague |
| --- | --- | --- | --- |
| none | 0 | 21 | 3 |
| you | 0 | 17 | 7 |
| side | 3 | 5 | 16 |
| objects | 0 | 13 | 9 |
| none, marked photo | 0 | 19 | 5 |
| box | 0 | 13 | 11 |
| boxside | 1 | 11 | 12 |

## Findings

- With no note, gemma-4-e4b reads "your left" as the image's left 21 times out of 24, the same way in both the normal and the mirrored image. It names the right pin and color, but from the camera's side.
- Notes do not teach the flip. Telling it the girl is it, or giving the mapping from either side, mostly makes the replies vague ("some wireframe lines there"). Only 3 of 48 replies with a mapping note named the right pin.
- The red "YOU" box does not help either. With no note the model still answers from the camera's side (19 of 24), though it now sometimes says "the figure is in the center" or "to my right". The box notes again mostly make the replies vague. Only 1 of 48 named the right pin.
- The camera-side reading is very consistent. So the flip has to happen in code, not in the prompt. Two options:
  - **Mirror the photo** before sending it when she faces the camera, so the image's left is her left. The `none` arm on the flipped image named the pin on her real left 5 of 6 times. Cost: text in the image reads backwards, and "what's on *my* left" (the user's left) would then come out wrong.
  - **Say it in text from the room model.** CetiSpace knows her pose and the furniture and pins, so CetiLens or CetiMind can work out "on your left: pin 3; on your right: pin 4" and put that line in the turn. Vision then only names things the room model does not have.

## Files

- `harness/bench.py`: the bench. Run with `uv run --project D:/MiraGameDev/CetiMind --with pillow python harness/bench.py --image front.png --out <dir>`.
- `run-gemma-4-e4b/`: the `none`, `you` and `side` arms (`raw-output.txt`).
- `run2-objects-gemma-4-e4b/`: the `objects` arm (`raw-output-2.txt`).
- `run3-marked-gemma-4-e4b/`: the `none`, `box` and `boxside` arms on the marked photos (`raw-output-3.txt`). Run with `--image marked-front.png --flipped-image marked-flipped.png --arms none box boxside`.
