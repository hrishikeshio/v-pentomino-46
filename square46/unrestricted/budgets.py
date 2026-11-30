"""Area congruences and the canonical allocation of center vacancies."""
from functools import cache
from itertools import product
from base_cases import cycle_support
from geometry import EDGES
from prepare import profiles,allowances

def convert(p,h,banks,edges,unknown=None):
    if unknown is None:unknown={j for j,g in enumerate(p)if str(g)=='A' or int(g)>4}
    new=[list(x)for x in banks];joined=[]
    for j in unknown:
        g=10 if str(p[j])=='A'else int(p[j]);new[j]=[]
        for w in banks[j]:
            n=w&15
            for east in range(5):
                south=(g-256-n.bit_count()-east)%5
                new[j].append((n+16*east)<<36|(n+16*south)<<4|n)
    for e,(l,r)in enumerate(EDGES):
        wild=unknown&{l,r};rows,states=edges[e];cap=int(h[e])
        if not wild:joined.append((rows,states));continue
        left=l in wild;groups={};byid={};output=[]
        @cache
        def split(st,size,res):
            possible=[]
            for mask,cmin in states[st]:
                c=cmin+(224-size-cmin+mask.bit_count()-res)%5
                if c<=cap:possible.append((mask,c))
            key=tuple(sorted(possible))
            if not key:return -1
            if key not in groups:
                i=len(groups);groups[key]=i;byid[i]=key
            return groups[key]
        for a,b,s in rows:
            if len(wild)==2:
                for x in range(5):
                    for y in range(5):
                        z=split(s,x,y)
                        if z>=0:output.append((a+16*x,b+16*y,z))
                continue
            u,n=(b,a)if left else(a,b)
            for residue in range(5):
                z=split(s,u.bit_count()%5,residue)
                if z>=0:output.append((n+16*residue,u,z)if left else(u,n+16*residue,z))
        joined.append((output,byid))
    return cycle_support(new,joined),joined

def stabilizers(p):
    for sign,start in product((-1,1),range(4)):
        dest=[(start+sign*i)%4 for i in range(4)]
        if all(p[j]==p[k]for j,k in enumerate(dest)):
            yield [dest[j if sign==1 else(j+1)%4]for j in range(4)]

def exact_edges(p):
    assert any(g>'4'for g in p)
    j=next((i for i,x in enumerate(p)if x=='5'),3);pivot=(j-1)%4
    # Images of the designated clockwise edge under every remaining square symmetry.
    movable={f[pivot]for f in stabilizers(p)}
    return sorted(set(range(4))-movable)

def restrict(h,edges,exact):
    joined=[]
    for e,(r,states)in enumerate(edges):
        if e not in exact:joined.append((r,states));continue
        need=int(h[e]);new={s:[(m,need)for m,c in terms if need>=c and (need-c)%5==0]for s,terms in states.items()}
        joined.append(([(a,b,s)for a,b,s in r if new[s]],new))
    return joined

def check_canonical():
    total=0
    for p in profiles():
        if max(p)<='4':continue
        R=16-sum(10 if x=='A'else int(x)for x in p);G=list(stabilizers(p));pivot=(next((i for i,x in enumerate(p)if x=='5'),3)-1)%4;exact=exact_edges(p);canon=set(allowances(p))
        for charges in product(range(R+1),repeat=4):
            if sum(charges)>R:continue
            rest=R-sum(charges);h=list(charges);h[pivot]+=rest
            def moved(vals,f):
                result=[0]*4
                for i,j in enumerate(f):result[j]=vals[i]
                return tuple(result)
            key=min(moved(h,f)for f in G);assert ''.join(map(str,key))in canon
            assert all(all(key[j]==moved(charges,f)[j]for j in exact)for f in G if moved(h,f)==key)
            total+=1
    print('classified',total,'exact arm and center vacancy compositions',flush=True)
