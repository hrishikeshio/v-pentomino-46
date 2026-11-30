"""Hrishikesh Huilgolkar. Replay the 46-square half-turn packing bound."""
import argparse
from collections import Counter
from pathlib import Path
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE/"core"))
from prepare import allowances,java,profiles
from base_cases import classify,cycle_support
from geometry import EDGES,expanded,side_word,write_center
from physical import reduce
from strips import generate_grammar
from witness import read


def conditional(work,folder,p,h,banks):
    large=[j for j,g in enumerate(p)if int(g)>4]
    assert large==[1,3] and p[1]==p[3] and p[0]==p[2]
    arguments=[]
    for dimension in (0,1):
        words=set();caps=[]
        for j in large:
            for e,(a,b)in enumerate(EDGES):
                if e%2==dimension and j in(a,b):
                    neighbour=b if j==a else a
                    words.update(side_word(v,e)for v in banks[neighbour])
                    caps.append(int(h[e]))
        cap=max(caps)
        assert cap<=1
        path=folder/f"side-{dimension}.bin"
        path.write_bytes(b"".join(struct.pack("<I",v)for v in sorted(words)))
        arguments.extend([work/f"v-armdfa-14-{cap}.bin",path])
    def quote(path):return "'"+str(path).replace("'","''")+"'"
    corners=folder/"physical-corners.bin"
    command=("Add-Type -Path "+quote(HERE/"core"/"GroupedFive.cs")+"\n"
             +f"[GroupedFive]::Run(16,16,{p[1]},{','.join(map(quote,[corners,*arguments]))},0,1)")
    result=subprocess.run(["pwsh","-NoProfile","-Command",command],check=True,capture_output=True,text=True)
    count=int(result.stdout.split("patterns=")[-1])
    assert corners.stat().st_size==16*count
    raw=np.fromfile(corners,dtype="<u8").reshape(-1,2)
    ports=[((int(v)&0xffffffff)<<36)|((int(v)>>32)<<4)|(int(c)>>60) for v,c in raw]
    for j in large:
        tips={v&15 for v in banks[j]}
        banks[j]=[v for v in expanded(ports,j)if v&15 in tips]
    edges=reduce(work,banks,list(map(int,h)))
    if edges is None:return count,None
    banks=cycle_support(banks,edges)
    return count,((banks,edges)if all(banks)else None)


def solve(work,p,h,seconds):
    stage="vwf46all-trim"if max(p)<="4"else"vwf46wild-wild"
    if not(work/f"{stage}-{p}-0-14.bin").exists():
        raise ValueError(f"Missing prepared corner profile {p}")
    state=classify(work,p,h,strong=True)
    if isinstance(state,str):return state,0,0
    banks,edges=state
    remaining=16-sum(map(int,p))
    with TemporaryDirectory(dir=work,prefix="half-")as temp:
        d=Path(temp);formula=d/"case.bin";rows=d/"rows.bin"
        def search(*extra):
            r=java(work,"HalfTurn46",formula,seconds,*extra,
                   options=["-Xmx4g","-XX:ActiveProcessorCount=2"],capture=True)
            return r.stdout.strip()
        write_center(formula,banks,edges,remaining)
        assert search(rows)=="EXHAUSTED",(p,h,"unfinished projection")
        accepted=np.fromfile(rows,dtype=">u4").reshape(-1,4)
        if not len(accepted):return "symmetric center",0,0
        banks=[[bank[int(i)]for i in np.unique(accepted[:,j])]for j,bank in enumerate(banks)]
        count,state=conditional(work,d,p,h,banks)
        if state is None:return "physical arms or cycle",len(accepted),count
        banks,edges=state
        write_center(formula,banks,edges,remaining)
        assert search()=="EXHAUSTED",(p,h,"physical search produced a candidate or timed out")
        return "physical symmetric center",len(accepted),count


def main(work,seconds):
    if not __debug__:raise ValueError("Run Python with assertions enabled")
    tiles,cells=read(HERE/"half-turn-418.txt",418)
    assert {frozenset((45-x,45-y)for x,y in t)for t in tiles}==set(map(frozenset,tiles))
    assert len(cells)==2090
    generate_grammar(work)
    controls=classify(work,"4444","0000",strong=True)
    assert isinstance(controls,tuple)
    with TemporaryDirectory(dir=work)as temp:
        f=Path(temp)/"control.bin";write_center(f,*controls,10)
        assert java(work,"HalfTurn46",f,seconds,capture=True).stdout.startswith("[")
    cases=[(p,h)for p in profiles()if p[:2]==p[2:]for h in allowances(p)if h[:2]==h[2:]]
    assert len(cases)==14
    counts=Counter()
    conditional_counts={("2525","0101"):(7,1686),("3535","0000"):(6,36)}
    for p,h in cases:
        step,rows,records=solve(work,p,h,seconds)
        assert (rows,records)==conditional_counts.get((p,h),(0,0)),(p,h,rows,records)
        counts[step]+=1
        print(p,h,step,"projected rows",rows,"conditional records",records,flush=True)
    print("All 14 cases excluded. The half-turn packing maximum is 418.",dict(counts))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work",type=Path)
    parser.add_argument("--seconds",type=int,default=1800,help="per center search")
    args=parser.parse_args()
    main(args.work.resolve(),args.seconds)
