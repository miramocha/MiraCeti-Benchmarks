"""Pulls every summary table out of a block module's HTML, run once in describe/ (gemma) and once in describe-qwen/."""
import importlib
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))


def tables(folder, module, attr):
    here = os.getcwd()
    os.chdir(os.path.join(ROOT, folder))
    sys.path.insert(0, os.getcwd())
    try:
        for name in list(sys.modules):
            if name.endswith("block") or name in ("pronoun_test_text",):
                del sys.modules[name]
        page = getattr(importlib.import_module(module), attr)
    finally:
        sys.path.pop(0)
        os.chdir(here)
    out = []
    for t in re.findall(r"<table[^>]*>(.*?)</table>", page, re.S):
        head = [re.sub("<[^>]+>", "", h).strip() for h in re.findall(r"<th[^>]*>(.*?)</th>", (re.findall(r"<thead>(.*?)</thead>", t, re.S) or [""])[0], re.S)]
        rows = []
        for tr in re.findall(r"<tr>(.*?)</tr>", re.sub(r"<thead>.*?</thead>", "", t, flags=re.S), re.S):
            cells = [re.sub("<[^>]+>", "", c).strip() for c in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", tr, re.S)]
            rows.append(cells)
        out.append({"head": head, "rows": rows})
    return out


if __name__ == "__main__":
    module, attr = sys.argv[1], sys.argv[2]
    print(json.dumps({"gemma": tables("describe", module, attr), "qwen": tables("describe-qwen", module, attr)}, ensure_ascii=False, indent=1))
