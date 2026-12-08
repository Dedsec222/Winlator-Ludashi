#!/usr/bin/env python3
"""V5.8: conservative A830 fragment branch flattening experiment on V5.7."""
from pathlib import Path
import subprocess
import sys
PIN = "64124d0257bd871af414b6c907c0a1b2862655e6"
REL = "src/freedreno/ir3/ir3_nir.c"
OLD = "      nir_opt_peephole_select_options peephole_select_options = {\n         .limit = 16,"
NEW = "      /* ALIEN V5.8: A830 fragment shaders may benefit from retaining\n       * medium-sized conditional regions instead of speculating both paths.\n       * Keep explicit shader control-flow hints and NIR legality checks. */\n      bool alien_a830_fs = compiler->gen == 8 &&\n         s->info.stage == MESA_SHADER_FRAGMENT && compiler->dev_id &&\n         ((uint32_t)compiler->dev_id->chip_id == 0x44050000u ||\n          (uint32_t)compiler->dev_id->chip_id == 0x44050001u);\n      nir_opt_peephole_select_options peephole_select_options = {\n         .limit = alien_a830_fs ? 8 : 16,"
def apply(root):
    if subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip() != PIN:
        raise SystemExit("Unexpected Mesa revision")
    p = root / REL
    s = p.read_text(encoding="utf-8")
    if s.count(OLD) != 1:
        raise SystemExit("Unexpected NIR source")
    p.write_text(s.replace(OLD, NEW, 1), encoding="utf-8")
    print("V5.8: A830 fragment default branch flattening limit 16 -> 8")
if __name__ == "__main__":
    apply(Path(sys.argv[1]))
