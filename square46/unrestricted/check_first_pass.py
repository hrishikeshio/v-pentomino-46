"""Audit the first search, enumerate the symmetry orbits, and optionally compare the second replay."""
import argparse
from hashlib import sha256
from itertools import product
import json
import lzma
from pathlib import Path

HERE = Path(__file__).resolve().parent
EMPTY_PROFILES = {'2229', '222A', '2239', '2248', '2257', '2266'}
TERMINAL_RESULTS = {
    'physical center', 'projected center', 'physical remainder UNSAT',
    'fourteen-square center', 'sixteen-row arms', 'prefix filter',
    'area-constrained center', 'shared physical center', 'physical center exclusion',
    'three physical corners', 'owned allowance, impossible center',
    'owned allowance, impossible cycle',
}


def compositions(total, length):
    if length == 1:
        yield (total,)
        return
    for first in range(total + 1):
        for tail in compositions(total - first, length - 1):
            yield (first, *tail)


def orbit(corners, allowances):
    images = []
    for start, direction in product(range(4), (-1, 1)):
        corners_at = [(start + i * direction) % 4 for i in range(4)]
        # Side i joins corner i to corner i+1. Reversing that order exchanges its ends.
        sides_at = corners_at if direction == 1 else corners_at[1:] + corners_at[:1]
        images.append((tuple(corners[j] for j in corners_at),
                       tuple(allowances[j] for j in sides_at)))
    return min(images)


def check():
    if not __debug__:
        raise ValueError('Run the verifier with Python assertions enabled.')
    remaining = set()
    for corner_total in range(8, 17):
        for excess in compositions(corner_total - 8, 4):
            corners = tuple(2 + value for value in excess)
            for caps in compositions(16 - corner_total, 4):
                remaining.add(orbit(corners, caps))

    manifest = json.loads((HERE / 'first-pass.json').read_text())
    with lzma.open(HERE / 'first-pass-records.json.xz', 'rt', encoding='ascii') as stream:
        records = json.load(stream)
    assert set(manifest) == set(records) and len(manifest) == len(remaining) == 862

    for key, metadata in manifest.items():
        profile, allowances = key.split('-')
        corners = tuple(int(c, 16) for c in profile)
        remaining.remove(orbit(corners, tuple(map(int, allowances))))
        raw = records[key].encode('ascii')
        assert sha256(raw).hexdigest() == metadata['sha256']
        method = metadata['method']
        if method == 'empty profile':
            assert raw == b'' and profile in EMPTY_PROFILES
            continue
        record = json.loads(raw)
        if method == 'projected':
            assert record['status'] == record['log'][0] == 'EXHAUSTED'
            assert record['triples'] == []
            continue
        assert record['result'] in TERMINAL_RESULTS
        if 'code' in record:
            assert record['code'] == 20
        transcript = record.get('transcript') or record.get('log')
        if transcript:
            assert transcript[0] == 'EXHAUSTED'
        if method == 'portable full replay':
            assert (record['profile'], record['caps']) == (profile, allowances)
        if 'exact' in record:
            assert metadata['exact'] == record['exact']

    assert not remaining
    print('Verified all 862 case records and all 862 square-symmetry orbits.')
    return set(manifest)


def check_replay(cases, replay_path, boundary_path):
    with boundary_path.open(encoding='utf-8') as stream:
        profiles = [json.loads(line) for line in stream]
    hashes = {row['profile']: row['sha256'] for row in profiles}
    assert len(profiles) == len(hashes) == 92
    assert hashes.keys() == {case[:4] for case in cases}
    assert all(len(bytes.fromhex(value)) == 32 for value in hashes.values())
    assert sum(row['files'] for row in profiles) == 3825
    simple = {'prefix filter', 'fourteen-row arms', 'sixteen-row arms', 'four-corner cycle',
              'area and vacancy-constrained cycle'}
    with replay_path.open(encoding='utf-8') as stream:
        for line in stream:
            row = json.loads(line)
            profile, caps = row['profile'], row['caps']
            cases.remove(f'{profile}-{caps}')
            result = row['result']
            if result in simple:
                continue
            if result == 'empty profile':
                assert profile in EMPTY_PROFILES and row['prefix_sha256'] == hashes[profile]
            elif result == 'projected center':
                assert row['counts'][0].startswith('0 physical corner triples,')
            elif result == 'physical center':
                assert row['counts']
            elif result.startswith('conditional '):
                assert result in {'conditional physical corners', 'conditional area-constrained cycle',
                                  'conditional physical center'}
                assert row['corner_records'] >= 0
                if result == 'conditional physical center':
                    assert row['counts']
            elif result == 'physical remainder UNSAT':
                assert row['triples'] > 0 and row['clauses'] > 0 and row['variables'] > 0
                assert len(bytes.fromhex(row['sha256'])) == 32
            else:
                raise ValueError(f'Unexpected terminal result for {profile}-{caps}: {result}')
    assert not cases
    print('Verified coverage of the second 862-case replay and all 92 boundary comparisons.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--replay', type=Path, help='check all terminal rows in this end-to-end replay')
    parser.add_argument('--boundary', type=Path, default=HERE / 'boundary-replay.jsonl')
    args = parser.parse_args()
    keys = check()
    if args.replay:
        check_replay(keys, args.replay, args.boundary)
