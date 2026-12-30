#!/usr/bin/env python3
"""Check that the pattern replicates: after n cycles an exact copy must sit at n * (0, 168).

  python verify.py out/propagator.mc [--cycles 3] [--compare golly_result.mc]

--compare checks a file written by  bgolly -a HashLife -m <cycles * 688905> -o golly_result.mc ...
against the lifelib result, cell by cell.
"""
import argparse

from life import CYCLE, OFFSET, advance, lt


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pattern")
    ap.add_argument("--cycles", type=int, default=3)
    ap.add_argument("--compare")
    args = ap.parse_args()
    start = p = lt.load(args.pattern)
    ok = True
    for n in range(1, args.cycles + 1):
        p = advance(p, CYCLE)
        child = start(OFFSET[0] * n, OFFSET[1] * n)
        exact = (p & child) == child
        ok &= exact
        print(f"cycle {n}: {p.population} cells, exact copy {'found' if exact else 'MISSING'}", flush=True)
    if args.compare:
        same = lt.load(args.compare) == p
        ok &= same
        print("Golly and lifelib", "agree" if same else "DIFFER")
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
