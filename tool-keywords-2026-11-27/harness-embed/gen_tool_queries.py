"""Write tool_queries.py: 3 English and 3 Japanese example requests per tool, for the embedding bench (#13).

qwen3.5-4b writes them from the tool's name and description alone, with thinking off and temperature 0, so the
real tools' intent examples and the bench lines never reach the prompt. Every tool, real and fake, gets the same
treatment. The output is frozen: the bench reads tool_queries.py and never calls this script.

    uv run --project CETIMIND python harness-embed/gen_tool_queries.py --base-url http://HOST:PORT/v1
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from pathlib import Path

if not os.environ.get("CETIMIND_DATA_DIR"):
    os.environ["CETIMIND_DATA_DIR"] = tempfile.mkdtemp(prefix="cetimind-embed-")
sys.path.insert(0, str(Path(__file__).parent))

import fake_tools  # noqa: E402
from intent_bench import CAPS, LIVE_TOOLS, MODEL  # noqa: E402

from cetimind.llm.client import LlmClient  # noqa: E402

PROMPT = """A voice assistant has this tool:

{name}: {description}

Write 3 short, varied things a user might say to the assistant that this tool handles, in English, and 3 in \
natural Japanese (not translations of the English ones). Write them as a person would speak, one sentence each, \
and don't name the tool.

Reply with JSON only: {{"en": ["...", "...", "..."], "ja": ["...", "...", "..."]}}"""


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", required=True)
    parser.add_argument("--out", default=str(Path(__file__).parent / "tool_queries.py"))
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    client = LlmClient(args.base_url, MODEL, "unused", max_tokens=1024, capabilities=CAPS)
    out: dict[str, dict[str, list[str]]] = {}
    try:
        for spec in (*LIVE_TOOLS, *fake_tools.FAKE_TOOLS):
            messages = [{"role": "user", "content": PROMPT.format(name=spec.name, description=spec.description)}]
            for attempt in range(3):
                text = client.chat(messages, temperature=0, think=False)
                body = text.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
                try:
                    got = json.loads(body)
                    if all(len(got.get(lang, ())) == 3 for lang in ("en", "ja")):
                        break
                except json.JSONDecodeError:
                    pass
                messages = [*messages, {"role": "assistant", "content": text},
                            {"role": "user", "content": "Reply with the JSON object only, 3 per language."}]
            else:
                sys.exit(f"no valid queries for {spec.name}: {text[:200]}")
            out[spec.name] = {lang: [str(q).strip() for q in got[lang]] for lang in ("en", "ja")}
            print(spec.name, json.dumps(out[spec.name], ensure_ascii=False), flush=True)
    finally:
        client.close()
    header = (
        '"""Example requests per tool for the embedding bench (#13), from gen_tool_queries.py on 2026-11-28.\n\n'
        "qwen3.5-4b wrote them from each tool's name and description alone, before any embedding run. Frozen: do\n"
        'not edit or regenerate for a rerun.\n"""\n\n'
        "QUERIES: dict[str, dict[str, list[str]]] = "
    )
    Path(args.out).write_text(header + json.dumps(out, ensure_ascii=False, indent=4) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
