"""Rebuild the unrestricted diagonal-reflection packing formula. Hrishikesh Huilgolkar."""
import argparse
from collections import Counter
from hashlib import sha256
from itertools import combinations, product
from pathlib import Path
import subprocess


HERE = Path(__file__).resolve().parent
SIDE = 35
EXPECTED_SHA256 = "9f76403f3a6b3d297136b633f9bf2b9e5ac49ae798a897b5cb2d6e7a3c7074f8"


def shape(t):
    x, y, a, b = t
    return {(x + i, y + j) for i in range(3) for j in range(3) if i == 2*a or j == 2*b}


def reflect(t):
    x, y, a, b = t
    return y, x, b, a


class Formula:
    def __init__(self):
        self.count = 0
        self.clauses = []
        self.values = [False]

    def variable(self, value):
        self.count += 1
        self.values.append(value)
        return self.count

    def at_most(self, variables, budget):
        # Prefix variable j counts at least j+1 true entries in the expanded list.
        previous = []
        actual = 0
        for v in variables:
            actual += self.values[v]
            current = [self.variable(actual >= j+1)
                       for j in range(min(budget, len(previous)+1))]
            self.clauses.append((-v, current[0]))
            for j, before in enumerate(previous):
                self.clauses.append((-before, current[j]))
                if j+1 < budget:
                    self.clauses.append((-before, -v, current[j+1]))
                else:
                    self.clauses.append((-before, -v))
            previous = current

    def write(self, path):
        with path.open("w", encoding="ascii", newline="\n") as stream:
            stream.write(f"p cnf {self.count} {len(self.clauses)}\n")
            for clause in self.clauses:
                stream.write(" ".join(map(str, clause))+" 0\n")

    def accepts_assignment(self):
        return all(any(self.values[abs(literal)] == (literal > 0) for literal in clause)
                   for clause in self.clauses)


def build(budget, packing=(), *, side=None):
    side = SIDE if side is None else side
    selected = set(packing)
    board = set(product(range(side), repeat=2))
    occupied = set().union(*(shape(t) for t in selected))
    reps = Counter(tuple(sorted(p)) for p in board)
    slots = {p: [] for p in sorted(reps)}
    formula = Formula()
    for t in product(range(side-2), range(side-2), range(2), range(2)):
        orbit = {t, reflect(t)}
        if t != min(orbit):
            continue
        cells = [p for u in orbit for p in shape(u)]
        if len(set(cells)) != len(cells):
            continue
        v = formula.variable(t in selected)
        for p in {tuple(sorted(q)) for q in cells}:
            slots[p].append(v)
    counter_input = []
    for p, multiplicity in sorted(reps.items()):
        h = formula.variable(p not in occupied)
        slots[p].append(h)
        counter_input.extend([h]*multiplicity)
    formula.at_most(counter_input, budget)
    for choices in slots.values():
        formula.clauses.append(choices)
        formula.clauses.extend((-a, -b) for a, b in combinations(choices, 2))
    return formula


def positive_control():
    packing = [tuple(map(int, s.split()))
               for s in (HERE/"positive-control.txt").read_text().splitlines()]
    assert len(packing) == len(set(packing))
    assert {reflect(t) for t in packing} == set(packing)
    cells = []
    for x, y, a, b in packing:
        assert 0 <= x < SIDE-2 and 0 <= y < SIDE-2 and a in (0,1) and b in (0,1)
        cells.extend(shape((x,y,a,b)))
    assert len(set(cells)) == len(cells) == 5*len(packing)
    holes = SIDE**2-len(cells)
    assert build(holes, packing).accepts_assignment()
    assert not build(holes-1, packing).accepts_assignment()
    print(f"Validated {len(packing)} reflected tiles and all clauses of the {holes}-hole control.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--solver", default="cadical")
    parser.add_argument("--encode-only", action="store_true")
    args = parser.parse_args()
    positive_control()
    args.directory.mkdir(parents=True, exist_ok=True)
    cnf = args.directory/"diagonal.cnf"
    formula = build(20)
    formula.write(cnf)
    assert (formula.count, len(formula.clauses)) == (26929, 142786)
    assert sha256(cnf.read_bytes()).hexdigest() == EXPECTED_SHA256
    print("Verified the unrestricted 20-hole CNF.", flush=True)
    if not args.encode_only:
        proof = cnf.with_suffix(".lrat")
        run = subprocess.run([args.solver, "--sat", "-q", "--seed=5601", "--lrat", "--no-binary",
                              str(cnf), str(proof)])
        if run.returncode != 20:
            raise RuntimeError(f"Expected an UNSAT proof, exit code {run.returncode}")


if __name__ == "__main__":
    main()
