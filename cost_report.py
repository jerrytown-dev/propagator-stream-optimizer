#!/usr/bin/env python3
"""List how many stream gliders each constructed object of the slow salvo costs.

  python3 cost_report.py out/salvo.json
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def groups(cells):
    todo, out = set(cells), []
    while todo:
        stack = [todo.pop()]
        g = set(stack)
        while stack:
            x, y = stack.pop()
            near = {(x + i, y + j) for i in (-1, 0, 1) for j in (-1, 0, 1)} & todo
            todo -= near
            g |= near
            stack += near
        out.append(frozenset(g))
    return out


def key(g):
    """Same key for both phases of a blinker."""
    xs, ys = sorted(x for x, _ in g), sorted(y for _, y in g)
    return ("blinker", xs[1], ys[1]) if len(g) == 3 and (xs[0] == xs[2] or ys[0] == ys[2]) else g


def states(part):
    lines = (HERE / f"data/states_{part}.txt").read_text().splitlines()
    n = int(lines[0].split()[0])
    for line in lines[1:n + 1]:
        v = list(map(int, line.split()))[5:]
        yield {key(g): g for g in groups(zip(v[::2], v[1::2]))}


def main():
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    plan = json.loads(Path(sys.argv[1]).read_text())["plan"]
    cost = {tuple(p["id"]): p["gliders"] + p["swims"] for p in plan}
    print("whole salvo:", sum(cost.values()))
    for part in "ABC":
        st = list(states(part))
        final, keep = [None] * len(st), set(st[-1])
        for i in range(len(st) - 1, -1, -1):
            keep = keep & set(st[i])
            final[i] = keep
        print(f"\npart {part}: {sum(c for k, c in cost.items() if k[0] == part)} gliders\n  steps     cost  finished objects (x, y, cells)")
        first = spent = 0
        for i in range(1, len(st)):
            spent += cost.get((part, i - 1), 0)
            done = final[i] - final[i - 1]
            if done or i == len(st) - 1:
                names = [(min(x for x, _ in g), min(y for _, y in g), len(g)) for g in (st[i][k] for k in done)]
                print(f"  {first:3}-{i:3}  {spent:5}  {', '.join(map(str, sorted(names))) or 'cleanup'}")
                first, spent = i, 0


if __name__ == "__main__":
    main()
