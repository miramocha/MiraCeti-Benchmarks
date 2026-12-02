"""Builds the labeled and cropped pictures for the labelbare, label and crop arms from front.png.

Her body spans x 400..590 in front.png and she faces the camera, so the strip right of her in the image is her left.
The flipped variant is the mirror image, with the labels drawn upright. Run from the bench folder:
    uv run --project D:/MiraGameDev/CetiMind --with pillow python harness/make_images.py
"""

from PIL import Image, ImageDraw, ImageFont, ImageOps

FONT = ImageFont.load_default(size=34)
RED = (237, 28, 36)
BODY = (400, 590)


def main() -> None:
    front = Image.open("front.png").convert("RGB")
    width = front.width
    variants = [
        ("front", front, BODY),
        ("flipped", ImageOps.mirror(front), (width - BODY[1], width - BODY[0])),
    ]
    for name, image, (x0, x1) in variants:
        labeled = image.copy()
        draw = ImageDraw.Draw(labeled)
        for text, cx in (("YOUR RIGHT", x0 / 2), ("YOUR LEFT", (x1 + width) / 2)):
            tw = draw.textlength(text, font=FONT)
            draw.rectangle([cx - tw / 2 - 8, 12, cx + tw / 2 + 8, 58], fill=(0, 0, 0))
            draw.text((cx - tw / 2, 16), text, fill=RED, font=FONT)
        draw.line([(x0, 0), (x0, image.height)], fill=RED, width=3)
        draw.line([(x1, 0), (x1, image.height)], fill=RED, width=3)
        labeled.save(f"labeled-{name}.png")
        image.crop((x1, 0, width, image.height)).save(f"crop-left-{name}.png")
        image.crop((0, 0, x0, image.height)).save(f"crop-right-{name}.png")


if __name__ == "__main__":
    main()
