#!/usr/bin/env python3
"""Install signed packages inside the dedicated VOID OS build root, never the WSL host."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import time


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--profiles', nargs='+', default=['desktop','developer','networking','containers'])
    args = parser.parse_args()
    if os.geteuid() != 0:
        parser.error('root required for isolated chroot build')
    project = Path(__file__).resolve().parents[1]
    root = Path('/var/tmp/void-os/root.x86_64')
    if not (root / 'usr/bin/pacman').is_file():
        parser.error('run distro/bootstrap.py first')
    profiles = json.loads((project/'distro/profiles.json').read_text())
    if any(name not in profiles for name in args.profiles):
        parser.error('unknown profile')
    packages = sorted({package for name in args.profiles for package in profiles[name]})
    evidence = project/'build/linux/evidence'
    evidence.mkdir(parents=True, exist_ok=True)
    mounted = not os.path.ismount(root)
    if mounted:
        subprocess.run(['mount','--bind',str(root),str(root)],check=True)
    start=time.monotonic()
    report=dict(recorded_utc=datetime.now(timezone.utc).isoformat(),profiles=args.profiles,
                root=str(root),packages_requested=packages,passed=False,
                scope='Package installation into target Linux root; not boot or hardware proof')
    try:
        with (evidence/'install-packages.log').open('wb') as log:
            command=['arch-chroot',str(root),'pacman','-Syu','--noconfirm','--needed',*packages]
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
    print('Signed target package installation completed',flush=True)


if __name__=='__main__':
    main()
