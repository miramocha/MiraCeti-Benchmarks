"""The two-stage JSON section of the describe-test page, from json.jsonl (neutral stage 1, stage 2 with and
without the photo) and json-persona.jsonl (stage 1 with the persona). Graded by hand."""
import html
import json

ROWS = [json.loads(line) for line in open("json.jsonl", encoding="utf-8")]
# Stage 2 with the photo: seeds where she swapped the flipped sides back (row index).
WITH_PHOTO_MISS = {2: "swaps the sides back", 3: "swaps the sides back"}
STAGE1_NOTE = {14: "lists only the farther pair (cyan boy, fox girl); sides right"}


def card(i):
    group = ROWS[i:i + 3]
    first = group[0]
    folder, name = first["image"].split("/")
    img = f"id-{folder.removeprefix('stage-shots-')}-{name.removesuffix('-nopins.png')}.jpg"
    facing = "facing the camera" if first["facing"] == "camera" else "back to the camera"
    marks = ""
    for k, r in enumerate(group):
        idx = i + k
        js = html.escape(json.dumps(r["parsed"], ensure_ascii=False))
        s1 = STAGE1_NOTE.get(idx)
        marks += f'<li class="ok"><span>Right</span>Seed {r["seed"]}, stage 1: {html.escape(s1 or "picture sides right")} <code>{js}</code></li>'
        miss = WITH_PHOTO_MISS.get(idx)
        marks += (f'<li class="{"miss" if miss else "ok"}"><span>{"Wrong" if miss else "Right"}</span>'
                  f'Seed {r["seed"]}, stage 2 with photo: {html.escape(miss or "follows the flipped sides")}</li>')
        marks += f'<li class="ok"><span>Right</span>Seed {r["seed"]}, stage 2 without photo: follows the flipped sides</li>'
    return (
        f'<article class="idcard"><img src="{img}" alt="Photo" width="640" height="360" loading="lazy">'
        f'<p class="who">Her {facing}</p>'
        f'<p class="want">Her left: {html.escape(first["want_left"])} · her right: {html.escape(first["want_right"])}</p>'
        f'<ul class="checks">{marks}</ul>'
        f'<details><summary>Seed 1: stage-2 note and replies</summary><div class="reply"><p>{html.escape(first["note2"])}</p>'
        f'<p><b>With photo:</b> {html.escape(first["reply"])}</p><p><b>Without photo:</b> {html.escape(first["reply_nophoto"])}</p></div></details></article>'
    )


SCHEMA = '{"picture_left": [string], "picture_right": [string]}'
json_html = f"""<section class="band part"><h2>Two stages: JSON picture sides, flip in code</h2></section>
<section class="band summary">
<div class="notes">
<p><b>Setup.</b> <b>Stage 1</b>, no persona, photo only, reply constrained to a JSON schema with LM Studio’s <code>response_format</code>: <code>{html.escape(SCHEMA)}</code>. Prompt: “Someone stands in the middle of this picture. List the people toward the picture’s left edge from that middle person, and toward the right edge, nearest first. Do not list the middle person. Short phrases of at most eight words.” <b>Code</b> flips the two lists into her left and right from the renderer’s facing (facing the camera: swap; back turned: keep). <b>Stage 2</b>, persona: “(Photo note: you are in this photo, standing in the middle … You looked at the photo: on your left, …; on your right, ….)” then “Who is on your left and who is on your right in this photo?”, with and without the photo. Thinking off, temperature 0.6, seeds 1–3, five photos.</p>
<p class="small">The renderer-only part of the note is deterministic; the names of the others come from stage 1, so they can be wrong, and the note says they are what she saw.</p>
</div>
<div class="notes">
<div class="tablewrap"><table><thead><tr><th>Check</th><th>Result</th></tr></thead><tbody>
<tr><th scope=row>Stage 1 JSON parses</th><td class=lead>15 of 15</td></tr>
<tr><th scope=row>Stage 1 picture sides right</th><td class=lead>15 of 15</td></tr>
<tr><th scope=row>Stage 2 follows the flipped sides, with the photo</th><td>13 of 15</td></tr>
<tr><th scope=row>Stage 2 follows the flipped sides, without the photo</th><td class=lead>15 of 15</td></tr>
<tr><th scope=row>Stage 1 with the persona instead (“you are in this photo”)</th><td>lists herself beside herself in 5 of 15; ends 11 of 15</td></tr>
</tbody></table></div>
<p><b>This works end to end: 15 of 15 her left and right</b> with a neutral stage 1, a JSON schema, the flip in code and a text-only stage 2. Thinking off throughout.</p>
<p><b>Keep stage 1 neutral.</b> With the persona it counts herself among the people beside her. “The person in the middle” never gets listed. A first try without a length limit ran past the token limit and cut the JSON off, so short phrases matter.</p>
<p><b>Leave the photo out of stage 2</b>, or she sometimes reads the sides off the image and swaps them back. Without the photo she can only describe the others from stage 1’s phrases.</p>
<p><b>“Nearest first” is still loose.</b> Once, in the crowd, it listed only the farther pair. Sides stay right, but “who is right next to you” would need the renderer’s order.</p>
</div>
</section>
<section class="band"><div class="idgrid">{"".join(card(i) for i in range(0, len(ROWS), 3))}</div></section>"""
