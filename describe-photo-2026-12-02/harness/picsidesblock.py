"""The picture-sides section of the describe-test page, from picsides.jsonl. Graded by hand: all 15 right."""
import html
import json
import re

ROWS = [json.loads(line) for line in open("picsides.jsonl", encoding="utf-8")]


def md(text):
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", html.escape(text))


def card(group):
    first = group[0]
    folder, name = first["image"].split("/")
    img = f"id-{folder.removeprefix('stage-shots-')}-{name.removesuffix('-nopins.png')}.jpg"
    facing = "facing the camera" if first["facing"] == "camera" else "back to the camera"
    marks = "".join(f'<li class="ok"><span>Right</span>Seed {r["seed"]}: picture sides right</li>' for r in group)
    return (
        f'<article class="idcard"><img src="{img}" alt="Photo sent as taken" width="640" height="360" loading="lazy">'
        f'<p class="who">Her {facing}</p>'
        f'<p class="want">Picture left of her: {html.escape(first["want_left"])} · picture right: {html.escape(first["want_right"])}</p>'
        f'<ul class="checks">{marks}</ul>'
        f'<details><summary>Seed 1: note and reply</summary><div class="reply"><p>{html.escape(first["note"])}</p>{md(first["reply"])}</div></details></article>'
    )


picsides_html = f"""<section class="band part"><h2>Ask for the picture’s sides, not hers</h2></section>
<section class="band summary">
<div class="notes">
<p><b>Setup.</b> First person, photo sent as taken, renderer-only note (“you are in this photo, standing in the middle of the picture and facing the camera.”). The question asks who stands to her left <i>in the picture</i> (toward the picture’s left edge) and who to her right in the picture, ending with PICTURE LEFT OF ME and PICTURE RIGHT OF ME lines. Thinking off, temperature 0.6, seeds 1–3, same five photos.</p>
</div>
<div class="notes">
<div class="tablewrap"><table><thead><tr><th>Check</th><th>Result</th></tr></thead><tbody>
<tr><th scope=row>Picture left and right of her</th><td class=lead>15 of 15</td></tr>
<tr><th scope=row>Says she is in the photo</th><td class=lead>15 of 15</td></tr>
</tbody></table></div>
<p><b>Picture sides are easy, even in first person.</b> No mirror, no thinking, no flip rule. If the app needs her own sides, it can flip these answers in code from her facing.</p>
<p><b>But her prose still says “to my left”</b> for the picture’s left. Read back to the user as is, that is wrong from her point of view whenever she faces the camera, so this suits a structured answer the app reads, not her chat reply.</p>
</div>
</section>
<section class="band"><div class="idgrid">{"".join(card(ROWS[i:i + 3]) for i in range(0, len(ROWS), 3))}</div></section>"""
