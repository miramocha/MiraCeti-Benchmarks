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
- Run 4 (`room`) uses the line CetiLens now sends with an AR photo (`src/core/surroundings.ts`). The pins stand in for the room's things, and the sides are worked out from the room model, so the flipped image gets the swapped note: "(Photo note: the girl in the middle of this photo is you. The person taking the photo is in front of you, 2.0 m away. On your left: blue pin 3 (1.4 m). On your right: green pin 4 (1.4 m).)"
- Run 5 tests whether she can pick things out of the picture by side, for things the room model does not know. `harness/make_images.py` builds the pictures from `front.png` and its mirror image, with her body spanning x 400–590:
  - `labelbare`: the photo with red lines at her edges and "YOUR LEFT" / "YOUR RIGHT" written above each side (`labeled-*.png`). No note.
  - `label`: the same photo with "(Photo note: the girl in the middle of this photo is you. The labels YOUR LEFT and YOUR RIGHT mark your sides.)"
  - `crop`: three pictures (the photo, the strip on her left, the strip on her right; `crop-*.png`) with "(Photo note: picture 1 is the photo; the girl in the middle is you. Picture 2 is what is on your left. Picture 3 is what is on your right.)"
- Run 6 repeats seven arms on `clean/front.png`, a 1940×1024 CetiSpace screenshot with the wireframes hidden: her from the hips up, pin 4 (green) on the image's left, pin 3 (blue) on its right. A real AR photo has no wireframes. Pictures are scaled to 1280 px on the long side, as CetiLens sends them. `make_images.py --dir clean --body 650 1250 --font 60` builds its labels and crops. In the mirrored copy the "4" reads backwards, and the model often calls it "a green arrow" or "the letter A". Those replies count as pin 4.
- Run 7 tests a flat proxy shape drawn in her place, as AR could render instead of the full model. `make_images.py --dir clean --body 650 1250 --font 60 --capsule-top 240` paints a capsule over her in `clean/front.png` and its mirror image (`capsule-*.png`, `twotone-*.png`). The colors stay clear of the pins' green and blue. Arms:
  - `capsule`: a plain red capsule, with "(Photo note: the red capsule in the middle of this photo is you, facing the camera.)"
  - `twotone`: the capsule with her left half yellow (the image's right) and her right half magenta, with "(Photo note: the capsule in the middle of this photo is you, facing the camera. Its yellow half is your left side and its magenta half is your right side.)"
  - `twotoneroom`: `twotone` plus the room note's sides ("On your left: blue pin 3 (1.4 m). On your right: green pin 4 (1.4 m).", swapped for the flipped image).
- Run 8 tests mirroring the photo before sending it, so the image's left is her left when she faces the camera. Each variant is sent as its mirror image (front goes out flipped, flipped goes out as front), and the expected answer stays the variant's own. Arms:
  - `mirrorbare`: the mirrored photo, no note.
  - `mirror`: the mirrored photo with "(Photo note: the girl in the middle of this photo is you. The photo is mirrored, like looking into a mirror, so the left side of the image is your left side and the right side is your right side.)"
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
| room | 24 | 0 | 0 |
| labelbare | 10 | 3 | 11 |
| label | 3 | 2 | 19 |
| crop | 4 | 19 | 1 |

### Run 6, no wireframes (24 replies per arm)

| Arm | Right | Camera side | Vague |
| --- | --- | --- | --- |
| none | 0 | 24 | 0 |
| you | 0 | 24 | 0 |
| side | 1 | 15 | 8 |
| labelbare | 6 | 1 | 17 |
| label | 14 | 3 | 7 |
| crop | 4 | 12 | 8 |
| room | 24 | 0 | 0 |

### Run 7, capsule in her place (24 replies per arm)

| Arm | Right | Camera side | Vague |
| --- | --- | --- | --- |
| capsule | 0 | 19 | 5 |
| twotone | 0 | 0 | 24 |
| twotoneroom | 14 | 8 | 2 |

### Run 8, photo mirrored before sending (24 replies per arm)

| Arm | Right | Camera side | Vague |
| --- | --- | --- | --- |
| mirrorbare | 23 | 0 | 1 |
| mirror | 17 | 0 | 7 |

"Camera side" here means the pin on the other side of the mirrored image. No reply named it.

## Findings

- With no note, gemma-4-e4b reads "your left" as the image's left 21 times out of 24, the same way in both the normal and the mirrored image. It names the right pin and color, but from the camera's side.
- Notes do not teach the flip. Telling it the girl is it, or giving the mapping from either side, mostly makes the replies vague ("some wireframe lines there"). Only 3 of 48 replies with a mapping note named the right pin.
- The red "YOU" box does not help either. With no note the model still answers from the camera's side (19 of 24), though it now sometimes says "the figure is in the center" or "to my right". The box notes again mostly make the replies vague. Only 1 of 48 named the right pin.
- The camera-side reading is very consistent. So the flip has to happen in code, not in the prompt. Two options:
  - **Mirror the photo** before sending it when she faces the camera, so the image's left is her left. The `none` arm on the flipped image named the pin on her real left 5 of 6 times. Cost: text in the image reads backwards, and "what's on *my* left" (the user's left) would then come out wrong.
  - **Say it in text from the room model.** CetiSpace knows her pose and the furniture and pins, so CetiLens or CetiMind can work out "on your left: pin 3; on your right: pin 4" and put that line in the turn. Vision then only names things the room model does not have.

- Saying the sides in text from the room model works: the `room` arm named the right pin 24 of 24 times, on both images. The model still reads the pins and colors from the photo, but it takes the side from the note. That is what CetiLens sends now. Some replies come back as "Blue pin 3 is on your left", which echoes the note's "your" where she means her own left. Watch for that wording in live chat.

- Finding things by side in the picture is still unreliable:
  - `labelbare` does best. "What's on your left?" got the right pin 10 of 12 times, since the model reads the "YOUR LEFT" label. "What's on your right?" got 0 of 12: the replies went vague ("a wireframe box").
  - Adding a note to the labeled photo (`label`) makes it vague again.
  - `crop` mixes the pictures up. In 3 of the 4 cells it named the pin from the other strip, or the camera's side of picture 1. Only "front, left" came out right (4 of 6). The crops themselves were checked and hold the right pin.

- Without wireframes (run 6) the picture is easier to read, so the camera-side habit shows more plainly: 24 of 24 with no note and with "you". The room note is still 24 of 24.
- The labeled photo with its note (`label`) jumps from 3 to 14 of 24 without wireframes. That is the best visual method so far, but still well short of the room note. "What's on your right?" in the mirrored copy was the weak cell (2 of 6). Without the note (`labelbare`), most replies describe the labels themselves ("an empty area marked YOUR LEFT").
- Crops stay poor (4 of 24): the model still mixes up the three pictures.

- A proxy shape in her place does not help:
  - With the plain capsule (`capsule`), it still answers from the camera's side, 19 of 24.
  - With the two-tone capsule (`twotone`), every reply talks about the capsule's own halves ("The yellow half is on my left") and never names a pin. It often gets even the halves wrong.
  - Adding the two-tone capsule to the room note (`twotoneroom`) drops the room note from 24 to 14 of 24. The colored halves pull the model back to reading the picture.
  - So if AR draws her into the photo, the room note should not also describe a marking on her, and the picture should not compete with the note.

- Mirroring the photo works for things the room model does not know:
  - With no note (`mirrorbare`), 23 of 24 replies named the pin on her real side. The other one described her hair. None named the wrong pin.
  - The model's habit of reading "your left" as the image's left now gives the right answer, because the image's left is her left.
  - The note saying the photo is mirrored (`mirror`) makes it worse, 17 of 24. The extra replies went vague ("dark strands of hair", "nothing on my left").
  - Cost: text in the photo reads backwards. The mirrored "4" was called "the letter A" in most replies. "What's on *my* left" (the photographer's left) would also come out wrong on a mirrored photo, so CetiLens should mirror only when she stands in the shot facing the camera.

## Files

- `harness/bench.py`: the bench. Run with `uv run --project D:/MiraGameDev/CetiMind --with pillow python harness/bench.py --image front.png --out <dir>`.
- `run-gemma-4-e4b/`: the `none`, `you` and `side` arms (`raw-output.txt`).
- `run2-objects-gemma-4-e4b/`: the `objects` arm (`raw-output-2.txt`).
- `run4-room-gemma-4-e4b/`: the `room` arm (`raw-output-4.txt`). Run with `--image front.png --arms room`.
- `run5-label-crop-gemma-4-e4b/`: the `labelbare`, `label` and `crop` arms (`raw-output-5.txt`). Run with `--image front.png --arms labelbare label crop` after `harness/make_images.py`.
- `run6-clean-gemma-4-e4b/`: seven arms on the wireframe-free screenshot (`raw-output-6.txt`). Run with `--image clean/front.png --arms none you side labelbare label crop room`.
- `run7-capsule-gemma-4-e4b/`: the `capsule`, `twotone` and `twotoneroom` arms (`raw-output-7.txt`). Run with `--image clean/front.png --arms capsule twotone twotoneroom` after `make_images.py ... --capsule-top 240`.
- `run8-mirror-gemma-4-e4b/`: the `mirrorbare` and `mirror` arms (`raw-output-8.txt`). Run with `--image clean/front.png --arms mirrorbare mirror`.
- `run3-marked-gemma-4-e4b/`: the `none`, `box` and `boxside` arms on the marked photos (`raw-output-3.txt`). Run with `--image marked-front.png --flipped-image marked-flipped.png --arms none box boxside`.
