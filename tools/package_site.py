#!/usr/bin/env python3
"""Build a private offline portfolio directory from tested VOID media. No network or uploads."""
import argparse
import json
from pathlib import Path
import shutil
import zipfile
import hashlib
import re

from void_release_check import ROOT, digest, require, verify_artifacts, verify_report, private


def validate_archive(archive, manifest):
    entries = json.loads(manifest.read_bytes())['files']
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
    for key in ('iso', 'report', 'archive', 'inventory', 'native', 'output'):
        p.add_argument('--'+key, type=Path, required=True)
    args = p.parse_args()
    output = args.output.resolve()
    require(ROOT/'build' in output.parents and not output.exists(), 'Choose a new output directory in build/')
    iso = args.iso.resolve()
    require(re.fullmatch(r'void-os-linux-x86_64-[0-9]{8}\.iso', iso.name), 'Unexpected image name')
    sha = digest(iso)
    verify_artifacts(iso, sha)
    report = json.loads(args.report.read_bytes())
    verify_report(report, sha)
    validate_archive(args.archive, args.inventory)
    results = [{'phase': phase['phase'], 'firmware': phase['firmware'],
                'live_iso_attached': phase['live_iso_attached'],
                'checks': [{key: check[key] for key in ('name','status','seconds')}
                           for check in phase['guest']['checks']]} for phase in report['phases']]
    media = dict(name=iso.name, bytes=iso.stat().st_size, sha256=sha,
                 archive_sha256=digest(args.archive), results=results)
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
    shutil.copyfile(args.archive, downloads/'voidkernel.zip')
    # Keep the original ISO independent from edits to the website or its downloads.
    shutil.copyfile(iso, downloads/iso.name)
    require(digest(downloads/iso.name) == sha and digest(downloads/'voidkernel.zip') == media['archive_sha256'],
            'Download copy failed verification')
    (downloads/'checks.json').write_text(json.dumps(media, indent=2)+'\n', encoding='utf-8')
    (downloads/'SHA256SUMS.txt').write_text(
        ''.join(f'{digest(path)}  {path.name}\n' for path in sorted(downloads.iterdir())), encoding='ascii')
    data = json.dumps(media).replace('<', r'\u003c')
    (output/'index.html').write_text(template.replace(token, 'const media = '+data+';'), encoding='utf-8')
    print('Offline preview only:', output/'index.html')


if __name__ == '__main__':
    main()
