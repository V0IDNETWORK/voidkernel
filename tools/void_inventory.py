#!/usr/bin/env python3
"""Write inventory.json beside a local VOID ISO without mounting or extracting it.

Requires Linux, xorriso and unsquashfs. This is an inventory of Pacman records,
not a license determination or a list of manually copied or bootloader files.
"""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

from void_release_check import GateError, command, require

PROJECT = Path(__file__).resolve().parents[1]
DATABASE = 'var/lib/pacman/local'
SQUASH = '/void/x86_64/airootfs.sfs'


def media_hash(iso):
    checksum = hashlib.sha256()
    with iso.open('rb') as stream:
        while block := stream.read(1024 * 1024):
            checksum.update(block)
            if hasattr(os, 'posix_fadvise'):
                os.posix_fadvise(stream.fileno(), stream.tell() - len(block), len(block),
                                 os.POSIX_FADV_DONTNEED)
    value = checksum.hexdigest()
    sums = (iso.parent / 'SHA256SUMS.txt').read_text(encoding='utf-8').splitlines()
    require([s for s in sums if s.endswith('  ' + iso.name)] == [value + '  ' + iso.name],
            'ISO checksum differs from the export or the checksum entry is missing or ambiguous')
    return value


def parse_records(text, paths):
    # Pacman begins each desc file with %NAME%. Only these four fields are exported.
    blocks = re.split(r'(?m)(?=^%NAME%$)', text)
    require(not blocks[0] and len(blocks) == len(paths) + 1, 'Incomplete package metadata')
    packages = {}
    observed = set()
    for block in blocks[1:]:
        fields = {}
        for section in block.strip().split('\n\n'):
            key, *values = section.splitlines()
            if key in {'%NAME%', '%VERSION%', '%ARCH%', '%LICENSE%'}:
                require(key not in fields, 'Repeated package metadata field')
                fields[key] = values
        name, version, arch = (fields[key] for key in ('%NAME%', '%VERSION%', '%ARCH%'))
        require(all(len(items) == 1 and re.fullmatch(r'[a-zA-Z0-9_.+:~-]+', items[0])
                    for items in (name, version, arch)), 'Invalid package identity')
        name, version, arch = name[0], version[0], arch[0]
        require(name not in packages, 'Duplicate package name in local Pacman database')
        licenses = fields.get('%LICENSE%', [])
        require(all(re.fullmatch(r'[a-zA-Z0-9_.+():/ -]{1,512}', item) and item.strip()
                    for item in licenses), 'Unexpected license field format')
        observed.add(f'{DATABASE}/{name}-{version}/desc')
        packages[name] = dict(name=name, version=version, architecture=arch, licenses=licenses)
    require(observed == set(paths), 'Package descriptors do not match database directories')
    return [packages[name] for name in sorted(packages)]


def inventory(iso):
    sha256 = media_hash(iso)
    table = command('xorriso', '-indev', str(iso), '-find', SQUASH, '-exec', 'report_lba', '--')
    rows = re.findall(rb'^File data lba:\s*0\s*,\s*(\d+)\s*,', table, re.M)
    require(len(rows) == 1 and table.count(b'File data lba:') == 1, 'Expected one SquashFS extent')
    opts = ('unsquashfs', '-processors', '1', '-o', str(int(rows[0]) * 2048))
    listing = command(*opts, '-ls', str(iso), DATABASE + '/*/desc').decode().splitlines()
    paths = [p.removeprefix('squashfs-root/') for p in listing if p.endswith('/desc')]
    require(paths and all(re.fullmatch(DATABASE + r'/[a-zA-Z0-9_.+:~-]+/desc', p)
                          for p in paths), 'Missing or malformed package database paths')
    chunks = []
    for i in range(0, len(paths), 256):
        chunks.append(command(*opts, '-cat', str(iso), *paths[i:i+256]).decode())
    packages = parse_records(''.join(chunks), paths)
    missing = [p['name'] for p in packages if not p['licenses']]
    return dict(schema_version=1, iso_sha256=sha256, package_count=len(packages),
                scope='Pacman descriptors in the live SquashFS. Manually staged files and boot media are outside this inventory.',
                license_review='Pending. Declared license fields do not establish redistribution rights or corresponding source availability.',
                architectures=dict(sorted(Counter(p['architecture'] for p in packages).items())),
                missing_license_count=len(missing), missing_license_packages=missing, packages=packages)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--iso', required=True, type=Path)
    iso = parser.parse_args().iso.resolve()
    if PROJECT / 'build/linux' not in iso.parents or iso.suffix != '.iso' or not iso.is_file():
        parser.error('Choose a regular ISO under build/linux')
    try:
        result = inventory(iso)
        output = iso.with_name('inventory.json')
        data = (json.dumps(result, indent=2) + '\n').encode()
        if output.exists():
            require(not output.is_symlink() and output.is_file() and output.read_bytes() == data,
                    'Different output already exists. Use a fresh build directory')
        else:
            with output.open('xb') as stream:
                stream.write(data)
        print('Package records', result['package_count'], result['architectures'])
        print('Missing license fields', result['missing_license_count'])
        print('Inventory SHA256', hashlib.sha256(data).hexdigest())
        print(result['license_review'])
    except GateError as error:
        raise SystemExit(str(error)) from None
    except (KeyError, OSError, ValueError, subprocess.SubprocessError) as error:
        raise SystemExit('Inventory failed (' + type(error).__name__ + ')') from None


if __name__ == '__main__':
    main()
