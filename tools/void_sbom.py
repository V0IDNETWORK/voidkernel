#!/usr/bin/env python3
"""Write sbom.cdx.json from void_inventory.py and its adjacent ISO and SHA256SUMS.txt.

Only installed Pacman records in the live SquashFS are covered. The inventory
does not identify package vendors, package hashes or dependency relationships.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re

from void_inventory import PROJECT, media_hash
from void_release_check import GateError, require


def package_component(package):
    name, version, arch = (package[key] for key in ('name', 'version', 'architecture'))
    require(all(isinstance(value, str) and re.fullmatch(r'[a-zA-Z0-9_.+:~-]+', value)
                for value in (name, version, arch)), 'Invalid package identity')
    licenses = package['licenses']
    require(isinstance(licenses, list) and all(isinstance(item, str) and item.strip()
            and re.fullmatch(r'[a-zA-Z0-9_.+():/ -]{1,512}', item) for item in licenses),
            'Invalid declared license list')
    # CycloneDX 1.6 uses application when a more specific type is unknown.
    # A vendor is required for an ALPM PURL and cannot be inferred from a name.
    component = {
        'type': 'application', 'bom-ref': 'pacman:' + name, 'name': name, 'version': version,
        'properties': [{'name': 'void:pacman:architecture', 'value': arch}],
    }
    if licenses:
        component['evidence'] = {'licenses': [
            {'license': {'name': item, 'acknowledgement': 'declared'}} for item in licenses
        ]}
    return component


def build_sbom(data, iso_sha256):
    inventory = json.loads(data)
    require(type(inventory['schema_version']) is int and inventory['schema_version'] == 1,
            'Unsupported inventory schema')
    require(re.fullmatch('[a-f0-9]{64}', iso_sha256) and inventory['iso_sha256'] == iso_sha256,
            'Inventory does not match the ISO SHA256')
    packages = inventory['packages']
    require(isinstance(packages, list) and packages and type(inventory['package_count']) is int
            and len(packages) == inventory['package_count'], 'Incorrect package count')
    components = [package_component(p) for p in packages]
    require(len({c['name'] for c in components}) == len(packages), 'Duplicate package name')
    require(dict(Counter(p['architecture'] for p in packages)) == inventory['architectures'],
            'Incorrect architecture totals')
    missing = [p['name'] for p in packages if not p['licenses']]
    require(missing == inventory['missing_license_packages'] and
            len(missing) == inventory['missing_license_count'], 'Incorrect missing license summary')
    return {
        '$schema': 'http://cyclonedx.org/schema/bom-1.6.schema.json',
        'bomFormat': 'CycloneDX', 'specVersion': '1.6', 'version': 1,
        'metadata': {
            'component': {
                'type': 'operating-system', 'name': 'VOID OS live ISO',
                'hashes': [{'alg': 'SHA-256', 'content': iso_sha256}],
                'description': 'Pacman descriptors in the live SquashFS only. '
                               'Excludes manually staged files and boot media.',
            },
            'properties': [
                {'name': 'void:inventory:sha256', 'value': hashlib.sha256(data).hexdigest()},
                {'name': 'void:license-review', 'value': 'Pending. Pacman declarations do not '
                 'establish redistribution rights or corresponding source availability.'},
            ],
        },
        'components': components,
    }


def generate(path):
    require(path.name == 'inventory.json' and not path.is_symlink() and path.is_file(),
            'Choose a regular inventory.json')
    images = list(path.parent.glob('*.iso'))
    require(len(images) == 1 and not images[0].is_symlink() and images[0].is_file(),
            'Expected one regular ISO beside inventory.json')
    sbom = build_sbom(path.read_bytes(), media_hash(images[0]))
    data = (json.dumps(sbom, indent=2) + '\n').encode()
    output = path.with_name('sbom.cdx.json')
    try:
        with output.open('xb') as stream:
            stream.write(data)
    except FileExistsError:
        require(not output.is_symlink() and output.is_file() and output.read_bytes() == data,
                'Different SBOM already exists. Use a fresh build directory')
    return len(sbom['components']), hashlib.sha256(data).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inventory', type=Path, required=True)
    path = parser.parse_args().inventory
    if PROJECT / 'build/linux' not in path.resolve().parents:
        parser.error('Choose inventory.json under build/linux')
    try:
        count, checksum = generate(path)
        print('Pacman components', count)
        print('SBOM SHA256', checksum)
    except GateError as error:
        raise SystemExit(str(error)) from None
    except (KeyError, OSError, TypeError, ValueError) as error:
        raise SystemExit('SBOM failed (' + type(error).__name__ + ')') from None


if __name__ == '__main__':
    main()
