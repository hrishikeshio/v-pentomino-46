"""Verify the nine-hole obstruction for large squares packed by V-pentominoes.

Hrishikesh Huilgolkar. Standard-library Python 3.10 or newer.
"""

from collections import Counter, defaultdict
from functools import cache
from itertools import product

CORNER = 15
STRIP = 5


def shape(x, y, a, b):
    return ({(x + 2 * a, y + i) for i in range(3)}
            | {(x + i, y + 2 * b) for i in range(3)})


def corner_patterns(n, budget):
    """Enumerate possible exact hole sets in a corner with two open sides."""
    width = n + 2
    inside = sum(1 << (x * width + y) for x, y in product(range(n), repeat=2))
    through = defaultdict(list)
    for x, y in product(range(n), repeat=2):
        for a, b in product(range(2), repeat=2):
            tile = shape(x, y, a, b)
            mask = sum(1 << (i * width + j) for i, j in tile)
            for i, j in tile:
                if i < n and j < n:
                    through[i * width + j].append(mask)
    found = set()

    def visit(used, holes, left):
        uncovered = inside & ~used
        if not uncovered:
            found.add(holes)
            return
        best = None
        while uncovered:
            cell = uncovered & -uncovered
            uncovered ^= cell
            options = [m for m in through[cell.bit_length() - 1] if not m & used]
            if best is None or len(options) < len(best):
                best, chosen = options, cell
            if not best:
                break
        for mask in best:
            visit(used | mask, holes, left)
        if left:
            visit(used | chosen, holes | chosen, left - 1)

    visit(0, 0, budget)
    return [tuple(divmod(i, width) for i in range(width * width) if mask >> i & 1)
            for mask in sorted(found)]


class BoundaryStrip:
    """Transfer across an open strip, including its two rows of possible overhang."""

    def __init__(self, depth):
        self.depth = depth
        self.full = (1 << depth) - 1
        placements = []
        for y in range(depth):
            for a, b in product(range(2), repeat=2):
                tile = shape(0, y, a, b)
                placements.append(tuple(sum(1 << j for i, j in tile if i == x)
                                        for x in range(3)))
        self.templates = defaultdict(set)

        def combine(index, masks):
            self.templates[masks[0] & self.full].add(masks)
            for j in range(index, len(placements)):
                tile = placements[j]
                if not any(x & y for x, y in zip(masks, tile)):
                    combine(j + 1, tuple(x | y for x, y in zip(masks, tile)))

        combine(0, (0, 0, 0))

    @cache
    def next_states(self, a, b, holes):
        if a & holes:
            return ()
        required = self.full & ~(a | holes)
        return tuple((b | y, z) for x, y, z in self.templates[required]
                     if not a & x and not b & y)

    def advance(self, states, holes):
        return frozenset(next_state for a, b in states
                         for next_state in self.next_states(a, b, holes))

    @cache
    def zero_run(self, states, length):
        if length == 0 or not states:
            return states
        return self.zero_run(self.advance(states, 0), length - 1)

    @cache
    def accepts_suffix(self, states, right):
        for holes in reversed(right):
            states = self.advance(states, holes)
            if not states:
                return False
        return (0, 0) in states

    def boundary(self, corner):
        return tuple(sum(1 << y for x, y in corner if x == i and y < self.depth)
                     for i in range(CORNER))

    @cache
    def after_prefix(self, prefix):
        if not prefix:
            return frozenset({(0, 0)})
        return self.advance(self.after_prefix(prefix[:-1]), prefix[-1])

    @cache
    def period(self, prefix):
        states = self.after_prefix(prefix)
        seen, sequence = {}, []
        while states not in seen:
            seen[states] = len(sequence)
            sequence.append(states)
            states = self.advance(states, 0)
        preperiod = seen[states]
        return sequence, preperiod, len(sequence) - preperiod

    @cache
    def compatible(self, left, right, n):
        sequence, start, period = self.period(left)
        middle = n - 2 * CORNER
        if middle >= start:
            middle = start + ((middle - start) % period)
        return self.accepts_suffix(sequence[middle], right)

    @cache
    def meet(self, left, right):
        """Join two incoming profiles on the two intervening columns."""
        groups = defaultdict(list)
        for c, d in right:
            groups[(self.full & ~d, self.full & ~c)].append((d, c))
        for a, b in left:
            if any(not (a & d or b & c) for d, c in groups[a & self.full, b & self.full]):
                return True
        return False

    @cache
    def compatible_middle(self, left, right, n):
        length = n - 2 * CORNER
        if length < 2:
            return self.compatible(left, right, n)
        sequence, start, period = self.period(left)
        zero_columns = length - 2
        if zero_columns >= start:
            zero_columns = start + (zero_columns - start) % period
        return self.meet(sequence[zero_columns], self.after_prefix(right))


# A root of 1+z+z²=0 is represented by its two coefficients in the basis 1,z.
OMEGA = ((1, 0), (0, 1), (-1, -1))


def weight(x, y):
    a, b = OMEGA[y % 3]
    c, d = OMEGA[x % 3]
    sx, sy = (-1 if x % 2 else 1), (-1 if y % 2 else 1)
    return (sx * a, sx * b, sy * c, sy * d)


def add(u, v):
    return tuple(a + b for a, b in zip(u, v))


def sub(u, v):
    return tuple(a - b for a, b in zip(u, v))


def total(weights):
    result = (0, 0, 0, 0)
    for w in weights:
        result = add(result, w)
    return result


def rotate_into_board(n, corner_index, point):
    x, y = point
    if corner_index in (1, 2):
        x = n - 1 - x
    if corner_index in (2, 3):
        y = n - 1 - y
    return x, y


def exclude_nine(n, strip, pairs, triples):
    # Corners travel clockwise: upper left, upper right, lower right, lower left.
    # The local coordinates at every corner increase inward along global axes.
    cell_weights = {weight(x, y) for x, y in product(range(6), repeat=2)}
    board = total(weight(x, y) for x, y in product(range(n % 6), repeat=2))

    @cache
    def charge(k, pattern):
        return total(weight(*rotate_into_board(n, k, v)) for v in pattern)

    @cache
    def edge(k, p, q):
        if k % 2:
            p, q = tuple((y, x) for x, y in p), tuple((y, x) for x, y in q)
        return strip.compatible(strip.boundary(p), strip.boundary(q), n)

    for corners in product(pairs, repeat=4):
        rest = sub(board, total(charge(k, p) for k, p in enumerate(corners)))
        if rest not in cell_weights:
            continue
        incompatible = sum(not edge(k, corners[k], corners[(k + 1) % 4])
                           for k in range(4))
        if incompatible <= 1:
            return False
    # Rotate a three-hole corner into the first position. All other holes
    # are in the four corner boxes, so every middle strip must be hole-free.
    for p1, p2, p3 in product(pairs, repeat=3):
        if not edge(1, p1, p2) or not edge(2, p2, p3):
            continue
        residual = sub(board, total((charge(1, p1), charge(2, p2), charge(3, p3))))
        for p0 in triples:
            if (charge(0, p0) == residual and edge(0, p0, p1)
                    and edge(3, p3, p0)):
                return False
    return True


def exclude_ten_odd(n, strip, pairs, triples):
    board = total(weight(x, y) for x, y in product(range(n % 6), repeat=2))

    @cache
    def charge(k, pattern):
        return total(weight(*rotate_into_board(n, k, v)) for v in pattern)

    @cache
    def edge(k, p, q):
        if k % 2:
            p, q = tuple((y, x) for x, y in p), tuple((y, x) for x, y in q)
        return strip.compatible(strip.boundary(p), strip.boundary(q), n)

    if any(edge(0, p, q) for p, q in product(pairs, repeat=2)):
        return False
    # Any side with two minimal corner patterns needs an outside hole. With
    # ten holes this forces two opposite pairs and two opposite triples,
    # with no holes left outside the corner boxes.
    for p0, p2 in product(pairs, repeat=2):
        remaining = sub(board, add(charge(0, p0), charge(2, p2)))
        first = {charge(1, p) for p in triples if edge(0, p0, p) and edge(1, p, p2)}
        last = {charge(3, p) for p in triples if edge(2, p2, p) and edge(3, p, p0)}
        if any(sub(remaining, c) in last for c in first):
            return False
    return True


class OneHoleChecks:
    """Exact one-hole charges in the middle of an oriented outer strip."""

    def __init__(self, n, strip):
        self.n, self.strip = n, strip

    @cache
    def finish(self, states, zero_columns, right):
        return self.strip.accepts_suffix(self.strip.zero_run(states, zero_columns), right)

    @cache
    def charges(self, side, left, right):
        sequence, start, period = self.strip.period(left)
        n = self.n
        output = set()
        for x in range(CORNER, n - CORNER):
            t = x - CORNER
            if t >= start:
                t = start + (t - start) % period
            for y in range(self.strip.depth):
                states = self.strip.advance(sequence[t], 1 << y)
                if self.finish(states, n - CORNER - 1 - x, right):
                    point = ((x, y), (n-1-y, x), (n-1-x, n-1-y), (y, n-1-x))[side]
                    output.add(weight(*point))
        return output


def all_state_periods(strip):
    """Factor the powers of the zero-hole transition on all singleton states."""
    store = {}
    width = 1 << (strip.depth + 2)
    for a, b in product(range(width), repeat=2):
        states = frozenset({(a, b)})
        path, seen = [], {}
        while states not in store and states not in seen:
            seen[states] = len(path)
            path.append(states)
            states = strip.advance(states, 0)
        if states in store:
            tail, period = store[states]
        else:
            start = seen[states]
            period = len(path) - start
            for t in path[start:]:
                store[t] = (0, period)
            path = path[:start]
            tail = 0
        for t in reversed(path):
            tail += 1
            store[t] = (tail, period)
    data = [store[frozenset({(a, b)})] for a, b in product(range(width), repeat=2)]
    return max(start for start, _ in data), {period for _, period in data}


def exclude_ten_even(n, strip, pairs, triples):
    board = total(weight(x, y) for x, y in product(range(n % 6), repeat=2))
    pool = {weight(x, y) for x, y in product(range(6), repeat=2)}
    one = OneHoleChecks(n, strip)

    @cache
    def charge(k, p):
        return total(weight(*rotate_into_board(n, k, v)) for v in p)

    @cache
    def boundary(k, p):
        return strip.boundary(tuple((y, x) for x, y in p) if k % 2 else p)

    @cache
    def good(k, p, q):
        return strip.compatible(boundary(k, p), boundary(k, q), n)

    def passes(corners, exterior):
        failed = [k for k in range(4) if not good(k, corners[k], corners[(k+1) % 4])]
        if len(failed) > exterior:
            return False
        needed = sub(board, total(charge(k, p) for k, p in enumerate(corners)))
        if len(failed) < exterior:
            # This branch allows every exterior charge as a relaxation.
            permitted = {(0, 0, 0, 0)}
            for _ in range(exterior):
                permitted = {add(a, b) for a in permitted for b in pool}
            if needed in permitted:
                return True
            return False
        permitted = {(0, 0, 0, 0)}
        for k in failed:
            dest = one.charges(k, boundary(k, corners[k]), boundary(k, corners[(k+1) % 4]))
            permitted = {add(a, b) for a in permitted for b in dest}
        return needed in permitted

    # A single four-hole corner leaves no exterior hole and three successive
    # minimal corners. The two sides between those three would have to match.
    if any(good(1, p1, p2) and good(2, p2, p3)
           for p1, p2, p3 in product(pairs, repeat=3)):
        return False
    # Rotate the three-hole corner into position zero.
    for others in product(pairs, repeat=3):
        if sum(not good(k, others[k-1], others[k]) for k in (1, 2)) > 1:
            continue
        for p in triples:
            if passes((p, *others), 1):
                return False
    for corners in product(pairs, repeat=4):
        if passes(corners, 2):
            return False
    # Two three-hole corners, with the two minimal corners adjacent or opposite.
    for p0, p1 in product(pairs, repeat=2):
        need = sub(board, add(charge(0, p0), charge(1, p1)))
        if good(0, p0, p1):
            last_by_charge = defaultdict(list)
            for p3 in triples:
                if good(3, p3, p0):
                    last_by_charge[charge(3, p3)].append(p3)
            for p2 in triples:
                if good(1, p1, p2) and any(good(2, p2, p3)
                                           for p3 in last_by_charge[sub(need, charge(2, p2))]):
                    return False
        need = sub(board, add(charge(0, p0), charge(2, p1)))
        first = {charge(1, p) for p in triples if good(0, p0, p) and good(1, p, p1)}
        last = {charge(3, p) for p in triples if good(2, p1, p) and good(3, p, p0)}
        if any(sub(need, c) in last for c in first):
            return False
    return True


def main():
    if corner_patterns(9, 1):
        raise AssertionError("A nine-by-nine corner admitted at most one hole")
    pats = corner_patterns(CORNER, 3)
    counts = Counter(map(len, pats))
    if counts != {2: 4, 3: 576}:
        raise AssertionError(counts)
    print(f"Corner patterns with at most three holes: {dict(counts)}", flush=True)
    pairs = [p for p in pats if len(p) == 2]
    triples = [p for p in pats if len(p) == 3]
    strip = BoundaryStrip(STRIP)
    profiles = {strip.boundary(q) for p in pats for q in (p, tuple((y, x) for x, y in p))}
    cycles = [strip.period(q)[1:] for q in profiles]
    preperiod = max(start for start, _ in cycles)
    if any(6 % period for _, period in cycles):
        raise AssertionError("Homogeneous strip period does not divide six")
    print(f"{len(profiles)} boundary profiles; maximum preperiod {preperiod}, periods "
          f"{sorted({period for _, period in cycles})}.")
    # Once the strips are periodic, charge and the number of cells modulo
    # five depend only on n modulo lcm(6, 5) = 30.
    for n in range(2 * CORNER, 2 * CORNER + preperiod + 30):
        if n * n % 5 == 4 and not exclude_nine(n, strip, pairs, triples):
            raise AssertionError(f"Unexcluded nine-hole configuration at side {n}")
    print("Nine holes excluded for every n ≥ 30 with n² ≡ 4 mod 5.")
    deep_strip = BoundaryStrip(9)
    profiles = {deep_strip.boundary(q) for p in pats for q in (p, tuple((y, x) for x, y in p))}
    cycles = [deep_strip.period(q)[1:] for q in profiles]
    deep_preperiod = max(start for start, _ in cycles)
    if any(6 % period for _, period in cycles):
        raise AssertionError("Deep strip period does not divide six")
    print(f"The nine-row strip has {len(profiles)} profiles, maximum preperiod "
          f"{deep_preperiod}, and periods {sorted({p for _, p in cycles})}.")
    for n in range(2 * CORNER, 2 * CORNER + deep_preperiod + 30):
        if n % 10 == 5 and not exclude_ten_odd(n, deep_strip, pairs, triples):
            raise AssertionError(f"Unexcluded ten-hole configuration at odd side {n}")
    print("Ten holes excluded for every odd multiple of five with n ≥ 30.")
    single_preperiod, single_periods = all_state_periods(strip)
    if any(6 % period for period in single_periods):
        raise AssertionError("A strip state has period not dividing six")
    print(f"All {1 << (2*(STRIP+2))} strip states have maximum preperiod "
          f"{single_preperiod} and periods {sorted(single_periods)}.")
    # One marked column divides a homogeneous middle into two runs. Above
    # this length one run has at least preperiod+6 zero columns and may
    # shrink by six. Conversely a sufficiently long run may grow by six.
    one_hole_periodic = 2 * CORNER + 2 * (single_preperiod + 6) + 1
    for n in range(2 * CORNER, one_hole_periodic + 30):
        if n % 30 in (10, 20) and not exclude_ten_even(n, strip, pairs, triples):
            raise AssertionError(f"Unexcluded ten-hole configuration at even side {n}")
    print("Ten holes excluded for every n ≥ 30 with n ≡ 10 or 20 mod 30.")


if __name__ == "__main__":
    main()
