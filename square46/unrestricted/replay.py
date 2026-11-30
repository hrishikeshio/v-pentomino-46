"""Hrishikesh Huilgolkar. Exact finite case verifier for the 46-square packing problem."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np

HERE = Path(__file__).resolve().parent
CORE = HERE.parent / 'core'
sys.path.insert(1, str(CORE))

from base_cases import classify, cycle_support
from budgets import check_canonical, convert, exact_edges, restrict
from compact import search
from prepare import allowances, profiles
from remainder import model

EMPTY = {'2229', '222A', '2239', '2248', '2257', '2266'}
CONDITIONED_CORNERS = {
    ('2525', '0002'): (1,), ('2525', '0011'): (1,),
    ('2525', '0101'): (1, 3), ('2525', '0110'): (1, 3),
    ('2526', '0001'): (1,), ('2526', '0100'): (1,), ('2527', '0000'): (1,),
    ('2535', '0001'): (1,), ('2535', '0010'): (1,), ('2536', '0000'): (1,),
    ('2545', '0000'): (1, 3), ('2626', '0000'): (1, 3), ('3535', '0000'): (1, 3),
}


def grades(profile):
    return [10 if letter == 'A' else int(letter) for letter in profile]


def catalogue_paths(data, profile, caps):
    small = max(profile) <= '4'
    name = 'vwf46all-trim' if small else 'vwf46wild-wild'
    profile_file = data / f'{name}-{profile}-0-14.bin'
    if profile in EMPTY:
        if profile_file.exists():
            raise ValueError(f'Unexpected nonempty prepared profile {profile}')
        return False
    if not profile_file.exists():
        raise FileNotFoundError(profile_file)
    name = 'vwf46cap' if small else 'wildcap'
    for j, grade in enumerate(grades(profile)):
        if grade <= 4:
            file = data / f'{name}-{profile}-{caps}-{j}.bin'
            if not file.is_file():
                raise FileNotFoundError(file)
    return True


def compile_backend(data):
    sources = sorted(HERE.glob('*.java'))
    subprocess.run(['javac', '-cp', data, '-d', data, *sources], check=True)


def run_case(request):
    data, profile, caps, seconds, solver, proof_dir = request
    os.environ['VWF46_PIPE_STRIPS'] = '1'
    record = {'profile': profile, 'caps': caps}
    if not catalogue_paths(data, profile, caps):
        from check_prefixes import batch
        with TemporaryDirectory(dir=data,prefix='prefix-check-class-') as classes:
            subprocess.run(['javac','-cp',data,'-d',classes,CORE/'VArmPrune.java'],check=True)
            fresh=list(batch([profile],int(sum(grades(profile))<16),False,data,data,data,
                             os.pathsep.join((classes,str(data)))))
        assert len(fresh)==1 and fresh[0]['profile']==profile
        return dict(record, result='empty profile', prefix_sha256=fresh[0]['sha256'])
    original = classify(data, profile, caps, strong=True)
    if isinstance(original, str):
        return dict(record, result=original)
    banks, edges = original
    values = grades(profile)
    room = 16 - sum(values)
    if max(values) <= 4:
        log = search(data, banks, edges, room, 'WindowMRV46', seconds, ['auto', 'full'])
        if log[0] != 'EXHAUSTED':
            raise ValueError(f'{profile}-{caps} returned {log}')
        return dict(record, result='physical center', counts=log[1:])

    if (profile, caps) in CONDITIONED_CORNERS:
        from conditional import generate
        count, physical, unknown = generate(data, profile, caps, banks, CONDITIONED_CORNERS[profile, caps])
        if physical is None:
            return dict(record, result='conditional physical corners', corner_records=count)
        actual, joins = physical
        if unknown:
            actual, joins = convert(profile,caps,actual,joins,unknown)
        if not all(actual):
            return dict(record, result='conditional area-constrained cycle', corner_records=count)
        log = search(data, actual, joins, room, 'WindowMRV46', seconds, ['auto'] if unknown else ['auto','full'])
        if log[0] != 'EXHAUSTED':
            raise ValueError(f'{profile}-{caps} returned {log}')
        return dict(record, result='conditional physical center', corner_records=count, counts=log[1:])

    banks, edges = convert(profile, caps, banks, edges)
    exact = exact_edges(profile)
    edges = restrict(caps, edges, exact)
    banks = cycle_support(banks, edges)
    if not all(banks):
        return dict(record, result='area and vacancy-constrained cycle')
    with TemporaryDirectory(dir=data, prefix='replay46-') as temp:
        temp = Path(temp)
        output = temp / 'projected.bin'
        log = search(data, banks, edges, room, 'CollectCorner46', seconds, [output])
        if log[0] != 'EXHAUSTED':
            raise ValueError(f'{profile}-{caps} returned {log}')
        indices = np.fromfile(output, dtype='>u4').reshape(-1, 3)
        assert len(indices) == int(log[1].split()[0])
        if not len(indices):
            return dict(record, result='projected center', counts=log[1:])
        assert values[3] > 4
        triples = sorted({tuple(banks[j][index] if values[j] <= 4 else 0
                                for j, index in enumerate(row)) for row in indices})
        physical = [sorted({t[j] for t in triples}) for j in range(3)] + [[]]
        formula, _, _, compressed = model(data, profile, caps, 16, physical, 3, True, exact, triples)
        cnf = temp / 'remainder.cnf'
        formula.write(cnf)
        digest = sha256(cnf.read_bytes()).hexdigest()
        command = [solver, '--sat', '-q', '--seed=46613']
        if proof_dir is None:
            command.append(cnf)
        else:
            proof_dir.mkdir(parents=True, exist_ok=True)
            archived = proof_dir / f'{profile}-{caps}.cnf'
            shutil.copyfile(cnf, archived)
            command.extend(['--lrat', '--no-binary', archived, archived.with_suffix('.lrat')])
        run = subprocess.run(command, capture_output=True, timeout=seconds)
        if run.returncode != 20:
            raise ValueError(f'{profile}-{caps} returned solver code {run.returncode}, expected UNSAT (20)')
        return dict(record, result='physical remainder UNSAT', triples=len(triples),
                    variables=formula.count, clauses=len(formula.clauses), sha256=digest,
                    compressed_arms=sorted(compressed), counts=log[1:])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('data', type=Path, help='output of ../core/prepare.py')
    parser.add_argument('--compile', action='store_true', help='compile the extension classes before the replay')
    parser.add_argument('--case', action='append', help='run one profile or PROFILE-CAPS, repeatable')
    parser.add_argument('--workers', type=int, default=1)
    parser.add_argument('--seconds', type=int, default=1800, help='wall-clock bound per center or SAT call')
    parser.add_argument('--solver', default='cadical')
    parser.add_argument('--proofs', type=Path, help='save each residual CNF and its LRAT trace in this directory')
    parser.add_argument('--results', type=Path, help='write a JSON line after each completed case')
    parser.add_argument('--resume', action='store_true', help='continue the completed case records already in --results')
    args = parser.parse_args()
    if not __debug__:
        raise ValueError('Run with Python assertions enabled.')
    data = args.data.resolve()
    if args.compile:
        compile_backend(data)
    check_canonical()
    all_cases = [(p, h) for p in profiles() for h in allowances(p)]
    assert len(all_cases) == len(set(all_cases)) == 862
    cases = all_cases
    if args.case:
        names = set(args.case)
        cases = [(p, h) for p, h in all_cases if p in names or f'{p}-{h}' in names]
        matched = {s for p, h in cases for s in (p, f'{p}-{h}') if s in names}
        if matched != names:
            raise ValueError(f'Unknown cases {names-matched}')
    proof_dir = args.proofs.resolve() if args.proofs else None
    finished = set()
    if args.resume:
        if not args.results or not args.results.is_file():
            raise ValueError('--resume requires an existing --results file')
        with args.results.open(encoding='utf-8') as prior:
            for line in prior:
                row = json.loads(line); key = (row['profile'],row['caps'])
                if key not in cases or key in finished or not row.get('result'):
                    raise ValueError(f'Invalid checkpoint entry {key}')
                finished.add(key)
        print(f'Resuming {len(finished)} previously completed cases.')
    jobs = [(data, p, h, args.seconds, args.solver, proof_dir) for p, h in cases if (p,h) not in finished]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        output = args.results.open('a' if args.resume else 'w', encoding='utf-8') if args.results else None
        try:
            for row in pool.map(run_case, jobs):
                text = json.dumps(row, sort_keys=True)
                if output:
                    print(text, file=output, flush=True)
                print(text, flush=True)
        finally:
            if output:
                output.close()
    print(f'Exhausted all {len(cases)} requested cases.')


if __name__ == '__main__':
    main()
