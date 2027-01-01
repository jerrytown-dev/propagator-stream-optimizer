#!/usr/bin/env python3
"""Rebuild the salvo transitions of data/salvo_model.json from data/states_*.txt.

Steps:
  1. salvo_variants.c    every (lane, parity) of each slow glider that leads to the next still life,
                         for all blinker phases, with its contact and settling time
  2. SHORTCUTS           other glider sequences that reach a later still life more cheaply
                         (found with salvo_shortcuts.c); check_shortcuts.c re-checks and times them
  3. export              all of this as a graph: one list of transitions per slow glider

Only the transitions ("items") are computed here. The stream, the arm units and the timing
constants of the machine are copied from the existing model.

Usage (needs a C compiler, no Python packages, about 10 s):
    python3 search/export_model.py out/salvo_model.json
    python3 optimize_salvo.py --model out/salvo_model.json out/salvo.json
"""
import argparse
import json
import os
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "data"

# The C programs count time from their own start position. These offsets (contact, settled) convert to
# the time base of the model, which comes from an earlier simulation in lifelib.
TIME_OFFSET = {"A": (40, 56), "B": (360, 376), "C": (320, 336)}

# Output of salvo_shortcuts.c: part, from step, blinker phase, to step, phase, gain, gliders, (lane, parity)...
SHORTCUTS = """
B 30 1 32 1 1 2 498 0 496 0
C 186 0 189 0 2 3 472 0 474 0 473 0
C 186 0 189 0 2 3 472 0 474 0 473 1
C 230 0 234 0 3 3 518 0 503 0 508 0
C 230 1 234 0 2 3 517 0 503 1 508 0
C 274 0 278 0 1 3 475 0 468 0 485 0
C 274 0 278 0 1 3 475 0 468 0 485 1
C 274 0 277 0 1 2 475 0 485 0
C 274 0 277 0 1 2 475 0 485 1
C 231 0 234 0 3 2 510 0 510 0
C 231 0 234 0 1 2 510 0 510 1
C 231 1 234 0 1 2 510 1 510 0
"""

# Two steps whose reaction leaves the 256 x 256 window of the C programs. They were simulated in lifelib:
# (phase before, phase after, lane, parity, contact, settled), already in the time base of the model.
LARGE_REACTIONS = {
    ("B", 231): [(0, 0, 370, 0, 596, 672), (0, 0, 370, 1, 592, 672)],
    ("C", 240): [(1, 0, 502, 0, 592, 736), (0, 0, 502, 1, 588, 720)],
}
FIRST_EXTRA_NODE = 100      # node numbers from here on are still lifes inside a shortcut


def build(name, folder):
    exe = Path(folder) / name
    subprocess.run([os.environ.get("CC", "cc"), "-O3", "-w", "-o", str(exe), str(HERE / f"{name}.c")], check=True)
    return exe


def run(exe, part, seconds, text=""):
    return subprocess.run([str(exe), str(DATA), part, "0", "1", str(seconds)], input=text,
                          capture_output=True, text=True, check=True).stdout.splitlines()


def transition(part, before, after, lane, parity, contact, settled):
    dc, ds = TIME_OFFSET[part]
    return {"f": before, "to": after, "lane": lane, "odd": parity, "contact": contact + dc, "settled": settled + ds}


def read_variants(part, lines, graph):
    """Fill graph[(part, step)]; return step -> {blinker phase in states_*.txt: node number}."""
    nodes = {0: {0: 0, 1: 1}}
    for line in lines:
        q = line.split()
        step = int(q[1])
        if q[2] == "-1":                        # reaction too large for the window
            graph[part, step] = [dict(zip(("f", "to", "lane", "odd", "contact", "settled"), v))
                                 for v in LARGE_REACTIONS[part, step]]
            nodes[step + 1] = {0: 0}
            continue
        before, lane, parity, _cost, after, contact, settled, _phase, phase_after = map(int, q[2:])
        if phase_after >= 0:
            nodes.setdefault(step + 1, {})[phase_after] = after
        graph.setdefault((part, step), []).append(transition(part, before, after, lane, parity, contact, settled))
    return nodes


def add_shortcuts(part, lines, nodes, graph, new_node):
    """Add the timed shortcuts; steps they save become transitions with "skip"."""
    for line in lines:
        q = list(map(int, line.split()))
        step, phase, target, target_phase, count = q[:5]
        if q[-1] != 1:
            raise SystemExit(f"shortcut not confirmed: {line}")
        at, end = nodes[step][phase], nodes[target][target_phase]
        for n in range(target - step):
            after = end
            if n < target - step - 1:
                after = new_node
            new_node += 1
            if n < count:
                lane, parity, contact, settled = q[5 + 4 * n:9 + 4 * n]
                new = transition(part, at, after, lane, parity, contact, settled)
            else:
                new = {"f": at, "to": after, "skip": True}
            graph[part, step + n].append(new)
            at = after
    return new_node


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out", type=Path)
    ap.add_argument("--machine", type=Path, default=DATA / "salvo_model.json",
                    help="model from which stream, arm units and timing constants are copied")
    args = ap.parse_args()

    wanted = {part: set() for part in "ABC"}
    for line in SHORTCUTS.split("\n"):
        q = line.split()
        if q:                                   # the check needs no gain column
            wanted[q[0]].add(tuple(map(int, q[1:5] + q[6:])))

    with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(3) as pool:
        variants_exe, check_exe = build("salvo_variants", tmp), build("check_shortcuts", tmp)
        variants = dict(zip("ABC", pool.map(lambda p: run(variants_exe, p, 100), "ABC")))
        checked = {p: run(check_exe, p, 1, "\n".join(" ".join(map(str, w)) for w in sorted(wanted[p])))
                   for p in "ABC" if wanted[p]}

    graph, new_node = {}, FIRST_EXTRA_NODE
    nodes = {p: read_variants(p, variants[p], graph) for p in "ABC"}
    for p, lines in checked.items():
        if len(lines) != len(wanted[p]):
            raise SystemExit(f"part {p}: {len(lines)} of {len(wanted[p])} shortcuts checked")
        new_node = add_shortcuts(p, lines, nodes[p], graph, new_node)

    model = json.loads(args.machine.read_text())
    old = model["items"]
    model["items"] = [it if it.get("special") else {"id": it["id"], "transitions": graph[tuple(it["id"])]}
                      for it in old]
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(model))
    print(f"{args.out}: {len(graph)} slow gliders, {sum(map(len, graph.values()))} transitions;",
          "items identical to" if model["items"] == old else "items DIFFER from", args.machine.name)


if __name__ == "__main__":
    main()
