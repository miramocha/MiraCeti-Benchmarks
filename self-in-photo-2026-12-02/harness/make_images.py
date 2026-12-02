"""Builds the labeled and cropped pictures for the labelbare, label and crop arms from <dir>/front.png.

She faces the camera, so the strip right of her in the image is her left. --body is her x span in front.png.
The flipped variant is the mirror image, with the labels drawn upright. Run from the bench folder:
    uv run --project D:/MiraGameDev/CetiMind --with pillow python harness/make_images.py            # front.png
    uv run ... python harness/make_images.py --dir clean --body 650 1250 --font 60               # clean/front.png
    uv run ... python harness/make_images.py --dir clean --body 650 1250 --font 60 --capsule-top 240   # + capsules
The capsule images stand in for a flat proxy shape rendered in her place: capsule-*.png is plain red, twotone-*.png
has her left half yellow and her right half magenta.
"""

import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

RED = (237, 28, 36)
# Capsule colors stay clear of the pins' green and blue.
CAPSULE_RED = (220, 40, 40)
YELLOW = (250, 210, 30)
MAGENTA = (220, 40, 200)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dir", type=Path, default=Path("."))
    parser.add_argument("--body", type=int, nargs=2, default=(400, 590))
    parser.add_argument("--font", type=int, default=34)
    parser.add_argument("--capsule-top", type=int, help="also draw capsule-*.png and twotone-*.png from this y")
    args = parser.parse_args()
    font = ImageFont.load_default(size=args.font)
    pad = args.font // 4
    BODY = tuple(args.body)
    front = Image.open(args.dir / "front.png").convert("RGB")
    width = front.width
    variants = [
        ("front", front, BODY),
        ("flipped", ImageOps.mirror(front), (width - BODY[1], width - BODY[0])),
    ]
    for name, image, (x0, x1) in variants:
        labeled = image.copy()
        draw = ImageDraw.Draw(labeled)
        for text, cx in (("YOUR RIGHT", x0 / 2), ("YOUR LEFT", (x1 + width) / 2)):
            tw = draw.textlength(text, font=font)
            draw.rectangle([cx - tw / 2 - pad, 12, cx + tw / 2 + pad, 24 + args.font], fill=(0, 0, 0))
            draw.text((cx - tw / 2, 16), text, fill=RED, font=font)
        draw.line([(x0, 0), (x0, image.height)], fill=RED, width=3)
        draw.line([(x1, 0), (x1, image.height)], fill=RED, width=3)
        labeled.save(args.dir / f"labeled-{name}.png")
        image.crop((x1, 0, width, image.height)).save(args.dir / f"crop-left-{name}.png")
        image.crop((0, 0, x0, image.height)).save(args.dir / f"crop-right-{name}.png")
        if args.capsule_top is not None:
            capsule(image, x0, x1, args.capsule_top, None).save(args.dir / f"capsule-{name}.png")
            capsule(image, x0, x1, args.capsule_top, (MAGENTA, YELLOW)).save(args.dir / f"twotone-{name}.png")


def capsule(image: Image.Image, x0: int, x1: int, top: int, halves: tuple | None) -> Image.Image:
    """A flat capsule over her body, running off the bottom edge. halves colors the image's left and right halves.

    She faces the camera, so the image's right half is her left side.
    """
    out = image.copy()
    mask = Image.new("L", image.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([x0, top, x1, image.height + (x1 - x0)], radius=(x1 - x0) // 2, fill=255)
    fill = Image.new("RGB", image.size, CAPSULE_RED)
    if halves:
        mid = (x0 + x1) // 2
        ImageDraw.Draw(fill).rectangle([0, 0, mid, image.height], fill=halves[0])
        ImageDraw.Draw(fill).rectangle([mid, 0, image.width, image.height], fill=halves[1])
    out.paste(fill, (0, 0), mask)
    return out


if __name__ == "__main__":
    main()
