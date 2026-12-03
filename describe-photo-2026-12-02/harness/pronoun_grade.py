"""Grades pronoun.jsonl: yes/no from the reply's last paragraph (as in the self-ID section), spot by keyword."""
import json
import re
import sys
from collections import defaultdict

sys.stdout.reconfigure(encoding="utf-8")
ROWS = [json.loads(line) for line in open("pronoun.jsonl", encoding="utf-8")]
SPOT = {"middle": r"\b(middle|center|centre)\b", "right": r"\bright\b"}


def verdict(reply):
    if re.search(r"provide (the|an) (photo|image)|no (photo|image) (was )?provided|haven.t provided|unable to see (the|any) photo|cannot see the photo|upload", reply, re.I):
        return "no photo"
    last = [p for p in reply.strip().split("\n\n") if p.strip()][-1]
    if re.search(r"\b(not|No)\b", last) or re.search(r"\b(cannot|no people|no one|nobody)\b", last, re.I):
        return "no"
    return "yes"


tot = defaultdict(lambda: defaultdict(int))
per = defaultdict(list)
for r in ROWS:
    v = verdict(r["reply"])
    last = [p for p in r["reply"].strip().split("\n\n") if p.strip()][-1]
    t = tot[r["arm"]]
    if r["expected"] == "absent":
        t["absent_n"] += 1
        t["absent_ok"] += v == "no"
        t["no_photo"] += v == "no photo"
        ok = v == "no"
    else:
        t["present_n"] += 1
        t["present_yes"] += v == "yes"
        spot = v == "yes" and re.search(SPOT[r["expected"]], last, re.I) is not None
        t["present_spot"] += spot
        ok = spot
    per[(r["arm"], r["image"])].append("ok" if ok else v)
for arm, t in tot.items():
    print(arm, dict(t))
for (arm, img), marks in per.items():
    print(f"  {arm:12} {img.split('/')[0][12:]:8} {img.split('/')[1].removesuffix('-nopins.png'):14} {marks}")
json.dump({a: dict(t) for a, t in tot.items()}, open("pronoun-grades.json", "w"), indent=1)
