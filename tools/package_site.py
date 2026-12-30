#!/usr/bin/env python3
"""Build a private offline portfolio directory from tested VOID media. No network or uploads."""
import argparse
import json
from pathlib import Path
import shutil
import zipfile
import hashlib
import re

from void_inventory import inventory
from void_release_check import ROOT, digest, require, verify_artifacts, verify_report, private, verify_sources
from void_sbom import build_sbom


def create_archive(archive, manifest):
    with zipfile.ZipFile(archive, 'x') as zipped:
        for row in sorted(manifest['files'], key=lambda entry: entry['path']):
            name = row['path']
            path = ROOT / name
            require(path.resolve() == path and path.is_relative_to(ROOT) and not private(name)
                    and not name.startswith(('youtube/', 'build/')), 'Excluded source path')
            data = path.read_bytes()
            require(hashlib.sha256(data).hexdigest() == row['sha256'], 'Checkout changed')
            # Fixed timestamp and modes keep output independent of the checkout filesystem.
            info = zipfile.ZipInfo('voidkernel/' + name, (1980, 1, 1, 0, 0, 0))
            info.external_attr = 0o100644 << 16
            zipped.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED)


def validate_archive(archive, manifest):
    entries = manifest['files']
    expected = {'voidkernel/' + row['path']: row['sha256'] for row in entries}
    require(len(entries) == len(expected) and bool(expected), 'Invalid source inventory')
    with zipfile.ZipFile(archive) as zipped:
        require(sorted(zipped.namelist()) == sorted(expected), 'Source archive contents differ')
        for name, sha in expected.items():
            require(not private(name) and '..' not in Path(name).parts and
                    not name.startswith(('voidkernel/youtube/', 'voidkernel/build/')), 'Excluded source path')
            require(hashlib.sha256(zipped.read(name)).hexdigest() == sha, 'Source archive hash mismatch')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ('iso', 'report', 'native', 'output'):
        p.add_argument('--'+key, type=Path, required=True)
    p.add_argument('--inventory', type=Path, help='Legacy schema 1 source manifest only')
    p.add_argument('--archive', type=Path, help='Legacy schema 1 source ZIP only')
    args = p.parse_args()
    output = args.output.resolve()
    require(ROOT/'build' in output.parents and not output.exists(), 'Choose a new output directory in build/')
    iso = args.iso.resolve()
    require(re.fullmatch(r'void-os-linux-x86_64-[0-9]{8}\.iso', iso.name), 'Unexpected image name')
    report = json.loads(args.report.read_bytes())
    legacy = report['schema_version'] == 1
    require(report['schema_version'] in (1, 2) and bool(args.inventory) == bool(args.archive) == legacy,
            'Pass both --inventory and --archive only for legacy schema 1 reports')
    packages = inventory(iso)
    sha = packages['iso_sha256']
    verify_artifacts(iso, sha)
    verify_report(report, sha)
    manifest = json.loads(args.inventory.read_bytes()) if legacy else verify_sources(iso)
    inventory_data = (json.dumps(packages, indent=2) + '\n').encode()
    sbom = build_sbom(inventory_data, sha)
    results = [{'phase': phase['phase'], 'firmware': phase['firmware'],
                'live_iso_attached': phase['live_iso_attached'],
                'checks': [{key: check[key] for key in ('name','status','seconds')}
                           for check in phase['guest']['checks']]} for phase in report['phases']]
    media = dict(name=iso.name, bytes=iso.stat().st_size, sha256=sha, results=results)
    if not legacy:
        media['commit'] = manifest['commit']
    source = ROOT/'site'
    template = (source/'index.html').read_text(encoding='utf-8')
    token = 'const media = null;'
    require(template.count(token) == 1, 'Missing data insertion point')
    downloads = output/'downloads'
    downloads.mkdir(parents=True)
    for asset in ('void.css', 'void.js', 'mark.svg'):
        shutil.copyfile(source/asset, output/asset)
    shutil.copyfile(args.report.parent/'installed/control-center.png', output/'glass.png')
    shutil.copyfile(args.native, output/'native.png')
    shutil.copyfile(ROOT/'INSTALL.md', downloads/'INSTALL.md')
    archive = downloads/'voidkernel.zip'
    if legacy:
        shutil.copyfile(args.archive, archive)
    else:
        create_archive(archive, manifest)
    validate_archive(archive, manifest)
    media['archive_sha256'] = digest(archive)
    (downloads/'inventory.json').write_bytes(inventory_data)
    (downloads/'sbom.cdx.json').write_bytes((json.dumps(sbom, indent=2) + '\n').encode())
    # Keep the original ISO independent from edits to the website or its downloads.
    shutil.copyfile(iso, downloads/iso.name)
    require(digest(downloads/iso.name) == sha, 'Download copy failed verification')
    (downloads/'checks.json').write_text(json.dumps(media, indent=2)+'\n', encoding='utf-8')
    hashes = {iso.name: sha, archive.name: media['archive_sha256']}
    for name in ('INSTALL.md', 'checks.json', 'inventory.json', 'sbom.cdx.json'):
        hashes[name] = digest(downloads/name)
    (downloads/'SHA256SUMS.txt').write_bytes(
        ''.join(f'{hashes[name]}  {name}\n' for name in sorted(hashes)).encode('ascii'))
    data = json.dumps(media).replace('<', r'\u003c')
    (output/'index.html').write_text(template.replace(token, 'const media = '+data+';'), encoding='utf-8')
    print('Offline preview only:', output/'index.html')


if __name__ == '__main__':
    main()
