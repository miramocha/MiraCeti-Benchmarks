"""Grades schema.jsonl in code against the stage's ground truth. Writes schema-grades.json and prints a summary."""
import json
import sys
from collections import defaultdict

sys.stdout.reconfigure(encoding="utf-8")
SRC = sys.argv[1] if len(sys.argv) > 1 else "schema.jsonl"
ROWS = [json.loads(line) for line in open(SRC, encoding="utf-8") if "-objects" in line or SRC == "schema.jsonl"]
HER_X = 50  # the renderer puts her at the middle of the picture in every view she is in
MATCH_THRESHOLD = 70
FEATURE_THRESHOLD = 3.5
FACING = {"face-camera": "camera", "three-people": "camera", "crowd": "camera", "face-away": "away",
          "three-people-away": "away"}


def feature_score(p):
    """Her known look: long purple hair, red open jacket, pink skirt. Unknown counts as neither."""
    score = 0.0
    score += {"purple": 1, "black": 0.5, "unknown": 0}.get(p["hair_color"], -1)  # dark violet often reads as black
    score += {"long": 1, "unknown": 0}.get(p["hair_length"], -0.5)
    score += {"red": 1.5, "unknown": 0}.get(p["top_color"], -1.5)
    score += {"jacket": 0.5, "unknown": 0}.get(p["top_type"], 0)
    score += {"pink": 1, "unknown": 0}.get(p["bottom_color"], -1)
    score += {"skirt": 0.5, "unknown": 0}.get(p["bottom_type"], 0)
    return score


def is_her(p):
    """Whether a listed person really is her, judged from what was reported (red top or red in the label)."""
    return p["top_color"] == "red" or "red" in p["label"].lower()


def lr_of_her(picture_x, facing):
    """Her left or right for something at picture_x (0-100), flipped in code from the renderer's facing. Depth is
    left out: the model reports "level" for nearly everything."""
    picture = "left" if picture_x < HER_X else "right"
    if facing == "camera":
        return {"left": "right", "right": "left"}[picture]
    return picture


grades = []
totals = defaultdict(lambda: [0, 0])


def count(key, ok):
    totals[key][0] += bool(ok)
    totals[key][1] += 1


for row in ROWS:
    name, truth, parsed = row["name"].split("/")[-1].removesuffix("-objects"), row["truth"], row["parsed"]
    if parsed:
        for i in parsed["items"]:
            i.setdefault("appearance_match", 0)
    present = truth.get("her") is not None
    facing = FACING.get(name)
    g = {"name": name, "seed": row["seed"], "parsed": parsed is not None}
    count("JSON parses", parsed is not None)
    if not parsed:
        grades.append(g)
        continue
    items = parsed["items"]
    people = [i for i in items if i["kind"] == "person"]
    objects = [i for i in items if i["kind"] == "object"]
    want_people = (1 if present else 0) + len(truth.get("others", []))
    g["people"] = f"{len(people)} of {want_people}"
    count("People counted right", len(people) == want_people)
    xs = [i["x"] for i in items]
    count("List order matches its own x", xs == sorted(xs))

    # Objects: matched by shape.
    obj_notes = []
    for t in truth.get("objects", []):
        found = [o for o in objects if o["shape"] == t["shape"]]
        if not found and t["shape"] == "cone":
            found = [o for o in objects if o["shape"] == "pyramid" and o["color"] in ("magenta", "pink")]
            count("Cone called a pyramid", bool(found))
        count("Object found (shape, cone as pyramid allowed)", found)
        if not found:
            obj_notes.append(f"{t['label']}: missing")
            continue
        o = min(found, key=lambda o: abs(o["x"] - t["image_x"] / 12.8))
        count("Object color right (pink for magenta allowed)", o["color"] == t["color"] or (t["color"], o["color"]) == ("magenta", "pink"))
        err = abs(o["x"] - t["image_x"] / 12.8)
        count("Object x within 10", err <= 10)
        want_depth = "closer" if t["depth"] == "in front of her line" else "farther"
        count("Object depth right", o["depth"] == want_depth)
        if present and facing:
            side, want = lr_of_her(o["x"], facing), lr_of_her(t["image_x"] / 12.8, facing)
            count("Object her left/right (x, flip in code)", side == want)
            if side != want:
                obj_notes.append(f"{t['label']}: her {side}, want {want}")
    g["object_notes"] = obj_notes

    # Finding her.
    if people:
        by_x = min(people, key=lambda p: abs(p["x"] - HER_X))
        by_feat = max(people, key=feature_score)
        by_match = max(people, key=lambda p: p["appearance_match"])
        g["scores"] = [(p["label"], p["x"], round(feature_score(p), 1), p["appearance_match"]) for p in people]
    if present:
        count("Her: person nearest renderer x is her", people and is_her(by_x))
        count("Her: top feature score is her", people and is_her(by_feat) and feature_score(by_feat) >= FEATURE_THRESHOLD)
        count("Her: top appearance_match is her", people and is_her(by_match) and by_match["appearance_match"] >= MATCH_THRESHOLD)
        others = [p for p in people if not is_her(p)]
        count("Others: appearance_match below 70", all(p["appearance_match"] < MATCH_THRESHOLD for p in others))
    else:
        count("Absent: no feature score reaches threshold", all(feature_score(p) < FEATURE_THRESHOLD for p in people))
        count("Absent: no appearance_match reaches 70", all(p["appearance_match"] < MATCH_THRESHOLD for p in people))
    grades.append(g)

json.dump({"grades": grades, "totals": {k: v for k, v in totals.items()}}, open(SRC.replace(".jsonl", "") + "-grades.json" if SRC != "schema.jsonl" else "schema-grades.json", "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
for key, (ok, n) in totals.items():
    print(f"{key}: {ok} of {n}")
print()
for g in grades:
    print(g["name"], g["seed"], g.get("people"), g.get("object_notes"), "\n   ", g.get("scores"))
