// Hrishikesh Huilgolkar. Finite verification for the Cibulis square-packing problem.
using System;
using System.IO;
using System.Collections.Generic;
using System.Linq;

public class VCheckRup
{
    static void Need(bool v)
    {
        if (!v)
            throw new InvalidDataException("Rejected clause or propagation");
    }

    static int Next(string s, ref int i)
    {
        while (i < s.Length && s[i] <= ' ')
            i++;
        Need(i < s.Length);
        bool neg = s[i] == '-';
        if (neg)
            i++;
        int n = 0, st = i;
        while (i < s.Length && s[i] >= '0' && s[i] <= '9')
        {
            n = checked(10 * n + s[i] - '0');
            i++;
        }

        Need(i > st);
        return neg ? -n : n;
    }

    public static void Run(string cnf, string lrat)
    {
        int n, nc, epoch = 0;
        List<int[]> db = new List<int[]>
        {
            null
        };
        using (var f = new StreamReader(cnf))
        {
            var hd = f.ReadLine().Split();
            Need(hd[0] == "p" && hd[1] == "cnf");
            n = int.Parse(hd[2]);
            nc = int.Parse(hd[3]);
            string ln;
            while ((ln = f.ReadLine()) != null)
            {
                int i = 0, a;
                var row = new List<int>();
                while ((a = Next(ln, ref i)) != 0)
                {
                    Need(Math.Abs(a) <= n);
                    if (!row.Contains(a))
                        row.Add(a);
                }

                db.Add(row.ToArray());
            }

            Need(db.Count == nc + 1);
        }

        int[] value = new int[n + 1];
        int added = 0;
        bool empty = false;
        using (var f = new StreamReader(lrat))
        {
            string ln;
            while ((ln = f.ReadLine()) != null)
            {
                int i = 0, id = Next(ln, ref i), a;
                while (i < ln.Length && ln[i] <= ' ')
                    i++;
                if (ln[i] == 'd')
                {
                    i++;
                    while ((a = Next(ln, ref i)) != 0)
                    {
                        Need(a > 0 && a < db.Count && db[a] != null);
                        db[a] = null;
                    }

                    continue;
                }

                Need(id >= db.Count);
                epoch = checked(epoch + 1);
                added++;
                var row = new List<int>();
                while ((a = Next(ln, ref i)) != 0)
                {
                    int v = Math.Abs(a), sg = a > 0 ? epoch : -epoch;
                    Need(v <= n && value[v] != sg);
                    value[v] = -sg;
                    if (!row.Contains(a))
                        row.Add(a);
                }

                bool conflict = false;
                int z = 0;
                while ((a = Next(ln, ref i)) != 0)
                {
                    Need(a > 0 && a < db.Count && db[a] != null && !conflict);
                    int ct = 0, lone = 0;
                    foreach (int l in db[a])
                    {
                        int v = Math.Abs(l), sg = l > 0 ? epoch : -epoch;
                        Need(value[v] != sg);
                        if (value[v] != -sg)
                        {
                            lone = l;
                            ct++;
                        }
                    }

                    Need(ct <= 1);
                    if (ct == 0)
                        conflict = true;
                    else
                        value[Math.Abs(lone)] = lone > 0 ? epoch : -epoch;
                    z++;
                }

                Need(z > 0 && conflict);
                while (db.Count < id)
                    db.Add(null);
                db.Add(row.ToArray());
                if (row.Count == 0)
                    empty = true;
            }
        }

        Need(empty);
        Console.WriteLine(Path.GetFileName(cnf) + " replayed " + added + " positive-hint derivations");
    }

    public static void Batch(string folder)
    {
        var files = Directory.GetFiles(folder, "v33bdd-????.unsat").Where(p => Path.GetFileNameWithoutExtension(p).Length == 11).OrderBy(p => new FileInfo(Path.ChangeExtension(p, "lrat")).Length);
        foreach (var ok in files)
        {
            string root = Path.Combine(folder, Path.GetFileNameWithoutExtension(ok));
            if (File.Exists(root + ".checked"))
                continue;
            Run(root + ".cnf", root + ".lrat");
            File.WriteAllText(root + ".checked", "Empty clause checked by reverse unit propagation.");
        }
    }
}
