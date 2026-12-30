#!/usr/bin/env python3
"""Put a stream into lumi's machine and write the pattern at generation 0.

First the original stream is rebuilt this way and compared with lumi's file.

  python build_pattern.py out/stream.json out/propagator.mc
"""
import json
import sys
from pathlib import Path

from life import LOOP, cells, components, lt, pattern, phases, total

HERE = Path(__file__).resolve().parent
ORIGINAL = HERE / "data/Replicator-p688176.mc"
CORNER = [85993, 171992]           # gliders hidden in the loop corners of the snapshot in salvo_model.json
CORNER_ORIGINAL = [85993, 86088]   # original gliders inside the corner at generation 0
LANE = {"NE": 258, "SW": 334}      # x + y of the two long loop sides
SIGN = {"NE": 1, "SW": -1}
SHIFT = {"NE": -111484, "SW": -60664}   # stream time minus position on each side
R = [(0, -1), (1, 0), (-1, 1), (0, 1), (1, 1)]
GLIDER = {"NE": phases([(x, -y) for x, y in R]), "SW": phases([(-x, y) for x, y in R])}


def normal(group):
    x, y = min(a for a, _ in group), min(b for _, b in group)
    return frozenset((a - x, b - y) for a, b in group), x, y


def place(side, z):
    phase = -z % 4
    x = (-z - phase) // 4 * SIGN[side]
    return GLIDER[side][phase](x, LANE[side] - x)


def take_apart(p):
    """Separate the stream gliders on the long sides from the machine."""
    shapes = {}
    for side in GLIDER:
        for phase, g in enumerate(GLIDER[side]):
            form, x, y = normal(cells(g))
            shapes[form] = side, phase, x, y
    stream, machine = [], []
    for group in components(cells(p), 1):
        form, x, y = normal(group)
        if form in shapes:
            side, phase, gx, gy = shapes[form]
            if x - gx + y - gy == LANE[side]:
                stream.append((side, -phase - 4 * SIGN[side] * (x - gx)))
                continue
        machine += group
    return stream, pattern(machine)


class Builder:
    def __init__(self, stream0):
        self.original = lt.load(str(ORIGINAL))
        placed, self.machine = take_apart(self.original)
        known = set(stream0) | {t - LOOP for t in stream0}
        self.foreign = [z for side, z in placed if side == "SW" and z + SHIFT["SW"] not in known]
        self.still = lt.pattern("")
        for group in components(cells(self.machine), 2):
            c = pattern(group)
            if c[1] == c:
                self.still = self.still + c
        self.corner0 = self.corner(CORNER_ORIGINAL)

    def corner(self, times):
        """Gliders that are being reflected in the loop corner at generation 0."""
        start = self.still + total(place("SW", t - LOOP - SHIFT["SW"] + 700) for t in times)
        return start[700] if times else self.still

    def build(self, stream):
        stream = sorted({t % LOOP for t in stream})
        placed, corner = [], []
        for t in stream:
            if t <= 85871:
                placed.append(("NE", t - SHIFT["NE"]))
            elif t >= LOOP - 85072:
                placed.append(("NE", t - LOOP - SHIFT["NE"]))
            elif t >= 86272:
                placed.append(("SW", t - LOOP - SHIFT["SW"]))
            else:
                corner.append(t)
        placed += [("SW", z) for z in self.foreign]
        return total(place(*q) for q in placed) + (self.machine ^ self.corner0 ^ self.corner(corner))


def main():
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    stream0 = [t % LOOP for t in json.loads((HERE / "data/salvo_model.json").read_text())["stream"]] + CORNER
    builder = Builder(stream0)
    if builder.build(stream0) != builder.original:
        raise SystemExit("rebuilding the original failed")
    p = builder.build(json.loads(Path(sys.argv[1]).read_text())["stream"])
    p.write_file(sys.argv[2])
    print("original rebuilt correctly; new pattern:", p.population, "cells, box", p.getrect()[2:])


if __name__ == "__main__":
    main()
