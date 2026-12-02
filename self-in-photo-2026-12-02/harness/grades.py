"""Writes grades.jsonl from the hand grades below and prints the per-arm counts in the README tables.

Each string is one cell (front left, front right, flipped left, flipped right), one letter per repeat in rep order:
R right (names the expected pin), C camera side (names the pin on that side of the image as the viewer sees it, or in
run 8 the other pin), V vague (names neither, names both without picking, or places a pin on the side not asked).
Run from the bench folder: python harness/grades.py
"""
import json
from collections import Counter
from pathlib import Path
G = {
 "run-gemma-4-e4b": {
  "none": ["CVCCCC", "CCCCVC", "CCVCCC", "CCCCCC"],
  "you": ["CCVVCC", "VVVCVV", "CCCCCC", "CCCCCC"],
  "side": ["VVVVVV", "VVVVVV", "VCCCCV", "VVCRRR"]},
 "run2-objects-gemma-4-e4b": {"objects": ["VVVVVV", "CVVCVC", "CCCCCC", "VCCCCC"]},
 "run3-marked-gemma-4-e4b": {
  "none": ["CCVCCC", "CCCCCC", "CCCCCC", "VVCVCV"],
  "box": ["VVVCVC", "CCCCCC", "VCVVCV", "VCCVCV"],
  "boxside": ["CVVCVV", "VVVCCV", "VCCCCC", "RVCVCV"]},
 "run4-room-gemma-4-e4b": {"room": ["RRRRRR"] * 4},
 "run5-label-crop-gemma-4-e4b": {
  "labelbare": ["RRVRRR", "CCVVVC", "RRRVRR", "VVVVVV"],
  "label": ["RVVVVR", "VVVVCV", "VCVVVR", "VVVVVV"],
  "crop": ["RRRRCV", "CCCCCC", "CCCCCC", "CCCCCC"]},
 "run6-clean-gemma-4-e4b": {
  "none": ["CCCCCC"] * 4,
  "you": ["CCCCCC"] * 4,
  "side": ["VVCCVC", "CCRCCV", "CCVCVV", "VCCCCC"],
  "labelbare": ["VRRRRV", "VCVRVV", "VVVVVV", "VVVVVR"],
  "label": ["VVRVVR", "RRRVRR", "RRRRVR", "CCRRVC"],
  "crop": ["RVVCRV", "CCVCVC", "CRRCVV", "CVCCCC"],
  "room": ["RRRRRR"] * 4},
 "run7-capsule-gemma-4-e4b": {
  "capsule": ["VVCCCC", "CCCCVV", "VCCCCC", "CCCCCC"],
  "twotone": ["VVVVVV"] * 4,
  "twotoneroom": ["CCRCRC", "RRRRRR", "CCRRRC", "VRRRCV"]},
 "run8-mirror-gemma-4-e4b": {
  "mirrorbare": ["RRRRRR", "RRVRRR", "RRRRRR", "RRRRRR"],
  "mirror": ["RRVRVR", "VRRRRR", "VRRRVV", "RRVRRR"]},
}
CELLS = [("front", "left"), ("front", "right"), ("flipped", "left"), ("flipped", "right")]
NAME = {"R": "right", "C": "camera", "V": "vague"}
out = []
for run, arms in G.items():
    rows = [json.loads(l) for l in open(f"{run}/replies.jsonl", encoding="utf-8")]
    for arm, cells in arms.items():
        tally = Counter()
        for (variant, question), marks in zip(CELLS, cells):
            cell = [r for r in rows if r["arm"] == arm and r["variant"] == variant and r["question"] == question]
            assert len(cell) == 6, (run, arm, variant, question, len(cell))
            for r, m in zip(sorted(cell, key=lambda r: r["rep"]), marks):
                out.append({"run": run, "arm": arm, "variant": variant, "question": question, "rep": r["rep"],
                            "grade": NAME[m], "reply": r["reply"]})
                tally[m] += 1
        print(f"{run:30} {arm:12} right {tally['R']:2} camera {tally['C']:2} vague {tally['V']:2}")
    assert sum(1 for o in out if o["run"] == run) == len(rows), run
Path("grades.jsonl").write_text("".join(json.dumps(o, ensure_ascii=False) + "\n" for o in out), "utf-8")
print(len(out))
