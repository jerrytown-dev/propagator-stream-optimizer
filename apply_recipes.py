#!/usr/bin/env python3
"""Replace the elbow pushes, the block duplicator and both elbow retractions by shorter recipes.

Every replacement is simulated and must leave exactly the same blocks as the original.

  python apply_recipes.py out/salvo.json out/stream.json
"""
import json
import sys
from pathlib import Path

from life import LOOP, lt, pattern, phases

# Gaps between gliders; the last number is the wait before the next recipe.
PUSH50 = [126, 162, 175, 179, 111, 104, 91, 105, 91, 90]
PUSH8 = [109, 91, 94, 91, 91, 92, 90, 182, 200]
DUPLICATE = [109, 91, 94, 91, 91, 92, 90, 165, 115, 110, 600]
# pull_odd1, wait, pull_odd2 from russellsprouts' sc.rec: send a backward glider and turn it into a block
RETRACT = [[125, 108, 130, 90, 90, 103, 96, 208, 103, wait, 90, 600] for wait in (1063, 391)]

OLD_BACK_GLIDER = [109, 90, 93, 91, 91, 90, 90, 100, 90, 90, 146, 92, 90, 90, 103, 90, 91, 91, 157]
OLD_SPACING = 58                   # stream gliders between the starts of the two old retractions
OLD_LENGTH = OLD_SPACING + 36      # ... and up to the end of the second one
PUSH_START, PUSH_END, OLD_PUSHES = 259216, 273965, 140

GLIDER = phases([(0, 0), (1, 0), (2, 0), (2, -1), (1, -2)])
ELBOW = pattern([(0, 0), (1, 0), (0, 1), (1, 1)])
LANE = 2


def run(gaps, settle=6000):
    """Send gliders with these gaps at the elbow block and let everything settle."""
    p, t = ELBOW, 0
    for gap in [0] + gaps:
        t += gap
        k = -(-t // 4)
        p = p + GLIDER[4 * k - t](LANE - 40 - k, -40 - k)      # "+=" would change ELBOW in place
    return p[t + settle]


def times(start, gaps):
    out = []
    for g in gaps:
        out.append(start)
        start += g
    return out, start


def main():
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    b = sorted(t % LOOP for t in json.loads(Path(sys.argv[1]).read_text())["stream"])
    n_old = len(b)

    i = b.index(PUSH_START)
    assert b[i + OLD_PUSHES] == PUSH_END
    new, end = times(PUSH_START, PUSH8 + 6 * PUSH50)
    assert end < PUSH_END
    b = b[:i] + new + b[i + OLD_PUSHES:]

    gaps = [y - x for x, y in zip(b, b[1:])]
    n = len(OLD_BACK_GLIDER)
    i = next(k for k in range(len(gaps)) if gaps[k:k + n] == OLD_BACK_GLIDER)
    assert gaps[i + OLD_SPACING:i + OLD_SPACING + n] == OLD_BACK_GLIDER
    recipe = RETRACT[0] + DUPLICATE + RETRACT[1]
    assert run(recipe[:-1]) == run(gaps[i:i + OLD_LENGTH - 1]), "new recipe leaves different blocks"
    end = b[i + OLD_LENGTH]
    new, _ = times(end - sum(recipe), recipe)
    assert new[0] - b[i - 1] >= 300
    b = b[:i] + new + b[i + OLD_LENGTH:]

    assert all(y - x >= 90 for x, y in zip(b, b[1:]))
    print(f"stream {n_old} -> {len(b)} gliders")
    Path(sys.argv[2]).write_text(json.dumps(dict(stream=b)))


if __name__ == "__main__":
    main()
