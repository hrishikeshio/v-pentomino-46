"""Ordinary exact-cover model after projecting to a set of physical corner interfaces."""
from itertools import combinations,product
from collections import defaultdict
from geometry import reflect,port,arm,EDGES,side_word,tile
from physical import vector_edge

def shape(placement):
    return tile(*placement)

class Formula:
    def __init__(self):
        self.count = 0
        self.clauses = []

    def variable(self):
        self.count += 1
        return self.count

    def cap(self, choices, limit):
        if limit == 0:
            self.clauses.extend((-v,) for v in choices)
            return
        previous = []
        for v in choices:
            current = [self.variable() for _ in range(min(limit, len(previous)+1))]
            self.clauses.append((-v, current[0]))
            for j, before in enumerate(previous):
                self.clauses.append((-before, current[j]))
                self.clauses.append((-before, -v, current[j+1]) if j+1 < limit else (-before, -v))
            previous = current
    def write(self, path):
        with path.open("w", newline="\n") as stream:
            stream.write(f"p cnf {self.count} {len(self.clauses)}\n")
            for clause in self.clauses:
                stream.write(" ".join(map(str, clause)) + " 0\n")

boxes=[{reflect(c,j)for c in product(range(16),repeat=2)}for j in range(4)]
side=[{arm(e,x,y)for x in range(14)for y in range(16)}for e in range(4)]
ports=[[reflect(port(i),j)for i in range(68)]for j in range(4)]
board=set(product(range(46),repeat=2));middle=board-set.union(*boxes,*side)

def decision(f,variables,level,true):
    for pos in variables:
        lut={};nxt={}
        for k in {z>>1 for z in level}:
            a=level.get(2*k,-true);b=level.get(2*k+1,-true)
            if a==b:v=a
            elif (a,b)in lut:v=lut[a,b]
            else:
                v=f.variable();lut[a,b]=v
                if a!=true:f.clauses.append((-v,pos,a))
                if b!=true:f.clauses.append((-v,-pos,b))
            nxt[k]=v
        level=nxt
    return level.get(0,-true)

def relation(f,variables,allowed):
    true=f.variable();f.clauses.append((true,));f.clauses.append((decision(f,variables,{w:true for w in allowed},true),))

def atleast(f,ls,number):
    if number==1:f.clauses.append(ls)
    elif number==2:
        # For at least two, some true member must have a true predecessor.
        previous=None;witness=[]
        for v in ls:
            if previous is None:previous=v;continue
            pair=f.variable();f.clauses.extend(((-pair,previous),(-pair,v)));witness.append(pair)
            u=f.variable();f.clauses.append((-u,previous,v));previous=u
        f.clauses.append(witness)
    elif number>2:
        true=f.variable();f.clauses.append((true,));last=[true]+[-true]*number
        for v in ls:
            now=[true]
            for k in range(1,number+1):
                u=f.variable();f.clauses.extend(((-u,last[k],v),(-u,last[k],last[k-1])));now.append(u)
            last=now
        f.clauses.append((last[number],))

def model(work,p,h,total,raw,skip,compressed,exact,triples):
    b=[j for j in range(4)if j!=skip and p[j]<='4'];cut=set.union(*(boxes[j]for j in b));f=Formula();through=defaultdict(list)
    ws={};ids={};hs={};extra={}
    for j in b:
        ws[j]=[f.variable()for _ in ports[j]];relation(f,ws[j],raw[j]);
        for v,c in zip(ws[j],ports[j]):through[c].append(v)
    if triples is not None:
        assert all(j<3 for j in b);relation(f,[v for j in b for v in ws[j]],{sum(row[j]<<(68*k)for k,j in enumerate(b)) for row in triples})
    if compressed:
        for e,(l,r) in enumerate(EDGES):
            if l not in b or r not in b or int(h[e])>1:continue
            left={side_word(v,e)for v in raw[l]};right={side_word(v,e)for v in raw[r]}
            if len(left)*len(right)>2000000:continue
            rows,states=vector_edge(work,left,right,int(h[e]));mass=sum(map(len,states.values()))
            if mass>300000:continue
            cut|=side[e];end=[f.variable()for _ in range(28)];price=[f.variable()for _ in range(int(h[e]))]
            for i,v in enumerate(end):through[arm(e,i%14,16+i//14)].append(v)
            true=f.variable();f.clauses.append((true,));roots={}
            for s,pairs in states.items():
                roots[s]=decision(f,end+price,{m|((1<<c)-1)<<28:true for m,c in pairs},true)
            offset=4 if e%2 else 36
            f.clauses.append((decision(f,ws[l][offset:offset+32]+ws[r][offset:offset+32],{a|(b<<32):roots[s]for a,b,s in rows},true),))
            extra[e]=end,price
    for t in product(range(44),range(44),range(2),range(2)):
        z=shape(t)
        if z&cut:continue
        v=f.variable();ids[v]=t
        for c in z:through[c].append(v)
    for c in sorted(board-cut):
        v=f.variable();hs[c]=v;ls=through[c];ls.append(v);f.clauses.append(ls)
        f.clauses.extend((-a,-b)for a,b in combinations(ls,2))
    gs=[10 if v=='A'else int(v)for v in p]
    for q in set(range(4))-set(b):f.cap([hs[c]for c in sorted(boxes[q])],gs[q])
    ex=(middle|set.union(*side))-cut
    f.cap([hs[c]for c in sorted(ex)]+[v for _,pr in extra.values()for v in pr],total-sum(gs))
    if exact:
        remaining=ex-set.union(*(side[i]for i in exact));room=total-sum(gs)-sum(int(h[i])for i in exact)
        f.cap([hs[c]for c in sorted(remaining)]+[v for i,(_,pr)in extra.items()if i not in exact for v in pr],room)
        for i in exact:
            if i in extra:f.clauses.extend((v,)for v in extra[i][1])
            else:atleast(f,[hs[c]for c in sorted(side[i])],int(h[i]))
    for e,(j,k)in enumerate(EDGES):
        if e not in extra:f.cap([hs[c]for c in sorted(side[e])],int(h[e]))
        fn=(lambda x,y:y,lambda x,y:45-x,lambda x,y:45-y,lambda x,y:x)[e]
        for depth,m in ((20,5),(27,6)):
            needed=m-gs[j]-gs[k]
            if needed>0:atleast(f,[hs[x,y]for x,y in sorted(ex)if fn(x,y)<depth]+[v for i,(_,pr)in extra.items()if any(fn(x,y)<depth for x,y in side[i])for v in pr],needed)
    return f,ws,ids,extra
