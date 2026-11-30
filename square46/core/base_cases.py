"""Build complete necessary boundary domains for one vacancy profile and arm allocation."""
from collections import defaultdict
from functools import cache
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from geometry import EDGES, bridges, center_word, expanded, full_records, port, reflect, side_word, tile, write_center
from prepare import SOURCE, allowances, java, profiles
from strips import fixed, generate_grammar, open_side


def build_edges(work,banks,grades,caps,prefix=False, strong=False, walls=False):
    known=[g<=4 for g in grades]
    grammar=not prefix and (known==[True,False,True,False] or strong)
    edges=[None]*4
    def bits(key,e):
        return (key>>(32*(e%2)))&0xffffffff if prefix else side_word(key,e)
    def candidates(e,j):
        return {bits(v,e) for v in banks[j]}
    while True:
        todo=[e for e,(a,b) in enumerate(EDGES) if edges[e] is None and (known[a] or known[b])]
        if not todo:
            break
        e=min(todo,key=lambda e:(-sum(known[j] for j in EDGES[e]),caps[e],
                                 len(banks[EDGES[e][0]])*len(banks[EDGES[e][1]])))
        a,b=EDGES[e]
        if known[a] and known[b]:
            edges[e]=fixed(work,candidates(e,a),candidates(e,b),caps[e],14 if prefix else 16)
        else:
            if prefix:
                raise ValueError("Prefix filtering expects four fixed-catalogue corners")
            j=a if known[a] else b
            edges[e]=open_side(work,candidates(e,j),caps[e],j==a,e,grammar)
        while True:
            sizes=list(map(len,banks))
            for i,edge in enumerate(edges):
                if edge is None:
                    continue
                l,r=EDGES[i]
                left,right=candidates(i,l),candidates(i,r)
                rows,states=edge
                rows=[(u,v,s) for u,v,s in rows if u in left and v in right]
                edges[i]=(rows,states)
                for j,k in ((l,0),(r,1)):
                    possible={row[k] for row in rows}
                    banks[j]=[z for z in banks[j] if bits(z,i) in possible]
            if not all(banks):
                return None
            if sizes==list(map(len,banks)):
                break
    for e,edge in enumerate(edges):
        if edge is None:
            from strips import both_sides
            assert not any(known[j] for j in EDGES[e])
            edges[e]=both_sides(work,caps[e])
            if not edges[e][0]:return None
            if grammar:
                rows,states=edges[e]
                a,b=EDGES[e]
                edges[e]=([(x,y,st)for _,__,st in rows for x in nibbles(a)for y in nibbles(b)],states)
    return edges


def cycle_support(banks,edges):
    words={};adj={};lookup={}
    for e,(a,b) in enumerate(EDGES):
        for src,dst in ((a,b),(b,a)):
            keys=[side_word(v,e) for v in banks[src]]
            words[src,dst]=keys
            positions=defaultdict(int)
            for i,w in enumerate(keys):
                positions[w]|=1<<i
            lookup[src,dst]=positions;adj[src,dst]=defaultdict(set)
        for left,right,_ in edges[e][0]:
            adj[a,b][left].add(right);adj[b,a][right].add(left)
    def paths(a,b,c):
        join=defaultdict(set)
        for w,v in zip(words[b,a],words[b,c]):
            join[w].add(v)
        @cache
        def from_b(w):
            reached=0
            for v in join[w]:
                for u in adj[b,c][v]:
                    reached|=lookup[c,b][u]
            return reached
        @cache
        def from_a(w):
            reached=0
            for v in adj[a,b][w]:
                reached|=from_b(v)
            return reached
        return from_a
    masks=[0]*4
    for a,b,c,d in ((0,1,2,3),(1,2,3,0)):
        left,right=paths(a,b,c),paths(a,d,c)
        for i,(w,v) in enumerate(zip(words[a,b],words[a,d])):
            opposite=left(w)&right(v)
            if opposite:
                masks[a]|=1<<i;masks[c]|=opposite
    return [[k for i,k in enumerate(bank) if masks[j]>>i&1] for j,bank in enumerate(banks)]


@cache
def nibbles(j):
    box={reflect((x,y),j) for x,y in product(range(16),repeat=2)}
    bits={reflect(port(i),j):1<<i for i in range(4)}
    local_ports={reflect(port(i),j) for i in range(68)}
    bridge=set(bridges()[j])
    choices=[]
    for x,y,a,b in product(range(44),range(44),range(2),range(2)):
        v=tile(x,y,a,b);mask=sum(t for pt,t in bits.items() if pt in v)
        if not mask:
            continue
        added=0
        if v<=local_ports:
            added=sum(1<<i for i in range(68) if reflect(port(i),j) in v)
        if v&box or added in bridge and added:
            choices.append((v,mask))
    allowed={0}
    def collect(i,occ,mask):
        allowed.add(mask)
        for k in range(i,len(choices)):
            v,m=choices[k]
            if not occ&v:
                collect(k+1,occ|v,mask|m)
    collect(0,set(),0)
    assert len(allowed)==14
    return sorted(allowed)


def classify(work,p,h,strong=False,walls=False):
    grades=[10 if x=="A" else int(x)for x in p];caps=list(map(int,h));small=max(grades)<=4
    prefix="vwf46cap" if small else "wildcap"
    arrays=[]
    for j,g in enumerate(grades):
        if g<=4:
            path=work/f"{prefix}-{p}-{h}-{j}.bin"
            row=np.fromfile(path,dtype="<u8")
            if not len(row):
                return "prefix filter"
            arrays.append(row)
        else:
            arrays.append([])
    if small and max(map(len,arrays))>50000:
        prefixes=[list(map(int,x)) for x in arrays]
        if build_edges(work,prefixes,grades,caps,prefix=True) is None:
            return "fourteen-row arms"
        arrays=[np.asarray(x,dtype="uint64") for x in prefixes]
    banks=[]
    opposite=(grades[0]<=4 and grades[1]>4 and grades[2]<=4 and grades[3]>4) or strong
    for j,g in enumerate(grades):
        if g<=4:
            banks.append(expanded(full_records(work,g,arrays[j]),j))
        elif opposite:
            banks.append([(n<<36)|(n<<4)|n for n in nibbles(j)])
        else:
            banks.append(list(range(16)))
    edges=build_edges(work,banks,grades,caps,strong=strong,walls=walls)
    if edges is None:
        return "sixteen-row arms"
    banks=cycle_support(banks,edges)
    if not all(banks):
        return "four-corner cycle"
    return banks,edges
