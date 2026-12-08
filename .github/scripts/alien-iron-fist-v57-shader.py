#!/usr/bin/env python3
"""V5.7 experimental A830 fragment shader scheduling, on the V5.1 baseline."""
from pathlib import Path
import subprocess
import sys
PIN = "64124d0257bd871af414b6c907c0a1b2862655e6"
REL = "src/freedreno/ir3/ir3_sched.c"
OLD = "   if (ctx->sy_index - ctx->first_outstanding_sy_index >= 8 && is_sy_producer(instr))\n      return true;"
NEW = "   /* ALIEN V5.7: conservative fragment scheduling experiment on A830.\n    * This is a soft scheduler preference, not a hardware queue limit.\n    * Keep all dependency, hazard and fallback scheduling rules intact. */\n   unsigned sy_limit = 8;\n   if (ctx->compiler->gen == 8 && ctx->ir->type == MESA_SHADER_FRAGMENT &&\n       ctx->compiler->dev_id) {\n      const uint32_t chip = (uint32_t)ctx->compiler->dev_id->chip_id;\n      if (chip == 0x44050000u || chip == 0x44050001u)\n         sy_limit = 6;\n   }\n   if (ctx->sy_index - ctx->first_outstanding_sy_index >= (int)sy_limit &&\n       is_sy_producer(instr))\n      return true;"
def apply(root):
    if subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip() != PIN:
        raise SystemExit("Unexpected Mesa revision")
    p = root / REL
    s = p.read_text(encoding="utf-8")
    if s.count(OLD) != 1:
        raise SystemExit("Unexpected scheduler source")
    p.write_text(s.replace(OLD, NEW, 1), encoding="utf-8")
    print("V5.7: A830 fragment soft SY scheduling limit 8 -> 6")
if __name__ == "__main__":
    apply(Path(sys.argv[1]))
