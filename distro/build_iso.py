#!/usr/bin/env python3
"""Build a Linux live ISO on Linux storage, exporting completed artifacts to build/linux."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import uuid


ROOT = Path('/var/tmp/void-os/root.x86_64')
DEFAULT_WORK = Path('/var/tmp/void-os/image')
ISO_NAME = 'void-os-linux-x86_64-20261230.iso'


def sha256(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def export_completed(source, destination):
    """Copy and hash the artifact, then publish its complete file with an atomic rename."""
    temporary = destination.with_name('.'+destination.name+'.'+uuid.uuid4().hex+'.tmp')
    digest = hashlib.sha256()
    try:
        with source.open('rb') as incoming, temporary.open('xb') as outgoing:
            while block := incoming.read(8 * 1024 * 1024):
                outgoing.write(block)
                digest.update(block)
            outgoing.flush()
            os.fchmod(outgoing.fileno(), 0o644)
            os.fsync(outgoing.fileno())
        os.replace(temporary, destination)
    finally:
        if temporary.exists():
            temporary.unlink()
    return digest.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work-dir', type=Path, default=DEFAULT_WORK,
                        help='dedicated image staging directory on Linux storage (default: %(default)s)')
    parser.add_argument("--output-dir", type=Path, default=None)
    parser.add_argument('--compact', action='store_true',
                        help='use a new disposable staging tree and retain only the exports')
    args = parser.parse_args()
    if os.geteuid() != 0:
        parser.error('root required to preserve rootfs metadata')
    project = Path(__file__).resolve().parents[1]
    output = (args.output_dir or project/"build/linux").resolve()
    if project/"build" not in output.parents:
        parser.error("output directory must stay under this project build directory")
    root = ROOT.resolve()
    work = args.work_dir.resolve()
    protected = (project, root, root.parent/'cache')
    if work == work.parent or any(work == path or work.is_relative_to(path) or path.is_relative_to(work)
                                  for path in protected):
        parser.error('work directory must be dedicated and separate from the project, target root and bootstrap cache')
    if str(work).startswith('/mnt/'):
        parser.error('use Linux storage for image staging, rather than a Windows-mounted filesystem')
    if not (root/'etc/void-release').exists():
        parser.error('configured target root required')
    if args.compact:
        work.mkdir(mode=0o700, parents=True, exist_ok=False)
        with tempfile.TemporaryDirectory(dir=work, prefix='stage-') as staging:
            build(project, root, Path(staging), output)
    else:
        build(project, root, work, output)


def build(project, root, work, output):
    from stage_installer import stage
    stage(root, project)
    # There is deliberately no reuse option: each image rebuild reads the current root.
    iso_root = work/'iso'
    work.mkdir(parents=True, exist_ok=True)
    qa = root/'usr/lib/void/guest-qa.sh'
    qa.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(project/'distro/guest_qa.sh', qa)
    qa.chmod(0o755)
    service = root/'etc/systemd/system/void-qa.service'
    service.write_text('[Unit]\nDescription=VOID explicit QA boot\nAfter=network-online.target display-manager.service\nWants=network-online.target\nConditionKernelCommandLine=void.qa=1\n[Service]\nType=oneshot\nExecStart=/usr/lib/void/guest-qa.sh\nTimeoutStartSec=15min\n[Install]\nWantedBy=multi-user.target\n')
    wants = root/'etc/systemd/system/multi-user.target.wants'
    wants.mkdir(parents=True, exist_ok=True)
    link = wants/'void-qa.service'
    if not link.exists():
        link.symlink_to('../void-qa.service')
    resolv = root/'etc/resolv.conf'
    if resolv.exists() or resolv.is_symlink():
        resolv.unlink()
    resolv.symlink_to('/run/systemd/resolve/stub-resolv.conf')
    for directory in ('boot/grub', 'void/x86_64'):
        (iso_root/directory).mkdir(parents=True, exist_ok=True)
    shutil.copyfile(root/'boot/vmlinuz-linux-lts', iso_root/'boot/vmlinuz')
    shutil.copyfile(root/'boot/void-live-initramfs.img', iso_root/'boot/initramfs.img')
    (iso_root/'boot/grub/grub.cfg').write_text('''set timeout=4
set default=0
insmod all_video
set gfxmode=1280x800,1024x768,auto
terminal_output gfxterm
menuentry 'VOID OS - Glass Desktop (Linux LTS)' {
 linux /boot/vmlinuz archisobasedir=void archisolabel=VOID_20261230 cow_spacesize=1G console=tty0 console=ttyS0,115200n8 lsm=landlock,lockdown,yama,integrity,apparmor,bpf
 initrd /boot/initramfs.img
}
menuentry 'VOID OS - QA and recovery diagnostics' {
 linux /boot/vmlinuz archisobasedir=void archisolabel=VOID_20261230 cow_spacesize=1G console=tty0 console=ttyS0,115200n8 void.qa=1 lsm=landlock,lockdown,yama,integrity,apparmor,bpf
 initrd /boot/initramfs.img
}
''')
    squash = iso_root/'void/x86_64/airootfs.sfs'
    # Preserve mountpoint/cache directory metadata while omitting their contents.
    exclude = ['var/cache/pacman/pkg/*', 'var/cache/void-effects-build/*', 'var/log/*',
        'tmp/*', 'run/*', 'proc/*', 'sys/*', 'dev/*', 'root/.ssh/*', 'root/.bash_history',
        'etc/shadow-', 'etc/gshadow-', 'etc/ssh/ssh_host_*', 'home/*/.ssh/*',
        'home/*/.bash_history', 'usr/share/void/__pycache__/*',
        'etc/pacman.d/gnupg/private-keys-v1.d/*', 'etc/pacman.d/gnupg/openpgp-revocs.d/*',
        'etc/pacman.d/gnupg/S.gpg-agent*', 'etc/pacman.d/gnupg/S.dirmngr*',
        'etc/pacman.d/gnupg/S.keyboxd*']
    command = ['mksquashfs', str(root), str(squash), '-noappend', '-wildcards', '-processors', '2',
        '-mem', '256M', '-comp', 'zstd', '-Xcompression-level', '12', '-no-progress', '-e', *exclude]
    subprocess.run(command, check=True)
    staged_iso = work/ISO_NAME
    subprocess.run(['grub-mkrescue', '-o', str(staged_iso), str(iso_root), '--', '-volid', 'VOID_20261230'], check=True)
    # None of the public build/linux artifacts is written until image construction succeeds.
    out = output
    out.mkdir(parents=True, exist_ok=True)
    target = out/ISO_NAME
    digest = export_completed(staged_iso, target)
    artifacts = [dict(path=target.name, bytes=target.stat().st_size, sha256=digest)]
    exported_boot = out/'boot'
    exported_boot.mkdir(parents=True, exist_ok=True)
    exported_boot.chmod(0o755)
    boot_hashes = {}
    for name in ('vmlinuz', 'initramfs.img'):
        destination = exported_boot/name
        boot_digest = export_completed(iso_root/'boot'/name, destination)
        boot_hashes[name] = boot_digest
        artifacts.append(dict(path=destination.relative_to(out).as_posix(),
                              bytes=destination.stat().st_size, sha256=boot_digest))
    manifest = dict(schema_version=1, recorded_utc=datetime.now(timezone.utc).isoformat(),
        architecture='x86_64', work_directory=str(work),
        scope='Linux live image build; runtime acceptance requires separate QEMU and hardware evidence',
        artifacts=artifacts,
        squashfs=dict(path_in_iso='void/x86_64/airootfs.sfs', bytes=squash.stat().st_size, sha256=sha256(squash)),
        boot=dict(kernel_sha256=boot_hashes['vmlinuz'], initramfs_sha256=boot_hashes['initramfs.img']),
        validation=dict(boot='not_run_for_this_artifact', physical_hardware='not_tested', secure_boot='not_verified'))
    manifest_path = work/'manifest.json'
    manifest_path.write_text(json.dumps(manifest, indent=2)+'\n')
    manifest_digest = export_completed(manifest_path, out/'manifest.json')
    sums = work/'SHA256SUMS.txt'
    lines = [f"{artifact['sha256']}  {artifact['path']}" for artifact in artifacts]
    sums.write_text('\n'.join([*lines, f'{manifest_digest}  manifest.json'])+'\n')
    # Publish checksums last, after the ISO, direct-boot payloads and manifest are present.
    export_completed(sums, out/'SHA256SUMS.txt')
    print(f'Built {target} ({target.stat().st_size} bytes); staging: {work}', flush=True)


if __name__ == '__main__':
    main()
