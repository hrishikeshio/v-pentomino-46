"""Check the coordinates of a V-pentomino packing on the 46-by-46 board."""
import argparse
from pathlib import Path


def read(path, count):
    tiles=[]
    occupied=set()
    for i,line in enumerate(path.read_text(encoding="ascii").splitlines(),1):
        x,y,a,b=map(int,line.split())
        if not(0<=x<=43 and 0<=y<=43 and a in (0,1) and b in (0,1)):
            raise ValueError(f"Invalid bounding box or orientation at line {i}")
        shape={(x+u,y+v) for u in range(3) for v in range(3) if u==2*a or v==2*b}
        if len(shape)!=5 or shape&occupied:raise ValueError(f"Invalid or overlapping tile at line {i}")
        tiles.append(shape);occupied.update(shape)
    if len(tiles)!=count or len(occupied)!=5*count:
        raise ValueError(f"Expected {count} complete disjoint tiles")
    return tiles,occupied


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file",nargs="?",type=Path,default=Path(__file__).resolve().parents[1]/"packing-46-419.txt")
    parser.add_argument("--count",type=int,default=419)
    parser.add_argument("--half-turn",action="store_true",help="check that a half-turn permutes the tiles")
    args=parser.parse_args()
    tiles,cells=read(args.file,args.count)
    if args.half_turn:
        images={frozenset((45-x,45-y)for x,y in t)for t in tiles}
        if images!=set(map(frozenset,tiles)):
            raise ValueError("A rotated tile is missing")
        print("A half-turn permutes the tiles.")
    print(f"Verified {len(tiles)} tiles, {len(cells)} distinct covered cells and {46**2-len(cells)} vacancies.")
