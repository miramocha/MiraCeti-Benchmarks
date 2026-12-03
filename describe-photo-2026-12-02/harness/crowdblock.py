"""The posed-crowd section of the describe-test page, from crowd.jsonl and hand grades."""
import html
import json
import re

ROWS = [json.loads(line) for line in open("crowd.jsonl", encoding="utf-8")]

# Per seed: "ok" (right answer, right spot), "soft" (found, wrong spot), "miss" (wrong answer). Order as crowd_test.py.
OK = ("ok", None)
MID_HIM = ("soft", "found him, says middle (he stands left of center)")
GRADES = {
    "short": [
        [OK] * 3,
        [("miss", "says no photo was given"), ("miss", "no: calls the skirt shorts"), ("miss", "no: calls the skirt shorts")],
        [OK] * 3,
        [OK] * 3,
        [OK] * 3,
        [OK] * 3,
        [("miss", "says no photo was given")] * 3,
        [OK] * 3,
        [MID_HIM] * 3,
        [OK] * 3,
        [OK] * 3,
    ],
    "sheet": [
        [OK] * 3,
        [OK] * 3,
        [OK] * 3,
        [OK] * 3,
        [("soft", "found her, says middle-left"), OK, OK],
        [OK] * 3,
        [("miss", "yes, left: invents two girls in red"), ("miss", "no people, so can’t tell"), ("miss", "no people, so can’t tell")],
        [("soft", "found him (“second figure from the left”), says middle"), MID_HIM, OK],
        [MID_HIM, OK, MID_HIM],
        [OK] * 3,
        [OK] * 3,
    ],
    "sheet+short": [
        [OK] * 3,
        [OK] * 3,
        [OK] * 3,
        [OK] * 3,
        [OK, ("soft", "found her, says middle-right"), OK],
        [OK] * 3,
        [OK, ("miss", "no people, so can’t tell"), ("miss", "no people, so can’t tell")],
        [OK, MID_HIM, MID_HIM],
        [MID_HIM] * 3,
        [OK] * 3,
        [OK, ("miss", "says the photo has no people, can’t tell"), ("miss", "no, but says the photo has no people")],
    ],
}
ARMS = [("short", "Short line only"), ("sheet", "Sheet only"), ("sheet+short", "Sheet + line")]
TALLY_LABEL = {"ok": "Right", "soft": "Spot", "miss": "Wrong"}


def md(text):
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", html.escape(text))


def tally(arm):
    rows = [r for r in ROWS if r["arm"] == arm]
    grades = [g for case in GRADES[arm] for g in case]
    present = [g for r, g in zip(rows, grades) if not r["expected"].startswith("absent")]
    absent = [(r, g) for r, g in zip(rows, grades) if r["expected"].startswith("absent")]
    found = sum(g[0] != "miss" for g in present)
    spot = sum(g[0] == "ok" for g in present)
    no = sum(g[0] == "ok" for _, g in absent)
    false_yes = sum(1 for _, g in absent if g[0] == "miss" and (g[1] or "").startswith("yes"))
    return found, spot, len(present), no, len(absent), false_yes


def cards(arm):
    rows = [r for r in ROWS if r["arm"] == arm]
    out = []
    for i, case in enumerate(GRADES[arm]):
        group = rows[i * 3:i * 3 + 3]
        persona, image, expected = group[0]["persona"], group[0]["image"], group[0]["expected"]
        img = f"id-crowd-{image.split('/')[1].removesuffix('-nopins.png')}.jpg"
        marks = "".join(
            f'<li class="{"miss" if state == "miss" else "ok" if state == "ok" else "soft"}"><span>{TALLY_LABEL[state]}</span>'
            f'Seed {r["seed"]}: {html.escape(said or "right")}</li>'
            for r, (state, said) in zip(group, case)
        )
        who = ("Her" if persona == "her" else "Him") + (" (line)" if arm == "short" else " (sheet)" if arm == "sheet" else " (sheet + line)")
        out.append(
            f'<article class="idcard"><img src="{img}" alt="{html.escape(expected)}" width="640" height="360" loading="lazy">'
            f'<p class="who">{who}</p><p class="want">In the photo: {html.escape(expected)}</p>'
            f'<ul class="checks">{marks}</ul>'
            f'<details><summary>Seed 1 reply</summary><div class="reply">{md(group[0]["reply"])}</div></details></article>'
        )
    return "".join(out)


T = {arm: tally(arm) for arm, _ in ARMS}
head_cells = "".join(f"<th>{label}</th>" for _, label in ARMS)


def row(label, fn):
    return f"<tr><th scope=row>{label}</th>" + "".join(f"<td>{fn(T[arm])}</td>" for arm, _ in ARMS) + "</tr>"


crowd_html = f"""<section class="band part"><h2>Posed crowd, five different people</h2></section>
<section class="band summary">
<div class="notes">
<p><b>Setup.</b> New photo set from the stage with VRMA poses: her in a hands-on-hips pose, plus the beige-blazer man, a pink bunny girl, a fox-eared girl and a small cyan-haired boy, each in a different pose. Up to five people, a back row, no look-alikes. Same three arms and prompts as above; the sheets are the old arms-down ones, so the pose never matches the sheet. 11 cases, seeds 1–3, graded by hand.</p>
<div class="sheets"><figure><img src="crowd-all.jpg" alt="All nine posed-set photos: her alone from four sides, with one, two and four others, the four others alone, and the empty room" width="1920" height="1200"><figcaption>All nine photos in the posed set, no pins. The two side views were not sent in this test.</figcaption></figure></div>
</div>
<div class="notes">
<div class="tablewrap"><table><thead><tr><th>Case</th>{head_cells}</tr></thead><tbody>
{row("Present, found", lambda t: f"{t[0]} of {t[2]}")}
{row("Present, found and right spot", lambda t: f"{t[1]} of {t[2]}")}
{row("Absent, says no", lambda t: f"{t[3]} of {t[4]}")}
{row("False match", lambda t: t[5])}
</tbody></table></div>
<p><b>Poses and a crowd don’t hurt finding her.</b> Every arm found her among five people in all three seeds, with the bunny girl’s arm reaching into her.</p>
<p><b>The back view still needs the sheet.</b> The line alone missed her back view 3 of 3 (it called the skirt shorts, or saw no photo). Both sheet arms got it 3 of 3, though the sheet shows her arms down and the photo doesn’t.</p>
<p><b>Different people stop the sheet’s false matches.</b> With no look-alikes, the sheet alone said no in all three four-person photos without her. Its one false match is the empty room again.</p>
<p><b>Left, middle, right breaks down in a crowd.</b> Most “wrong spot” answers are the man at 27% of the width, second of four or five, called “middle”. The model counts by people, not by image thirds. A spot check wants the order from the left, not thirds.</p>
<p><b>Empty room still fails.</b> 1 of 9 right across all arms. Twice, the sheet + line arm also said the photo of her alone had no people.</p>
<p class="small">“Spot” means found, wrong spot. False match means saying yes where nobody right is there.</p>
</div>
</section>
<section class="band part"><h3 class="sub">Short line only</h3></section>
<section class="band"><div class="idgrid">{cards("short")}</div></section>
<section class="band part"><h3 class="sub">Sheet only</h3></section>
<section class="band"><div class="idgrid">{cards("sheet")}</div></section>
<section class="band part"><h3 class="sub">Sheet + line</h3></section>
<section class="band"><div class="idgrid">{cards("sheet+short")}</div></section>"""

if __name__ == "__main__":
    for arm, label in ARMS:
        print(label, T[arm])
