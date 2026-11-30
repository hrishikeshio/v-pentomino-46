"""Enumerate strip ends for fixed corner words and for unrestricted corner sides."""
from collections import defaultdict
from functools import cache
from itertools import product
from pathlib import Path
import struct,os,subprocess
from tempfile import TemporaryDirectory

import numpy as np

from prepare import java


def generate_grammar(work):
    templates = []
    for x,a,b in product(range(2),repeat=3):
        cells = {(x+2*a,y) for y in range(3)} | {(x+i,2*b) for i in range(3)}
        templates.append(tuple(sum(1<<u for u,v in cells if v==y) for y in range(3)))
    choices = []
    def place(start, rows):
        choices.append(rows)
        for i in range(start, len(templates)):
            t = templates[i]
            if not any(x&y for x,y in zip(rows,t)):
                place(i+1, tuple(x|y for x,y in zip(rows,t)))
    place(0,(0,0,0))
    @cache
    def advance(state, digit):
        a, b = state&15, state>>4
        return {(b|y)|(z<<4) for x,y,z in choices if not (x&a or y&b) and (a|x)>>2==digit}
    states=[(0,)]; identifiers={states[0]:0}; rows=[]
    for st in states:
        tr=[]
        for digit in range(4):
            nxt=tuple(sorted(set().union(*(advance(v,digit) for v in st))))
            if nxt not in identifiers:
                identifiers[nxt]=len(states);states.append(nxt)
            tr.append(identifiers[nxt])
        accepted=0
        for v in st:
            a,b=(v&15)>>2,v>>6
            nib=(a&1)|((a&2)<<1)|((b&1)<<1)|((b&2)<<2)
            accepted|=1<<nib
        rows.append((accepted,*tr))
    assert len(rows)==546
    with TemporaryDirectory(dir=work,prefix="grammar-") as folder:
        path=Path(folder)/"grammar.bin"
        with path.open("wb") as out:
            out.write(struct.pack(">II",len(states),identifiers[()]))
            for r in rows:
                out.write(struct.pack(">5I",*r))
        path.replace(work/"side-grammar.bin")


def records(path):
    numbers = np.fromfile(path,dtype=">u4")
    offset=0
    while offset < len(numbers):
        state, length = map(int,numbers[offset:offset+2]);offset+=2
        row=numbers[offset:offset+length];offset+=length
        assert len(row)==length
        yield state,row


@cache
def both_sides(work,cap):
    """A necessary relation allowing all two-bit protrusions on both sides."""
    with TemporaryDirectory(dir=work,prefix="both-") as dirname:
        folder=Path(dirname)
        (folder/"words").write_bytes(struct.pack(">II",1,0))
        java(work,"OpenFrontier46",cap,-1,folder,capture=True)
        pairs=np.fromfile(folder/"map", dtype=">u4").reshape(-1,2)
        return [(0,0,int(s)) for _,s in pairs], states(folder/"frontiers")



def states(path):
    return {s:[(x&0xfffffff,x>>28) for x in map(int,row)] for s,row in records(path)}

def piped(work,kind,q,detail,data):
    cmd=['java','-Xmx4g','-XX:ActiveProcessorCount=2','-cp',str(work),'StreamArms46',kind,str(q),str(detail)]
    r=subprocess.run(cmd,input=data,capture_output=True,cwd=work)
    if r.returncode:raise RuntimeError(r.stderr.decode()[:1500])
    split=8+struct.unpack_from('>Q',r.stdout)[0];head=np.frombuffer(r.stdout,dtype='>u4',count=(split-8)//4,offset=8);tail=np.frombuffer(r.stdout,dtype='>u4',offset=split)
    ends={};i=0
    while i<len(tail):
        s,n=map(int,tail[i:i+2]);i+=2;ends[s]=[(x&0xfffffff,x>>28)for x in map(int,tail[i:i+n])];i+=n
    assert i==len(tail)
    return head,ends


def fixed(work, left, right, cap, depth=16):
    if not len(left) or not len(right):
        return [],{}
    if os.environ.get('VWF46_PIPE_STRIPS')=='1':
        data=struct.pack('>II',len(left),len(right))+np.asarray(sorted(left),dtype='>u4').tobytes()+np.asarray(sorted(right),dtype='>u4').tobytes()
        values,ends=piped(work,'fixed',cap,depth,data)
        return list(map(lambda r:tuple(map(int,r)),values.reshape(-1,3))),ends
    with TemporaryDirectory(dir=work,prefix="strip-") as dirname:
        folder=Path(dirname)
        with (folder/"input").open("wb") as out:
            out.write(struct.pack(">II",len(left),len(right)))
            for group in (left,right):
                out.write(np.asarray(sorted(group),dtype=">u4").tobytes())
        java(work,"FrontierJoin46",cap,folder,depth,capture=True)
        raw=np.fromfile(folder/"pairs",dtype=">u4").reshape(-1,3)
        return [tuple(map(int,r)) for r in raw], states(folder/"states") if depth==16 else {}


def open_side(work, words, cap, known_left, e, grammar):
    if not words:
        return [],{}
    def reverse(word):
        return sum(((word>>(2*i))&3)<<(30-2*i) for i in range(16))
    with TemporaryDirectory(dir=work,prefix="open-") as dirname:
        folder=Path(dirname)
        with (folder/"words").open("wb") as out:
            out.write(struct.pack(">I",len(words)))
            out.write(np.asarray(sorted(words,key=reverse),dtype=">u4").tobytes())
        orient=str(int(known_left))
        if not grammar:
            java(work,"OpenFrontier46",cap,orient,folder,capture=True)
            raw=np.fromfile(folder/"map",dtype=">u4").reshape(-1,2)
            rows=[(int(w),0,int(s)) for w,s in raw]
            ends=states(folder/"frontiers")
        else:
            if os.environ.get('VWF46_PIPE_STRIPS')=='1':data,phys=piped(work,'grammar',cap,orient,(folder/'words').read_bytes())
            else:
                java(work,"GrammarFrontier46",cap,orient,folder,capture=True)
                phys=states(folder/"grammar-states");data=np.fromfile(folder/"grammar-map",dtype=">u4")
            ends={};codes={};rows=[]
            # Each reader state supplies the allowed 4-cell nibbles at the end of the corner.
            i=0
            @cache
            def union(identifiers):
                out={}
                for s in identifiers:
                    for m,c in phys[s]:
                        out[m]=min(c,out.get(m,100))
                key=tuple(sorted(out.items()))
                if key not in codes:
                    codes[key]=len(ends);ends[codes[key]]=key
                return codes[key]
            while i<len(data):
                w, length=map(int,data[i:i+2]);i+=2
                part=data[i:i+2*length].reshape(-1,2);i+=2*length
                for n in range(16):
                    t=((n&9)|((n&2)<<1)|((n&4)>>1)) if e%2 else n
                    ids=tuple(sorted(map(int,part[(part[:,1]&(1<<t))!=0,0])))
                    if ids:
                        rows.append((w,n,union(ids)))
        if not known_left:
            rows=[(b,a,s) for a,b,s in rows]
        return rows,ends

