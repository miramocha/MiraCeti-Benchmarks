from pathlib import Path

p = Path("build.py")
s = p.read_text(encoding="utf-8")


def esc(text):
    return "".join(c if ord(c) < 128 else chr(92) + "u%04x" % ord(c) for c in text)


def rep(a, b):
    global s
    for old, new in ((a, b), (esc(a), esc(b))):
        if s.count(old) == 1:
            s = s.replace(old, new)
            return
    raise SystemExit("not found: " + a[:70])


rep('if re.search(r"provide|upload|unable to see", reply, re.I) and "Described Person" not in reply:',
    'if re.search(r"provide|upload|unable to see", reply, re.I) and not re.search(r"described person", reply, re.I):')
rep('match = [json.loads(line) for line in open("match.jsonl", encoding="utf-8")]',
    'match = [json.loads(line) for line in open("match.jsonl", encoding="utf-8")]\n'
    'short = [json.loads(line) for line in open("match-short.jsonl", encoding="utf-8")]\n'
    'SHORT = {\n'
    '    "her": "A girl with long dark violet hair, in an open red jacket and a pink skirt.",\n'
    '    "him": "A young man with short dark hair, in a beige blazer and grey trousers.",\n'
    '}')
rep("m_yes, m_n, m_no, m_abs, m_np = tallies(match)",
    "m_yes, m_n, m_no, m_abs, m_np = tallies(match)\nk_yes, k_n, k_no, k_abs, k_np = tallies(short)")
rep("<p><b>Two framings, same 12 photos, seeds 1\u20133, no pins.</b>",
    "<p><b>Three runs, same 12 photos, seeds 1\u20133, no pins.</b>")
rep("and the question is whether that person is in the photo and where.</p>",
    "and the question is whether that person is in the photo and where. <i>Third person, short:</i> the same question "
    "with a one-line description of the key features.</p>")
rep('<p class="quote"><b>Him:</b> {html.escape(APPEARANCE["him"])}</p>',
    '<p class="quote"><b>Him:</b> {html.escape(APPEARANCE["him"])}</p>\n'
    '<p class="quote"><b>Short:</b> {html.escape(SHORT["her"])} / {html.escape(SHORT["him"])}</p>')
rep("<tr><th>Case</th><th>First person</th><th>Third person</th></tr>",
    "<tr><th>Case</th><th>First person</th><th>Third person</th><th>Third, short</th></tr>")
rep("<td>{s_yes} of {s_n}</td><td class=lead>{m_yes} of {m_n}</td></tr>",
    "<td>{s_yes} of {s_n}</td><td>{m_yes} of {m_n}</td><td class=lead>{k_yes} of {k_n}</td></tr>")
rep("<td>{s_no} of {s_abs}</td><td class=lead>{m_no} of {m_abs}</td></tr>",
    "<td>{s_no} of {s_abs}</td><td>{m_no} of {m_abs}</td><td class=lead>{k_no} of {k_abs}</td></tr>")
rep("<td>{s_np} of 3</td><td>{m_np} of 3</td></tr>",
    "<td>{s_np} of 3</td><td>{m_np} of 3</td><td>{k_np} of 3</td></tr>")
start = s.index("<p><b>Third person helps.</b>")
end = s.index("</div>\n</section>", start)
s = s[:start] + (
    "<p><b>Third person and a short description work.</b> With one line of key features it found her or him in "
    "{k_yes} of {k_n} present cases, every time at the right spot, and never called a look-alike a match. The long "
    "description made it strict: it rejected him once because the tie looked black, not green striped.</p>\n"
    "<p><b>Still missing.</b> Her back view is never matched in any run, and the empty room is read as a missing "
    "image. In first person, \\u201cno\\u201d is the default answer.</p>\n"
) + s[end:]
rep('<section class="band part"><h3 class="sub">Third person: is the described person in the photo?</h3></section>',
    '<section class="band part"><h3 class="sub">Third person, short description</h3></section>\n'
    '<section class="band"><div class="idgrid">{id_grid(short, ", short description")}</div></section>\n'
    '<section class="band part"><h3 class="sub">Third person, long description</h3></section>')
rep("<h1>gemma-4-e4b finds her in a photo when asked in the third person, not as \u201cyou\u201d</h1>",
    "<h1>Asked \u201cis this person in the photo?\u201d with a short description, gemma-4-e4b finds her 18 of 21 times</h1>")
p.write_text(s, encoding="utf-8")
print("patched")
