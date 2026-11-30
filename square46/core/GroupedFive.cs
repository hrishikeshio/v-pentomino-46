// Hrishikesh Huilgolkar. Finite verification for the Cibulis square-packing problem.
using System;
using System.Collections.Generic;
using System.IO;

public class GroupedFive
{
    int width, height, stride, holeBudget;
    int[][] tileCells, tilesThroughCell, coreCellsOfTile;
    int[] occupied, blockedCellCount, availableTiles;
    long visitedNodes;
    int[] holes;
    Dictionary<ulong, ulong>[] protrusions = new Dictionary<ulong, ulong>[16];
    sealed class ArmFilter {
        readonly int[] table;
        readonly int dead;
        readonly List<int[]> trie=new List<int[]>();
        readonly Dictionary<uint,bool>[] saved=new Dictionary<uint,bool>[15];
        public ArmFilter(string dfa,string words) {
            byte[] raw=File.ReadAllBytes(dfa);int p=0;
            Func<int> next=()=>{int v=(raw[p]<<24)|(raw[p+1]<<16)|(raw[p+2]<<8)|raw[p+3];p+=4;return v;};
            int n=next();dead=next();table=new int[16*n];
            for(int i=0;i<n;i++){next();for(int k=0;k<16;k++)table[i*16+k]=next();}
            trie.Add(new int[4]);
            using(var reader=new BinaryReader(File.OpenRead(words))){
                while(reader.BaseStream.Position<reader.BaseStream.Length){
                    uint x=reader.ReadUInt32();int node=0;
                    for(int j=0;j<14;j++,x>>=2){
                        int k=(int)(x&3u);int child=trie[node][k];
                        if(child==0){child=trie.Count;trie[node][k]=child;trie.Add(new int[4]);}
                        node=child;
                    }
                }
            }
            for(int k=0;k<15;k++)saved[k]=new Dictionary<uint,bool>();
        }
        bool Test(uint x,int n,int state,int node) {
            if(n==0)return true;
            for(int i=0;i<4;i++){int child=trie[node][i];if(child==0)continue;
                int z=table[16*state+i+4*(int)(x&3u)];
                if(z!=dead&&Test(x>>2,n-1,z,child))return true;
            }return false;
        }
        public bool Allowed(uint x,int n) {
            if(n<3)return true;
            bool ok;if(!saved[n].TryGetValue(x,out ok)){ok=Test(x,n,0,0);saved[n][x]=ok;}return ok;
        }
    }
    ArmFilter eastFilter,southFilter;
    int part,parts;
    long leaves,cut;
    bool PossibleSide(bool east) {
        ArmFilter filter=east?eastFilter:southFilter; if(filter==null)return true;
        uint word=0;
        for(int i=0;i<14;i++){
            for(int d=0;d<2;d++){
                int c=east?(16+d)*stride+i:i*stride+16+d;
                if(occupied[c]!=0)word|=1u<<(2*i+d);
                else {
                    foreach(int p in tilesThroughCell[c])if(blockedCellCount[p]==0)
                        return filter.Allowed(word&((1u<<(2*i))-1),i);
                }
            }
        }
        return filter.Allowed(word,14);
    }
    GroupedFive(int width, int height, int holeBudget)
    {
        this.width = width;
        this.height = height;
        this.stride = height + 2;
        this.holeBudget = holeBudget;
        for (int i = 0; i < 16; i++)
            protrusions[i] = new Dictionary<ulong, ulong>();
        List<int[]> tiles = new List<int[]>();
        List<int>[] cov = new List<int>[(width + 2) * stride];
        for (int i = 0; i < cov.Length; i++)
            cov[i] = new List<int>();
        for (int x = 0; x < width; x++)
            for (int y = 0; y < height; y++)
                for (int a = 0; a < 2; a++)
                    for (int b = 0; b < 2; b++)
                    {
                        HashSet<int> pts = new HashSet<int>();
                        for (int s = 0; s < 3; s++)
                        {
                            pts.Add((x + 2 * a) * stride + y + s);
                            pts.Add((x + s) * stride + y + 2 * b);
                        }

                        int[] p = new int[5];
                        pts.CopyTo(p);
                        foreach (int c in p)
                            cov[c].Add(tiles.Count);
                        tiles.Add(p);
                    }

        tileCells = tiles.ToArray();
        tilesThroughCell = new int[(width + 2) * stride][];
        availableTiles = new int[(width + 2) * stride];
        occupied = new int[(width + 2) * stride];
        blockedCellCount = new int[tileCells.Length];
        holes = new int[holeBudget];
        for (int i = 0; i < tilesThroughCell.Length; i++)
        {
            tilesThroughCell[i] = cov[i].ToArray();
            availableTiles[i] = tilesThroughCell[i].Length;
        }

        coreCellsOfTile = new int[tileCells.Length][];
        for (int j = 0; j < tileCells.Length; j++)
        {
            List<int> a = new List<int>();
            foreach (int i in tileCells[j])
                if (i / stride < width && i % stride < height)
                    a.Add(i);
            coreCellsOfTile[j] = a.ToArray();
        }
    }

    // Incremental counters are reversible when a trial tile or hole is removed.
    void UpdateCell(int i, int d)
    {
        occupied[i] += d;
        foreach (int z in tilesThroughCell[i])
        {
            int t = blockedCellCount[z];
            blockedCellCount[z] += d;
            if (t == 0 || blockedCellCount[z] == 0)
                foreach (int j in coreCellsOfTile[z])
                    availableTiles[j] -= d;
        }
    }

    // Branch on the covering tile or vacancy of the most constrained unassigned core cell.
    void SearchCorner(int h,int depth,int branch)
    {
        if(depth==4 && branch%parts!=part)return;
        visitedNodes++;
        if(depth>=15 && depth%4==0 && (!PossibleSide(true)||!PossibleSide(false))){cut++;return;}

        int chosenCell = -1, fewestOptions = 100;
        for (int x = 0; x < width && fewestOptions > 0; x++)
            for (int y = 0; y < height; y++)
            {
                int c = x * stride + y;
                if (occupied[c] == 0 && availableTiles[c] < fewestOptions)
                {
                    chosenCell = c;
                    fewestOptions = availableTiles[c];
                    if (fewestOptions == 0)
                        break;
                }
            }

        if (chosenCell == -1)
        {
            if(h!=holeBudget)return;
            leaves++;
            ulong s = 0;
            int center = 0;
            for (int t = 0; t < 2; t++)
            {
                for (int i = 0; i < height; i++)
                    if (occupied[(width + t) * stride + i] != 0)
                        s |= 1UL << (2 * i + t);
                for (int i = 0; i < width; i++)
                    if (occupied[i * stride + height + t] != 0)
                        s |= 1UL << (32 + 2 * i + t);
            }

            for (int i = 0; i < 2; i++)
                for (int j = 0; j < 2; j++)
                    if (occupied[(width + i) * stride + height + j] != 0)
                        center |= 1 << (2 * i + j);
            if(eastFilter!=null&&!eastFilter.Allowed((uint)s&0xfffffff,14)||southFilter!=null&&!southFilter.Allowed((uint)(s>>32)&0xfffffff,14))return;
            int[] hh = new int[h];
            Array.Copy(holes, hh, h);
            Array.Sort(hh);
            ulong key = 0;
            foreach (int v in hh)
                key = (key << 9) + (ulong)v;
            if (!protrusions[center].ContainsKey(s))
                protrusions[center][s] = key;
            return;
        }

        int code=0;
        foreach (int z in tilesThroughCell[chosenCell])
            if (blockedCellCount[z] == 0)
            {
                foreach (int c in tileCells[z])
                    UpdateCell(c, 1);
                SearchCorner(h,depth+1,depth<4?branch*19+code++:0);
                foreach (int c in tileCells[z])
                    UpdateCell(c, -1);
            }

        if (h < holeBudget)
        {
            holes[h] = (chosenCell / stride) * height + (chosenCell % stride) + 1;
            UpdateCell(chosenCell, 1);
            SearchCorner(h+1,depth+1,depth<4?branch*19+code:0);
            UpdateCell(chosenCell, -1);
        }
    }

    public static void Run(int width, int height, int holeBudget, string output,string dfaE,string wordsE,string dfaS,string wordsS,int part,int parts)
    {
        var v = new GroupedFive(width, height, holeBudget);
        v.part=part;v.parts=parts;v.eastFilter=dfaE=="*"?null:new ArmFilter(dfaE,wordsE); v.southFilter=dfaS=="*"?null:new ArmFilter(dfaS,wordsS);v.SearchCorner(0,0,0);
        int total = 0;
        using (var f = new BinaryWriter(File.Create(output)))
            for (int c = 0; c < 16; c++)
            {
                total += v.protrusions[c].Count;
                foreach (var kv in v.protrusions[c])
                {
                    if (width == 15 && height == 15)
                    {
                        ulong flat = (kv.Key & 0x3fffffffUL) | ((kv.Key >> 32) << 30) | ((ulong)c << 60);
                        ulong h0 = kv.Value, h8 = 0;
                        int bit = 0;
                        while (h0 != 0)
                        {
                            h8 |= (h0 & 511UL) << bit;
                            h0 >>= 9;
                            bit += 8;
                        }

                        f.Write(flat);
                        f.Write(h8);
                    }
                    else
                    {
                        f.Write(kv.Key);
                        f.Write(kv.Value | ((ulong)c << 60));
                    }
                }
            }

        Console.WriteLine("leaf {0} pruned {1}",v.leaves,v.cut);
        Console.WriteLine("rect={0}x{1} holeBudget={2} visitedNodes={3} patterns={4}", width, height, holeBudget, v.visitedNodes, total);
    }
}
