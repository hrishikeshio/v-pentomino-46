"""Binary pipe for the 196-cell center and the four strip tables."""
import struct,subprocess
import numpy as np
from geometry import EDGES,center_word,reflect,port,side_word

def write(out,banks,edges,left,blocked=()):
    def put(fmt,*v):out.write(struct.pack('>'+fmt,*v))
    put('ii',-4646,left)
    for j,b in enumerate(banks):
        put('I',len(b));masks=[center_word([reflect(port(i),j)for i in range(4)if n>>i&1]+(list(blocked)if j==1 else[]))for n in range(16)]
        for v in b:put('IIQQQQ',side_word(v,0),side_word(v,1),*masks[v&15])
    for e,(rows,states)in enumerate(edges):
        l,r=EDGES[e];u={side_word(v,e)for v in banks[l]};v={side_word(t,e)for t in banks[r]};rows=[(a,b,s)for a,b,s in rows if a in u and b in v];active=sorted({s for a,b,s in rows});put('I',len(active))
        for s in active:
            z=states[s];put('II',s,len(z));out.write(np.fromiter((m|(c<<28)for m,c in z),dtype='>u4',count=len(z)).tobytes())
        put('I',len(rows));out.write(np.asarray(rows,dtype='>u4').tobytes())

def search(work,banks,edges,left,engine,secs,params=(),blocked=()):
    cmd=['java','-Xmx4g','-XX:ActiveProcessorCount=2','-cp',str(work),engine,'-',str(secs),*map(str,params)]
    with subprocess.Popen(cmd,cwd=work,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)as child:
        try:write(child.stdin,banks,edges,left,blocked);child.stdin.close()
        except BrokenPipeError:pass
        child.stdin=None;stdout,stderr=child.communicate()
    if child.returncode!=0:raise RuntimeError(f'{engine} returned {child.returncode}: {stderr.decode()[:1400]}')
    return stdout.decode().splitlines()
