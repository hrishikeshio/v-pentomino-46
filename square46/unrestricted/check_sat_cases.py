"""Regenerate the three first-search SAT formulas and verify each refutation as it is produced."""
import argparse
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(1, str(HERE.parent / 'core'))
from base_cases import classify
from budgets import exact_edges
from remainder import model

FORMULAS = {
    '3335-0002': 'f84ccca0713ab881d4bec7f4e5c462f133ea359d900f1e2a7c1e33c86f397673',
    '3335-0011': '217323fa3951ea78f9139c687570b889cbfa0fdec9714654f0a796481ae4ed2b',
    '2235-2011': '3a1ab90215e254928fbb203b6982e0b685f54d339ba4eac6d2c62ae59eecb09f',
}


def quote_powershell(value):
    return "'" + str(value).replace("'", "''") + "'"


def stream_proof(solver, formula, work):
    source = HERE.parents[1] / 'square33-audit' / 'VCheckRup.cs'
    checker = work / 'CheckStream.cs'
    # Only replace the proof's input stream. The positive-hint checker stays identical.
    original = source.read_text()
    assert original.count('new StreamReader(lrat)') == 1
    checker.write_text(original.replace('new StreamReader(lrat)',
                                        'new StreamReader(Console.OpenStandardInput())'))
    command = ('Add-Type -Path ' + quote_powershell(checker)
               + '\n[VCheckRup]::Run(' + quote_powershell(formula) + ", '-')")
    proof_hash = sha256()
    proof_bytes = 0
    status_seen = False
    with subprocess.Popen(['pwsh', '-NoProfile', '-Command', command],
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE) as check:
        with subprocess.Popen([solver, '--lrat', '--no-binary', '--sat', '-q', '--seed=46613',
                               formula, '-'], stdout=subprocess.PIPE) as cadical:
            try:
                for raw in cadical.stdout:
                    line = raw.rstrip(b'\r\n')
                    if line == b's UNSATISFIABLE':
                        assert not status_seen
                        status_seen = True
                        continue
                    assert not status_seen and line[:1].isdigit(), line[:100]
                    line += b'\n'
                    check.stdin.write(line)
                    proof_hash.update(line)
                    proof_bytes += len(line)
            except BaseException:
                cadical.kill()
                raise
            finally:
                check.stdin.close()
            assert cadical.wait() == 20 and status_seen
        summary = check.stdout.read().decode()
        assert check.wait() == 0, summary
    match = re.search(r'replayed (\d+) positive-hint derivations', summary)
    assert match is not None, summary
    return {'derivations': int(match.group(1)), 'proof_bytes_lf': proof_bytes,
            'proof_sha256_lf': proof_hash.hexdigest()}


def verify(data, solver, case):
    profile, caps = case.split('-')
    banks, _ = classify(data, profile, caps, strong=True)
    compressed = case == '2235-2011'
    exact = exact_edges(profile) if compressed else []
    formula, _, _, _ = model(data, profile, caps, 16, banks, 3, compressed, exact, None)
    with TemporaryDirectory(dir=data, prefix='first-search-sat-') as name:
        work = Path(name)
        file = work / (case + '.cnf')
        formula.write(file)
        with file.open('rb') as handle:
            digest = file_digest(handle, 'sha256').hexdigest()
        assert digest == FORMULAS[case], (case, digest)
        print(f'{case}: verified formula, checking its LRAT derivation.', flush=True)
        return {'case': case, 'variables': formula.count, 'clauses': len(formula.clauses),
                'formula_sha256': digest, **stream_proof(solver, file, work)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('data', type=Path, help='output of ../core/prepare.py')
    parser.add_argument('--solver', default='cadical')
    parser.add_argument('--case', action='append', choices=FORMULAS)
    args = parser.parse_args()
    if not __debug__:
        raise ValueError('Run the verifier with Python assertions enabled.')
    os.environ['VWF46_PIPE_STRIPS'] = '1'
    for case in args.case or FORMULAS:
        print(json.dumps(verify(args.data.resolve(), args.solver, case), sort_keys=True), flush=True)


if __name__ == '__main__':
    main()
