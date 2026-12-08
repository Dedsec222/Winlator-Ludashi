#!/usr/bin/env python3
"""IRON FIST V5.1: equivalent IR3 register-pressure search.
Does not alter subgroup width rules, register limits or barrier workarounds.
"""
import subprocess
import sys
from pathlib import Path

PIN = "64124d0257bd871af414b6c907c0a1b2862655e6"
OLD = "   while (target <= limit / (2 * 4) &&\n          ir3_should_double_threadsize(v, target) == double_threadsize &&\n          ir3_get_reg_dependent_max_waves(v->compiler, target,\n                                          double_threadsize) >= target_waves)\n      target++;\n\n   return (target - 1) * 2 * 4;"
NEW = "   /* The wave-size decision can only change from double to single as\n    * register count increases. For a fixed wave size, the register-limited\n    * wave count is non-increasing for positive register counts. Find the\n    * same upper bound without repeatedly rescanning the shader IR. */\n   unsigned max_target = limit / (2 * 4);\n   if (target > max_target)\n      return (target - 1) * 2 * 4;\n\n   while (target < max_target) {\n      unsigned mid = target + (max_target - target + 1) / 2;\n      if (ir3_should_double_threadsize(v, mid) == double_threadsize &&\n          ir3_get_reg_dependent_max_waves(v->compiler, mid,\n                                          double_threadsize) >= target_waves)\n         target = mid;\n      else\n         max_target = mid - 1;\n   }\n\n   return target * 2 * 4;"

def apply(root):
    if subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip() != PIN:
        raise SystemExit("Unexpected Mesa revision")
    p = root / "src/freedreno/ir3/ir3_ra.c"
    s = p.read_text(encoding="utf-8")
    if s.count(OLD) != 1:
        raise SystemExit("Unexpected IR3 pressure search")
    p.write_text(s.replace(OLD, NEW, 1), encoding="utf-8")
    print("ALIEN V5.1: equivalent IR3 pressure-bound binary search")

if __name__ == "__main__":
    apply(Path(sys.argv[1]))
