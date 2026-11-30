"""Check both search engines on an actual 419-piece packing and a one-cell negative control."""
import argparse
from itertools import product
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from replay import HERE, search, model, np
sys.path.append(str(HERE.parent))
from witness import read
from geometry import EDGES, arm, port, reflect, side_word, tile


def run(data, solver):
    source = HERE.parents[1] / 'packing-46-419.txt'
    pieces, occupied = read(source, 419)
    boxes = [{reflect(z, j) for z in product(range(16), repeat=2)} for j in range(4)]
    rails = [{arm(e, x, y) for x in range(14) for y in range(16)} for e in range(4)]
    ports = [{reflect(port(i), j): i for i in range(68)} for j in range(4)]
    corners = [set() for _ in range(4)]
    arms = [set() for _ in range(4)]
    for piece in pieces:
        corner = [j for j, r in enumerate(boxes) if r & piece]
        adjoining = [e for e, r in enumerate(rails) if r & piece]
        if not corner and len(adjoining) > 1:
            corner = [j for j, sites in enumerate(ports) if piece <= sites.keys()]
        if corner:
            assert len(corner) == 1
            corners[corner[0]].update(piece)
        elif adjoining:
            assert len(adjoining) == 1
            arms[adjoining[0]].update(piece)
    words = [sum(1 << ports[j][z] for z in corners[j] - boxes[j]) for j in range(4)]
    banks = [[word] * (j+2) for j, word in enumerate(words)]
    edges = []
    for e, (j, k) in enumerate(EDGES):
        mask = sum(1 << i for i in range(28) if arm(e, i%14, 16+i//14) in arms[e] - rails[e])
        edges.append(([(side_word(words[j], e), side_word(words[k], e), 0)], {0: [(mask, 0)]}))
    center = set(product(range(16,30), repeat=2))
    holes = center - occupied
    assert len(holes) == 5 and all(len(box-occupied) == 4 for box in boxes) and all(rail <= occupied for rail in rails)
    with TemporaryDirectory(dir=data) as temp:
        out = Path(temp)/'indices'
        for reserved, expected in ((holes, 24), (holes | {min(center-holes)}, 0)):
            log = search(data, banks, edges, 0, 'CollectCorner46', 180, [out], reserved)
            ids = np.fromfile(out, dtype='>u4').reshape(-1,3)
            wanted = set(product(range(2),range(3),range(4))) if expected else set()
            assert log[0] == 'EXHAUSTED' and set(map(tuple,ids)) == wanted
        raw = [[w] for w in words]
        formula, _, placements, _ = model(data, '4444','0000',21,raw,3,True,[0,1],[words[:3]])
        actual = {frozenset(piece) for piece in pieces}
        detached = set.union(*corners[:3], arms[0], arms[1])
        for variable, spec in placements.items():
            cells = frozenset(tile(*spec))
            if cells in actual and not cells & detached:
                formula.clauses.append((variable,))
        path = Path(temp)/'positive.cnf'; formula.write(path)
        status = subprocess.run([solver, '-q', path], capture_output=True, timeout=180).returncode
        assert status == 10, status
    print('Checked 419 tiles, all 24 labelled corner triples, the zero-triple negative control, and the satisfiable physical remainder.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('data', type=Path); parser.add_argument('--solver', default='cadical')
    args = parser.parse_args(); run(args.data.resolve(), args.solver)
