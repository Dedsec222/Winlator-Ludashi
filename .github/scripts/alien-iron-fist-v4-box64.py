#!/usr/bin/env python3
"""Box64: exact unsigned X31 fallback hash, four-byte polynomial unroll."""
from pathlib import Path
import sys
p=Path(sys.argv[1])/"src/dynarec/dynablock.c"
s=p.read_text()
old="    int32_t h = *p;\n    for (--len, ++p; len; --len, ++p) h = (h << 5) - h + (int32_t)*p;\n    return (uint32_t)h;"
new="    uint32_t h = *p++;\n    --len;\n    /* Evaluate four polynomial steps together, modulo 2^32. Do not read\n     * beyond the original byte range or alter the architecture CRC path. */\n    for (; len >= 4; len -= 4, p += 4)\n        h = h * 923521u + (uint32_t)p[0] * 29791u\n                + (uint32_t)p[1] * 961u + (uint32_t)p[2] * 31u + p[3];\n    for (; len; --len, ++p)\n        h = h * 31u + *p;\n    return h;"
assert s.count(old)==1, "Box64 source context changed"
p.write_text(s.replace(old,new,1))
print("IRON FIST Box64: exact X31 fallback hash")
