#!/usr/bin/env python3
"""Compare the files in two materialized skill directories by SHA-256."""
import argparse
import hashlib
from pathlib import Path, PurePosixPath
import sys


def files(root, ignored):
    result = {}
    for path in root.rglob('*'):
        rel = path.relative_to(root).as_posix()
        if '__pycache__' in path.relative_to(root).parts or path.suffix == '.pyc':
            continue
        if path.is_symlink():
            raise ValueError(f'symlinks are not supported: {path}')
        if path.is_file() and rel not in ignored:
            result[rel] = hashlib.sha256(path.read_bytes()).hexdigest()
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('github', type=Path)
    parser.add_argument('installed', type=Path)
    parser.add_argument('--ignore', action='append', default=[], metavar='RELATIVE_PATH')
    args = parser.parse_args()
    for root in (args.github, args.installed):
        if not root.is_dir() or not (root / 'SKILL.md').is_file():
            parser.error(f'not a skill directory with SKILL.md: {root}')
    for name in args.ignore:
        p = PurePosixPath(name)
        if p.is_absolute() or '..' in p.parts or str(p) != name or name == 'SKILL.md':
            parser.error(f'invalid ignored path: {name}')
    try:
        a, b = files(args.github, set(args.ignore)), files(args.installed, set(args.ignore))
    except (OSError, ValueError) as exc:
        print(f'Comparison failed: {exc}', file=sys.stderr)
        return 2
    for path in sorted(a.keys() - b.keys()):
        print(f'GitHub only: {path}')
    for path in sorted(b.keys() - a.keys()):
        print(f'Installed only: {path}')
    for path in sorted(a.keys() & b.keys()):
        if a[path] != b[path]:
            print(f'Different: {path}')
    if a == b:
        print('Files match' + (f' (ignored: {", ".join(args.ignore)})' if args.ignore else ''))
        return 0
    return 1


if __name__ == '__main__':
    sys.exit(main())
