"""The thinking-on section of the describe-test page, from think.jsonl and hand grades."""
import html
import json
import re

ROWS = [json.loads(line) for line in open("think.jsonl", encoding="utf-8")]
OK = ("ok", None)
NOT_FLIPPED = ("miss", "not flipped: picture's left named as her left")
GRADES = {
    "note": [NOT_FLIPPED, NOT_FLIPPED, NOT_FLIPPED, OK, NOT_FLIPPED],
    "note + rule": [OK] * 5,
}
LABEL = {"ok": "Right", "miss": "Wrong"}


def md(text):
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", html.escape(text))


def tally(arm):
    return sum(g[0] == "ok" for g in GRADES[arm])


def cards():
    out = []
    for arm in ("note", "note + rule"):
        rows = [r for r in ROWS if r["arm"] == arm]
        for r, (state, said) in zip(rows, GRADES[arm]):
            folder, name = r["image"].split("/")
            img = f"id-{folder.removeprefix('stage-shots-')}-{name.removesuffix('-nopins.png')}.jpg"
            out.append(
                f'<article class="idcard"><img src="{img}" alt="Photo sent as taken" width="640" height="360" loading="lazy">'
                f'<p class="who">{"Note" if arm == "note" else "Note + flip rule"}, thinking on</p>'
                f'<p class="want">Her left: {html.escape(r["want_left"])} · her right: {html.escape(r["want_right"])}</p>'
                f'<ul class="checks"><li class="{state}"><span>{LABEL[state]}</span>{html.escape(said or "right")}</li></ul>'
                f'<details><summary>Thinking and reply</summary><div class="reply"><p><i>{html.escape(r["reasoning"])}</i></p>'
                f'<p>{html.escape(r["note"])}</p>{md(r["reply"])}</div></details></article>'
            )
    return "".join(out)


think_html = f"""<section class="band part"><h2>No mirror, thinking on, temperature 0</h2></section>
<section class="band summary">
<div class="notes">
<p><b>Setup.</b> Photos sent as taken. Renderer-only note, as in the photo-note test, with and without the flip rule (“Because you face the camera, your left is the picture’s right…”). Thinking on (<code>reasoning_effort: high</code>, LM Studio reasoning budget raised to 512), temperature 0, one run per photo. Same five photos and question.</p>
<p><b>The thinking still hits the cap.</b> Every reply stopped at 521 reasoning tokens with “Reasoning budget exhausted. Let’s answer now.”</p>
</div>
<div class="notes">
<div class="tablewrap"><table><thead><tr><th>Her left and right</th><th>Thinking on, temp 0</th><th>Thinking off, temp 0.6</th></tr></thead><tbody>
<tr><th scope=row>Note, no rule</th><td>{tally("note")} of 5</td><td>—</td></tr>
<tr><th scope=row>Note + flip rule</th><td class=lead>{tally("note + rule")} of 5</td><td>4 of 15</td></tr>
<tr><th scope=row>Mirrored, note silent</th><td>—</td><td class=lead>14 of 15</td></tr>
</tbody></table></div>
<p><b>Thinking makes the rule work.</b> With the rule, 5 of 5, the look-alike girls and the five-person crowd included; without it, only the back-turned photo is right, so thinking alone doesn’t flip. Without thinking the same rule gave 4 of 15. Five runs at temperature 0 is a small sample.</p>
</div>
</section>
<section class="band"><div class="idgrid">{cards()}</div></section>"""

if __name__ == "__main__":
    print(tally("note"), tally("note + rule"))
