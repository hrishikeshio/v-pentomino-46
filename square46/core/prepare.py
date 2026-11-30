"""Hrishikesh Huilgolkar. Regenerate and filter the 46-square corner catalogues."""
import argparse
import hashlib
from itertools import product
from pathlib import Path
import os
import shutil
import subprocess
import sys

import numpy as np

SOURCE = Path(__file__).resolve().parent

MASK = (1 << 28) - 1
CATALOGUE = {
    3: "ec07f7172d1ff5ee5db6abc6a4041947a9de91ec3c1afc1cfc8a6eac819bfe22",
    4: "39fdfd928987641290c16983de6d288754932b10c1a9a07b0f70f4cb2ddbb487",
}


def canonical(p):
    return min(s[i:] + s[:i] for s in (p, p[::-1]) for i in range(4))


def profiles():
    representatives = {}
    for p in product(range(2, 11), repeat=4):
        if sum(p) > 16:
            continue
        if max(p) <= 4:
            selected = p == canonical(p)
        elif sum(v >= 5 for v in p) == 1:
            selected = p[3] >= 5 and p[0] <= p[2]
        elif p[0] < 5 and p[1] < 5:
            selected = p <= (p[1], p[0], p[3], p[2])
        else:
            selected = p[0] < 5 and p[2] < 5 and p[0] <= p[2] and p[1] <= p[3]
        if selected:
            old = representatives.setdefault(canonical(p), p)
            assert old == p
    all_profiles = {canonical(p) for p in product(range(2, 11), repeat=4) if sum(p) <= 16}
    assert len(representatives) == 92 and set(representatives) == all_profiles
    return sorted("".join("A" if n==10 else str(n) for n in p) for p in representatives.values())


def allowances(profile):
    remaining = 16 - sum(10 if v=="A" else int(v) for v in profile)
    reps = set()
    for caps in product(range(remaining + 1), repeat=4):
        if sum(caps) != remaining:
            continue
        images = []
        for step, start in product((-1, 1), range(4)):
            dest = [(start + step*i) % 4 for i in range(4)]
            if any(profile[i] != profile[j] for i, j in enumerate(dest)):
                continue
            row = [0] * 4
            for i, value in enumerate(caps):
                row[dest[i if step == 1 else (i+1) % 4]] = value
            images.append(tuple(row))
        reps.add("".join(map(str, min(images))))
    return sorted(reps)


def run(work, command, capture=False):
    return subprocess.run(list(map(str, command)), cwd=work, text=True, capture_output=capture, check=True)


def java(work, cls, *args, options=(), capture=False):
    return run(work, ["java", "-Xmx4g", *options, "-cp", work, cls, *args], capture)


def make_index(work, grade):
    path = work / f"v33-16-16-{max(3, grade)}.bin"
    raw = np.memmap(path, mode="r", dtype="<u8").reshape(-1, 2)
    a, b = raw.T
    holes = b & ((1 << 60) - 1)
    keep = (holes >= 1 << (9*(grade-1))) & (holes < 1 << (9*grade))
    a, b = a[keep], b[keep]
    prefixes = a & (MASK * ((1 << 32) + 1))
    tails = (((a >> 28 & 15) << 8) | ((a >> 60) << 4) | (b >> 60)).astype("uint16")
    assert len(tails) == {2: 37078, 3: 1475166, 4: 33664204}[grade]
    order = np.lexsort((tails, prefixes))
    np.save(work / f"prefix-{grade}.npy", prefixes[order])
    np.save(work / f"tail-{grade}.npy", tails[order])


def filter_profiles(work, small, q, cases):
    prefix = "vwf46all" if small else "vwf46wild"
    options = ["-Dvn=46", "-Dvh=16", f"-Dvg={q}", "-Dvx="+prefix]
    for depth, previous in ((9, 0), (12, 9), (14, 12)):
        for i in range(0,len(cases),6):
            batch=cases[i:i+6]
            if small:
                java(work,"VArmPrune",depth,16,previous,*batch,options=["-Xmx12g",*options])
            else:
                java(work,"VWild46",depth,previous,*batch,options=["-Xmx12g",*options])
    for p in cases:
        stage = "trim" if small else "wild"
        if (work / f"{prefix}-{stage}-{p}-0-14.bin").exists():
            java(work,"VWF46Budget" if small else "VWF46WildBudget",p,*allowances(p),options=["-Xmx8g",*options])


def prepare(work, half=False, shared=None, compare=None):
    if not __debug__:
        raise ValueError("Run Python with assertions enabled")
    work.mkdir(parents=True, exist_ok=True)
    if compare==work:raise ValueError("Use separate directories for the replay and the reference")
    for pattern in ("v35-pair-*.bin","v-armdfa-*.bin","physical-states-*.bin","prefix-*.npy","tail-*.npy"):
        if any(p.stat().st_nlink>1 for p in work.glob(pattern)):
            raise ValueError("This work directory already contains shared computed tables. Start a new replay directory.")
    def deduplicate(path):
        if compare is None:return
        previous=compare/path.name
        if not previous.is_file()or previous.samefile(path):return
        def digest(p):
            with p.open("rb")as stream:return hashlib.file_digest(stream,"sha256").hexdigest()
        if digest(path)!=digest(previous):raise ValueError(f"Reference disagrees with regenerated {path}")
        duplicate=path.with_name(path.name+".matched")
        try:
            os.link(previous,duplicate)
        except OSError:
            return
        duplicate.replace(path)
    cs = SOURCE / "VRectSignatures.cs"
    def corners(width, budget, filename):
        path = work / filename
        if not path.exists():
            escaped = str(cs).replace("'", "''")
            run(work, ["pwsh", "-NoProfile", "-Command",
                       f"Add-Type -Path '{escaped}'\n[VRectSignatures]::Run({width},{width},{budget},'{filename}')"])
        return path
    assert corners(9, 1, "min9.bin").stat().st_size == 0
    for g, digest in CATALOGUE.items():
        filename=f"v33-16-16-{g}.bin"
        if shared is not None and not (work/filename).exists():
            candidate=shared/filename
            with candidate.open("rb") as stream:
                if hashlib.file_digest(stream,"sha256").hexdigest()!=digest:
                    raise ValueError(f"Incorrect shared corner catalogue {candidate}")
            try:
                os.link(candidate,work/filename)
            except OSError:
                shutil.copyfile(candidate,work/filename)
        path = corners(16, g, filename)
        with path.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
                raise ValueError(f"Incorrect corner data in {path}")
    sources = sorted(SOURCE.glob("*.java"))
    run(work, ["javac", "-d", work, *sources])
    java(work, "ProjectPorts")
    for path in work.glob("v35-pair-*.bin"):deduplicate(path)
    for q in (0, 1):
        options=["-Xmx32g","-XX:ActiveProcessorCount=4"] if q else []
        java(work, "WholeTransfer", q,options=options)
        deduplicate(work/f"v-armdfa-14-{q}.bin")
        java(work, "StateDump46", q,options=options)
        deduplicate(work/f"physical-states-{q}.bin")
    for g in (2, 3, 4):
        make_index(work, g)
        for name in ("prefix","tail"):deduplicate(work/f"{name}-{g}.npy")
    selected=[p for p in profiles()if not half or p[:2]==p[2:]]
    for q in (0,1):
        for small in (True,False):
            cases=[p for p in selected if (max(p)<="4")==small and
                  (sum(10 if c=="A" else int(c)for c in p)==16)==(q==0)]
            filter_profiles(work,small,q,cases)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("--half-turn-only",action="store_true")
    parser.add_argument("--shared-corners",type=Path,help="use two existing SHA-256 checked raw corner catalogues")
    parser.add_argument("--compare-static",type=Path,help="after regenerating common tables, share storage with a SHA-256 identical reference")
    args=parser.parse_args()
    prepare(args.work.resolve(),args.half_turn_only,args.shared_corners.resolve()if args.shared_corners else None,
            args.compare_static.resolve()if args.compare_static else None)

