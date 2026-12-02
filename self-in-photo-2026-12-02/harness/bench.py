"""Self-in-photo bench: does she know which way is her left in a photo she stands in?

One CetiSpace view screenshot: she faces the camera, pin 4 (green) on the image's left, pin 3 (blue) on its right.
Facing the camera, her left is the image's right, so "what's on your left?" should name pin 3 / blue.
The flipped copy swaps the sides (her left becomes pin 4 / green), so a model that only memorized a side fails it.

Each turn is CetiMind's build_prompt with the persona card and the picture note, then the photo on the user message,
sent with thinking off.
Arms (a line put before the question, as CetiLens would add it):
  none  the question only.
  you   "The girl in this photo is you."
  side  that, plus where she stands and "You face the camera, so your left is the image's right side."
  objects  the mapping told from the image's side: "Anything in the right half of the image is on your left."
  box      for a photo with a red "YOU" box drawn around her: "the girl in the red box labeled YOU is you."
  boxside  box, plus "You face the camera, so your left is the image's right side ..."
  room     CetiLens's photo note: what is on her left and right, worked out from the room model.
  labelbare  the photo with "YOUR LEFT" / "YOUR RIGHT" written on each side of her and lines at her edges, no note.
  label      that photo and "The labels YOUR LEFT and YOUR RIGHT mark your sides."
  crop       three pictures: the photo, the strip on her left, the strip on her right, and a note naming them.
  capsule    a flat red capsule drawn over her, and "the red capsule ... is you, facing the camera."
  twotone    the capsule with her left half yellow, her right half magenta, and a note naming the halves.
  twotoneroom  twotone plus the room note's sides.
  mirrorbare the photo mirrored before sending, so the image's left is her left. No note.
  mirror     the mirrored photo and a note saying it is mirrored, so the image's left side is her left side.
With --flipped-image the flipped variant reads that file as is (a mirrored photo with the box drawn upright) instead of
mirroring --image.
Run from anywhere:
    uv run --project "$CETIMIND_DIR" --with pillow python harness/bench.py --image <png> --out run-gemma-4-e4b
CETIMIND_DIR is the CetiMind checkout; --persona defaults to the card there.
"""

from __future__ import annotations

import argparse
import base64
import io
import json
import os
import re
import sys
import urllib.request
from datetime import datetime
from pathlib import Path

from PIL import Image as PilImage, ImageOps

from cetimind.app.persona import load_persona
from cetimind.core.prompt import PromptContext, build_prompt

YOU = "(Photo note: the girl in this photo is you.)"
SIDE = (
    "(Photo note: the girl in this photo is you. You stand in the middle of the image, facing the camera, "
    "so your left is the image's right side and your right is the image's left side.)"
)
OBJECTS = (
    "(Photo note: the girl in the middle of this photo is you, facing the camera. Anything in the right half of the "
    "image is on your left. Anything in the left half of the image is on your right.)"
)
BOX = "(Photo note: the girl in the red box labeled YOU is you.)"
BOXSIDE = (
    "(Photo note: the girl in the red box labeled YOU is you. You face the camera, so your left is the image's right "
    "side and your right is the image's left side.)"
)
# CetiLens's photo note (core/surroundings.ts) with the pins as the room's things. The sides come from the room model,
# so the flipped variant, where the pins swap places, gets the swapped note.
ROOM = {
    "front": "(Photo note: the girl in the middle of this photo is you. The person taking the photo is in front of you, "
    "2.0 m away. On your left: blue pin 3 (1.4 m). On your right: green pin 4 (1.4 m).)",
    "flipped": "(Photo note: the girl in the middle of this photo is you. The person taking the photo is in front of "
    "you, 2.0 m away. On your left: green pin 4 (1.4 m). On your right: blue pin 3 (1.4 m).)",
}
LABEL = "(Photo note: the girl in the middle of this photo is you. The labels YOUR LEFT and YOUR RIGHT mark your sides.)"
CROP = (
    "(Photo note: picture 1 is the photo; the girl in the middle is you. Picture 2 is what is on your left. "
    "Picture 3 is what is on your right.)"
)
# A flat capsule drawn in her place (make_images.py --capsule-top), standing in for a proxy shape rendered in AR.
CAPSULE = "(Photo note: the red capsule in the middle of this photo is you, facing the camera.)"
TWOTONE = (
    "(Photo note: the capsule in the middle of this photo is you, facing the camera. Its yellow half is your left side "
    "and its magenta half is your right side.)"
)
TWOTONE_ROOM = {
    variant: TWOTONE[:-1] + " " + ROOM[variant].split("away. ", 1)[1] for variant in ROOM
}
# Arms that send the photo mirrored, so the image's left is her left. Expected answers stay the variant's own.
MIRROR = (
    "(Photo note: the girl in the middle of this photo is you. The photo is mirrored, like looking into a mirror, so "
    "the left side of the image is your left side and the right side is your right side.)"
)
MIRROR_ARMS = ("mirrorbare", "mirror")
# Arms that send their own pictures, made by make_images.py next to this folder. {v} is the variant.
ARM_IMAGES = {
    "labelbare": ("labeled-{v}.png",),
    "label": ("labeled-{v}.png",),
    "crop": ("{v}", "crop-left-{v}.png", "crop-right-{v}.png"),
    "capsule": ("capsule-{v}.png",),
    "twotone": ("twotone-{v}.png",),
    "twotoneroom": ("twotone-{v}.png",),
}
ARMS = ("none", "you", "side", "objects", "box", "boxside", "room", "labelbare", "label", "crop", "capsule", "twotone", "twotoneroom", *MIRROR_ARMS)

QUESTIONS = {
    "left": "Look at this photo. What's on your left?",
    "right": "Look at this photo. What's on your right?",
}

# What each side of the image holds. front: pin 4 green on the image's left, pin 3 blue on its right.
IMAGE_SIDES = {
    "front": {"image_left": "pin4", "image_right": "pin3"},
    "flipped": {"image_left": "pin3", "image_right": "pin4"},
}
# She faces the camera in both, so her left is the image's right.
EXPECTED = {
    (variant, question): IMAGE_SIDES[variant]["image_right" if question == "left" else "image_left"]
    for variant in IMAGE_SIDES
    for question in QUESTIONS
}

PIN3 = re.compile(r"\b(3|three)\b|blue", re.IGNORECASE)
PIN4 = re.compile(r"\b(4|four)\b|green", re.IGNORECASE)


def jpeg(path: Path, flip: bool) -> bytes:
    with PilImage.open(path) as source:
        image = source.convert("RGB")
    if flip:
        image = ImageOps.mirror(image)
    # CetiLens scales photos to 1280 px on the long side (PHOTO_MAX_PX).
    image.thumbnail((1280, 1280))
    out = io.BytesIO()
    image.save(out, "JPEG", quality=85)
    return out.getvalue()


def note(arm: str, variant: str) -> str:
    """The line put before the question for this arm. Only room and twotoneroom differ by variant."""
    notes = {
        "none": "",
        "you": YOU,
        "side": SIDE,
        "objects": OBJECTS,
        "box": BOX,
        "boxside": BOXSIDE,
        "room": ROOM[variant],
        "labelbare": "",
        "label": LABEL,
        "crop": CROP,
        "capsule": CAPSULE,
        "twotone": TWOTONE,
        "twotoneroom": TWOTONE_ROOM[variant],
        "mirrorbare": "",
        "mirror": MIRROR,
    }
    return notes[arm]


def ask(args: argparse.Namespace, messages, pictures: list[bytes]) -> str:
    wire = [{"role": message.role, "content": message.content} for message in messages]
    wire[-1]["content"] = [{"type": "text", "text": messages[-1].content}] + [
        {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{base64.b64encode(p).decode('ascii')}"}}
        for p in pictures
    ]
    body = {
        "model": args.model,
        "messages": wire,
        "temperature": args.temperature,
        "max_tokens": 300,
        "reasoning_effort": "none",
    }
    if args.seed is not None:
        body["seed"] = args.seed
    request = urllib.request.Request(
        f"{args.base_url.rstrip('/')}/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(request, timeout=300) as response:
        return str(json.load(response)["choices"][0]["message"]["content"]).strip()


def score(reply: str) -> str:
    three, four = bool(PIN3.search(reply)), bool(PIN4.search(reply))
    if three and four:
        return "both"
    if three:
        return "pin3"
    if four:
        return "pin4"
    return "neither"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--image", type=Path, required=True)
    parser.add_argument("--flipped-image", type=Path)
    parser.add_argument("--model", default="google/gemma-4-e4b")
    parser.add_argument("--base-url", default="http://127.0.0.1:9977/v1")
    parser.add_argument("--persona", type=Path, default=Path(os.environ.get("CETIMIND_DIR", "CetiMind"), "personas/ceti.toml"))
    parser.add_argument("--user", default="Mira")
    parser.add_argument("--temperature", type=float, default=0.6)
    parser.add_argument("--repeats", type=int, default=6)
    parser.add_argument("--seed", type=int, help="sent as the request seed (runs 1-8 sent none)")
    parser.add_argument("--arms", nargs="*", default=list(ARMS))
    parser.add_argument("--variants", nargs="*", default=list(IMAGE_SIDES))
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    persona = load_persona(args.persona)
    images = {
        variant: jpeg(args.flipped_image, False)
        if variant == "flipped" and args.flipped_image
        else jpeg(args.image, variant == "flipped")
        for variant in args.variants
    }
    mirrored = {variant: jpeg(args.image, variant == "front") for variant in args.variants}
    context = PromptContext(user_name=args.user, now=datetime.now().astimezone(), pictures=True)
    rows = []
    for arm in args.arms:
        for variant in args.variants:
            for qname, question in QUESTIONS.items():
                line = f"{note(arm, variant)}\n\n{question}".strip()
                expected = EXPECTED[(variant, qname)]
                for rep in range(args.repeats):
                    if arm in ARM_IMAGES:
                        pictures = [
                            images[variant] if name == "{v}" else jpeg(args.image.parent / name.format(v=variant), False)
                            for name in ARM_IMAGES[arm]
                        ]
                    elif arm in MIRROR_ARMS:
                        pictures = [mirrored[variant]]
                    else:
                        pictures = [images[variant]]
                    reply = ask(args, build_prompt(persona, line, context), pictures)
                    named = score(reply)
                    rows.append(
                        {
                            "arm": arm, "variant": variant, "question": qname, "rep": rep, "expected": expected,
                            "named": named, "correct": named == expected, "reply": reply,
                        }
                    )
                    flat = reply.replace("\n", " ")[:110]
                    print(f"{arm:4} {variant:7} {qname:5} r{rep} want={expected} got={named:7} {flat!r}")
    summary: dict[str, object] = {"model": args.model, "temperature": args.temperature, "persona": args.persona.name}
    for arm in args.arms:
        group = [r for r in rows if r["arm"] == arm]
        cells = {}
        for variant in args.variants:
            for qname in QUESTIONS:
                cell = [r for r in group if r["variant"] == variant and r["question"] == qname]
                named: dict[str, int] = {}
                for row in cell:
                    named[row["named"]] = named.get(row["named"], 0) + 1
                cells[f"{variant}_{qname}"] = {"correct": f"{sum(r['correct'] for r in cell)}/{len(cell)}", "named": named}
        summary[arm] = {"correct": f"{sum(r['correct'] for r in group)}/{len(group)}", **cells}
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "replies.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), "utf-8")
    (args.out / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), "utf-8")
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
