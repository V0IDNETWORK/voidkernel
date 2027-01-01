"""Regenerate the live boot payload from the installed target kernel before imaging."""
import hashlib
import os
from pathlib import Path
import subprocess
import uuid

LIVE_CONFIG = ('MODULES=(virtio_pci virtio_blk virtio_scsi virtio_net virtio_gpu sr_mod isofs loop squashfs overlay)\n'
               'HOOKS=(base udev microcode modconf archiso block filesystems keyboard)\nCOMPRESSION="zstd"\n')


def regenerate(root):
    kernels = [path for path in (root/'usr/lib/modules').iterdir() if (path/'vmlinuz').is_file()]
    if len(kernels) != 1:
        raise ValueError('expected one installed kernel; refuse an ambiguous boot payload')
    def digest(path):
        with path.open('rb') as stream:
            return hashlib.file_digest(stream, 'sha256').digest()
    if digest(kernels[0]/'vmlinuz') != digest(root/'boot/vmlinuz-linux-lts'):
        raise ValueError('installed kernel and boot kernel differ')
    config = root/'etc/mkinitcpio.conf.d/void-live.conf'
    if config.is_symlink():
        raise ValueError('unexpected live initramfs configuration link')
    config.parent.mkdir(parents=True, exist_ok=True)
    config.write_text(LIVE_CONFIG)
    temporary = '/boot/.void-live-'+uuid.uuid4().hex+'.img'
    mounted = not os.path.ismount(root)
    if mounted:
        subprocess.run(['mount', '--bind', str(root), str(root)], check=True)
    try:
        subprocess.run(['arch-chroot', str(root), 'mkinitcpio', '-k', kernels[0].name, '-g', temporary],
                       check=True, timeout=600)
        payload = root/temporary.lstrip('/')
        if not payload.is_file() or not payload.stat().st_size:
            raise ValueError('empty live initramfs')
        payload.chmod(0o600)
        os.replace(payload, root/'boot/void-live-initramfs.img')
    finally:
        if mounted:
            subprocess.run(['umount', str(root)], check=True)
