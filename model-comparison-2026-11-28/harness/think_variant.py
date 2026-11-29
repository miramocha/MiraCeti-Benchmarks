"""Scratch wrapper: run bench.py with the thinking request field swapped (2026-11-28 bolt check).

THINK_VARIANT picks the fields sent for thinking on / off:
  lownone  reasoning_effort low / none (CetiMind as shipped)
  onoff    reasoning_effort on / off
  onomit   reasoning_effort on / no field
  budget0  reasoning_effort low / none plus thinking_budget_tokens 0
"""
import os
import runpy
import sys
from pathlib import Path

import cetimind.llm.capabilities as caps
import cetimind.llm.client as client

VARIANTS = {
    "lownone": ({"reasoning_effort": "low"}, {"reasoning_effort": "none"}),
    "onoff": ({"reasoning_effort": "on"}, {"reasoning_effort": "off"}),
    "onomit": ({"reasoning_effort": "on"}, {}),
    "budget0": ({"reasoning_effort": "low"}, {"reasoning_effort": "none", "thinking_budget_tokens": 0}),
}
ON, OFF = VARIANTS[os.environ["THINK_VARIANT"]]
original = caps.thinking_fields


def thinking_fields(switch, on):
    if switch == caps.THINK_REASONING_EFFORT:
        return dict(ON if on else OFF)
    return original(switch, on)


caps.thinking_fields = thinking_fields
client.thinking_fields = thinking_fields
here = Path(__file__).parent
sys.argv = [str(here / "bench.py"), *sys.argv[1:]]
runpy.run_path(str(here / "bench.py"), run_name="__main__")
