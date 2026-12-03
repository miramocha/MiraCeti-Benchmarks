"""The first-person sheet section of the describe-test page, from fp-sheet.jsonl and hand grades."""
import html
import json
import re

ROWS = [json.loads(line) for line in open("fp-sheet.jsonl", encoding="utf-8")]

OK = ("ok", None)
MID_HIM = ("soft", "found himself, says middle (he stands left of center)")
NO_PEOPLE = ("miss", "no people, so can’t tell")
NO_PHOTO = ("miss", "says no photo was given")
# Per seed, in fp_sheet_test.py's CASES order: 12 look-alike cases, then 11 crowd cases.
GRADES = {
    "fp-sheet": [
        [OK] * 3,
        [OK] * 3,
        [OK] * 3,
        [("miss", "no: misses herself in the middle")] * 3,
        [OK] * 3,
        [("miss", "yes, right: claims the green look-alike"), OK, ("miss", "yes, right: claims the green look-alike")],
        [("miss", "yes, right: claims the blue look-alike"), OK, ("miss", "yes, left: claims the green look-alike")],
        [NO_PHOTO, NO_PEOPLE, NO_PEOPLE],
        [OK, MID_HIM, OK],
        [OK] * 3,
        [OK] * 3,
        [OK] * 3,
        [OK] * 3,
        [OK] * 3,
        [("miss", "no: misses herself on the right"), ("miss", "no: misses herself in the middle"), ("miss", "yes, left: claims the man")],
        [OK] * 3,
        [OK] * 3,
        [OK] * 3,
        [("miss", "no, but invents two people"), NO_PEOPLE, NO_PEOPLE],
        [MID_HIM, OK, OK],
        [MID_HIM, OK, OK],
        [OK] * 3,
        [OK] * 3,
    ],
    "fp-sheet+line": [
        [OK] * 3,
        [OK] * 3,
        [OK] * 3,
        [OK] * 3,
        [OK] * 3,
        [("miss", "yes, right: claims the green look-alike")] * 3,
        [("miss", "yes, right: claims the blue look-alike")] * 3,
        [("miss", "yes, middle: invents two people"), NO_PEOPLE, NO_PEOPLE],
        [OK] * 3,
        [OK] * 3,
        [OK] * 3,
        [OK] * 3,
        [OK] * 3,
        [OK] * 3,
        [OK] * 3,
        [OK] * 3,
        [OK] * 3,
        [("miss", "yes: claims the bunny girl"), OK, ("miss", "yes, middle: claims the bunny girl")],
        [("miss", "yes, middle: invents two people"), NO_PEOPLE, NO_PEOPLE],
        [OK, MID_HIM, OK],
        [MID_HIM] * 3,
        [OK] * 3,
        [OK] * 3,
    ],
}
ARMS = [("fp-sheet", "Sheet “of you”"), ("fp-sheet+line", "Sheet “of you” + “You are …”")]
LABEL = {"ok": "Right", "soft": "Spot", "miss": "Wrong"}


def md(text):
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", html.escape(text))


def graded(arm, photo_set):
    rows = [r for r in ROWS if r["arm"] == arm]
    grades = [g for case in GRADES[arm] for g in case]
    return [(r, g) for r, g in zip(rows, grades) if r["set"] == photo_set]


def tally(arm, photo_set):
    pairs = graded(arm, photo_set)
    present = [g for r, g in pairs if not r["expected"].startswith("absent")]
    absent = [g for r, g in pairs if r["expected"].startswith("absent")]
    return {
        "found": sum(g[0] != "miss" for g in present), "spot": sum(g[0] == "ok" for g in present), "present": len(present),
        "no": sum(g[0] == "ok" for g in absent), "absent": len(absent),
        "false": sum(1 for g in absent if g[0] == "miss" and (g[1] or "").startswith("yes")),
    }


def cards(arm, photo_set):
    pairs = graded(arm, photo_set)
    out = []
    for i in range(0, len(pairs), 3):
        group = pairs[i:i + 3]
        first = group[0][0]
        folder, name = first["image"].split("/")
        img = f"id-{folder.removeprefix('stage-shots-')}-{name.removesuffix('-nopins.png')}.jpg"
        marks = "".join(
            f'<li class="{state}"><span>{LABEL[state]}</span>Seed {r["seed"]}: {html.escape(said or "right")}</li>'
            for r, (state, said) in group
        )
        who = "Her" if first["persona"] == "her" else "Him"
        out.append(
            f'<article class="idcard"><img src="{img}" alt="{html.escape(first["expected"])}" width="640" height="360" loading="lazy">'
            f'<p class="who">{who}</p><p class="want">In the photo: {html.escape(first["expected"])}</p>'
            f'<ul class="checks">{marks}</ul>'
            f'<details><summary>Seed 1 reply</summary><div class="reply">{md(first["reply"])}</div></details></article>'
        )
    return "".join(out)


T = {(arm, s): tally(arm, s) for arm, _ in ARMS for s in ("lookalike", "crowd")}


def cell(t, key):
    if key == "found":
        return f"{t['found']} of {t['present']}"
    if key == "spot":
        return f"{t['spot']} of {t['present']}"
    if key == "no":
        return f"{t['no']} of {t['absent']}"
    return str(t["false"])


# Third-person results from the sections below, same photos, for comparison.
THIRD = {
    "lookalike": {"Sheet": "20 of 21 · 8 of 15 · 5", "Sheet + line": "17 of 21 · 10 of 15 · 0"},
    "crowd": {"Sheet": "24 of 24 · 6 of 9 · 1", "Sheet + line": "24 of 24 · 5 of 9 · 0"},
}


def table(photo_set):
    head = "".join(f"<th>{label}</th>" for _, label in ARMS)
    rows = [("Present, found", "found"), ("Present, right spot", "spot"), ("Absent, says no", "no"), ("False match", "false")]
    body = "".join(
        f"<tr><th scope=row>{label}</th>" + "".join(f"<td>{cell(T[(arm, photo_set)], key)}</td>" for arm, _ in ARMS) + "</tr>"
        for label, key in rows
    )
    return f'<div class="tablewrap"><table><thead><tr><th>Case</th>{head}</tr></thead><tbody>{body}</tbody></table></div>'


fp_html = f"""<section class="band part"><h2>First person with the sheet</h2></section>
<section class="band summary">
<div class="notes">
<p><b>Setup.</b> Same two pictures as the third-person sheet test, but the prompt says picture 1 is “a reference sheet of <i>you</i>” and asks “are you in picture 2?”. One arm sends only that; the other adds the short line as a system message, “You are a girl with long dark violet hair, in an open red jacket and a pink skirt.” (or his line). Both photo sets, seeds 1–3, graded by hand.</p>
<p class="quote"><b>Prompt:</b> Picture 1 is a reference sheet of you, shown from the front, the back and both sides. Picture 2 is a photo. First describe each person in picture 2 in one short line: where they stand in the picture and what they wear. Then say whether you are in picture 2, and if you are, where you stand (left, middle or right).</p>
<p><b>The sheet fixes first person’s “no”.</b> With text alone, first person found her 3 of 21. With the sheet it finds her or him in nearly every photo, back view included.</p>
<p><b>But first person claims look-alikes much more.</b> With the line, it said “that’s me” about the green or blue look-alike in all 6 replies where she was absent, and twice claimed the bunny girl in the crowd. Third person with the same sheet and line made no false match on either set.</p>
<p><b>The empty room fails here too</b>, and twice the line arm invented two people and placed herself between them.</p>
</div>
<div class="notes">
<h3 class="sub">Look-alike set (12 cases)</h3>
{table("lookalike")}
<h3 class="sub">Posed crowd (11 cases)</h3>
{table("crowd")}
<p class="small">Third person, for comparison (found · says no · false matches). Look-alike set: sheet {THIRD["lookalike"]["Sheet"]}; sheet + line {THIRD["lookalike"]["Sheet + line"]}. Crowd: sheet {THIRD["crowd"]["Sheet"]}; sheet + line {THIRD["crowd"]["Sheet + line"]}.</p>
</div>
</section>
<section class="band part"><h3 class="sub">Sheet “of you”, look-alike set</h3></section>
<section class="band"><div class="idgrid">{cards("fp-sheet", "lookalike")}</div></section>
<section class="band part"><h3 class="sub">Sheet “of you”, posed crowd</h3></section>
<section class="band"><div class="idgrid">{cards("fp-sheet", "crowd")}</div></section>
<section class="band part"><h3 class="sub">Sheet “of you” + “You are …”, look-alike set</h3></section>
<section class="band"><div class="idgrid">{cards("fp-sheet+line", "lookalike")}</div></section>
<section class="band part"><h3 class="sub">Sheet “of you” + “You are …”, posed crowd</h3></section>
<section class="band"><div class="idgrid">{cards("fp-sheet+line", "crowd")}</div></section>"""

if __name__ == "__main__":
    for key, value in T.items():
        print(key, value)
