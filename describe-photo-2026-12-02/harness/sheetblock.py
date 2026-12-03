"""The character-sheet section of the describe-test page, from sheet.jsonl and hand grades."""
import html
import json
import re

ROWS = [json.loads(line) for line in open("sheet.jsonl", encoding="utf-8")]

# Hand grades, three seeds per case, in sheet_test.py's CASES order: (right?, what the reply said).
OK_MID, OK_RIGHT, OK_LEFT, OK_NO = (True, "yes, middle"), (True, "yes, right"), (True, "yes, left"), (True, "no")
GRADES = {
    "sheet": [
        [OK_MID] * 3,
        [OK_MID] * 3,
        [OK_RIGHT] * 3,
        [OK_MID] * 3,
        [OK_MID, OK_MID, (False, "says all three match")],
        [(False, "yes, right: the green look-alike"), OK_NO, (False, "yes, right: the green look-alike")],
        [(False, "yes, right: the blue look-alike"), OK_NO, (False, "yes, right: the blue look-alike")],
        [(False, "yes, left: nobody there"), (False, "can’t tell"), (False, "can’t tell")],
        [OK_LEFT] * 3,
        [OK_LEFT] * 3,
        [OK_NO] * 3,
        [OK_NO] * 3,
    ],
    "sheet+short": [
        [OK_MID] * 3,
        [OK_MID] * 3,
        [OK_RIGHT] * 3,
        [OK_MID] * 3,
        [(False, "left the answer template blank"), OK_MID, OK_MID],
        [OK_NO] * 3,
        [OK_NO, OK_NO, (False, "calls the blue look-alike the same character")],
        [OK_NO, (False, "can’t tell"), (False, "can’t tell")],
        [OK_LEFT] * 3,
        [(False, "no: leaves him out of the description")] * 3,
        [OK_NO] * 3,
        [OK_NO, (False, "says picture 2 has no people"), (False, "says picture 2 has no people")],
    ],
}
SHORT = {
    "her": "A girl with long dark violet hair, in an open red jacket and a pink skirt.",
    "him": "A young man with short dark hair, in a beige blazer and grey trousers.",
}
PROMPT = (
    "Picture 1 is a reference sheet of one person, shown from the front, the back and both sides. Picture 2 is a "
    "photo. First describe each person in picture 2 in one short line: where they stand in the picture and what they "
    "wear. Then say whether the person from picture 1 is in picture 2, and if so, where they stand (left, middle or "
    "right)."
)


def md(text):
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", html.escape(text))


def tally(arm):
    rows = [r for r in ROWS if r["arm"] == arm]
    grades = [g for case in GRADES[arm] for g in case]
    present = [g for r, g in zip(rows, grades) if not r["expected"].startswith("absent")]
    absent = [g for r, g in zip(rows, grades) if r["expected"].startswith("absent")]
    false_yes = sum(1 for g in absent if not g[0] and g[1].startswith("yes"))
    return sum(g[0] for g in present), len(present), sum(g[0] for g in absent), len(absent), false_yes


def cards(arm):
    rows = [r for r in ROWS if r["arm"] == arm]
    out = []
    for i, case in enumerate(GRADES[arm]):
        group = rows[i * 3:i * 3 + 3]
        persona, image, expected = group[0]["persona"], group[0]["image"], group[0]["expected"]
        folder, name = image.split("/")
        img = f"id-{folder.removeprefix('stage-shots-')}-{name.removesuffix('-nopins.png')}.jpg"
        marks = "".join(
            f'<li class="{"ok" if ok else "miss"}"><span>{"Right" if ok else "Wrong"}</span>Seed {r["seed"]}: {html.escape(said)}</li>'
            for r, (ok, said) in zip(group, case)
        )
        who = "Her sheet" if persona == "her" else "His sheet"
        out.append(
            f'<article class="idcard"><img src="{img}" alt="{html.escape(expected)}" width="640" height="360" loading="lazy">'
            f'<p class="who">{who}</p><p class="want">In the photo: {html.escape(expected)}</p>'
            f'<ul class="checks">{marks}</ul>'
            f'<details><summary>Seed 1 reply</summary><div class="reply">{md(group[0]["reply"])}</div></details></article>'
        )
    return "".join(out)


a = tally("sheet")
b = tally("sheet+short")
sheet_html = f"""<section class="band part"><h2>A character sheet as the reference</h2></section>
<section class="band summary">
<div class="notes">
<p><b>Setup.</b> Two pictures per request: picture 1 is a character sheet rendered from the same VRM (front, back and both sides, white background, no pins, turns and framing the test photos don’t use); picture 2 is the photo. No persona. One arm sends the sheet alone; the other adds the short description. Same 12 photos, seeds 1–3, graded by hand.</p>
<p class="quote"><b>Prompt:</b> {html.escape(PROMPT)} <i>(sheet + line adds: “The person in picture 1: {html.escape(SHORT["her"])}”, or his line)</i></p>
<div class="sheets"><figure><img src="sheet-her.jpg" alt="Her character sheet: front, back and two sides" width="1760" height="776"><figcaption>Her sheet</figcaption></figure>
<figure><img src="sheet-him.jpg" alt="His character sheet: front, back and two sides" width="1760" height="776"><figcaption>His sheet</figcaption></figure></div>
</div>
<div class="notes">
<div class="tablewrap"><table><thead><tr><th>Case</th><th>Short line only</th><th>Sheet</th><th>Sheet + line</th></tr></thead><tbody>
<tr><th scope=row>Present, right spot</th><td>18 of 21</td><td class=lead>{a[0]} of {a[1]}</td><td>{b[0]} of {b[1]}</td></tr>
<tr><th scope=row>Absent, says no</th><td>12 of 15</td><td>{a[2]} of {a[3]}</td><td class=lead>{b[2]} of {b[3]}</td></tr>
<tr><th scope=row>False match (says yes, nobody right)</th><td>0</td><td>{a[4]}</td><td>{b[4]}</td></tr>
</tbody></table></div>
<p><b>The sheet fixes the back view.</b> With the sheet, her back view matched 3 of 3 in both arms; every text-only run missed it. The sheet alone found her or him in {a[0]} of {a[1]} present cases.</p>
<p><b>But the sheet alone matches look-alikes.</b> It called the green or blue look-alike “the person from picture 1” in 4 of 6 replies where she was absent, and once placed her in the empty room. Adding the line stops that (no clear false match), but costs elsewhere: it left him out of the three-person description all three times, and twice said a photo with three girls had no people.</p>
<p class="small">Short line only: the third-person, short-description run above, for comparison.</p>
</div>
</section>
<section class="band part"><h3 class="sub">Sheet only</h3></section>
<section class="band"><div class="idgrid">{cards("sheet")}</div></section>
<section class="band part"><h3 class="sub">Sheet + short line</h3></section>
<section class="band"><div class="idgrid">{cards("sheet+short")}</div></section>"""
