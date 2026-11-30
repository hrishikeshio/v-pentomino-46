"""Check the exact maximum on a 32-by-32 square using Python 3.10 or newer.

Hrishikesh Huilgolkar. Place packing-32.txt next to this file and run it.
"""
from itertools import product
from pathlib import Path


def tile(x, y, a, b):
    return {(x + i, y + j) for i, j in product(range(3), repeat=2)
            if i == 2 * a or j == 2 * b}


class Region:
    """Required rectangle, with optional space beyond its inward-facing sides."""

    def __init__(self, width, height, extra_x, extra_y):
        self.stride = width + extra_x
        full_height = height + extra_y
        self.required = sum(self.bit(x, y) for x, y in product(range(width), range(height)))
        self.covering = {}
        for x, y in product(range(self.stride - 2), range(full_height - 2)):
            for a, b in product(range(2), repeat=2):
                cells = tile(x, y, a, b)
                mask = sum(self.bit(i, j) for i, j in cells)
                for i, j in cells:
                    if i < width and j < height:
                        self.covering.setdefault(self.bit(i, j), []).append(mask)

    def bit(self, x, y):
        return 1 << (y * self.stride + x)

    def choices(self, used):
        empty = self.required & ~used
        shortest = None
        while empty:
            cell = empty & -empty
            empty ^= cell
            options = [t for t in self.covering[cell] if not used & t]
            if shortest is None or len(options) < len(shortest):
                best_cell, shortest = cell, options
                if not options:
                    break
        return best_cell, shortest

    def hole_sets(self, allowance):
        result = set()

        def visit(used, holes, left):
            if not self.required & ~used:
                result.add(holes)
                return
            cell, options = self.choices(used)
            for piece in options:
                visit(used | piece, holes, left)
            if left:
                visit(used | cell, holes | cell, left - 1)

        visit(0, 0, allowance)
        return result

    def admits(self, prescribed):
        def visit(used):
            if not self.required & ~used:
                return True
            _, options = self.choices(used)
            return any(visit(used | p) for p in options)

        return visit(sum(self.bit(x, y) for x, y in prescribed))


def check_lower():
    rows = Path(__file__).with_name("packing-32.txt").read_text().splitlines()
    occupied = set()
    for row in rows:
        x, y, a, b = map(int, row.split())
        assert 0 <= x <= 29 and 0 <= y <= 29 and a in (0, 1) and b in (0, 1)
        cells = tile(x, y, a, b)
        assert len(cells) == 5 and cells.isdisjoint(occupied)
        occupied.update(cells)
    assert len(rows) == 202 and len(occupied) == 1010
    return {(x, y) for x, y in product(range(32), repeat=2)} - occupied


def check_upper():
    corner = Region(14, 14, 2, 2)
    patterns = [
        {(0, 0), (0, 2)}, {(0, 0), (2, 0)},
        {(2, 3), (3, 0)}, {(0, 3), (3, 2)},
    ]
    assert corner.hole_sets(2) == {sum(corner.bit(x, y) for x, y in p) for p in patterns}
    edge = Region(32, 4, 0, 2)
    pairs = set()
    for i, left in enumerate(patterns):
        for j, right in enumerate(patterns):
            holes = {(x, y) for x, y in left if y < 4}
            holes.update((31-x, y) for x, y in right if y < 4)
            if edge.admits(holes):
                pairs.add((i, j))
    assert pairs == {(1, 2), (2, 1)}
    horizontal = {i for pair in pairs for i in pair}
    vertical = {i for i, p in enumerate(patterns)
                if {(y, x) for x, y in p} in [patterns[j] for j in horizontal]}
    assert horizontal.isdisjoint(vertical)
    return pairs


if __name__ == "__main__":
    holes = check_lower()
    assert len(holes) == 14
    print("Packing: 202 disjoint tiles, 1010 covered cells and 14 holes.")
    print("Holes:", sorted(holes))
    check_upper()
    print("Upper bound: four two-hole corner patterns; only BC and CB span a clean side.")
    print("Exactly 202 V-pentominoes fit in a 32-by-32 square.")
