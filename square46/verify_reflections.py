"""Hrishikesh Huilgolkar. Rebuild a reflection exclusion for the 46-square."""
import argparse
from collections import defaultdict
import hashlib
from itertools import combinations,product
import lzma
from pathlib import Path
import shutil
import subprocess
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"square35-diagonal"))
from check import Formula,reflect,shape


def axial():
    f=Formula();through=defaultdict(list)
    for t in product(range(21),range(44),range(2),range(2)):
        v=f.variable(False)
        for p in shape(t):through[p].append(v)
    holes=[[]for _ in range(4)]
    for x,y in product(range(23),range(46)):
        choices=through[x,y]
        if (x<9 or x>=14)and(y<9 or y>=37):
            v=f.variable(False)
            holes[int(x>=14)+2*int(y>=37)].append(v)
            choices.append(v)
        f.clauses.append(choices)
        f.clauses.extend((-a,-b)for a,b in combinations(choices,2))
    for corner in holes:
        assert len(corner)==81
        f.at_most(corner,2)
    return f


def diagonal_corner(budget,packing=()):
    w=21;f=Formula();through=defaultdict(list);orb=[];holes=[]
    present=set(packing);occupied=set().union(*(shape(t)for t in present))
    for t in product(range(w),range(w),range(2),range(2)):
        pair={t,reflect(t)}
        if t!=min(pair):continue
        cells=[p for u in pair for p in shape(u)]
        if len(set(cells))!=len(cells)or not any(x<w and y<w for x,y in cells):continue
        v=f.variable(t in present);orb.append(pair)
        for p in {tuple(sorted(p))for p in cells}:through[p].append(v)
    for (x,y),choices in sorted(through.items()):
        if y<w:
            v=f.variable((x,y)not in occupied);holes.extend([v]*(1+(x!=y)))
            choices.append(v);f.clauses.append(choices)
        f.clauses.extend((-a,-b)for a,b in combinations(choices,2))
    assert len(holes)==w*w
    f.at_most(holes,budget)
    return f,orb


def corner_control():
    tiles=[tuple(map(int,s.split()))for s in (HERE/"corner21-control.txt").read_text().splitlines()]
    assert len(set(tiles))==len(tiles) and set(tiles)==set(map(reflect,tiles))
    used=set()
    for t in tiles:
        x,y,a,b=t
        assert 0<=x<21 and 0<=y<21 and a in(0,1)and b in(0,1)
        z=shape(t);assert any(i<21 and j<21 for i,j in z)and not used&z;used|=z
    assert sum((x,y)not in used for x,y in product(range(21),repeat=2))==10
    assert diagonal_corner(10,tiles)[0].accepts_assignment()
    assert not diagonal_corner(9,tiles)[0].accepts_assignment()


def main(work,solver):
    work.mkdir(parents=True,exist_ok=True)
    corner_control()
    cases=(("axial-420",axial,46202,"9ae69221d05ed7684bd9620d6c59b2775c6aadd932cf2df1e77b2c559dcfe423"),
           ("diagonal-corner-21",lambda:diagonal_corner(9)[0],46206,"13488ce2aa4e80c0e06a3adb70f6efc3a5f1413b7c880e751aca43dd0b230b41"))
    for stem,formula,seed,digest in cases:
        cnf=work/(stem+".cnf");trace=cnf.with_suffix(".lrat")
        formula().write(cnf)
        assert hashlib.sha256(cnf.read_bytes()).hexdigest()==digest
        if solver:
            r=subprocess.run([solver,"--sat","-q",f"--seed={seed}","--lrat","--no-binary",str(cnf),str(trace)])
            if r.returncode!=20:raise ValueError(f"The SAT solver did not finish {stem}")
        else:
            with lzma.open(HERE/(stem+".lrat.xz"),"rb")as source,trace.open("wb")as out:shutil.copyfileobj(source,out)
        print(cnf.name,"and",trace.name,"are ready for the RUP checker.",flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work",type=Path)
    parser.add_argument("--regenerate-with",metavar="CADICAL")
    args=parser.parse_args()
    main(args.work.resolve(),args.regenerate_with)
