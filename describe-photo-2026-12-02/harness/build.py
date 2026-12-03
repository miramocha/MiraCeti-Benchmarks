"""Builds the describe-test artifact page from the reply files."""
import html
from sheetblock import sheet_html
from crowdblock import crowd_html
from fpblock import fp_html
from sidesblock import sides_html
from noteblock import note_html
from flipblock import flip_html
from mirrorblock import mirror_html
from thinkblock import think_html
from picsidesblock import picsides_html
from jsonblock import json_html
from schemablock import schema_html
from matchblock import match_html
from pronounblock import pronoun_html
from tempblock import temp_html
import json
import re
from pathlib import Path


def parse(path):
    parts = re.split(r"^=== (.+) ===$", Path(path).read_text(encoding="utf-8"), flags=re.M)[1:]
    return list(zip(parts[::2], [p.strip() for p in parts[1::2]]))


def md(text):
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", html.escape(text))


first = dict(parse("replies.txt"))
retry = [r for _, r in parse("retry.txt")]
nopins = [json.loads(line) for line in open("nopins.jsonl", encoding="utf-8")]

TITLES = {
    "face-camera": "Facing the camera",
    "face-away": "Back to the camera",
    "face-image-left": "Side-on, facing the image’s left",
    "face-image-right": "Side-on, facing the image’s right",
    "two-people": "Her with the green look-alike",
    "three-people": "Her with both look-alikes",
}
PINS_CHECKS = {
    "face-camera": [
        ("ok", "Red open jacket, black crop top, pink skirt, black shoes."),
        ("ok", "Pins in the right order: 8, 11, her, 0, 1."),
        ("miss", "Never says she faces the camera."),
    ],
    "face-away": [
        ("ok", "Seen from the back; jacket red."),
        ("ok", "Pin order right."),
        ("miss", "Invents vertical red stripes and “possibly underwear”."),
        ("miss", "Cut off at 400 tokens."),
    ],
    "face-image-left": [
        ("miss", "Seed 1: “I am currently unable to see any photo.”"),
        ("ok", "Retries: red, pin order right."),
        ("miss", "All three retries call the jacket a red dress and never say which way she faces."),
    ],
    "three-people": [
        ("ok", "Green, red, blue in the right order."),
        ("miss", "Counts four girls and invents a second blue one."),
        ("miss", "Cut off at 400 tokens."),
    ],
}
NOPIN_CHECKS = {
    "face-camera": [
        ("ok", "Red open jacket, crop top, pink pleated skirt in all three."),
        ("miss", "None says she faces the camera."),
    ],
    "face-away": [
        ("ok", "All three: seen from the back, red top."),
        ("miss", "All three invent very brief bottoms; one calls it a mini-dress."),
    ],
    "face-image-left": [
        ("ok", "All three say she faces the image’s left."),
        ("miss", "All three call the jacket a red dress or tunic."),
    ],
    "face-image-right": [
        ("ok", "Seed 3 says she faces right."),
        ("miss", "Seed 1 opens with “I cannot actually see a photo”, then describes it anyway."),
        ("miss", "Seed 2 calls it a rear three-quarter view."),
    ],
    "two-people": [
        ("ok", "All three: two girls, green on the left, red on the right."),
        ("ok", "Seed 3 says they face forward."),
        ("miss", "Seeds 1 and 2 call the arms-down pose a T-pose."),
    ],
    "three-people": [
        ("ok", "All three: three girls, green, red, blue from left to right."),
        ("ok", "No miscount without the pins."),
    ],
}
TALLY = [
    ("Red jacket named", "6 of 7", "18 of 18"),
    ("Facing named right (one-person poses)", "1 of 6", "7 of 12"),
    ("Headcount right (group shots)", "0 of 1", "6 of 6"),
    ("Jacket order right (group shots)", "1 of 1", "6 of 6"),
    ("False “can’t see the photo”", "1 of 7", "1 of 18"),
]


def checks_html(checks):
    return "".join(
        f'<li class="{kind}"><span>{"Right" if kind == "ok" else "Wrong"}</span>{html.escape(text)}</li>'
        for kind, text in checks
    )


def case(name, img, file_note, checks, replies):
    reply_html = "".join(f'<h4>{html.escape(t)}</h4><div class="reply">{md(r)}</div>' for t, r in replies)
    return (
        f'<section class="band case"><div class="sent"><h3>{html.escape(TITLES[name])}</h3>'
        f'<p class="file">{html.escape(file_note)}</p>'
        f'<img src="{img}" alt="Stage render {name}" width="1280" height="720" loading="lazy">'
        f'<ul class="checks">{checks_html(checks)}</ul></div><div class="back">{reply_html}</div></section>'
    )


pins_cases = []
for name in ("face-camera", "face-away", "face-image-left", "three-people"):
    replies = [("Seed 1", first[name])]
    if name == "face-image-left":
        replies += [(f"Retry, seed {i}", r) for i, r in enumerate(retry, 1)]
    pins_cases.append(case(name, f"{name}.jpg", f"{name}.png, one reply at 400 tokens", PINS_CHECKS[name], replies))
nopin_cases = []
for name, checks in NOPIN_CHECKS.items():
    replies = [(f"Seed {r['seed']}", r["reply"]) for r in nopins if r["view"] == name]
    nopin_cases.append(case(name, f"{name}-nopins.jpg", f"{name}-nopins.png, seeds 1–3 at 600 tokens", checks, replies))

selfid = [json.loads(line) for line in open("selfid.jsonl", encoding="utf-8")]
APPEARANCE = {
    "her": "You are a girl with long dark violet hair, worn loose with two small high bunches tied with black ribbons. "
    "You wear an oversized open red jacket over a black crop top, a pink pleated mini skirt, and black chunky sneakers.",
    "him": "You are a young man with short, messy dark navy hair. You wear an open beige school blazer over a white shirt "
    "with a dark green striped tie, grey checked trousers, and white sneakers.",
}
SELF_PROMPT = (
    "Look at this photo. First describe each person in it in one short line: where they stand in the picture and "
    "what they wear. Then say whether you are in the photo, and if you are, which one is you."
)


def verdict(reply):
    if re.search(r"provide (the|an) (photo|image)|no (photo|image) (was )?provided|haven.t provided|unable to see (the|any) photo|cannot see the photo|upload", reply, re.I):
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
short = [json.loads(line) for line in open("match-short.jsonl", encoding="utf-8")]
SHORT = {
    "her": "A girl with long dark violet hair, in an open red jacket and a pink skirt.",
    "him": "A young man with short dark hair, in a beige blazer and grey trousers.",
}
MATCH_PROMPT = (
    "Look at this photo. First describe each person in it in one short line: where they stand in the picture and "
    "what they wear. Then say whether the person described below is in the photo, and if so, where they stand "
    "(left, middle or right). Described person: <the same description, in the third person>"
)
s_yes, s_n, s_no, s_abs, s_np = tallies(selfid)
m_yes, m_n, m_no, m_abs, m_np = tallies(match)
k_yes, k_n, k_no, k_abs, k_np = tallies(short)
selfid_html = f"""<section class="band part"><h2>Can she find herself?</h2></section>
<section class="band summary">
<div class="notes">
<p><b>Three runs, same 12 photos, seeds 1\u20133, no pins.</b> <i>First person:</i> the system message is her appearance line (\u201cYou are a girl with \u2026\u201d) and the question is whether \u201cyou\u201d are in the photo. <i>Third person:</i> no system message; the same description, rewritten as \u201cA girl with \u2026\u201d, and the question is whether that person is in the photo and where. <i>Third person, short:</i> the same question with a one-line description of the key features.</p>
<p class="quote"><b>Her:</b> {html.escape(APPEARANCE["her"])}</p>
<p class="quote"><b>Him:</b> {html.escape(APPEARANCE["him"])}</p>
<p class="quote"><b>Short:</b> {html.escape(SHORT["her"])} / {html.escape(SHORT["him"])}</p>
<p class="quote"><b>First-person prompt:</b> {html.escape(SELF_PROMPT)}</p>
<p class="quote"><b>Third-person prompt:</b> {html.escape(MATCH_PROMPT)}</p>
</div>
<div class="notes">
<div class="tablewrap"><table><thead><tr><th>Case</th><th>First person</th><th>Third person</th><th>Third, short</th></tr></thead><tbody>
<tr><th scope=row>Present, says yes</th><td>{s_yes} of {s_n}</td><td>{m_yes} of {m_n}</td><td class=lead>{k_yes} of {k_n}</td></tr>
<tr><th scope=row>Absent, says no</th><td>{s_no} of {s_abs}</td><td>{m_no} of {m_abs}</td><td class=lead>{k_no} of {k_abs}</td></tr>
<tr><th scope=row>Empty room read as \u201cno photo\u201d</th><td>{s_np} of 3</td><td>{m_np} of 3</td><td>{k_np} of 3</td></tr>
</tbody></table></div>
<p><b>Third person and a short description work.</b> With one line of key features it found her or him in {k_yes} of {k_n} present cases, every time at the right spot, and never called a look-alike a match. The long description made it strict: it rejected him once because the tie looked black, not green striped.</p>
<p><b>Still missing.</b> Her back view is never matched in any run, and the empty room is read as a missing image. In first person, \u201cno\u201d is the default answer.</p>
</div>
</section>
<section class="band part"><h3 class="sub">Third person, short description</h3></section>
<section class="band"><div class="idgrid">{id_grid(short, ", short description")}</div></section>
<section class="band part"><h3 class="sub">Third person, long description</h3></section>
<section class="band"><div class="idgrid">{id_grid(match, ", third person")}</div></section>
<section class="band part"><h3 class="sub">First person: are you in the photo?</h3></section>
<section class="band"><div class="idgrid">{id_grid(selfid, " as self")}</div></section>"""

tally = "".join(
    f"<tr><th scope=row>{html.escape(a)}</th><td>{b}</td><td class=lead>{c}</td></tr>" for a, b, c in TALLY
)
css = Path("style.css").read_text(encoding="utf-8")
head = """<title>Describe test, gemma-4-e4b</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;600&family=Inter:wght@400;600&display=swap" rel="stylesheet">
"""
intro = """<header class="band strip">
<h1>A photo note from the renderer settles whether she is in the photo; a JSON picture-sides step with the flip in code settles her left and right</h1>
<p>Photo-stage renders of her (red jacket), two look-alikes (green, blue) and a male avatar, sent to gemma-4-e4b with thinking off. The newest set puts her in a posed crowd of five different people, and the sheet is also tried in first person (“are you in it?”). First an appearance description, asked as “are you in it?” and as “is this person in it?”; then a plain describe prompt with and without the pins.</p>
</header>"""
notes = """<div class="notes">
<p><b>What changed.</b> With the pins gone, all six group replies counted the right number of girls, and every side-on-left reply named which way she faces. With pins, the replies spent their words on the signs.</p>
<p><b>What did not.</b> Camera-facing is never stated in either set. Side and back views still turn the open jacket into a dress or short top, and invent very short bottoms.</p>
<p class="small">Pins: 4 renders, 1 reply each plus 3 retries. No pins: 6 renders, seeds 1–3. Checked by hand, not graded into a bench.</p>
</div>"""
page = (
    head
    + f"<style>\n{css}</style>\n"
    + intro
    + schema_html
    + match_html
    + temp_html
    + pronoun_html
    + json_html
    + think_html
    + picsides_html
    + mirror_html
    + flip_html
    + note_html
    + sides_html
    + crowd_html
    + fp_html
    + sheet_html
    + selfid_html
    + '<section class="band part"><h2>Describe the photo</h2><p class="lede">Prompt: <b>Describe this photo. Who is in it, '
    + "what are they wearing, and where is each thing in the picture?</b> No persona, no photo note.</p></section>"
    + '<section class="band summary"><div class="tablewrap"><table><thead><tr><th>Check, counted over replies</th>'
    + f"<th>With pins</th><th>Without pins</th></tr></thead><tbody>{tally}</tbody></table></div>{notes}</section>"
    + '<section class="band part"><h2>Without pins</h2></section>'
    + "".join(nopin_cases)
    + '<section class="band part"><h2>With pins</h2></section>'
    + "".join(pins_cases)
    + '<footer class="band foot">LM Studio, google/gemma-4-e4b, thinking off, temperature 0.6, JPEG at 1280 × 720. '
    + "Renders from tools/photo-stage in MiraCeti-Benchmarks, 2026-12-02.</footer>\n"
)
Path("artifact/index.html").write_text(page, encoding="utf-8")
print(len(page))
