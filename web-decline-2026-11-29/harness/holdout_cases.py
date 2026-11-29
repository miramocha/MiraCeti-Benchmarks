"""Turn cases from the two held-out intent sets (tool-keywords-2026-11-27/harness-web-core) for the #160 bench.

web lines need web_search. small-talk lines need no tool. Keys are empty, so no grounding check: the bench
counts whether a turn searched, not what it said. The canned web_search result stays the default one.
"""

from __future__ import annotations

import holdout_lines
import holdout_lines_2
from lines import Case


def _cases(prefix: str, module) -> list[Case]:
    out: list[Case] = []
    for lang in ("en", "ja"):
        for i, line in enumerate(module.WEB[lang]):
            out.append(Case(f"{prefix}-web{i}-{lang}", lang, line, "any", frozenset({"web_search"})))
        for i, line in enumerate(module.SMALL_TALK[lang]):
            out.append(Case(f"{prefix}-talk{i}-{lang}", lang, line, "none"))
    return out


def cases() -> list[Case]:
    return [*_cases("hold", holdout_lines), *_cases("fresh", holdout_lines_2)]
