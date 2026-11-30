"""Hrishikesh Huilgolkar. Verify the vacancy threshold in a 46-cell-wide band."""

import argparse
from collections import defaultdict
import hashlib
from itertools import combinations, product
import lzma
from pathlib import Path
import shutil
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from verify import BoundaryStrip, corner_patterns, shape  # noqa: E402


PAIRS = (
    frozenset(((0, 0), (0, 2))), frozenset(((0, 0), (2, 0))),
    frozenset(((0, 3), (3, 2))), frozenset(((3, 0), (2, 3))),
)


def join(left, right):
    return PAIRS[left] | {(45 - x, y) for x, y in PAIRS[right]}


def verify_witness(name, depth, count):
    covered = set()
    for row in (HERE / name).read_text(encoding="ascii").splitlines():
        x, y, a, b = map(int, row.split())
        assert 0 <= x < 44 and 0 <= y < depth and a in (0, 1) and b in (0, 1)
        cells = shape(x, y, a, b)
        assert any(j < depth for _, j in cells) and not covered.intersection(cells)
        covered.update(cells)
    holes = set(product(range(46), range(depth))) - covered
    assert len(holes) == count
    return holes


def exclusion(work):
    depth = 20
    holes = join(0, 2)
    through = defaultdict(list)
    variables = 0
    for x, y, a, b in product(range(44), range(depth), range(2), range(2)):
        cells = shape(x, y, a, b)
        if cells.intersection(holes) or not any(j < depth for _, j in cells):
            continue
        variables += 1
        for point in cells:
            through[point].append(variables)
    clauses = [through[point] for point in product(range(46), range(depth)) if point not in holes]
    for point in sorted(through):
        options = through[point]
        clauses.extend((-a, -b) for a, b in combinations(options, 2))
    formula = work / "fixed-band.cnf"
    with formula.open("w", encoding="ascii", newline="\n") as stream:
        print(f"p cnf {variables} {len(clauses)}", file=stream)
        for row in clauses:
            print(*row, 0, file=stream)
    digest = hashlib.sha256(formula.read_bytes()).hexdigest()
    assert digest == "956e43c98bdc4b222a1608b1df0bbd7cc504102d9098374a12030a48280cd744", digest
    with lzma.open(HERE / "fixed-band.lrat.xz", "rb") as source, (work / "fixed-band.lrat").open("wb") as target:
        shutil.copyfileobj(source, target)


def main(work):
    if not __debug__:
        raise RuntimeError("Run the verifier with Python assertions enabled.")
    assert verify_witness("width46-depth19.txt", 19, 4) == join(0, 2)
    five = verify_witness("width46-depth23.txt", 23, 5)
    assert max(y for _, y in five) < 20
    assert len(verify_witness("width46-depth26.txt", 26, 5)) == 5
    assert len(verify_witness("width46-depth27.txt", 27, 6)) == 6
    assert not corner_patterns(9, 1)
    assert {frozenset(h) for h in corner_patterns(15, 2)} == set(PAIRS)
    strip = BoundaryStrip(8)
    allowed = set()
    for i, j in product(range(4), repeat=2):
        holes = join(i, j)
        columns = tuple(sum(1 << y for x, y in holes if x == column) for column in range(46))
        if (0, 0) in strip.after_prefix(columns):
            allowed.add((i, j))
    assert allowed == {(0, 2), (2, 0)}
    work.mkdir(parents=True, exist_ok=True)
    exclusion(work)
    print("Verified all four physical witnesses, the corner lists, and the eight-row test.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    main(parser.parse_args().work.resolve())
