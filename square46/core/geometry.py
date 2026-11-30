"""Physical cells, corner records and strip boundary words for side 46."""
from functools import cache
from itertools import combinations, product
from pathlib import Path
import struct

import numpy as np

from prepare import MASK

EDGES = ((0, 1), (1, 2), (3, 2), (0, 3))


def tile(x, y, a, b):
    return {(x+2*a, y+i) for i in range(3)} | {(x+i, y+2*b) for i in range(3)}


def reflect(cell, j):
    x, y = cell
    return (45-x if j in (1, 2) else x, 45-y if j in (2, 3) else y)


def port(i):
    if i < 4:
        return 16+i//2, 16+i%2
    if i < 36:
        return (i-4)//2, 16+(i-4)%2
    return 16+(i-36)%2, (i-36)//2


def arm(e, c, r):
    return ((16+c, r), (45-r, 16+c), (16+c, 45-r), (r, 16+c))[e]


def center_word(cells):
    mask = 0
    for x, y in cells:
        assert 16 <= x < 30 and 16 <= y < 30
        mask |= 1 << (x-16+14*(y-16))
    return tuple((mask>>(64*i)) & ((1<<64)-1) for i in range(4))


@cache
def bridges():
    sides = [{arm(e, c, r) for c in range(14) for r in range(16)} for e in range(4)]
    corners = [{reflect((x, y),j) for x, y in product(range(16), repeat=2)} for j in range(4)]
    core = set.union(*corners)
    ports = [{reflect(port(i),j): i for i in range(68)} for j in range(4)]
    masks = [[] for _ in corners]
    for t in product(range(44), range(44), range(2), range(2)):
        cells = tile(*t)
        if cells & core or sum(bool(cells & side) for side in sides) < 2:
            continue
        owners = [j for j in range(4) if cells <= ports[j].keys()]
        assert len(owners) == 1
        j = owners[0]
        word = sum(1 << ports[j][xy] for xy in cells)
        masks[j].append(word)
    result = []
    for row in masks:
        assert len(row) == 4
        options = [0]
        for m in row:
            options.extend(k | m for k in tuple(options) if not (k & m))
        result.append(options)
    return result


def expanded(raw, j):
    return sorted({word | extra for word in raw for extra in bridges()[j] if not word & extra})


@cache
def index(work, grade):
    return (np.load(work/f"prefix-{grade}.npy", mmap_mode="r"),
            np.load(work/f"tail-{grade}.npy", mmap_mode="r"))


def unpack(prefix, tail):
    tail = tail.astype("uint64", copy=False)
    east = (prefix & MASK) | ((tail >> 8) << 28)
    south = (prefix >> 32) | (((tail >> 4) & 15) << 28)
    tip = tail & 15
    # Both edge words have 16 pairs of cells. Verify the inverse map even
    # when a truncated or oversized edge would still fit the Python integer.
    if (np.any((east | south) >> 32)
            or np.any(((east & MASK) | ((south & MASK) << 32)) != prefix)
            or np.any((((east >> 28) << 8) | ((south >> 28) << 4) | tip) != tail)):
        raise ValueError("Decoded corner word fails its inverse mapping")
    return east, south, tip


def full_records(work, grade, selected):
    a, b = index(work, grade)
    lo = a.searchsorted(selected)
    hi = a.searchsorted(selected, side="right")
    if np.any(lo == hi):
        raise ValueError("A surviving prefix is absent from the full physical catalogue")
    counts = hi-lo
    idx = np.repeat(lo-(np.cumsum(counts)-counts),counts)+np.arange(int(counts.sum()))
    east, south, tip = unpack(a[idx], b[idx])
    return [(int(e)<<36) | (int(s)<<4) | int(n) for e,s,n in zip(east,south,tip)]


def side_word(word, edge):
    return (word >> (36 if edge % 2 == 0 else 4)) & 0xffffffff


def write_center(path, banks, edges, remaining, blocked=()):
    with path.open("wb") as output:
        def write(fmt, *values):
            output.write(struct.pack(">"+fmt,*values))
        write("I", remaining)
        for j, bank in enumerate(banks):
            write("I",len(bank))
            masks = [center_word([reflect(port(i),j) for i in range(4) if n>>i&1] + (list(blocked) if j==1 else [])) for n in range(16)]
            for word in bank:
                write("IIQQQQ",side_word(word,0),side_word(word,1),*masks[word&15])
        for e, (rows, states) in enumerate(edges):
            left, right = EDGES[e]
            a = {side_word(t,e) for t in banks[left]}
            b = {side_word(t,e) for t in banks[right]}
            rows = [(x,y,s) for x,y,s in rows if x in a and y in b]
            active = sorted({s for x,y,s in rows})
            write("I",len(active))
            for s in active:
                write("II",s,len(states[s]))
                for mask, cost in states[s]:
                    cells = (arm(e,i%14,16+i//14) for i in range(28) if mask>>i&1)
                    write("QQQQI",*center_word(cells),cost)
            write("I",len(rows))
            for row in rows:
                write("III",*row)

