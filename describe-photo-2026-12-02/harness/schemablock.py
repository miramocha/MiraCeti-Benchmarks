"""The scene-schema section of the describe-test page, from schema.jsonl and schema-grades.json (graded in code)."""
import html
import json

ROWS = [json.loads(line) for line in open("schema.jsonl", encoding="utf-8")]
T = json.load(open("schema-grades.json", encoding="utf-8"))["totals"]
VIEWS = {"face-camera": "Her alone, facing the camera", "face-away": "Her alone, back turned",
         "three-people": "Three people", "three-people-away": "Three people, her back turned",
         "crowd": "Crowd of five", "others-only": "Four others, no her", "no-her": "Shapes only"}


def t(key):
    ok, n = T[key]
    return f"{ok} of {n}"


def table(items):
    head = "<tr><th>x</th><th>kind</th><th>label</th><th>depth</th><th>hair</th><th>top</th><th>bottom</th><th>shape</th><th>match</th></tr>"
    body = ""
    for i in sorted(items, key=lambda i: i["x"]):
        person = i["kind"] == "person"
        body += (
            f"<tr><td>{i['x']}</td><td>{i['kind']}</td><td>{html.escape(i['label'])}</td><td>{i['depth']}</td>"
            f"<td>{(i['hair_color'] + ', ' + i['hair_length']) if person else ''}</td>"
            f"<td>{(i['top_color'] + ' ' + i['top_type']) if person else ''}</td>"
            f"<td>{(i['bottom_color'] + ' ' + i['bottom_type']) if person else ''}</td>"
            f"<td>{'' if person else i['color'] + ' ' + i['shape']}</td>"
            f"<td>{i['appearance_match'] if person else ''}</td></tr>"
        )
    return f'<div class="tablewrap"><table class="mini">{head}{body}</table></div>'


def card(row):
    img = f"id-crowd-{row['name']}-objects.jpg"
    return (
        f'<article class="idcard"><img src="{img}" alt="{html.escape(VIEWS[row["name"]])}" width="640" height="360" loading="lazy">'
        f'<p class="who">{html.escape(VIEWS[row["name"]])}</p>'
        f'<details><summary>Seed 1 items, sorted by x</summary>{table(row["parsed"]["items"])}</details></article>'
    )


SCHEMA_TEXT = ('items[]: kind (person|object), label, x (0–100), depth (closer|level|farther), facing, hair_color, '
               'hair_length, top_color, top_type, bottom_color, bottom_type, appearance_match (0–100), shape, color. '
               'All but label, x and appearance_match are fixed choices with unknown and n/a.')
schema_html = f"""<section class="band part"><h2>Scene schema: people and shapes, left to right</h2></section>
<section class="band summary">
<div class="notes">
<p><b>Setup.</b> New photos: six plain shapes on the floor (orange cube, teal pyramid, white sphere, black torus, yellow cylinder, magenta cone), two of them far behind, plus the posed people. One call, no persona: “List every person and every object in this photo, in order from the picture’s left edge to its right edge…”, with a reference line for appearance_match (her own short description). Reply constrained by a JSON schema: <code>{html.escape(SCHEMA_TEXT)}</code></p>
<p><b>Graded in code</b> against the stage’s ground truth. Code finds her three ways: the person nearest the renderer’s x for her (she stands at x 50), the best feature score (purple or black hair, long, red jacket, pink skirt), and the top appearance_match. Her left and right for each object come from x, flipped in code from her facing. Seven photos, seeds 1–3, thinking off.</p>
</div>
<div class="notes">
<div class="tablewrap"><table><thead><tr><th>Check</th><th>Result</th></tr></thead><tbody>
<tr><th scope=row>JSON parses</th><td class=lead>{t("JSON parses")}</td></tr>
<tr><th scope=row>People counted right</th><td class=lead>{t("People counted right")}</td></tr>
<tr><th scope=row>Shape found (cone as pyramid allowed)</th><td>{t("Object found (shape, cone as pyramid allowed)")}</td></tr>
<tr><th scope=row>Cone called a pyramid</th><td>{t("Cone called a pyramid")}</td></tr>
<tr><th scope=row>Object color right</th><td class=lead>{t("Object color right (pink for magenta allowed)")}</td></tr>
<tr><th scope=row>Object x within 10</th><td class=lead>{t("Object x within 10")}</td></tr>
<tr><th scope=row>Object her left/right (x, flip in code)</th><td class=lead>{t("Object her left/right (x, flip in code)")}</td></tr>
<tr><th scope=row>Object depth right</th><td>{t("Object depth right")}</td></tr>
<tr><th scope=row>List order follows x</th><td>{t("List order matches its own x")}</td></tr>
<tr><th scope=row>Her: nearest renderer x</th><td class=lead>{t("Her: person nearest renderer x is her")}</td></tr>
<tr><th scope=row>Her: top feature score</th><td>{t("Her: top feature score is her")}</td></tr>
<tr><th scope=row>Her: top appearance_match ≥ 70</th><td>{t("Her: top appearance_match is her")}</td></tr>
<tr><th scope=row>Absent: no feature score at threshold</th><td class=lead>{t("Absent: no feature score reaches threshold")}</td></tr>
<tr><th scope=row>Absent: no appearance_match ≥ 70</th><td>{t("Absent: no appearance_match reaches 70")}</td></tr>
</tbody></table></div>
</div>
<div class="notes">
<p><b>Reliable:</b> the JSON, the head count, colors, x (within 10 of the truth in nearly every case), and her left and right worked out from x in code (85 of 86). Finding her by the renderer’s x never failed.</p>
<p><b>Not reliable:</b> depth (it answers “level” for almost everything, even shapes two metres behind), shape names (the round cone is always a “pyramid”, a fair naming overlap), and the list order (it lists the people first, then the objects), so code should sort by x and ignore depth.</p>
<p><b>Feature score beats appearance_match.</b> Scored in code, the features find her 13 of 15 and never pass the threshold without her; appearance_match finds her only 6 of 15 (it often gives her 0 when others are in the photo) and once gave the bunny girl 100. Counting black hair as half a match for dark violet matters: without it the feature score found her 10 of 15.</p>
</div>
</section>
<section class="band"><div class="idgrid">{"".join(card(r) for r in ROWS if r["seed"] == 1)}</div></section>"""
