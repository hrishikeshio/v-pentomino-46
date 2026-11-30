"""Verify the odd eleven-hole obstruction.

Hrishikesh Huilgolkar. See README.md for the boundary and periodicity arguments.
"""

import argparse
from collections import defaultdict
from functools import cache
import gzip
from itertools import product
from pathlib import Path
import struct

from verify import (BoundaryStrip, OneHoleChecks, add, corner_patterns, rotate_into_board,
                    sub, total, weight)

ARCHIVE = Path(__file__).with_name("corner-patterns-15.u32.gz")


def encode(pattern):
    key = 0
    for x, y in sorted(pattern):
        key = 256 * key + 15 * x + y + 1
    return key


def decode(key):
    cells = []
    while key:
        cells.append(divmod((key & 255) - 1, 15))
        key //= 256
    return tuple(reversed(cells))


def get_patterns(rebuild):
    keys = [key for (key,) in struct.iter_unpack("<I", gzip.decompress(ARCHIVE.read_bytes()))]
    if rebuild:
        fresh = sorted(map(encode, corner_patterns(15, 4)))
        if fresh != keys:
            raise AssertionError("Regenerated corner data differ from the stored patterns")
    if sorted(set(keys)) != keys:
        raise AssertionError("Repeated or unordered corner patterns")
    result = defaultdict(list)
    for key in keys:
        p = decode(key)
        result[len(p)].append(p)
    counts = {k: len(v) for k, v in result.items()}
    if counts != {2: 4, 3: 576, 4: 32339}:
        raise AssertionError(counts)
    return result


def admissible_periods(strip):
    # Every state after a column has the form (y | b, z), where y,z belong
    # to the new column template and b was the third mask of the last one.
    templates = set().union(*strip.templates.values())
    last = {z for _, _, z in templates}
    atlas = {(y | b, z) for _, y, z in templates for b in last if not y & b}
    cycles = {}
    for initial in atlas:
        states = frozenset({initial})
        path, seen = [], {}
        while states not in seen and states not in cycles:
            seen[states] = len(path)
            path.append(states)
            states = strip.advance(states, 0)
        if states in cycles:
            tail, period = cycles[states]
        else:
            start = seen[states]
            period = len(path) - start
            for s in path[start:]:
                cycles[s] = (0, period)
            path, tail = path[:start], 0
        for s in reversed(path):
            tail += 1
            cycles[s] = (tail, period)
    values = [cycles[frozenset({s})] for s in atlas]
    return len(atlas), max(a for a, _ in values), {b for _, b in values}


def exclude(n, strip, pats, marked_strip=None):
    p2, p3, p4 = pats[2], pats[3], pats[4]
    pool = {weight(x, y) for x, y in product(range(6), repeat=2)}
    board = total(weight(x, y) for x, y in product(range(n % 6), repeat=2))
    marked_strip = marked_strip or strip
    one = OneHoleChecks(n, marked_strip)

    @cache
    def ch(k, p):
        return total(weight(*rotate_into_board(n, k, v)) for v in p)

    @cache
    def profile(k, p):
        return strip.boundary(tuple((y, x) for x, y in p) if k % 2 else p)

    def good(k, p, q):
        # Reflection exchanges the two ends of a strip; use the smaller
        # corner as the prefix when finding a homogeneous state cycle.
        if len(p) > len(q):
            p, q = q, p
        return strip.compatible(profile(k, p), profile(k, q), n)

    @cache
    def marked(k, p, q):
        left = tuple(v & marked_strip.full for v in profile(k, p))
        right = tuple(v & marked_strip.full for v in profile(k, q))
        weights = one.charges(k, left, right)
        if (marked_strip.depth < strip.depth
                and marked_strip.compatible(left, right, n)):
            weights = set(weights)
            for x in range(15, n-15):
                for y in range(marked_strip.depth, strip.depth):
                    point = ((x, y), (n-1-y, x), (n-1-x, n-1-y), (y, n-1-x))[k]
                    weights.add(weight(*point))
        return weights

    if any(good(0, p, q) for p, q in product(p2, repeat=2)):
        return False

    # Three minimal corners, one triple, two exterior holes. Both sides
    # joining two minimal corners must receive their own exterior hole.
    for a, b, c in product(p2, repeat=3):
        outside = {add(u, v) for u in marked(1, a, b) for v in marked(2, b, c)}
        goal = sub(board, total((ch(1, a), ch(2, b), ch(3, c))))
        for q in p3:
            if sub(goal, ch(0, q)) in outside and good(0, q, a) and good(3, c, q):
                return False

    # Two adjacent minimal corners, two triples and one exterior hole.
    for a, b in product(p2, repeat=2):
        ext = marked(0, a, b)
        if not ext:
            continue
        goal = sub(board, add(ch(0, a), ch(1, b)))
        groups = defaultdict(list)
        for y in p3:
            if good(3, y, a):
                groups[ch(3, y)].append(y)
        for x in p3:
            if not good(1, b, x):
                continue
            rem = sub(goal, ch(2, x))
            if any(good(2, x, y) for v in ext for y in groups[sub(rem, v)]):
                return False

    # Even-numbered corners a,b are minimal. The full color allowance of
    # each intermediate triple is grouped by its number of necessary holes.
    @cache
    def options(k, a, b):
        zero, extra = set(), set()
        l, r = k - 1, k
        for p in p3:
            low, high = good(l, a, p), good(r, p, b)
            if low and high:
                zero.add(ch(k, p))
            elif low or high:
                weights = marked(r, p, b) if low else marked(l, a, p)
                extra.update(add(ch(k, p), w) for w in weights)
        return zero, extra

    for a, b in product(p2, repeat=2):
        goal = sub(board, add(ch(0, a), ch(2, b)))
        left, left_extra = options(1, a, b)
        right, right_extra = options(3, b, a)
        if (any(sub(sub(goal, u), v) in right for u in left for v in pool)
                or any(sub(goal, u) in right for u in left_extra)
                or any(sub(goal, u) in right_extra for u in left)):
            return False
        # Replace one of the triples by a quadruple, leaving no exterior
        # holes. Rotate by 180 degrees to position that quadruple at corner 3.
        need = {sub(goal, u) for u in left}
        if any(ch(3, p) in need and good(2, b, p) and good(3, p, a) for p in p4):
            return False

    # One minimal corner and three triples, with no exterior holes.
    for a in p2:
        left_end = [p for p in p3 if good(0, a, p)]
        right_end = [p for p in p3 if good(3, p, a)]
        for b in p3:
            goal = sub(board, add(ch(0, a), ch(2, b)))
            left = {ch(1, p) for p in left_end if good(1, p, b)}
            if any(sub(goal, ch(3, p)) in left and good(2, b, p) for p in right_end):
                return False
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rebuild", action="store_true", help="exhaustively regenerate all corner patterns")
    parser.add_argument("--short", action="store_true", help="only run the four cases that need nine boundary rows")
    args = parser.parse_args()
    pats = get_patterns(args.rebuild)
    strip = BoundaryStrip(9)
    states, tail, periods = admissible_periods(strip)
    print(f"Nine-row transfer: {states} admissible states; preperiod ≤ {tail}; periods {sorted(periods)}.", flush=True)
    if any(6 % t for t in periods):
        raise AssertionError("Unexpected period")
    # Every fully constrained side uses at most one exterior hole. When
    # there are two, they are forced onto different sides of the square.
    periodic = 30 + 2 * (tail + 6) + 1
    for n in range(30, periodic + 30):
        if n % 30 in (9, 11, 21, 29):
            if not exclude(n, strip, pats):
                raise AssertionError(f"Unexcluded eleven-hole configuration at side {n}")
            strip.compatible.cache_clear()
            OneHoleChecks.finish.cache_clear()
            OneHoleChecks.charges.cache_clear()
    print("Eleven holes excluded for all n ≥ 30 with n ≡ 9, 11, 21 or 29 mod 30.")
    if args.short:
        return
    deep, marked = BoundaryStrip(12), BoundaryStrip(10)
    small_patterns = pats[2] + pats[3]
    prefixes = {deep.boundary(p) for p in small_patterns}
    pure = [deep.period(h)[1:] for h in prefixes]
    if any(6 % period for _, period in pure):
        raise AssertionError("Unexpected twelve-row period")
    marked_states, marked_tail, marked_periods = admissible_periods(marked)
    if any(6 % period for period in marked_periods):
        raise AssertionError("Unexpected ten-row period")
    print(f"The twelve-row pure transfer has {len(prefixes)} prefixes and maximum "
          f"preperiod {max(t for t, _ in pure)}. The ten-row marked transfer has "
          f"{marked_states} states and maximum preperiod {marked_tail}.", flush=True)
    periodic = max(30 + max(t for t, _ in pure), 30 + 2 * (marked_tail + 6) + 1)
    seen = set()
    for n in range(30, periodic + 30):
        if n % 30 not in (1, 19):
            continue
        if n >= periodic and n % 6 in seen:
            continue
        if not exclude(n, deep, pats, marked):
            raise AssertionError(f"Unexcluded eleven-hole configuration at side {n}")
        if n >= periodic:
            seen.add(n % 6)
        print(f"Checked side {n}.", flush=True)
        deep.compatible.cache_clear()
        marked.accepts_suffix.cache_clear()
        marked.zero_run.cache_clear()
        OneHoleChecks.finish.cache_clear()
        OneHoleChecks.charges.cache_clear()
    print("Eleven holes excluded for all n ≥ 30 with n ≡ 1 or 19 mod 30.")


if __name__ == "__main__":
    main()
