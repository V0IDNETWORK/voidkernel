#!/usr/bin/env python3
"""Install signed packages inside the dedicated VOID OS build root, never the WSL host."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import shutil
import tarfile
import tempfile
import time


def package_budget(root, packages):
    output = subprocess.check_output(['chroot', str(root), 'pacman', '-Sup', '--needed',
                                      '--print-format', '%n %v %s', *packages], text=True)
    requested = {}
    for line in output.splitlines():
        fields = line.split()
        if len(fields) == 3 and fields[2].isdigit():
            requested[(fields[0], fields[1])] = int(fields[2])
        elif line.strip():
            raise ValueError('unexpected package resolution output: '+line)
    sizes = {}
    for database in (root/'var/lib/pacman/sync').glob('*.db'):
        with tarfile.open(database) as archive:
            for entry in archive:
                if not entry.name.endswith('/desc'):
                    continue
                payload = archive.extractfile(entry).read().decode()
                fields = payload.strip().split('\n\n')
                metadata = {block.splitlines()[0].strip('%'): block.splitlines()[1:]
                            for block in fields}
                identity = (metadata['NAME'][0], metadata['VERSION'][0])
                if identity in requested and identity not in sizes:
                    sizes[identity] = int(metadata['ISIZE'][0])
    if set(sizes) != set(requested):
        raise ValueError('resolved package sizes unavailable in sync metadata')
    return dict(packages=len(requested), download_bytes=sum(requested.values()),
                installed_bytes=sum(sizes.values()),
                required_bytes=sum(requested.values())+sum(sizes.values())+2*1024**3)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--profiles', nargs='+', default=['desktop','gnome','hardware','developer'])
    parser.add_argument('--evidence-dir', type=Path)
    parser.add_argument('--backing-path', type=Path)
    args = parser.parse_args()
    if os.geteuid() != 0:
        parser.error('root required for isolated chroot build')
    project = Path(__file__).resolve().parents[1]
    root = Path('/var/tmp/void-os/root.x86_64')
    if not (root / 'usr/bin/pacman').is_file() or not (root/'etc/void-release').is_file():
        parser.error('run distro/bootstrap.py first')
    profiles = json.loads((project/'distro/profiles.json').read_text())
    if any(name not in profiles for name in args.profiles):
        parser.error('unknown profile')
    packages = sorted({package for name in args.profiles for package in profiles[name]})
    if args.evidence_dir:
        evidence = args.evidence_dir.resolve()
        if project/'build' not in evidence.parents:
            parser.error('evidence directory must stay below project build/')
        evidence.mkdir(parents=True, exist_ok=False)
    else:
        parent = project/'build/linux/package-runs'
        parent.mkdir(parents=True, exist_ok=True)
        evidence = Path(tempfile.mkdtemp(prefix='install-', dir=parent))
    budget = package_budget(root, packages)
    from build_space import is_windows_volume
    if 'microsoft' in Path('/proc/sys/kernel/osrelease').read_text().lower():
        if args.backing_path is None or not is_windows_volume(args.backing_path):
            parser.error('WSL requires a verified Windows --backing-path')
    locations = [root] + ([args.backing_path] if args.backing_path else [])
    budget['checks'] = [dict(path=str(path), available_bytes=shutil.disk_usage(path).free)
                        for path in locations]
    (evidence/'capacity.json').write_text(json.dumps(budget, indent=2)+'\n')
    if any(entry['available_bytes'] < budget['required_bytes'] for entry in budget['checks']):
        parser.error('insufficient physical headroom for package transaction; see '+str(evidence))
    policy = subprocess.check_output(['chroot', str(root), 'python3', '-I', '-B', '-c',
        "import sys,json; sys.path.insert(0,'/usr/share/void'); import vpm; print(json.dumps(vpm.signature_guard()))"], text=True)
    (evidence/'signature-policy.json').write_text(policy)
    mounted = not os.path.ismount(root)
    if mounted:
        subprocess.run(['mount','--bind',str(root),str(root)],check=True)
    start=time.monotonic()
    report=dict(recorded_utc=datetime.now(timezone.utc).isoformat(),profiles=args.profiles,
                root=str(root),packages_requested=packages,passed=False,
                scope='Package installation into target Linux root; not boot or hardware proof')
    try:
        with (evidence/'install-packages.log').open('wb') as log:
            command=['arch-chroot',str(root),'pacman','-Su','--noconfirm','--needed',*packages]
            print('Installing signed packages into the VOID Linux target root',flush=True)
            result=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT,timeout=3600)
        report['exit_code']=result.returncode
        if result.returncode:
            print((evidence/'install-packages.log').read_text(errors='replace')[-5000:])
            raise SystemExit(result.returncode)
        inventory=subprocess.check_output(['arch-chroot',str(root),'pacman','-Q'],text=True)
        (evidence/'installed-packages.txt').write_text(inventory)
        report['passed']=True
    finally:
        report['seconds']=round(time.monotonic()-start,2)
        (evidence/'installation.json').write_text(json.dumps(report,indent=2)+'\n')
        if mounted:
            subprocess.run(['umount',str(root)],check=True)
    print('Signed target package installation completed; evidence: '+str(evidence),flush=True)


if __name__=='__main__':
    main()
