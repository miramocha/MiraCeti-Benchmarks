"""The two-step (flip in code) section of the describe-test page, from flip.jsonl and hand grades."""
import html
import json
import re

ROWS = [json.loads(line) for line in open("flip.jsonl", encoding="utf-8")]
OK = ("ok", None)
# Per seed: (step 1 grade, step 2 grade), in flip_test.py's CASES order.
GRADES = [
    [(OK, OK)] * 3,
    [(OK, ("miss", "ignores the note: works the sides out from the image, unflipped")), (OK, OK), (OK, OK)],
    [(OK, OK)] * 3,
    [(OK, OK)] * 3,
    [(("miss", "misses the man on the picture's left"), OK),
     (("ok", "right people, but farthest first"), OK), (("ok", "right people, but farthest first"), OK)],
]
LABEL = {"ok": "Right", "miss": "Wrong"}


def md(text):
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", html.escape(text))


def card(i, case):
    group = ROWS[i * 3:i * 3 + 3]
    first = group[0]
    folder, name = first["image"].split("/")
    img = f"id-{folder.removeprefix('stage-shots-')}-{name.removesuffix('-nopins.png')}.jpg"
    facing = "facing the camera" if first["facing"] == "camera" else "back to the camera"
    marks = ""
    for r, ((s1, why1), (s2, why2)) in zip(group, case):
        marks += f'<li class="{s1}"><span>{LABEL[s1]}</span>Seed {r["seed"]}, step 1: {html.escape(why1 or "picture sides right")}</li>'
        marks += f'<li class="{s2}"><span>{LABEL[s2]}</span>Seed {r["seed"]}, step 2: {html.escape(why2 or "answers as the note says")}</li>'
    return (
        f'<article class="idcard"><img src="{img}" alt="{html.escape(first["want_pic_left"])}, her, {html.escape(first["want_pic_right"])}" '
        f'width="640" height="360" loading="lazy"><p class="who">Her {facing}</p>'
        f'<p class="want">Picture left: {html.escape(first["want_pic_left"])} · picture right: {html.escape(first["want_pic_right"])}</p>'
        f'<ul class="checks">{marks}</ul>'
        f'<details><summary>Seed 1: note and reply</summary><div class="reply"><p>{html.escape(first["note"])}</p>{md(first["step2"])}</div></details></article>'
    )


cards = "".join(card(i, case) for i, case in enumerate(GRADES))

flip_html = f"""<section class="band part"><h2>Two-call vision pipeline: flip in code, then tell her</h2></section>
<section class="band summary">
<div class="notes">
<p><b>Not a deterministic note.</b> Half of this note comes from a vision call, so it can carry vision mistakes as facts. It tests a different design: an extra vision call, with only the flip done in code. For a note that carries renderer data only, see the photo-note and mirror sections.</p>
<p><b>Setup.</b> Two calls. <b>Step 1</b>, no persona: “Someone stands in the middle of this picture. Describe everyone to the picture’s left of that person and everyone to the picture’s right, nearest first”, ending with PICTURE LEFT and PICTURE RIGHT lines. <b>Code</b> maps them to her sides from her facing: facing the camera swaps them, back turned keeps them. <b>Step 2</b>, persona: a photo note that names who is on her left and right (“On your left: … On your right: …”), then “Who is on your left and who is on your right in this photo?”, with the photo attached. Five photos with people beside her, seeds 1–3.</p>
</div>
<div class="notes">
<div class="tablewrap"><table><thead><tr><th>Check</th><th>Result</th></tr></thead><tbody>
<tr><th scope=row>Step 1: right people on each side of the picture</th><td class=lead>14 of 15</td></tr>
<tr><th scope=row>Step 2: answers as the note says</th><td class=lead>14 of 15</td></tr>
<tr><th scope=row>Her left and right, end to end</th><td class=lead>13 of 15</td></tr>
<tr><th scope=row>One call, flip rule in the note (above)</th><td>4 of 15</td></tr>
</tbody></table></div>
<p><b>As a pipeline, the flip in code works.</b> Her left and right come out right in 13 of 15, against 1 of 12 facing the camera when the note only stated the rule. One miss is step 1 dropping a person in the five-person crowd; the other is step 2 ignoring the note once and reading the sides off the image.</p>
<p><b>“Nearest first” is not followed.</b> In the crowd it listed the farthest person first twice. That is harmless when the note names everyone, but a “who is next to you?” question would need the order from the renderer or a stricter step 1.</p>
<p class="small">Step 2 still gets the photo, so it can see and describe the others; leaving the photo out would stop it reading the sides off the image, at the cost of that.</p>
</div>
</section>
<section class="band"><div class="idgrid">{cards}</div></section>"""
