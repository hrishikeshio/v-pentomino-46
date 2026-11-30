"""Condition physical corner footprints on all possible neighboring small corners."""
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np

from base_cases import cycle_support
from geometry import EDGES, expanded, side_word
from physical import prefix_allowed, reduce

CORE = Path(__file__).resolve().parents[1] / 'core'


def faces(profile,caps,banks,slot):
    sides = [None,None]
    for e,(left,right) in enumerate(EDGES):
        if slot not in (left,right):
            continue
        other = right if slot == left else left
        assert profile[other] <= '4'
        sides[e%2] = int(caps[e]), {side_word(record,e) for record in banks[other]}
    return sides


def generate(data,profile,caps,banks,slots):
    grades = {int(profile[j]) for j in slots}
    assert len(grades) == 1
    grade = grades.pop()
    assert grade in (5, 6)
    filters = [set(),set()]; most = [0,0]; requests = {}
    for j in slots:
        request = faces(profile,caps,banks,j)
        reverse = int(request[0][0] > request[1][0]); requests[j] = request,reverse
        for i,(limit,words) in enumerate(request):
            filters[i^reverse].update(w & 0xfffffff for w in words)
            most[i^reverse] = max(most[i^reverse],limit)
    assert max(most) <= 1
    with TemporaryDirectory(dir=data,prefix='conditional-corner-') as folder:
        folder = Path(folder); binary = folder/'corners.bin'; arguments = [binary]
        for i,values in enumerate(filters):
            words = folder/f'face-{i}.bin'; words.write_bytes(np.asarray(sorted(values),dtype='<u4').tobytes())
            arguments.extend((data/f'v-armdfa-14-{most[i]}.bin',words))
        def quote(path):return "'" + str(path).replace("'","''") + "'"
        command = ('Add-Type -Path '+quote(CORE/'GroupedFive.cs')+'\n'
                   +f'[GroupedFive]::Run(16,16,{grade},'+','.join(map(quote,arguments))+',0,1)')
        result = subprocess.run(['pwsh','-NoProfile','-Command',command],text=True,capture_output=True,check=True)
        count = int(result.stdout.split('patterns=')[-1]); assert binary.stat().st_size == 16*count
        records = np.fromfile(binary,dtype='<u8').reshape(-1,2)
    banks = [list(row) for row in banks]
    for j,(request,reverse) in requests.items():
        east = records[:,0].astype('uint32'); south = (records[:,0]>>32).astype('uint32'); nibble = records[:,1]>>60
        if reverse:
            east,south = south,east; nibble = (nibble&9) | ((nibble&2)<<1) | ((nibble&4)>>1)
        keep = np.ones(count,dtype=bool)
        for side,(limit,neighbors) in zip((east,south),request):
            keep &= np.isin(side&0xfffffff,prefix_allowed(data,side,neighbors,limit))
        physical = [(int(east[i])<<36) | (int(south[i])<<4) | int(nibble[i]) for i in np.flatnonzero(keep)]
        permitted = {v&15 for v in banks[j]}; banks[j] = [v for v in expanded(physical,j) if (v&15) in permitted]
    unknown = {i for i,c in enumerate(profile) if c>'4' and i not in slots}
    edges = reduce(data,banks,list(map(int,caps)),unknown)
    if edges is None:return count,None,unknown
    banks = cycle_support(banks,edges)
    return count,((banks,edges) if all(banks) else None),unknown
