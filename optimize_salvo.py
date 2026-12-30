#!/usr/bin/env python3
"""Find a cheap stream encoding of the slow salvo (dynamic programming, no lifelib needed).

Input is data/salvo_model.json: for every slow glider the usable (lane, parity) choices, the
blinker-phase states they connect, contact/settling times, and the arm units that emit them.

  python3 optimize_salvo.py out/salvo.json
  python3 optimize_salvo.py out/salvo.json --drop-parent-block
"""
import argparse
import json
from collections import defaultdict
from itertools import accumulate
from pathlib import Path

HERE = Path(__file__).resolve().parent
MARGIN = 16            # spare generations between two slow gliders at the target
BEAM = 6               # DP keys (blinker state, arm counter) kept per slow glider
FRONT = 4              # Pareto-optimal entries kept per key
MAX_SWIMS = 10         # filler gliders allowed before one unit
MAX_WAIT = 1500        # longest wait before a unit, in generations
MIN_GAP = 90           # smallest gap the arm accepts
PARENT_BLOCK_START = 215   # from this step on, part B only rebuilds the parent's start block


def load_items(model, drop_parent_block):
    items = model["items"]
    if not drop_parent_block:
        return items
    kept = [it for it in items if not (it["id"][0] == "B" and it["id"][1] >= PARENT_BLOCK_START)]
    last = next(it for it in kept if it["id"] == ["B", PARENT_BLOCK_START - 1])
    last["transitions"] = [t for t in last["transitions"] if t["to"] == 0]
    return kept


def rest_cost(items, cheapest, default):
    """Lower bound on the remaining cost for every (step, state), ignoring timing."""
    after, bound = {0: 0}, {}
    for n in range(len(items) - 1, -1, -1):
        for state, cost in after.items():
            bound[n, state] = cost
        if items[n].get("special"):
            after = {0: after[0] + len(items[n].get("unit", default)["gaps"]) + 1}
            continue
        before = {}
        for t in items[n]["transitions"]:
            if t["to"] in after:
                cost = after[t["to"]] + (0 if t.get("skip") else cheapest[t["lane"] % 2, t["odd"]])
                before[t["f"]] = min(cost, before.get(t["f"], cost))
        after = before
    return bound, after[0]


def pareto(entries):
    entries.sort(key=lambda e: e[:3])
    keep = []
    for e in entries:
        if not any(all(a <= b for a, b in zip(k[:3], e[:3])) for k in keep):
            keep.append(e)
        if len(keep) == FRONT:
            break
    return keep


def optimize(model, items):
    units = defaultdict(list)          # (lane parity, glider parity) -> arm units
    for u in model["units"]:
        units[int("white" in u["name"]), int(u["name"].endswith("odd"))].append(u)
    cheapest = {k: min(len(u["gaps"]) + 1 for u in v) for k, v in units.items()}
    c0 = model["arm_offset"]
    bound, total = rest_cost(items, cheapest, model["special"]["unit"])
    print("lower bound for this construction sequence:", total)

    # state: (blinker state, arm counter) -> [(gliders, stream free at, target free at, history)]
    states = {(0, model["counter0"]): [(0, model["t0"], model["z0"], None)]}
    for n, item in enumerate(items):
        new = defaultdict(list)
        special = {**model["special"], **item}
        if item.get("special"):
            options = [(special["unit"], special["lane"], None, 0, 0)]
        else:
            options = [(u, model["lane_base"] - t["lane"], t, t["f"], t["to"])
                       for t in item["transitions"] if not t.get("skip")
                       for u in units[t["lane"] % 2, t["odd"]]]
        for (state, counter), entries in states.items():
            for t in item.get("transitions", ()):
                if t.get("skip") and t["f"] == state:
                    new[t["to"], counter] += entries
            for cost, free, target_free, history in entries:
                front = [(cost, free, counter, ())]
                waits = list(front)
                for _ in range(MAX_SWIMS):
                    best = {}
                    for a, b, c, d in front:
                        for s in model["swims"]:
                            at = b + (c0 + s["par"] - b) % 8
                            x = (a + 1, at + s["follow"], c + 120 * s["cons"], d + (at,))
                            if x[2] not in best or x[1] < best[x[2]][1]:
                                best[x[2]] = x
                    front = list(best.values())
                    waits += front
                for u, lane, t, f, to in options:
                    if f != state:
                        continue
                    for a, b, c, swims in waits:
                        at = c + 4 * (lane - (u["offset"] or 0)) + u["par"] + c0
                        if not b <= at <= b + MAX_WAIT:
                            continue
                        if t is None:
                            settled = at + special["settled"]
                        else:
                            z = at + 4 * t["lane"] + u["z0"]
                            if z + t["contact"] < target_free + MARGIN:
                                continue
                            settled = z + t["settled"]
                        new[to, c + 120 * u["cons"]].append(
                            (a + len(u["gaps"]) + 1, at + sum(u["gaps"]) + u["follow"], settled,
                             (history, item["id"], swims, at, u["gaps"])))
        new = {k: pareto(v) for k, v in new.items() if (n, k[0]) in bound}
        order = sorted(new, key=lambda k: (new[k][0][0] + bound[n, k[0]], k[1]))
        states = {k: new[k] for k in order[:BEAM]}
        if not states:
            raise SystemExit(f"dead end at {item['id']}")
    return states


def assemble(model, states):
    """Put the best salvo into the original stream; the start may only move by multiples of 240."""
    h, end, c_end = model["stream"], model["salvo_end"], model["counter_end"]
    valid = [(e[0], counter, e) for (state, counter), entries in states.items() for e in entries
             if state == 0 and counter <= c_end and (counter - c_end) % 240 == 0
             and e[1] <= h[end] + counter - c_end]
    if not valid:
        raise SystemExit("no solution meets the end conditions")
    _, counter, entry = min(valid, key=lambda v: v[:2])
    steps, history = [], entry[3]
    while history:
        history, *step = history
        steps.append(step)
    steps.reverse()
    salvo, plan = [], []
    for name, swims, at, gaps in steps:
        salvo += [*swims, at, *(at + s for s in accumulate(gaps))]
        plan.append(dict(id=name, gliders=len(gaps) + 1, swims=len(swims)))
    shift, tail = counter - c_end, end + 31          # 31 gliders after the salvo shut the arm down
    stream = h[:model["salvo_first"]] + salvo + [t + shift for t in h[end:tail]] + h[tail:]
    assert all(b - a >= MIN_GAP for a, b in zip(stream, stream[1:]))
    print(f"salvo {len(salvo)} gliders, stream {len(stream)} (was {len(h)})")
    return dict(stream=[int(t) for t in stream], plan=plan)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out", type=Path)
    ap.add_argument("--drop-parent-block", action="store_true",
                    help="do not rebuild the parent's start block (the parent is then no longer an exact copy)")
    ap.add_argument("--model", type=Path, default=HERE / "data/salvo_model.json")
    args = ap.parse_args()
    model = json.loads(args.model.read_text())
    result = assemble(model, optimize(model, load_items(model, args.drop_parent_block)))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result))


if __name__ == "__main__":
    main()
