#!/usr/bin/env python3
"""Create an isolated Arch-based VOID OS build root from an authenticated bootstrap."""
import argparse
import atexit
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default="/var/tmp/void-os/root.x86_64", type=Path)
    parser.add_argument("--cache", default="/var/tmp/void-os/cache", type=Path)
    args = parser.parse_args()
    if os.geteuid() != 0:
        parser.error("run as root in the Linux build environment")
    root, cache = args.root.resolve(), args.cache.resolve()
    if root != Path('/var/tmp/void-os/root.x86_64') or cache != Path('/var/tmp/void-os/cache'):
        parser.error("this initial builder is restricted to /var/tmp/void-os")
    archive = cache / 'archlinux-bootstrap-x86_64.tar.zst'
    signature = archive.with_suffix(archive.suffix + '.sig')
    keyring = cache / 'archlinux-keyring.gpg'
    result = subprocess.run(['gpgv', '--keyring', str(keyring), str(signature), str(archive)],
                            text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=True)
    receipt = dict(recorded_utc=datetime.now(timezone.utc).isoformat(), source='https://archlinux.org/download/',
                   archive_sha256=hashlib.sha256(archive.read_bytes()).hexdigest(),
                   signature_verification=result.stdout, root=str(root))
    (cache / 'bootstrap-verification.json').write_text(json.dumps(receipt, indent=2) + '\n')
    if not (root / 'usr/bin/pacman').exists():
        root.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(['tar', '--zstd', '--xattrs', '-xpf', str(archive), '-C', str(root.parent)], check=True)
    # Resolve the destination inside the build root, never through an absolute host symlink.
    resolv = root / 'etc/resolv.conf'
    if resolv.is_symlink():
        resolv.unlink()
    shutil.copyfile('/etc/resolv.conf', resolv)
    (root / 'etc/pacman.d/mirrorlist').write_text('Server = https://geo.mirror.pkgbuild.com/$repo/os/$arch\n')
    config = root / 'etc/pacman.conf'
    text = config.read_text()
    text = text.replace('#ParallelDownloads = 5', 'ParallelDownloads = 4')
    text = text.replace('SigLevel    = Required DatabaseOptional', 'SigLevel    = Required DatabaseOptional')
    config.write_text(text)
    if not os.path.ismount(root):
        subprocess.run(['mount', '--bind', str(root), str(root)], check=True)
        atexit.register(subprocess.run, ['umount', str(root)], check=False)
    def chroot(*command, timeout=1800):
        subprocess.run(['arch-chroot', str(root), *command], check=True, timeout=timeout)
    chroot('pacman-key', '--init')
    chroot('pacman-key', '--populate', 'archlinux')
    chroot('pacman', '-Syu', '--noconfirm', 'archlinux-keyring')
    print(f'Authenticated build root initialized: {root}', flush=True)


if __name__ == '__main__':
    main()
