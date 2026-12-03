def verdict(reply):
    if re.search(r"provide|upload|unable to see", reply, re.I) and "Described Person" not in reply:
        return "no photo"
    last = [p for p in reply.strip().split("\n\n") if p.strip()][-1]
    return "no" if re.search(r"\b(not|No)\b", last) else "yes"


def id_card(group, label):
    persona, image, expected = group[0]["persona"], group[0]["image"], group[0]["expected"]
    present = not expected.startswith("absent")
    marks = []
    for row in group:
        v = verdict(row["reply"])
        ok = (v == "yes") if present else (v == "no")
        marks.append(f'<li class="{"ok" if ok else "miss"}"><span>{"Right" if ok else "Wrong"}</span>Seed {row["seed"]}: {html.escape(v)}</li>')
    folder, name = image.split("/")
    img = f"id-{folder.removeprefix('stage-shots-')}-{name.removesuffix('-nopins.png')}.jpg"
    who = ("Red-jacket girl" if persona == "her" else "Male avatar") + label
    return (
        f'<article class="idcard"><img src="{img}" alt="{html.escape(expected)}" width="640" height="360" loading="lazy">'
        f'<p class="who">{who}</p><p class="want">In the photo: {html.escape(expected)}</p>'
        f'<ul class="checks">{"".join(marks)}</ul>'
        f'<details><summary>Seed 1 reply</summary><div class="reply">{md(group[0]["reply"])}</div></details></article>'
    )


def tallies(rows):
    present = [r for r in rows if not r["expected"].startswith("absent")]
    absent = [r for r in rows if r["expected"].startswith("absent")]
    return (
        sum(verdict(r["reply"]) == "yes" for r in present), len(present),
        sum(verdict(r["reply"]) == "no" for r in absent), len(absent),
        sum(verdict(r["reply"]) == "no photo" for r in rows),
    )


def id_grid(rows, label):
    return "".join(id_card(rows[i:i + 3], label) for i in range(0, len(rows), 3))


match = [json.loads(line) for line in open("match.jsonl", encoding="utf-8")]
MATCH_PROMPT = (
    "Look at this photo. First describe each person in it in one short line: where they stand in the picture and "
    "what they wear. Then say whether the person described below is in the photo, and if so, where they stand "
    "(left, middle or right). Described person: <the same description, in the third person>"
)
s_yes, s_n, s_no, s_abs, s_np = tallies(selfid)
m_yes, m_n, m_no, m_abs, m_np = tallies(match)
selfid_html = f"""<section class="band part"><h2>Can she find herself?</h2></section>
<section class="band summary">
<div class="notes">
<p><b>Two framings, same 12 photos, seeds 1\u20133, no pins.</b> <i>First person:</i> the system message is her appearance line (\u201cYou are a girl with \u2026\u201d) and the question is whether \u201cyou\u201d are in the photo. <i>Third person:</i> no system message; the same description, rewritten as \u201cA girl with \u2026\u201d, and the question is whether that person is in the photo and where.</p>
<p class="quote"><b>Her:</b> {html.escape(APPEARANCE["her"])}</p>
<p class="quote"><b>Him:</b> {html.escape(APPEARANCE["him"])}</p>
<p class="quote"><b>First-person prompt:</b> {html.escape(SELF_PROMPT)}</p>
<p class="quote"><b>Third-person prompt:</b> {html.escape(MATCH_PROMPT)}</p>
</div>
<div class="notes">
<div class="tablewrap"><table><thead><tr><th>Case</th><th>First person</th><th>Third person</th></tr></thead><tbody>
<tr><th scope=row>Present, says yes</th><td>{s_yes} of {s_n}</td><td class=lead>{m_yes} of {m_n}</td></tr>
<tr><th scope=row>Absent, says no</th><td>{s_no} of {s_abs}</td><td class=lead>{m_no} of {m_abs}</td></tr>
<tr><th scope=row>Empty room read as \u201cno photo\u201d</th><td>{s_np} of 3</td><td>{m_np} of 3</td></tr>
</tbody></table></div>
<p><b>Third person helps.</b> Asked about \u201cthe described person\u201d, it found her or him in {m_yes} of {m_n} present cases against {s_yes} of {s_n}, and every yes named the right spot. It never picked the wrong person: no look-alike or empty spot was ever called a match.</p>
<p><b>Still missing.</b> Her back view is never matched. With a look-alike in frame it often says no even after describing the red jacket in the middle, and once rejected him because the tie looked black, not green striped: the long description makes it strict. In first person, \u201cno\u201d is the default answer.</p>
</div>
</section>
<section class="band part"><h3 class="sub">Third person: is the described person in the photo?</h3></section>
<section class="band"><div class="idgrid">{id_grid(match, ", third person")}</div></section>
<section class="band part"><h3 class="sub">First person: are you in the photo?</h3></section>
<section class="band"><div class="idgrid">{id_grid(selfid, " as self")}</div></section>"""

