"""Lines for the embedding bench (#13), with a dev or test split.

dev:  the 78 intent-bench lines and the first held-out set (holdout_lines.py). Configs, k and thresholds are
      chosen on these.
test: the fresh held-out set (holdout_lines_2.py) and the module-need lines (module_lines.py). Never used to
      choose anything.
"""

from __future__ import annotations

import importlib

from intent_bench import Line, all_lines
from module_lines import MODULE
from tool_filter import norm
from tool_keywords import CORE_TOOLS
from tool_queries import QUERIES


def holdout(module_name: str, prefix: str) -> list[Line]:
    module = importlib.import_module(module_name)
    out = []
    for lang in ("en", "ja"):
        for i, text in enumerate(module.WEB[lang]):
            out.append(Line(f"{prefix}-web{i}-{lang}", lang, text, "tool", frozenset({"web_search"}), "any"))
        for i, text in enumerate(module.SMALL_TALK[lang]):
            out.append(Line(f"{prefix}-talk{i}-{lang}", lang, text, "none", frozenset(), "none"))
    return out


def module_lines() -> list[Line]:
    out = []
    for i, lang in enumerate(("en", "ja")):
        for tool, texts in MODULE.items():
            out.append(Line(f"mod-{tool}-{lang}", lang, texts[i], "module", frozenset({tool}), "any"))
    return out


def source(line: Line) -> str:
    """bench, hold, fresh or mod."""
    head = line.id.split("-", 1)[0]
    return head if head in ("hold", "fresh", "mod") else "bench"


def split(line: Line) -> str:
    return "dev" if source(line) in ("bench", "hold") else "test"


def lines(sources: tuple[str, ...] = ("bench", "hold", "fresh", "mod")) -> list[Line]:
    out: list[Line] = []
    if "bench" in sources:
        out += all_lines()
    if "hold" in sources:
        out += holdout("holdout_lines", "hold")
    if "fresh" in sources:
        out += holdout("holdout_lines_2", "fresh")
    if "mod" in sources:
        out += module_lines()
    return out


class QueryReuseError(Exception):
    """An example request is a whole bench line, so the bench would measure copying."""


def check_queries(all_: list[Line]) -> None:
    """Raise when a ranked tool's example request is a whole line. Core tools are never ranked, so their examples
    are never embedded and are skipped: current_time's "What time is it right now?" is a bench line."""
    texts = {norm(" ".join(line.text.split())) for line in all_}
    for name, by_lang in QUERIES.items():
        if name in CORE_TOOLS:
            continue
        for query in (*by_lang["en"], *by_lang["ja"]):
            if norm(" ".join(query.split())) in texts:
                raise QueryReuseError(f"{name} example is a bench line: {query!r}")
