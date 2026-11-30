"""Hrishikesh Huilgolkar. Four exact exclusions at depth 27 of a width-46 band."""

import argparse
from collections import defaultdict
import hashlib
from itertools import combinations, product
import lzma
from pathlib import Path
import shutil
import subprocess


PAIRS = (
    ((0, 0), (0, 2)), ((0, 0), (2, 0)), ((0, 3), (3, 2)), ((3, 0), (2, 3)),
)
DIGESTS = (
    "ddce4af67a5ed5121d6bda1bee6595e2759feb671809b09c57c67961ec4f3f60",
    "c9ee49d0836ecb38dcc9e14027aa5da858f01d488d96ed33844d319694041202",
    "e90c569a007ddd63cc70b914994f3e462d688812e3eeaf2e8beab43555d6f53a",
    "ac653a47098f8f7fdffa0b1c1eb8e2f031691b41aaf2cc872264b8e8940a1f4b",
)


class Formula:
    def __init__(self):
        self.count = 0
        self.clauses = []

    def variable(self):
        self.count += 1
        return self.count

    def at_most(self, variables, limit):
        previous = []
        for v in variables:
            current = [self.variable() for _ in range(min(limit, len(previous) + 1))]
            self.clauses.append((-v, current[0]))
            for i, before in enumerate(previous):
                self.clauses.append((-before, current[i]))
                if i + 1 < limit:
                    self.clauses.append((-before, -v, current[i + 1]))
                else:
                    self.clauses.append((-before, -v))
            previous = current


def build(k):
    forbidden = set(PAIRS[k])
    f = Formula()
    through = defaultdict(list)
    for x, y, a, b in product(range(44), range(27), range(2), range(2)):
        cells = {(x+i, y+j) for i, j in product(range(3), repeat=2) if i == 2*a or j == 2*b}
        if forbidden.intersection(cells):
            continue
        v = f.variable()
        for u in cells:
            through[u].append(v)
    holes = {}
    for x, y in product(range(46), range(27)):
        pos = x, y
        if pos in forbidden:
            continue
        if x >= 23 and y < 20:
            v = f.variable()
            holes[pos] = v
            through[pos].append(v)
        f.clauses.append(through[pos])
    for pos in sorted(through):
        f.clauses.extend((-a, -b) for a, b in combinations(through[pos], 2))
    f.at_most(list(holes.values()), 3)
    exterior = [v for (x, y), v in holes.items() if x < 31 or y >= 15]
    f.at_most(exterior, 1)
    active = f.variable()
    f.clauses.extend((-v, active) for v in exterior)
    selectors = []
    for pair in PAIRS:
        v = f.variable()
        selectors.append(v)
        f.clauses.extend((-v, holes[45-x, y]) for x, y in pair)
    f.clauses.append([-active, *selectors])
    return f


def main(work, k, solver):
    f = build(k)
    work.mkdir(parents=True, exist_ok=True)
    cnf = work / f"depth27-{k}.cnf"
    with cnf.open("w", encoding="ascii", newline="\n") as stream:
        print(f"p cnf {f.count} {len(f.clauses)}", file=stream)
        for row in f.clauses:
            print(*row, 0, file=stream)
    if hashlib.sha256(cnf.read_bytes()).hexdigest() != DIGESTS[k]:
        raise ValueError("Depth-27 formula digest changed")
    if solver:
        result = subprocess.run([solver, "--sat", "-q", "--seed=46232", "--lrat", "--no-binary", str(cnf), str(cnf.with_suffix(".lrat"))])
        if result.returncode != 20:
            raise RuntimeError(f"Depth-27 case {k} did not produce a refutation")
    else:
        source = Path(__file__).resolve().with_name(f"depth27-{k}.lrat.xz")
        with lzma.open(source, "rb") as trace, cnf.with_suffix(".lrat").open("wb") as output:
            shutil.copyfileobj(trace, output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("case", choices=range(4), type=int)
    parser.add_argument("--solver")
    args = parser.parse_args()
    main(args.work, args.case, args.solver)
