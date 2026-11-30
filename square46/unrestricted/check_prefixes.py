"""Regenerate each prefix filter in fresh storage and compare every case file byte for byte."""
import argparse
from collections import defaultdict
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
CORE = HERE.parent / 'core'
sys.path.insert(0, str(CORE))
from prepare import allowances, profiles


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def files(folder, profile):
    names = ('vwf46all-trim', 'vwf46cap') if max(profile) <= '4' else ('vwf46wild-wild', 'wildcap')
    return {file.name: file for prefix in names for file in folder.glob(f'{prefix}-{profile}-*.bin')}


def batch(targets, q, small, statics, reference, parent, classpath):
    prefix = 'vwf46all' if small else 'vwf46wild'
    budget_solver = 'VWF46Budget' if small else 'VWF46WildBudget'
    expected = {p: files(reference, p) for p in targets}
    bytes_expected = sum(f.stat().st_size for group in expected.values() for f in group.values())
    if shutil.disk_usage(parent).free < bytes_expected + 100_000_000:
        raise ValueError(f'Insufficient temporary disk space for {targets}, which need {bytes_expected} bytes')
    with TemporaryDirectory(dir=parent, prefix='fresh-profile-') as name:
        scratch = Path(name)
        java = ['java', '-Xmx12g', '-XX:ActiveProcessorCount=2', '-cp', classpath, '-Dvn=46', '-Dvh=16',
                f'-Dvg={q}', f'-Dvx={prefix}', f'-Dvstatic={statics}']
        def run(*args):
            subprocess.run([*java, *map(str, args)], cwd=scratch, check=True, stdout=subprocess.DEVNULL)
        for depth, prior in ((9, 0), (12, 9), (14, 12)):
            if small:
                run('VArmPrune', depth, 16, prior, *targets)
            else:
                run('VWild46', depth, prior, *targets)
        for p in targets:
            stage = 'trim' if small else 'wild'
            if (scratch / f'{prefix}-{stage}-{p}-0-14.bin').is_file():
                run(budget_solver, p, *allowances(p))
            actual = files(scratch, p)
            if actual.keys() != expected[p].keys():
                raise ValueError(f'Different files for {p}: {actual.keys() ^ expected[p].keys()}')
            combined = hashlib.sha256()
            for file in sorted(actual):
                value = digest(actual[file]); matched = digest(expected[p][file])
                if value != matched:
                    raise ValueError(f'Different contents for {file}')
                combined.update(file.encode('ascii') + b'\0' + bytes.fromhex(value))
            yield {'profile': p, 'files': len(actual), 'sha256': combined.hexdigest()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('statics', type=Path, help='independently generated common tables and compiled classes')
    parser.add_argument('reference', type=Path, help='prepared outputs to check')
    parser.add_argument('work', type=Path, help='directory for newly generated temporary data')
    parser.add_argument('--case', action='append')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(); statics = args.statics.resolve(); ref = args.reference.resolve(); parent = args.work.resolve()
    parent.mkdir(parents=True, exist_ok=True)
    groups = defaultdict(list)
    selected = profiles() if not args.case else args.case
    assert set(selected) <= set(profiles())
    for p in selected:
        q = int(sum(10 if c=='A' else int(c) for c in p) < 16)
        groups[q, max(p) <= '4'].append(p)
    with TemporaryDirectory(dir=parent, prefix='java-prefix-') as classes, args.output.open('w', encoding='utf-8') as output:
        subprocess.run(['javac', '-cp', statics, '-d', classes, CORE/'VArmPrune.java'], check=True)
        classpath = os.pathsep.join((classes, str(statics)))
        for (q, small), group in sorted(groups.items()):
            increment = 1 if small else 6
            for i in range(0,len(group),increment):
                for row in batch(group[i:i+increment],q,small,statics,ref,parent,classpath):
                    print(json.dumps(row,sort_keys=True),file=output,flush=True)
                    print(row['profile'],row['files'],flush=True)


if __name__ == '__main__':
    main()
