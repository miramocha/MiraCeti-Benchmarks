"""The photo-note section of the describe-test page, from note.jsonl and hand grades."""
import html
import json
import re

ROWS = [json.loads(line) for line in open("note.jsonl", encoding="utf-8")]
OK = ("ok", None)
NOT_FLIPPED = ("miss", "in photo right; left and right not flipped")
# Per seed, in note_test.py's CASES order.
GRADES = [
    [OK] * 3,
    [OK] * 3,
    [OK, NOT_FLIPPED, NOT_FLIPPED],
    [NOT_FLIPPED] * 3,
    [NOT_FLIPPED] * 3,
    [OK] * 3,
    [NOT_FLIPPED, ("miss", "in photo right; puts herself on her own left"), NOT_FLIPPED],
    [OK] * 3,
    [OK] * 3,
    [OK] * 3,
    [OK] * 3,
    [OK] * 3,
]
LABEL = {"ok": "Right", "miss": "Wrong"}


def md(text):
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", html.escape(text))


def card(i, case):
    group = ROWS[i * 3:i * 3 + 3]
    first = group[0]
    folder, name = first["image"].split("/")
    img = f"id-{folder.removeprefix('stage-shots-')}-{name.removesuffix('-nopins.png')}.jpg"
    if first["facing"] is None:
        want = "Not in the photo"
    else:
        want = f"Her left: {first['want_left']} · her right: {first['want_right']}"
    marks = "".join(
        f'<li class="{state}"><span>{LABEL[state]}</span>Seed {r["seed"]}: {html.escape(said or "right")}</li>'
        for r, (state, said) in zip(group, case)
    )
    return (
        f'<article class="idcard"><img src="{img}" alt="{html.escape(want)}" width="640" height="360" loading="lazy">'
        f'<p class="who">{html.escape(first["note"])}</p><p class="want">{html.escape(want)}</p>'
        f'<ul class="checks">{marks}</ul>'
        f'<details><summary>Seed 1 reply</summary><div class="reply">{md(first["reply"])}</div></details></article>'
    )


cards = "".join(card(i, case) for i, case in enumerate(GRADES))

note_html = f"""<section class="band part"><h2>A photo note from the renderer</h2></section>
<section class="band summary">
<div class="notes">
<p><b>Setup.</b> First person, persona “You are a girl with long dark violet hair, in an open red jacket and a pink skirt.”, no sheet. Before the question, a note like CetiLens’s “(Photo note: …)”, filled from the scene as the renderer knows it: whether she is in the photo, where she stands, which way she faces, and which side of the picture is her left.</p>
<p class="quote"><b>Note when present:</b> (Photo note: you are in this photo, standing in the middle of the picture and facing the camera. Because you face the camera, your left is the picture’s right and your right is the picture’s left.)<br><b>When absent:</b> (Photo note: you are not in this photo.)<br><b>Question:</b> Who is in this photo? Are you in it? If you are, who is on your left and who is on your right? Ends with IN PHOTO / MY LEFT / MY RIGHT lines.</p>
<p class="small">12 photos from three sets, seeds 1–3, graded by hand.</p>
</div>
<div class="notes">
<div class="tablewrap"><table><thead><tr><th>Check</th><th>With the note</th><th>Best without it</th></tr></thead><tbody>
<tr><th scope=row>In photo, said yes</th><td class=lead>21 of 21</td><td>first person, text only: 3 of 21</td></tr>
<tr><th scope=row>Not in photo, said no</th><td class=lead>15 of 15</td><td>sheet + line: 10 of 15</td></tr>
<tr><th scope=row>Empty room</th><td class=lead>6 of 6</td><td>1 of 9</td></tr>
<tr><th scope=row>Claims a look-alike</th><td class=lead>0</td><td>first person + sheet: up to 7</td></tr>
<tr><th scope=row>Her left and right, facing the camera</th><td>1 of 12</td><td>0 of 18</td></tr>
<tr><th scope=row>Her left and right, back turned</th><td>3 of 3</td><td>3 of 3</td></tr>
</tbody></table></div>
<p><b>The note settles presence.</b> Every reply follows it, the empty room included, and none claims a look-alike after “you are not in this photo”.</p>
<p><b>The flip still fails.</b> Even told “your left is the picture’s right”, it named the picture’s left as her left in 11 of 12 replies. Only one seed applied the rule. So the note should not leave the flip to the model: ask for the picture’s left and right and map them in code, or have the renderer state who is where if it knows.</p>
</div>
</section>
<section class="band"><div class="idgrid">{cards}</div></section>"""
