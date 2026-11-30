"""Compare the complete corner index with the physical C# records in both directions."""
from pathlib import Path
import argparse
import numpy as np
from geometry import index, full_records, port, unpack


def verify(work, raw_dir=None):
    # Include mathematically possible 4-bit values that the physical catalogue
    # may never attain. East and south vary independently.
    for x in range(16):
        for y in range(16):
            prefix=np.array([0x1234567_00000000 | 0x7654321],dtype="uint64")
            tail=np.array([256*x+16*y+11],dtype="uint16")
            a,b,c=unpack(prefix,tail)
            assert tuple(map(int,(a[0],b[0],c[0]))) == (x*16**7+0x7654321,y*16**7+0x1234567,11)
    sample_count = 0
    for grade in (2, 3, 4):
        source = (raw_dir or work) / f"v33-16-16-{max(3, grade)}.bin"
        data = np.memmap(source, dtype="<u8", mode="r").reshape(-1, 2)
        boundaries, metadata = data.T
        holes = metadata % (1 << 60)
        keep = (holes >= 512**(grade-1)) & (holes < 512**grade)
        original = boundaries[keep]
        tip = (metadata[keep] >> 60).astype("uint8")
        del holes, keep
        # Sort by the public index order, keeping each original 64-bit word as
        # the expected edge pair. Neither original edge is reconstructed here.
        east = original.astype("uint32")
        south = (original >> 32).astype("uint32")
        size = 16**7
        key = east.astype("uint64") % size + ((south.astype("uint64") % size) << 32)
        extra = (east // size).astype("uint16")*256 + (south // size).astype("uint16")*16 + tip
        order = np.lexsort((extra, key))
        ap, at = index(work, grade)
        assert len(ap) == len(at) == len(order)
        # Every raw physical record is used exactly once. Equality in this
        # order checks both inclusion directions, including multiplicities.
        for start in range(0,len(order),250000):
            block = slice(start,start+250000)
            ids = order[block]
            e, s, t = unpack(ap[block], at[block])
            assert np.array_equal(e, east[ids])
            assert np.array_equal(s, south[ids])
            assert np.array_equal(t, tip[ids])

        # Invoke the actual bank-building entry point on one raw record for
        # every observed pair of high nibbles. Construct and reverse the 68
        # physical cells independently using the C# geometry.
        nibble_pair = (east // size)*16 + south // size
        for pair, i in zip(*np.unique(nibble_pair, return_index=True)):
            x, y, c = int(east[i]), int(south[i]), int(tip[i])
            cells = {(16+j,a) for a in range(16) for j in range(2) if x >> (2*a+j) & 1}
            cells |= {(a,16+j) for a in range(16) for j in range(2) if y >> (2*a+j) & 1}
            cells |= {(16+a,16+b) for a in range(2) for b in range(2) if c >> (2*a+b) & 1}
            word = sum(1 << b for b in range(68) if port(b) in cells)
            assert word in full_records(work,grade,np.array([key[i]],dtype="uint64"))
            back = {port(b) for b in range(68) if word >> b & 1}
            assert back == cells
            assert (sum(1 << (2*a+j) for a in range(16) for j in range(2) if (16+j,a) in back),
                    sum(1 << (2*a+j) for a in range(16) for j in range(2) if (a,16+j) in back),
                    sum(1 << (2*a+b) for a in range(2) for b in range(2) if (16+a,16+b) in back)) == (x,y,c)
            sample_count += 1
        values = set(map(int,np.unique(nibble_pair)))
        print(f"Grade {grade}: {len(order):,} complete raw records, {len(values)} physical high-nibble pairs; "
              f"east {sorted({v//16 for v in values})}, south {sorted({v%16 for v in values})}",flush=True)
    print(f"Raw/index comparison passed in both directions. {sample_count} physical spot checks.",flush=True)


if __name__ == "__main__":
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument("work",type=Path)
    args.add_argument("--raw-dir",type=Path)
    opt=args.parse_args()
    verify(opt.work,opt.raw_dir)
