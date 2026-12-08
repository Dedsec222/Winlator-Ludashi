#!/usr/bin/env python3
"""Compare old and new IR3 pressure-bound searches using the pinned policy model."""
import random

def compare(regs, limit, file_size, gran, max_waves, independent, mode, half_alu):
    def double(n):
        if mode != "auto":
            return mode == "double"
        return n * 2 <= (file_size if half_alu else file_size // 4)
    d = double(regs)
    def dependent(n):
        return file_size // (n * (2 if d else 1)) * gran if n else max_waves
    waves = min(independent, dependent(regs))
    def ok(n):
        return double(n) == d and dependent(n) >= waves
    old = regs
    old_checks = 0
    while old <= limit:
        old_checks += 1
        if not ok(old):
            break
        old += 1
    old -= 1
    low, high = regs, limit
    new_checks = 0
    if low > high:
        new = low - 1
    else:
        while low < high:
            mid = low + (high - low + 1) // 2
            new_checks += 1
            if ok(mid):
                low = mid
            else:
                high = mid - 1
        new = low
    assert old == new, (regs, limit, file_size, gran, max_waves, independent, mode, half_alu, old, new)
    return old_checks, new_checks

def main():
    r = random.Random(830)
    cases = 250_000
    old = new = 0
    for _ in range(cases):
        args = (r.randrange(0,129), r.randrange(0,129),
                r.choice([48,64,96,128,192,256,384,512]),
                r.choice([1,2,4]), r.choice([8,16,32]),
                r.choice([1,2,4,8,16,32]),
                r.choice(["auto","single","double"]), r.choice([True,False]))
        a,b = compare(*args)
        old += a
        new += b
    print(f"{cases:,} model cases passed; search predicate evaluations {old:,} -> {new:,}")

if __name__ == "__main__":
    main()
