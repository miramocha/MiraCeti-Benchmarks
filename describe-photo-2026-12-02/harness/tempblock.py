"""Temperature 0 against 0.6 for the bool scene schema, from the graders' JSON files."""
import json
from collections import defaultdict

A = json.load(open("match-bool-grades.json", encoding="utf-8"))["totals"]
B = json.load(open("match-bool-t0-grades.json", encoding="utf-8"))["totals"]
M = json.load(open("match-grades-bool_bool-t0.json", encoding="utf-8"))


def same_json(path):
    d = defaultdict(set)
    for line in open(path, encoding="utf-8"):
        r = json.loads(line)
        d[r["name"]].add(json.dumps(r["parsed"], sort_keys=True))
    return f"{sum(len(v) == 1 for v in d.values())} of {len(d)}"


def t(T, key):
    return f"{T[key][0]} of {T[key][1]}"


def m(arm, ok, n):
    T = M[arm]["totals"]
    return f"{T[ok]} of {T[n]}"


ROWS = [
    ("JSON parses", t(A, "JSON parses"), t(B, "JSON parses")),
    ("People counted right", t(A, "People counted right"), t(B, "People counted right")),
    ("Shape found (cone as pyramid allowed)", t(A, "Object found (shape, cone as pyramid allowed)"), t(B, "Object found (shape, cone as pyramid allowed)")),
    ("Object color right", t(A, "Object color right (pink for magenta allowed)"), t(B, "Object color right (pink for magenta allowed)")),
    ("Object x within 10", t(A, "Object x within 10"), t(B, "Object x within 10")),
    ("Object her left/right (x, flip in code)", t(A, "Object her left/right (x, flip in code)"), t(B, "Object her left/right (x, flip in code)")),
    ("Object depth right", t(A, "Object depth right"), t(B, "Object depth right")),
    ("Her found, features matched in code", m("bool", "feat_present_ok", "present_n"), m("bool-t0", "feat_present_ok", "present_n")),
    ("No her, nobody matched in code", m("bool", "feat_absent_ok", "absent_n"), m("bool-t0", "feat_absent_ok", "absent_n")),
    ("Bool: her flagged, others not", m("bool", "present_ok", "present_n"), m("bool-t0", "present_ok", "present_n")),
    ("Same JSON for seeds 1–3", same_json("match-bool.jsonl"), same_json("match-bool-t0.jsonl")),
]
body = "".join(f"<tr><th scope=row>{a}</th><td>{b}</td><td class=lead>{c}</td></tr>" for a, b, c in ROWS)
temp_html = f"""<section class="band part"><h2>Scene schema at temperature 0</h2></section>
<section class="band summary">
<div class="notes">
<p><b>Setup.</b> The bool scene schema from the section above, unchanged (thinking off, seeds 1–3, the same eleven photos), with temperature 0 in place of 0.6. Object checks use the seven shape photos; the her and no-her rows use all eleven.</p>
</div>
<div class="notes">
<div class="tablewrap"><table><thead><tr><th>Check</th><th>0.6</th><th>0</th></tr></thead><tbody>{body}</tbody></table></div>
</div>
<div class="notes">
<p><b>Temperature 0 is a little better on every field that matters</b> and never worse: more shapes found, x closer, her left and right right every time, and the features matched in code found her in all 21 photos, the crowd included. It is steadier but not fully deterministic: seeds still change the JSON for six of eleven photos.</p>
<p><b>Unchanged:</b> depth is still unusable, and the bool still answers false for her once anyone else is in the photo. Calling the round cone a pyramid is a fair naming overlap, not a vision error; code should match objects by color and x, not by shape name.</p>
</div>
</section>"""
