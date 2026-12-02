"""Builds the labeled and cropped pictures for the labelbare, label and crop arms from <dir>/front.png.

She faces the camera, so the strip right of her in the image is her left. --body is her x span in front.png.
The flipped variant is the mirror image, with the labels drawn upright. Run from the bench folder:
    uv run --project D:/MiraGameDev/CetiMind --with pillow python harness/make_images.py            # front.png
    uv run ... python harness/make_images.py --dir clean --body 650 1250 --font 60               # clean/front.png
"""

import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

RED = (237, 28, 36)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dir", type=Path, default=Path("."))
    parser.add_argument("--body", type=int, nargs=2, default=(400, 590))
    parser.add_argument("--font", type=int, default=34)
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


if __name__ == "__main__":
    main()
