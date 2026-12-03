"""The her-left/her-right section of the describe-test page, from sides.jsonl. Graded by hand: every reply names the
image-left person as her left, so image sides are always right and her sides are right only when her back is turned."""
import html
import json
import re

ROWS = [json.loads(line) for line in open("sides.jsonl", encoding="utf-8")]
FACING_SAID = {  # what each reply said about which way she faces, by row index (graded by hand)
    "no hint": ["camera"] * 3 + ["camera"] * 3 + ["camera"] * 6,
    "facing hint": ["camera"] * 3 + ["away"] * 3 + ["camera"] * 6,
}


def md(text):
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", html.escape(text))


def card(group):
    first = group[0]
    folder, name = first["image"].split("/")
    img = f"id-{folder.removeprefix('stage-shots-')}-{name.removesuffix('-nopins.png')}.jpg"
    facing = "facing the camera" if first["facing"] == "camera" else "back to the camera"
    sides_ok = first["facing"] == "away"
    marks = "".join(
        f'<li class="ok"><span>Right</span>Seed {r["seed"]}: image left and right</li>' for r in group
    ) + "".join(
        f'<li class="{"ok" if sides_ok else "miss"}"><span>{"Right" if sides_ok else "Wrong"}</span>Seed {r["seed"]}: '
        f'her left = {html.escape(r["image_left"])}{"" if sides_ok else " (mirrored)"}</li>'
        for r in group
    )
    return (
        f'<article class="idcard"><img src="{img}" alt="{html.escape(first["image_left"])}, her, {html.escape(first["image_right"])}" '
        f'width="640" height="360" loading="lazy"><p class="who">{first["arm"].capitalize()}, her {facing}</p>'
        f'<p class="want">Her left: {html.escape(first["her_left"])} · her right: {html.escape(first["her_right"])}</p>'
        f'<ul class="checks">{marks}</ul>'
        f'<details><summary>Seed 1 reply</summary><div class="reply">{md(first["reply"])}</div></details></article>'
    )


cards = "".join(card(ROWS[i:i + 3]) for i in range(0, len(ROWS), 3))

sides_html = f"""<section class="band part"><h2>Who is on her left and right?</h2></section>
<section class="band summary">
<div class="notes">
<p><b>Setup.</b> Three people with her in the middle; third person, sheet + short line. The model names who stands on the picture’s left and right, says which way she faces, then names who is on <i>her</i> left and right. Four photos: three with her facing the camera (her left is the picture’s right) and a new one with her back turned (her left is the picture’s left). One arm also states her facing, as an AR anchor check could. Seeds 1–3.</p>
<div class="tablewrap"><table><thead><tr><th>Check</th><th>No hint</th><th>Facing hint</th></tr></thead><tbody>
<tr><th scope=row>Picture’s left and right</th><td class=lead>12 of 12</td><td class=lead>12 of 12</td></tr>
<tr><th scope=row>Which way she faces</th><td>9 of 12 (calls the back view “facing the viewer”)</td><td>12 of 12 (repeats the hint)</td></tr>
<tr><th scope=row>Her left and right, facing the camera</th><td>0 of 9</td><td>0 of 9</td></tr>
<tr><th scope=row>Her left and right, back turned</th><td>3 of 3 (by luck)</td><td>3 of 3</td></tr>
</tbody></table></div>
</div>
<div class="notes">
<p><b>It never mirrors.</b> In all 24 replies, her left is whoever stands on the picture’s left, even in replies that say she faces the camera. It is right only when her back is turned, where no flip is needed.</p>
<p><b>Telling it which way she faces doesn’t help.</b> With the hint it states the facing correctly and still copies the picture’s sides.</p>
<p><b>The picture’s sides are reliable.</b> 24 of 24. So ask the model only for the picture’s left and right, and let the app flip them using her yaw from the anchor: facing the camera, swap them; back turned, keep them.</p>
</div>
</section>
<section class="band"><div class="idgrid">{cards}</div></section>"""
