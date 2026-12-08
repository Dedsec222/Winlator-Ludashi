#!/usr/bin/env python3
"""FEX: eliminate a second range boundary tree search during code invalidation."""
from pathlib import Path
import sys
p=Path(sys.argv[1])/"FEXCore/Source/Interface/Core/LookupCache.h"
s=p.read_text()
old="    auto lower = CodePages.lower_bound(Start >> 12);\n    auto upper = CodePages.upper_bound((Start + Length - 1) >> 12);\n\n    for (auto it = lower; it != upper; it++) {\n      for (const auto& Entry : it->second) {\n        Erase(Entry, lk);\n      }\n    }\n    CodePages.erase(lower, upper);"
new="    auto lower = CodePages.lower_bound(Start >> 12);\n    const auto last = (Start + Length - 1) >> 12;\n    auto upper = lower;\n    // Visit exactly the same sorted range without a second tree lookup.\n    for (; upper != CodePages.end() && upper->first <= last; ++upper) {\n      for (const auto& Entry : upper->second) {\n        Erase(Entry, lk);\n      }\n    }\n    CodePages.erase(lower, upper);"
assert s.count(old)==1, "FEX source context changed"
p.write_text(s.replace(old,new,1))
print("IRON FIST FEX: single-search code invalidation")
