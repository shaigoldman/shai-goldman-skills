#!/usr/bin/env python3
"""Create a minimal skill skeleton without overwriting existing work."""
import argparse
import json
import re
import sys
from pathlib import Path
from string import Template


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('name', help='lowercase hyphenated skill name (max 64 characters)')
    parser.add_argument('--path', required=True, type=Path, help='existing parent directory')
    parser.add_argument('--description', required=True, help='what the skill does and when to use it')
    parser.add_argument('--resources', default='', help='comma-separated optional directories: scripts,references,assets')
    args = parser.parse_args()
    if len(args.name) > 64 or not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', args.name):
        parser.error('name must be lowercase letters or numbers separated by single hyphens, at most 64 characters')
    description = args.description.strip()
    if not description or len(description) > 1024 or any(ord(c) < 32 or ord(c) == 127 for c in description):
        parser.error('description must be a single nonempty line of at most 1024 characters')
    resources = [x.strip() for x in args.resources.split(',') if x.strip()]
    if len(resources) != len(set(resources)) or set(resources) - {'scripts', 'references', 'assets'}:
        parser.error('resources must be unique names from scripts,references,assets')
    if not args.path.is_dir():
        parser.error('path must be an existing directory')
    target = args.path / args.name
    try:
        target.mkdir()
    except FileExistsError:
        parser.error(f'destination already exists: {target}')
    title = args.name.replace('-', ' ').title()
    try:
        template = (Path(__file__).resolve().parent.parent / 'assets' / 'SKILL.md.template').read_text(encoding='utf-8')
        content = Template(template).substitute(name=args.name, description=json.dumps(description, ensure_ascii=False), title=title)
    except (OSError, ValueError, KeyError) as exc:
        print(f'Cannot load skill template: {exc}', file=sys.stderr)
        target.rmdir()
        return 1
    try:
        (target / 'SKILL.md').write_text(content, encoding='utf-8')
        for resource in resources:
            (target / resource).mkdir()
    except OSError as exc:
        print(f'Initialization failed in {target}: {exc}; remove the incomplete directory before retrying.', file=sys.stderr)
        return 1
    print(f'Created {target}. Complete SKILL.md and validate the skill before use.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
