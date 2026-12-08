#!/usr/bin/env python3
"""V5.6 adaptive render-pass selection. Requires TU_AUTOTUNE_ALGO=profiled."""
import json
import subprocess
import sys
from pathlib import Path
PIN = "64124d0257bd871af414b6c907c0a1b2862655e6"
REL = "src/freedreno/vulkan/tu_autotune.cc"
EDITS = json.loads("[[\"               /* If the RP duration exceeds a certain minimum duration threshold (i.e. has a large impact on frametime)\",\"               /* ALIEN V5.6: after both modes have a mature sample history,\\n                * reduce exploration of a substantially slower path. Bias to 5/95 only; subsequent upstream\\n                * exploration and lock rules still apply. */\\n               const uint64_t alien_min = MIN2(avg_gmem, avg_sysmem);\\n               const uint64_t alien_max = MAX2(avg_gmem, avg_sysmem);\\n               const bool alien_clear_winner =\\n                  sysmem_ema.count >= 15 && gmem_ema.count >= 15 &&\\n                  alien_min != 0 &&\\n                  alien_max - alien_min >= alien_min / 4 + (alien_min % 4 != 0) &&\\n                  alien_max >= GPU_TICKS_PER_US * 1'000;\\n               if (alien_clear_winner && avg_gmem < avg_sysmem && sysmem_prob > 5)\\n                  sysmem_prob = 5;\\n               else if (alien_clear_winner && avg_sysmem < avg_gmem && sysmem_prob < 95)\\n                  sysmem_prob = 95;\\n\\n               /* If the RP duration exceeds a certain minimum duration threshold (i.e. has a large impact on frametime)\"],[\"               uint64_t percent_diff = (100 * (max_avg - min_avg)) / min_avg;\",\"               uint64_t percent_diff = min_avg ? (100 * (max_avg - min_avg)) / min_avg : 0;\"]]")
def apply(root):
    if subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip() != PIN:
        raise SystemExit("Unexpected Mesa revision")
    p = root / REL
    s = p.read_text(encoding="utf-8")
    for old, new in EDITS:
        if s.count(old) != 1:
            raise SystemExit("Unexpected anchor: " + old)
        s = s.replace(old, new, 1)
    p.write_text(s, encoding="utf-8")
    print("V5.6: mature timing bias and zero-duration guard applied")
if __name__ == "__main__":
    apply(Path(sys.argv[1]))
