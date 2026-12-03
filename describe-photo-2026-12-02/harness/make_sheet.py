"""Joins the four sheet-*.png views from the photo stage into one labeled character sheet."""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

src, out = Path(sys.argv[1]), Path(sys.argv[2])
views = [("front", "Front"), ("back", "Back"), ("side-a", "Side"), ("side-b", "Side")]
panels = []
for name, _ in views:
    image = Image.open(src / f"sheet-{name}.png").convert("RGB")
    panels.append(image.crop((420, 0, 860, 720)))
label_h = 56
sheet = Image.new("RGB", (sum(p.width for p in panels), 720 + label_h), "white")
draw = ImageDraw.Draw(sheet)
font = ImageFont.load_default(size=34)
x = 0
for panel, (_, label) in zip(panels, views):
    sheet.paste(panel, (x, label_h))
    width = draw.textlength(label, font=font)
    draw.text((x + (panel.width - width) / 2, 10), label, fill=(30, 30, 30), font=font)
    x += panel.width
    if x < sheet.width:
        draw.line([(x, 0), (x, sheet.height)], fill=(200, 200, 200), width=2)
sheet.save(out)
print(out, sheet.size)
