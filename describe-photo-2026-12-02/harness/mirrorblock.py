"""The mirror-trick section of the describe-test page, from mirror.jsonl and hand grades."""
import html
import json
import re

ROWS = [json.loads(line) for line in open("mirror.jsonl", encoding="utf-8")]
OK = ("ok", None)
UNDO = ("miss", "un-mirrors it: swaps the sides back")
GRADES = {
    "mirror": [
        [OK] * 3,
        [OK] * 3,
        [OK] * 3,
        [("miss", "says nobody is on her left"), OK, OK],
        [("ok", "names the farther pair (cyan boy, fox girl's side), sides right"), OK, OK],
    ],
    "mirror + line": [
        [OK, OK, UNDO],
        [UNDO, OK, UNDO],
        [UNDO] * 3,
        [OK] * 3,
        [UNDO, ("miss", "jumbled: puts herself on her own right"), UNDO],
    ],
}
LABEL = {"ok": "Right", "miss": "Wrong"}


def md(text):
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", html.escape(text))


def tally(arm):
    return sum(g[0] == "ok" for case in GRADES[arm] for g in case)


def cards(arm):
    rows = [r for r in ROWS if r["arm"] == arm]
    out = []
    for i, case in enumerate(GRADES[arm]):
        group = rows[i * 3:i * 3 + 3]
        first = group[0]
        folder, name = first["image"].split("/")
        stem = f"id-{folder.removeprefix('stage-shots-')}-{name.removesuffix('-nopins.png')}"
        img = f"{stem}-mirror.jpg" if first["facing"] == "camera" else f"{stem}.jpg"
        sent = "mirrored" if first["facing"] == "camera" else "as taken (back turned)"
        marks = "".join(
            f'<li class="{state}"><span>{LABEL[state]}</span>Seed {r["seed"]}: {html.escape(said or "right")}</li>'
            for r, (state, said) in zip(group, case)
        )
        out.append(
            f'<article class="idcard"><img src="{img}" alt="Photo sent {sent}" width="640" height="360" loading="lazy">'
            f'<p class="who">Sent {sent}</p><p class="want">Her left: {html.escape(first["want_left"])} · her right: {html.escape(first["want_right"])}</p>'
            f'<ul class="checks">{marks}</ul>'
            f'<details><summary>Seed 1: note and reply</summary><div class="reply"><p>{html.escape(first["note"])}</p>{md(first["reply"])}</div></details></article>'
        )
    return "".join(out)


mirror_html = f"""<section class="band part"><h2>Mirror the photo, note holds renderer data only</h2></section>
<section class="band summary">
<div class="notes">
<p><b>Setup.</b> When she faces the camera, the app mirrors the photo before sending it, so the picture’s left is her left; with her back turned it sends the photo as taken. The note carries only what the renderer knows: “(Photo note: you are in this photo, standing in the middle of the picture and facing the camera.)” One arm adds “The photo is mirrored, so the picture’s left is your left.” Same persona and question as the photo-note test; five photos with people beside her, seeds 1–3.</p>
<div class="tablewrap"><table><thead><tr><th>Her left and right</th><th>Result</th></tr></thead><tbody>
<tr><th scope=row>Mirrored, note doesn’t say so</th><td class=lead>{tally("mirror")} of 15</td></tr>
<tr><th scope=row>Mirrored, note says so</th><td>{tally("mirror + line")} of 15</td></tr>
<tr><th scope=row>Not mirrored, note states the flip rule (above)</th><td>4 of 15</td></tr>
</tbody></table></div>
</div>
<div class="notes">
<p><b>Mirror silently.</b> It already takes the picture’s left as her left, so a mirrored photo gives the right answer in 14 of 15, with no vision step and nothing but renderer data in the note.</p>
<p><b>Don’t tell it.</b> Saying the photo is mirrored makes it “undo” the mirror and swap the sides back: 6 of 15, and all of those right answers are the back-turned photo or one-off seeds.</p>
<p><b>Cost.</b> The model sees a mirrored scene: text in the photo reads backwards, and anything it says about the picture’s sides is reversed for the user. Mirror only while she faces the camera, and only for photos she is in.</p>
</div>
</section>
<section class="band part"><h3 class="sub">Mirrored, note doesn’t say so</h3></section>
<section class="band"><div class="idgrid">{cards("mirror")}</div></section>
<section class="band part"><h3 class="sub">Mirrored, note says so</h3></section>
<section class="band"><div class="idgrid">{cards("mirror + line")}</div></section>"""

if __name__ == "__main__":
    print(tally("mirror"), tally("mirror + line"))
