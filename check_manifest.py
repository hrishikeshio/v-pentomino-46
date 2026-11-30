"""Verify the SHA-256 digest of each file in the side-46 reviewer deposit."""
from hashlib import file_digest
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parent


def main():
    listed = set()
    for line in (ROOT / 'SHA256SUMS').read_text(encoding='utf-8').splitlines():
        expected, name = line.split('  ', 1)
        rel = PurePosixPath(name)
        if rel.is_absolute() or '..' in rel.parts or '\\' in name or ':' in name or name in listed:
            raise ValueError(f'Invalid or duplicate manifest path: {name}')
        listed.add(name)
        with (ROOT / rel).open('rb') as stream:
            if file_digest(stream, 'sha256').hexdigest() != expected:
                raise ValueError(f'Incorrect SHA-256 digest for {name}')
    if not listed:
        raise ValueError('Empty manifest')
    print(f'Verified SHA-256 digests for {len(listed)} files.')


if __name__ == '__main__':
    main()
