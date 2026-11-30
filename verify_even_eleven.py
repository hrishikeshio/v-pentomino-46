"""Check the even eleven-hole alternatives at n ≡ 4, 14, 16, 26 (mod 30).

Hrishikesh Huilgolkar. See README.md for the boundary and periodicity arguments.
"""

from collections import defaultdict
from functools import cache
from itertools import product

from verify import BoundaryStrip, OneHoleChecks, add, rotate_into_board, sub, total, weight
from verify_eleven import admissible_periods, get_patterns


class TwoHoleChecks:
    def __init__(self, n, strip):
        self.n, self.strip = n, strip

    @cache
    def color(self, side, column, row):
        n, x, y = self.n, column + 15, row
        point = ((x, y), (n-1-y, x), (n-1-x, n-1-y), (y, n-1-x))[side]
        return weight(*point)

    @cache
    def charges(self, side, left, right):
        strip, length = self.strip, self.n - 30
        left_start, right_start = strip.after_prefix(left), strip.after_prefix(right)
        prefixes = [strip.zero_run(left_start, i) for i in range(length)]
        suffixes = [strip.zero_run(right_start, i) for i in range(length)]
        output = set()
        for i in range(length):
            for y in range(strip.depth):
                color = self.color(side, i, y)
                first = strip.advance(prefixes[i], 1 << y)
                for j in range(i, length):
                    if j > i and not first:
                        continue
                    for z in range(y+1 if j == i else 0, strip.depth):
                        val = add(color, self.color(side, j, z))
                        if val in output:
                            continue
                        if j - i >= 3:
                            second = strip.advance(suffixes[length-1-j], 1 << z)
                            accepted = second and strip.meet(strip.zero_run(first, j-i-3), second)
                        else:
                            if j == i:
                                states = strip.advance(prefixes[i], (1 << y) | (1 << z))
                            else:
                                states = strip.advance(strip.zero_run(first, j-i-1), 1 << z)
                            accepted = strip.accepts_suffix(strip.zero_run(states, length-1-j), right)
                        if accepted:
                            output.add(val)
        return output


def verify_side(n, deep, thin, pats):
    one, two = OneHoleChecks(n, thin), TwoHoleChecks(n, thin)
    pool = {weight(x, y) for x, y in product(range(6), repeat=2)}
    free = [{(0, 0, 0, 0)}]
    for _ in range(3):
        free.append({add(v, w) for v in free[-1] for w in pool})
    board = total(weight(x, y) for x, y in product(range(n % 6), repeat=2))

    @cache
    def profile(k, p, strip):
        return strip.boundary(tuple((y, x) for x, y in p) if k % 2 else p)

    @cache
    def charge(k, p):
        return total(weight(*rotate_into_board(n, k, v)) for v in p)

    def good(k, a, b, strip=thin):
        if len(a) > len(b):
            a, b = b, a
        return strip.compatible_middle(profile(k, a, strip), profile(k, b, strip), n)

    def marked(k, a, b, count):
        opt = one if count == 1 else two
        return opt.charges(k, profile(k, a, thin), profile(k, b, thin))

    def allocations(total_count, slots):
        if not slots:
            if total_count == 0:
                yield ()
            return
        for i in range(total_count + 1):
            for rest in allocations(total_count-i, slots-1):
                yield (i, *rest)

    # Cases with at least two exterior holes have at most one nonminimal
    # corner, so there are at most 4^3 * 576 corner tuples.
    def sparse(corners, exterior):
        bad = [k for k in range(4) if not good(k, corners[k], corners[(k+1) % 4])]
        if len(bad) > exterior:
            return False
        need = sub(board, total(charge(k, p) for k, p in enumerate(corners)))
        if need not in free[exterior]:
            return False
        for excess in allocations(exterior - len(bad), len(bad) + 1):
            vals = free[excess[-1]]
            for k, extra in zip(bad, excess):
                allowed = (marked(k, corners[k], corners[(k+1) % 4], 1 + extra)
                           if extra <= 1 else free[extra+1])
                vals = {add(a, b) for a in vals for b in allowed}
            if need in vals:
                return True
        return False

    for corners in product(pats[2], repeat=4):
        if sparse(corners, 3):
            return False
    for a, b, c in product(pats[2], repeat=3):
        if sum(not good(k, u, v) for k, u, v in ((1, a, b), (2, b, c))) > 2:
            continue
        if any(sparse((p, a, b, c), 2) for p in pats[3]):
            return False

    # Three minimal corners force an incompatible side in the shallow strip.
    # For one quadruple, that unique forced repair must use the shallow band.
    # The other three sides are therefore tested unmarked in the deep band.
    for a, b, c in product(pats[2], repeat=3):
        broken = [(k, u, v) for k, u, v in ((1, a, b), (2, b, c)) if not good(k, u, v)]
        if not broken:
            return False
        if len(broken) != 1:
            continue
        k, u, v = broken[0]
        if not (good(1, a, b, deep) if k == 2 else good(2, b, c, deep)):
            continue
        residual = sub(board, total((charge(1, a), charge(2, b), charge(3, c))))
        needed = {sub(residual, w) for w in marked(k, u, v, 1)}
        if any(charge(0, q) in needed and good(0, q, a, deep) and good(3, c, q, deep)
               for q in pats[4]):
            return False
    # A quintuple together with three minimal corners leaves no exterior hole
    # for the compulsory repair just established.

    # Two triples, two minimal corners, and a single exterior hole. Fix
    # opposite corners, then independently enumerate the two remaining ones.
    def intermediate(k, a, b, size):
        zero, extra = set(), set()
        for q in pats[size]:
            left, right = good(k-1, a, q), good(k, q, b)
            if left and right:
                zero.add(charge(k, q))
            elif left or right:
                wc = marked(k, q, b, 1) if left else marked(k-1, a, q, 1)
                extra.update(add(charge(k, q), x) for x in wc)
        return zero, extra

    for sizes in ((2, 2, 3, 3), (2, 3, 2, 3)):
        for a, b in product(pats[sizes[0]], pats[sizes[2]]):
            target = sub(board, add(charge(0, a), charge(2, b)))
            l0, l1 = intermediate(1, a, b, sizes[1])
            if not l0 and not l1:
                continue
            r0, r1 = intermediate(3, b, a, sizes[3])
            if (any(sub(target, x) in r0 for x in l1)
                    or any(sub(target, x) in r1 for x in l0)
                    or any(sub(sub(target, x), z) in r0 for x in l0 for z in pool)):
                return False

    # All holes are in the corners. The quintuple case has been ruled out.
    for sizes in ((2, 2, 3, 4), (2, 3, 2, 4), (2, 3, 3, 3)):
        for a in pats[sizes[0]]:
            last = defaultdict(list)
            for d in pats[sizes[3]]:
                if good(3, d, a, deep):
                    last[charge(3, d)].append(d)
            first = [c for c in pats[sizes[1]] if good(0, a, c, deep)]
            for b in pats[sizes[2]]:
                target = sub(board, add(charge(0, a), charge(2, b)))
                for c in first:
                    if good(1, c, b, deep) and any(
                            good(2, b, d, deep) for d in last[sub(target, charge(1, c))]):
                        return False
    return True


def main():
    pats = get_patterns(False)
    thin, deep = BoundaryStrip(9), BoundaryStrip(12)
    _, tail, periods = admissible_periods(thin)
    # In a pure join the smaller corner is put first, so at most a triple
    # is used as the prefix. Two central columns are reserved for the join.
    pure_prefixes = {deep.boundary(p) for p in pats[2] + pats[3]}
    pure_cycles = [deep.period(h)[1:] for h in pure_prefixes]
    if any(6 % v for v in periods) or any(6 % b for _, b in pure_cycles):
        raise AssertionError("Unexpected transfer period")
    periodic = max(32 + max(a for a, _ in pure_cycles), 30 + 3 * (tail + 6) + 2)
    print(f"The uniform periodic range starts by side {periodic}.", flush=True)
    seen = set()
    for n in range(30, periodic + 30):
        if n % 30 not in (4, 14, 16, 26) or (n >= periodic and n % 6 in seen):
            continue
        if not verify_side(n, deep, thin, pats):
            raise AssertionError(f"Unexcluded candidate at {n}")
        print(f"Checked side {n}.", flush=True)
        if n >= periodic:
            seen.add(n % 6)
        for strip in (thin, deep):
            strip.compatible_middle.cache_clear()
            strip.meet.cache_clear()
            strip.zero_run.cache_clear()
            strip.accepts_suffix.cache_clear()
        OneHoleChecks.finish.cache_clear()
        OneHoleChecks.charges.cache_clear()
        TwoHoleChecks.charges.cache_clear()
        TwoHoleChecks.color.cache_clear()
    print("Proved the four even eleven-hole exclusions.")


if __name__ == "__main__":
    main()
