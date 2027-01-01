#!/usr/bin/env python3
"""Validate research provenance and local report structure; never installs software.

This offline check validates records, not the truth or currentness of upstream
claims. Network access, importing upstream code, and release approval are absent.
"""
import argparse
from datetime import date
import json
from pathlib import Path
import re
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parents[1] / 'research'
SECTIONS = ('Scope', 'Findings', 'Implementation', 'Compatibility', 'Security',
            'Licensing', 'Recommendations', 'Unresolved questions', 'References')
SOURCE_TYPES = {'official-documentation', 'distribution-documentation', 'specification'}


class ResearchError(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise ResearchError(message)


def report_sections(text):
    sections = {}
    current = None
    fence = None
    text = re.sub(r'<!--(?:.*?-->|.*\Z)', '', text, flags=re.S)
    for line in text.splitlines():
        marker = re.match(r'^ {0,3}(`{3,}|~{3,})(.*)$', line)
        if marker:
            if fence is None:
                fence = marker[1]
            elif marker[1][0] == fence[0] and len(marker[1]) >= len(fence) and not marker[2].strip():
                fence = None
            continue
        if fence is not None:
            continue
        heading = re.fullmatch(r'## (.+)', line)
        if heading:
            current = heading[1].strip()
            require(current not in sections, 'Duplicate report section')
            sections[current] = []
        elif current is not None and not re.match(r'^#{1,6} ', line):
            sections[current].append(line)
    return {name: '\n'.join(lines).strip() for name, lines in sections.items()}


def validate(registry, root, today=None):
    today = today or date.today()
    require(isinstance(registry, dict) and type(registry.get('schema_version')) is int and
            registry['schema_version'] == 1, 'Unsupported research schema')
    sources = registry.get('sources')
    require(isinstance(sources, list) and sources, 'No source records')
    identifiers = set()
    reports = set()
    root = root.resolve()
    for source in sources:
        require(isinstance(source, dict), 'Invalid source record')
        identifier = source.get('id')
        require(isinstance(identifier, str) and re.fullmatch('[a-z][a-z0-9-]+', identifier),
                'Invalid source identifier')
        require(identifier not in identifiers, 'Duplicate source identifier')
        identifiers.add(identifier)
        for field in ('name', 'url', 'version', 'investigated', 'report'):
            require(isinstance(source.get(field), str) and source[field].strip() and
                    source[field] == source[field].strip(),
                    'Missing source field: ' + field)
        address = urlsplit(source['url'])
        require(address.scheme == 'https' and address.hostname and
                not address.username and not address.password and not address.fragment,
                'Expected an HTTPS source URL without credentials or fragment')
        require(source.get('source_type') in SOURCE_TYPES, 'Unknown source type')
        require(source.get('status') == 'reviewed', 'Registry contains an unreviewed source')
        require(source['version'].lower() not in {'latest', 'current', 'unknown'},
                'Use an exact version or identify an unversioned documentation snapshot')
        try:
            investigated = date.fromisoformat(source['investigated'])
        except ValueError as error:
            raise ResearchError('Invalid investigation date') from error
        require(investigated.isoformat() == source['investigated'] and investigated <= today,
                'Investigation date is noncanonical or in the future')
        architectures = source.get('architectures')
        require(isinstance(architectures, list) and architectures and
                all(isinstance(item, str) and item in {'x86_64', 'aarch64', 'architecture-independent'}
                    for item in architectures), 'Invalid architecture scope')
        relative = Path(source['report'])
        report = (root / relative).resolve()
        require(not relative.is_absolute() and report.is_relative_to(root) and
                report.suffix == '.md' and report.is_file(), 'Report missing or outside research root')
        text = report.read_text(encoding='utf-8')
        sections = report_sections(text)
        require(all(sections.get(section) for section in SECTIONS),
                'Incomplete report sections')
        require(source['url'] in text and source['investigated'] in text and
                source['version'] in text, 'Report and source metadata differ')
        reports.add(source['report'])
    return len(sources), len(reports)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    args = parser.parse_args()
    try:
        registry = json.loads((args.root / 'sources.json').read_text(encoding='utf-8'))
        sources, reports = validate(registry, args.root)
    except (OSError, ValueError, TypeError) as error:
        print('FAIL research provenance:', type(error).__name__)
        return 1
    print(f'PASS research structure: {sources} reviewed sources, {reports} reports')
    print('Structural validation only; not upstream trust, currentness or release approval.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
