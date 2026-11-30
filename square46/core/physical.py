"""Join actual 16-square corner catalogues against the two-row strip states."""
from functools import cache
import numpy as np
from base_cases import EDGES, side_word
from strips import fixed

def transpose(w):
    n=w&15
    return side_word(w,1)<<36|side_word(w,0)<<4|(n&9)|((n&2)<<1)|((n&4)>>1)
class Indexed:
    def __init__(self,work,q,n):
        path=work/f'physical-states-{q}.bin'
        self.data=np.memmap(path,mode='r',dtype='>u4')
        self.offset=np.empty(n,dtype='int64');i=0
        for k in range(n):
            assert self.data[i]==k;self.offset[k]=i+2;i+=2+int(self.data[i+1])
        assert i==len(self.data)
    def get(self,i):
        lo=self.offset[i];hi=lo+int(self.data[lo-1])
        return [(v&0xfffffff,v>>28)for v in map(int,self.data[lo:hi])]
@cache
def table(work,q):
    a=np.memmap(work/f'v-armdfa-14-{q}.bin',dtype='>u4',mode='r')
    return int(a[1]),a[2:].reshape(-1,17)[:,1:].astype('int32')
@cache
def indexed(work,q):return Indexed(work,q,len(table(work,q)[1]))
def prefix_allowed(work,vals,other,q):
    vals=np.unique(vals&0xfffffff)
    if q>=2:return vals
    near=np.unique(np.asarray(list(other),dtype='uint32')&0xfffffff)
    dead,t=table(work,q);keep=[];chunks=max(1,220000//max(1,len(near)))
    for i in range(0,len(vals),chunks):
        v=vals[i:i+chunks,None];s=np.zeros((len(v),len(near)),dtype='int32')
        for row in range(14):s=t[s,((near>>(2*row))&3)+4*((v>>(2*row))&3)]
        keep.extend(v[(s!=dead).any(axis=1),0])
    return keep
def vector_edge(work,ls,rs,q):
    if q>=2:return fixed(work,ls,rs,q)
    left=np.asarray(sorted(ls),dtype='uint32');right=np.asarray(sorted(rs),dtype='uint32')
    dead,t=table(work,q);dx=indexed(work,q);edges=[];active=set();chunk=max(1,200000//max(1,len(right)))
    for i in range(0,len(left),chunk):
        l=left[i:i+chunk,None];s=np.zeros((len(l),len(right)),dtype='int32')
        for d in range(16):s=t[s,((l>>(2*d))&3)+4*((right>>(2*d))&3)]
        a,b=np.nonzero(s!=dead);new=list(zip(map(int,left[i+a]),map(int,right[b]),map(int,s[a,b])))
        edges.extend(new);active.update(z for _,_,z in new)
    return edges,{s:dx.get(s)for s in active}
def reduce(work,banks,caps,unknown=()):
    from strips import open_side
    edges=[None]*4
    while any(x is None for x in edges):
        keys=[[{side_word(v,e)for v in banks[j]}for j in pair]for e,pair in enumerate(EDGES)]
        e=min((i for i in range(4)if edges[i]is None),key=lambda i:(any(k in unknown for k in EDGES[i]),caps[i]>=2,(2+caps[i])*len(keys[i][0])*len(keys[i][1])))
        l,r=EDGES[e]
        if l in unknown or r in unknown:
            assert not (l in unknown and r in unknown)
            edges[e]=open_side(work,keys[e][l in unknown],caps[e],l not in unknown,e,True)
        else:edges[e]=vector_edge(work,*keys[e],caps[e])
        while True:
            sizes=list(map(len,banks))
            for i,z in enumerate(edges):
                if z is None:continue
                l,r=EDGES[i];a={side_word(v,i)for v in banks[l]};b={side_word(v,i)for v in banks[r]}
                rows,states=z;rows=[x for x in rows if x[0]in a and x[1]in b];edges[i]=(rows,states)
                a={x[0]for x in rows};b={x[1]for x in rows};banks[l]=[v for v in banks[l]if side_word(v,i)in a];banks[r]=[v for v in banks[r]if side_word(v,i)in b]
            if not all(banks):return None
            if sizes==list(map(len,banks)):break
    return edges
