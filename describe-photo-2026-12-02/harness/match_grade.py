"""Grades match-enum.jsonl and match-bool.jsonl in code. She stands at x 50 in every photo she is in, so the listed
person nearest x 50 (within 10) is taken as her; everyone else is someone else. Also scores features in code (as in
schema_grade.py) on the same replies, for comparison. Writes match-grades.json."""
import json
import sys

sys.stdout.reconfigure(encoding="utf-8")
FEATURE_CUTOFF = 2


def feature_score(p):
    score = 0.0
    score += {"purple": 1, "black": 0.5, "unknown": 0}.get(p["hair_color"], -1)
    score += {"long": 1, "unknown": 0}.get(p["hair_length"], -0.5)
    score += {"red": 1.5, "unknown": 0}.get(p["top_color"], -1.5)
    score += {"jacket": 0.5, "unknown": 0}.get(p["top_type"], 0)
    score += {"pink": 1, "unknown": 0}.get(p["bottom_color"], -1)
    score += {"skirt": 0.5, "unknown": 0}.get(p["bottom_type"], 0)
    return score


def is_match(p):
    """Her red jacket is the one feature look-alikes lack, so it is required on top of the score."""
    return p["top_color"] == "red" and feature_score(p) >= FEATURE_CUTOFF


def split(people, present):
    her = min(people, key=lambda p: abs(p["x"] - 50)) if present and people else None
    if her is not None and abs(her["x"] - 50) > 10:
        her = None
    return her, [p for p in people if p is not her]


def short(name):
    folder, stem = name.split("/")
    return f"{folder.removeprefix('stage-shots-')}/{stem.removesuffix('-objects').removesuffix('-nopins')}"


out = {}
ARMS = sys.argv[1:] or ["enum", "bool"]
for arm in ARMS:
    flag = (lambda p: p["appearance_match"] == "same") if arm.startswith("enum") else (lambda p: p["is_reference_person"])
    rows = [json.loads(line) for line in open(f"match-{arm}.jsonl", encoding="utf-8")]
    per_photo = {}
    tot = {"present_ok": 0, "present_n": 0, "absent_ok": 0, "absent_n": 0, "false_flags": 0,
           "feat_present_ok": 0, "feat_absent_ok": 0, "similar_on_lookalikes": 0, "lookalike_people": 0}
    for r in rows:
        present = r["truth"].get("her") is not None
        people = [i for i in (r["parsed"] or {"items": []})["items"] if i["kind"] == "person"]
        her, others = split(people, present)
        flagged_others = [p for p in others if flag(p)]
        tot["false_flags"] += len(flagged_others)
        feat_others = [p for p in others if is_match(p)]
        if present:
            ok = her is not None and flag(her) and not flagged_others
            feat_ok = her is not None and is_match(her) and not feat_others
            tot["present_ok"] += ok
            tot["present_n"] += 1
            tot["feat_present_ok"] += feat_ok
        else:
            ok = not flagged_others
            feat_ok = not feat_others
            tot["absent_ok"] += ok
            tot["absent_n"] += 1
            tot["feat_absent_ok"] += feat_ok
        if arm == "enum" and "jackets" in r["name"]:
            look = [p for p in others if p["top_color"] in ("green", "blue", "teal")]
            tot["lookalike_people"] += len(look)
            tot["similar_on_lookalikes"] += sum(p["appearance_match"] == "similar" for p in look)
        key = short(r["name"])
        note = []
        if present and (her is None or not flag(her)):
            note.append("her not flagged")
        note += [f"flags {p['label']}" for p in flagged_others]
        per_photo.setdefault(key, []).append({"seed": r["seed"], "ok": ok, "feat_ok": feat_ok, "note": "; ".join(note),
                                              "people": [(p["label"], p["x"], round(feature_score(p), 1),
                                                          p.get("appearance_match", p.get("is_reference_person")))
                                                         for p in people]})
    out[arm] = {"totals": tot, "photos": per_photo}
    print(arm, tot)
    for k, v in per_photo.items():
        print("  ", k, [("ok" if x["ok"] else "MISS") + ("" if x["feat_ok"] else "/featMISS") for x in v],
              [x["note"] for x in v if x["note"]])
json.dump(out, open("match-grades.json" if not sys.argv[1:] else f"match-grades-{'_'.join(ARMS)}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
