"""lifelib helpers shared by the other scripts."""
import lifelib

LOOP = 344088          # generations per loop of the glider stream
CYCLE = 688905         # generations per replication
OFFSET = (0, 168)      # displacement of the child

lt = lifelib.load_rules("b3s23").lifetree(memory=3000)


def pattern(cells):
    """Pattern from a list of (x, y)."""
    cells = list(cells)
    if not cells:
        return lt.pattern("")
    x0, y0 = min(x for x, _ in cells), min(y for _, y in cells)
    rows = {}
    for x, y in cells:
        rows.setdefault(y, []).append(x)
    rle, last = "", y0
    for y in sorted(rows):
        rle, last, at = rle + "$" * (y - last), y, x0
        for x in sorted(rows[y]):
            rle, at = rle + "b" * (x - at) + "o", x + 1
    return lt.pattern(rle + "!")(x0, y0)


def cells(p):
    return [tuple(map(int, c)) for c in p.coords()]


def phases(cell_list):
    """The four phases of a glider."""
    out = [pattern(cell_list)]
    for _ in range(3):
        out.append(out[-1][1])
    return out


def components(cell_set, reach):
    """Split cells into groups whose members are at most `reach` apart."""
    todo, out = set(cell_set), []
    while todo:
        stack = [todo.pop()]
        group = set(stack)
        while stack:
            x, y = stack.pop()
            for i in range(-reach, reach + 1):
                for j in range(-reach, reach + 1):
                    c = (x + i, y + j)
                    if c in todo:
                        todo.remove(c)
                        group.add(c)
                        stack.append(c)
        out.append(frozenset(group))
    return out


def total(patterns):
    """Sum of many patterns, added pairwise for speed."""
    patterns = list(patterns)
    if not patterns:
        return lt.pattern("")
    while len(patterns) > 1:
        patterns = [a + b for a, b in zip(patterns[::2], patterns[1::2] + [lt.pattern("")] * (len(patterns) % 2))]
    return patterns[0]


def advance(p, generations):
    """Run in powers of two, which HashLife handles best."""
    for k in range(generations.bit_length() - 1, -1, -1):
        if generations >> k & 1:
            p = p[1 << k]
    return p
