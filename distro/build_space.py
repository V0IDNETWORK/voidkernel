"""Read-only capacity planning; compression and future package growth are not known exactly."""
import argparse
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess

GIB = 1024 ** 3


def existing_parent(path):
    path = path.resolve()
    while not path.exists():
        path = path.parent
    if not path.is_dir():
        raise ValueError('capacity probe requires a directory: '+str(path))
    return path


def tree_bytes(root):
    root = root.resolve(strict=True)
    device = root.stat().st_dev
    total = 0
    for directory, folders, filenames in os.walk(root, followlinks=False):
        base = Path(directory)
        folders[:] = [name for name in folders if not (base/name).is_symlink()]
        if any((base/name).stat().st_dev != device for name in folders):
            raise ValueError('mounted subtree in target root; unmount it before sizing or imaging: '+str(base))
        for name in filenames:
            metadata = (base/name).lstat()
            if stat.S_ISREG(metadata.st_mode):
                total += metadata.st_size
    return total


def is_windows_volume(path):
    result = subprocess.run(['findmnt', '--json', '--target', str(path), '--output', 'FSTYPE,SOURCE,TARGET'],
                            capture_output=True, text=True, timeout=10, check=True)
    mounts = json.loads(result.stdout)['filesystems']
    return len(mounts) == 1 and mounts[0]['fstype'] in ('9p', 'drvfs') and bool(mounts[0]['source'])


def reservations(root_bytes, boot_bytes, editions=1, vm_bytes=0):
    if any(type(value) is not int or value < 0 for value in (root_bytes, boot_bytes, vm_bytes)):
        raise ValueError('nonnegative integer byte counts required')
    if type(editions) is not int or editions not in (1, 2):
        raise ValueError('one or two editions supported')
    squash_budget = root_bytes + max(root_bytes//10, 256*1024**2)
    iso_budget = squash_budget + boot_bytes + 128*1024**2
    return dict(work=squash_budget + iso_budget + boot_bytes + vm_bytes,
                output=editions * (iso_budget + boot_bytes),
                squash_budget=squash_budget, iso_budget=iso_budget)


def plan(root, work, output, editions=1, backing=None, vm_bytes=0):
    root_bytes = tree_bytes(root)
    boot_bytes = sum((root/'boot'/name).stat().st_size
                     for name in ('vmlinuz-linux-lts', 'void-live-initramfs.img'))
    budget = reservations(root_bytes, boot_bytes, editions, vm_bytes)
    volumes = {}
    destinations = [('work', work, budget['work'])]
    destinations.extend(('output', location, budget['output']//editions) for location in
                        ([output/'live', output/'installer'] if editions == 2 else [output]))
    for label, location, required in destinations:
        location = existing_parent(location)
        device = str(location.stat().st_dev)
        entry = volumes.setdefault(device, dict(path=str(location), required_bytes=2*GIB,
                                                available_bytes=shutil.disk_usage(location).free))
        entry['required_bytes'] += required
    checks = list(volumes.values())
    is_wsl = 'microsoft' in Path('/proc/sys/kernel/osrelease').read_text().lower()
    blockers = []
    if is_wsl and backing is None:
        blockers.append('WSL virtual capacity is not physical headroom; supply --backing-path for its host volume')
    if backing is not None:
        backing = backing.resolve(strict=True)
        if not backing.is_dir():
            raise ValueError('backing path must be an existing host-volume directory')
        if is_wsl and not is_windows_volume(backing):
            blockers.append('WSL backing path must resolve to a Windows-mounted volume, not virtual Linux storage')
        checks.append(dict(path=str(backing), required_bytes=budget['work']+budget['output']+2*GIB,
                           available_bytes=shutil.disk_usage(backing).free,
                           scope='operator-selected physical backing volume; verify VHDX placement'))
    for check in checks:
        check['passed'] = check['available_bytes'] >= check['required_bytes']
        if not check['passed']:
            blockers.append('insufficient headroom at '+check['path'])
    return dict(schema_version=1, root_bytes=root_bytes, boot_bytes=boot_bytes,
                budgets=budget, checks=checks, blockers=blockers, passed=not blockers,
                scope='Conservative reservation, not an exact final size. No cleanup or writes. '
                      'Does not budget new packages; rerun after target changes. VM budget is optional.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path('/var/tmp/void-os/root.x86_64'))
    parser.add_argument('--work-dir', type=Path, default=Path('/var/tmp/void-os/image'))
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument('--edition', choices=['live', 'installer', 'both'], default='live')
    parser.add_argument('--backing-path', type=Path)
    parser.add_argument('--vm-budget-bytes', type=int, default=0)
    args = parser.parse_args()
    try:
        result = plan(args.root, args.work_dir, args.output_dir, 2 if args.edition == 'both' else 1,
                      args.backing_path, args.vm_budget_bytes)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        parser.error('cannot establish safe build capacity: '+str(error))
    print(json.dumps(result, indent=2))
    return 0 if result['passed'] else 2


if __name__ == '__main__':
    raise SystemExit(main())
