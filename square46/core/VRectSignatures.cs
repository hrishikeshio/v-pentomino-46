// Hrishikesh Huilgolkar. Finite verification for the Cibulis square-packing problem.
using System;
using System.Collections.Generic;
using System.IO;

public class VRectSignatures
{
    int width, height, stride, holeBudget;
    int[][] tileCells, tilesThroughCell, coreCellsOfTile;
    int[] occupied, blockedCellCount, availableTiles;
    long visitedNodes;
    int[] holes;
    Dictionary<ulong, ulong>[] protrusions = new Dictionary<ulong, ulong>[16];
    VRectSignatures(int width, int height, int holeBudget)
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
    void SearchCorner(int h)
    {
        visitedNodes++;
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
            int[] hh = new int[h];
            Array.Copy(holes, hh, h);
            Array.Sort(hh);
            ulong key = 0;
            foreach (int v in hh)
                key = (key << 9) + (ulong)v;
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
            if (!protrusions[center].ContainsKey(s))
                protrusions[center][s] = key;
            return;
        }

        foreach (int z in tilesThroughCell[chosenCell])
            if (blockedCellCount[z] == 0)
            {
                foreach (int c in tileCells[z])
                    UpdateCell(c, 1);
                SearchCorner(h);
                foreach (int c in tileCells[z])
                    UpdateCell(c, -1);
            }

        if (h < holeBudget)
        {
            holes[h] = (chosenCell / stride) * height + (chosenCell % stride) + 1;
            UpdateCell(chosenCell, 1);
            SearchCorner(h + 1);
            UpdateCell(chosenCell, -1);
        }
    }

    public static void Run(int width, int height, int holeBudget, string output)
    {
        var v = new VRectSignatures(width, height, holeBudget);
        v.SearchCorner(0);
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

        Console.WriteLine("rect={0}x{1} holeBudget={2} visitedNodes={3} patterns={4}", width, height, holeBudget, v.visitedNodes, total);
    }
}
