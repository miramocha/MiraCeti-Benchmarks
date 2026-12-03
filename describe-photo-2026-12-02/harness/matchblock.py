"""The appearance-match section (enum and bool) of the describe-test page, from match-grades.json (graded in code)."""
import json

G = json.load(open("match-grades.json", encoding="utf-8"))
GROUPS = [
    ("Her alone (facing camera, back turned)", ["crowd/face-camera", "crowd/face-away"]),
    ("Her with others (three people, back turned, crowd)", ["crowd/three-people", "crowd/three-people-away", "crowd/crowd"]),
    ("Her with look-alikes (jackets, Z)", ["jackets/three-people", "z/three-people"]),
    ("No her (others only, shapes only)", ["crowd/others-only", "crowd/no-her"]),
    ("No her, look-alikes only (jackets, Z)", ["jackets/others-only", "z/others-only"]),
]


def cell(arm, keys, field):
    rows = [x for k in keys for x in G[arm]["photos"][k]]
    return f"{sum(x[field] for x in rows)} of {len(rows)}"


rows = "".join(
    f"<tr><th scope=row>{label}</th><td>{cell('enum', keys, 'ok')}</td><td>{cell('bool', keys, 'ok')}</td>"
    f"<td>{cell('bool', keys, 'feat_ok')}</td></tr>"
    for label, keys in GROUPS
)
match_html = f"""<section class="band part"><h2>Appearance match as an enum or a bool</h2></section>
<section class="band summary">
<div class="notes">
<p><b>Setup.</b> The scene-schema call again, with the 0–100 appearance_match swapped for a fixed answer. Enum arm: <code>appearance_match: same | similar | different | n/a</code> (“same if they are the reference person below, similar if they only look alike, different otherwise”). Bool arm: <code>is_reference_person</code> (“true only if they are the reference person below”). Eleven photos: the seven shape photos plus three people and others only from the jackets and Z look-alike sets. Seeds 1–3, thinking off.</p>
<p><b>Graded in code.</b> She stands at x 50, so the listed person nearest x 50 is her. A photo with her counts when she alone is flagged; a photo without her counts when nobody is. The feature match is computed in code from the same bool replies: a red top and a feature score of 2 or more.</p>
</div>
<div class="notes">
<div class="tablewrap"><table><thead><tr><th>Photos</th><th>Enum: same</th><th>Bool: true</th><th>Features matched in code</th></tr></thead><tbody>
{rows}
<tr><th scope=row>Wrong person flagged</th><td>{G['enum']['totals']['false_flags']}</td><td>{G['bool']['totals']['false_flags']}</td><td>–</td></tr>
</tbody></table></div>
</div>
<div class="notes">
<p><b>Enum: never “same”.</b> It answers n/a for nearly everyone, her included, and twice called her “different”. It never used “same” or “similar”, so n/a works as an escape hatch.</p>
<p><b>Bool: true only when she is alone.</b> With anyone else in the photo it answers false for everyone, her included. It never flagged the wrong person, not even a look-alike, so it is cautious rather than confused, but it cannot pick her out of a group.</p>
<p><b>Features matched in code work, look-alikes included.</b> The model reported the look-alikes’ features correctly (same hair and skirt, green or blue jacket). A score alone at cutoff 2 still passed them (2.5), so the red top is required: then 41 of 42 with her and 24 of 24 without, over both arms. A score of 3.5 or more alone gives 38 of 42 and 24 of 24. The model should report features and x; code decides who she is.</p>
</div>
</section>"""
