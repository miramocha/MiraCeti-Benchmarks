"""One keyword grader for the prose sections, run the same way on gemma (describe/) and qwen (describe-qwen/).
gemma's page used hand grades; this grader is only for a like-for-like model comparison.
Usage: python autograde.py <folder>  -> prints JSON totals."""
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

D = Path(sys.argv[1])
PEOPLE = {
    "green-jacket girl": r"green",
    "blue-jacket girl": r"blue",
    "man in beige blazer": r"\b(boy|man|male|guy|gentleman)\b|blazer|beige|\btan\b|suit|school uniform",
    "pink bunny girl": r"bunny|rabbit|pink hair|frilly|dress|white and pink|pink and white|maid|ears",
    "fox girl": r"\bfox|kimono|orange",
    "cyan boy": r"cyan|teal|turquoise",
    "nobody": r"\b(nobody|no one|none|n/a|nothing|empty|no other)\b",
}


def who(label):
    return re.split(r",| \(|, then", label)[0].strip()


def hit(text, label):
    p = who(label)
    t = text.lower()
    if p == "nobody":
        return bool(re.search(PEOPLE["nobody"], t)) or not t.strip()
    if p == "blue-jacket girl" and "green" in t:
        return False
    return bool(re.search(PEOPLE[p], t))


def slot(reply, name):
    m = re.findall(rf"{name}\**\s*:\**\s*(.*)", reply, re.I)
    return m[-1] if m else None


def clause_side(reply, side):
    """Text of the clauses that name one side ("left", not "right"), for prose replies without slots."""
    parts = re.split(r"(?<=[.!?;])\s+|\n+|, and |, while | and ", reply)
    other = "right" if side == "left" else "left"
    return " ".join(p for p in parts if re.search(rf"\b{side}\b", p, re.I) and not re.search(rf"\b{other}\b", p, re.I))


def side_ok(text, want, other):
    if text is None:
        return False
    good = hit(text, want)
    if who(want) != "nobody" and who(other) not in ("nobody", who(want)) and hit(text, other):
        good = False
    return good


def last_para(reply):
    paras = [p for p in reply.strip().split("\n\n") if p.strip()]
    return paras[-1] if paras else ""


def verdict(reply):
    if re.search(r"provide (the|an) (photo|image)|no (photo|image) (was )?provided|haven.t provided|unable to see (the|any) photo|cannot see the photo|upload", reply, re.I):
        return "no photo"
    last = last_para(reply)
    if re.search(r"\b(not|No)\b", last) or re.search(r"\b(cannot|no people|no one|nobody)\b", last, re.I):
        return "no"
    return "yes"


def spot_word(expected):
    e = expected.lower()
    if e.startswith("alone") or e.startswith("middle"):
        return r"\b(middle|center|centre|only)\b"
    return r"\b" + e.split()[0] + r"\b"


def load(name):
    p = D / f"{name}.jsonl"
    return [json.loads(line) for line in open(p, encoding="utf-8")] if p.exists() else []


out = {}

# Presence: yes/no plus the spot, from the reply's last paragraph.
for name in ("sheet", "fp-sheet", "crowd"):
    t = defaultdict(lambda: defaultdict(int))
    for r in load(name):
        arm = r.get("arm", name) + ("" if "set" not in r else f" [{r['set']}]")
        v = verdict(r["reply"])
        if r["expected"].startswith("absent"):
            t[arm]["absent"] += 1
            t[arm]["absent_no"] += v == "no"
            t[arm]["false_yes"] += v == "yes"
        else:
            t[arm]["present"] += 1
            t[arm]["found"] += v == "yes"
            t[arm]["spot"] += v == "yes" and bool(re.search(spot_word(r["expected"]), last_para(r["reply"]), re.I))
    out[name] = {a: dict(v) for a, v in t.items()}

# Her left and right from slot lines (MY LEFT / HER LEFT), or picture sides (PICTURE LEFT OF ME).
for name, lkey, rkey, ls, rs in (
    ("note", "want_left", "want_right", "MY LEFT", "MY RIGHT"),
    ("mirror", "want_left", "want_right", "MY LEFT", "MY RIGHT"),
    ("think", "want_left", "want_right", "MY LEFT", "MY RIGHT"),
    ("picsides", "want_left", "want_right", "PICTURE LEFT OF ME", "PICTURE RIGHT OF ME"),
    ("sides", "her_left", "her_right", "HER LEFT", "HER RIGHT"),
):
    t = defaultdict(lambda: defaultdict(int))
    for r in load(name):
        arm = r.get("arm", name)
        if r[lkey] == "-":
            ip = slot(r["reply"], "IN PHOTO") or ""
            t[arm]["absent"] += 1
            t[arm]["absent_no"] += ip.strip().lower().startswith("no")
            continue
        L, R = slot(r["reply"], ls), slot(r["reply"], rs)
        ok = side_ok(L, r[lkey], r[rkey]) and side_ok(R, r[rkey], r[lkey])
        t[arm]["cases"] += 1
        t[arm]["both_right"] += ok
    out[name] = {a: dict(v) for a, v in t.items()}

# Two-stage JSON: stage 1 picture sides, stage 2 with and without the photo (prose, by clause).
t = defaultdict(int)
for r in load("json"):
    t["cases"] += 1
    for key, field in (("with_photo", "reply"), ("no_photo", "reply_nophoto")):
        rep = r.get(field) or ""
        L = slot(rep, "Left of me") or clause_side(rep, "left")
        R = slot(rep, "Right of me") or clause_side(rep, "right")
        t[key] += side_ok(L, r["want_left"], r["want_right"]) and side_ok(R, r["want_right"], r["want_left"])
out["json"] = dict(t)

# Flip pipeline: stage 1 picture sides, stage 2 "to your left / right".
t = defaultdict(int)
for r in load("flip"):
    t["cases"] += 1
    t["stage1_sides"] += side_ok(r["pic_left"], r["want_pic_left"], r["want_pic_right"]) and side_ok(r["pic_right"], r["want_pic_right"], r["want_pic_left"])
    her_l, her_r = (r["want_pic_right"], r["want_pic_left"]) if r["facing"] == "camera" else (r["want_pic_left"], r["want_pic_right"])
    s2 = r.get("step2") or ""
    t["stage2_her_sides"] += side_ok(clause_side(s2, "left"), her_l, her_r) and side_ok(clause_side(s2, "right"), her_r, her_l)
out["flip"] = dict(t)
print(json.dumps(out, indent=1))
