#!/usr/bin/env python3
"""VOID Linux whole-disk installer. Importable headless backend; destructive work requires a reviewed plan."""
import argparse
from contextlib import ExitStack
from datetime import datetime, timezone
import errno
import fcntl
import getpass
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
from zoneinfo import ZoneInfo

MINIMUM_BYTES = 16 * 1024**3
SUBVOLUMES = {'@': '/', '@home': '/home', '@snapshots': '/.snapshots',
              '@log': '/var/log', '@cache': '/var/cache'}
USER = re.compile(r'[a-z_][a-z0-9_-]{0,30}\Z')
HOST = re.compile(r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\Z')


def run(argv, *, capture=False, input=None, timeout=900):
    result = subprocess.run([str(v) for v in argv], input=input, text=True,
                            stdout=subprocess.PIPE if capture else None,
                            stderr=subprocess.PIPE if capture else None, timeout=timeout, check=False)
    if result.returncode:
        # Stdin is deliberately absent from every error and receipt.
        detail = (result.stderr or '')[-2000:] if capture else ''
        raise RuntimeError(f'{argv[0]} failed ({result.returncode}): {detail}')
    return result.stdout if capture else ''


def validate_identity(username, hostname, timezone):
    if not USER.fullmatch(username) or username in {'root', 'nobody'}:
        raise ValueError('choose a regular lowercase user name (up to 31 characters)')
    if not HOST.fullmatch(hostname):
        raise ValueError('hostname must be a lowercase DNS label')
    if timezone.startswith('/') or '..' in timezone.split('/'):
        raise ValueError('invalid timezone')
    ZoneInfo(timezone)


def validate_password(password):
    if not isinstance(password, str) or not 12 <= len(password) <= 1024 or any(c in password for c in '\n\r\x00:'):
        raise ValueError('password must have 12..1024 characters and no colon or control separators')


def flatten(node):
    yield node
    for child in node.get('children', []):
        yield from flatten(child)


def inspect_disk(disk):
    path = Path(disk)
    if not path.is_absolute() or str(path.resolve()) != disk or not stat.S_ISBLK(path.stat().st_mode):
        raise ValueError('target must be a canonical whole block device, such as /dev/vda')
    data = json.loads(run(['lsblk', '--bytes', '--json', '--tree', '--output',
        'PATH,TYPE,SIZE,RO,MOUNTPOINTS,FSTYPE,MODEL,SERIAL,MAJ:MIN', disk], capture=True))
    if len(data.get('blockdevices', [])) != 1:
        raise ValueError('ambiguous target disk')
    node = data['blockdevices'][0]
    if node['path'] != disk or node['type'] != 'disk' or node['ro'] or int(node['size']) < MINIMUM_BYTES:
        raise ValueError('target must be a writable whole disk of at least 16 GiB')
    nodes = list(flatten(node))
    if any(any(p for p in n.get('mountpoints', []) or []) for n in nodes):
        raise ValueError('target or a descendant is mounted; installation is refused')
    if any(n.get('type') != 'part' for n in nodes[1:]):
        raise ValueError('target has active mapped devices; deactivate them before continuing')
    swap = [line.split()[0] for line in Path('/proc/swaps').read_text().splitlines()[1:] if line.split()]
    if any(Path(name).resolve() in {Path(n['path']).resolve() for n in nodes} for name in swap):
        raise ValueError('target contains active swap')
    sequence = Path('/sys/dev/block') / node['maj:min'] / 'diskseq'
    return dict(path=disk, bytes=int(node['size']), model=(node.get('model') or '').strip(),
                disk_sequence=sequence.read_text().strip() if sequence.is_file() else None,
                serial=(node.get('serial') or '').strip(), device_number=node['maj:min'],
                existing_partitions=[n['path'] for n in nodes[1:]])


def make_plan(record, username, hostname, timezone):
    validate_identity(username, hostname, timezone)
    plan = dict(schema_version=1, disk=record, username=username, hostname=hostname, timezone=timezone,
        operation='ERASE WHOLE DISK: replace partition table and all existing files',
        layout=[dict(number=1, purpose='BIOS GRUB', start_mib=1, size_mib=2),
                dict(number=2, purpose='UEFI FAT32 ESP', start_mib=3, size_mib=512),
                dict(number=3, purpose='Btrfs root/home/snapshots/log/cache', start_mib=515)],
        subvolumes=SUBVOLUMES, encryption='not configured',
        limitations=['whole disk only; no dual boot or preservation of existing partitions',
                     'Linux track; does not install the independent research kernel',
                     'Secure Boot and physical hardware not certified'])
    identity = hashlib.sha256(json.dumps(plan, sort_keys=True).encode()).hexdigest()[:24]
    plan['confirmation'] = 'ERASE ' + record['path'] + ' ' + identity
    return plan


def partition_path(disk, number):
    return disk + ('p' if disk[-1].isdigit() else '') + str(number)


def root_write(root, relative, content, mode=0o644):
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_symlink():
        path.unlink()
    path.write_text(content)
    path.chmod(mode)


def boot_config(filesystem_uuid):
    options = (f'root=UUID={filesystem_uuid} rootfstype=btrfs rootflags=subvol=@ rw '
               'console=tty0 console=ttyS0,115200n8 lsm=landlock,lockdown,yama,integrity,apparmor,bpf')
    lines = ['set timeout=4', 'set default=0', 'insmod part_gpt', 'insmod btrfs',
             'serial --unit=0 --speed=115200', 'terminal_input console serial', 'terminal_output console serial']
    for title, extra in [('VOID OS', ''), ('VOID OS - recovery console', ' systemd.unit=multi-user.target')]:
        lines += [f"menuentry '{title}' {{", f' search --no-floppy --fs-uuid --set=root {filesystem_uuid}',
                  f' linux /@/boot/vmlinuz-linux-lts {options}{extra}',
                  ' initrd /@/boot/initramfs-linux-lts.img', '}']
    return '\n'.join(lines) + '\n'


def configure_target(root, plan, password):
    def chroot(*argv, **kwargs):
        return run(['arch-chroot', root, *argv], **kwargs)
    root_write(root, 'etc/hostname', plan['hostname'] + '\n')
    if (root/'etc/void-desktop').is_file():
        root_write(root, 'etc/gdm/custom.conf', '[daemon]\nAutomaticLoginEnable=False\nDefaultSession=gnome.desktop\n')
    localtime = root / 'etc/localtime'
    if localtime.exists() or localtime.is_symlink():
        localtime.unlink()
    localtime.symlink_to('/usr/share/zoneinfo/' + plan['timezone'])
    for relative in ('etc/sddm.conf.d/void-live.conf', 'etc/mkinitcpio.conf.d/void-live.conf',
                     'etc/systemd/system/multi-user.target.wants/void-qa.service',
                     'etc/systemd/system/multi-user.target.wants/void-installer.service',
                     'etc/systemd/system/void-installer.service',
                     'usr/share/applications/void-install.desktop',
                     'usr/share/applications/void-installer.desktop',
                     'etc/xdg/autostart/void-setup.desktop',
                     'etc/xdg/autostart/void-glass.desktop'):
        path = root / relative
        if path.exists() or path.is_symlink():
            path.unlink()
    root_write(root, 'etc/machine-id', '')
    for key in (root / 'etc/ssh').glob('ssh_host_*'):
        key.unlink()
    # userdel --force operates on the copied target account; it never kills live processes.
    if any(line.startswith('void:') for line in (root / 'etc/passwd').read_text().splitlines()):
        chroot('userdel', '--force', '--remove', 'void')
    chroot('useradd', '-m', '-u', '1000', '-G', 'wheel,video,audio', '-s', '/bin/bash', plan['username'])
    chroot('chpasswd', input=plan['username'] + ':' + password + '\n')
    chroot('passwd', '-l', 'root')
    root_write(root, 'etc/mkinitcpio.conf.d/void-installed.conf',
        'MODULES=(virtio_pci virtio_blk virtio_scsi btrfs)\n'
        'HOOKS=(base systemd microcode modconf keyboard block filesystems fsck)\nCOMPRESSION="zstd"\n')
    root_write(root, 'etc/sysctl.d/40-void.conf',
        'kernel.kptr_restrict=2\nkernel.dmesg_restrict=1\nfs.protected_hardlinks=1\nfs.protected_symlinks=1\n')
    chroot('mkinitcpio', '-P')
    return chroot


def remove_empty_directory(path):
    # If unmount failed, never descend into the mounted filesystem during cleanup.
    try:
        path.rmdir()
    except OSError as error:
        if error.errno not in {errno.EBUSY, errno.ENOTEMPTY, errno.ENOENT}:
            raise


def install(plan, confirmation, password):
    validate_password(password)
    validate_identity(plan['username'], plan['hostname'], plan['timezone'])
    if os.geteuid() != 0 or not Path('/etc/void-release').is_file():
        raise RuntimeError('installation requires root inside VOID Linux live media')
    if 'archisobasedir=void' not in Path('/proc/cmdline').read_text().split():
        raise RuntimeError('boot VOID live media before installing')
    source_image = Path('/run/archiso/bootmnt/void/x86_64/airootfs.sfs')
    if not source_image.is_file():
        raise RuntimeError('the mounted VOID live root image is unavailable')
    current = make_plan(inspect_disk(plan['disk']['path']), plan['username'], plan['hostname'], plan['timezone'])
    if confirmation != plan['confirmation'] or current != plan:
        raise ValueError('disk identity or plan changed; review a fresh plan and confirm its exact ERASE phrase')
    required = ['sfdisk', 'mkfs.fat', 'mkfs.btrfs', 'mount', 'umount', 'btrfs', 'arch-chroot', 'cp', 'udevadm']
    if missing := [name for name in required if not shutil.which(name)]:
        raise RuntimeError('installer dependencies unavailable: ' + ', '.join(missing))
    lockfd = os.open('/run/lock/void-installer.lock', os.O_WRONLY | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    with os.fdopen(lockfd, 'w') as lock, ExitStack() as cleanup:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        # Revalidate after taking the installer lock, immediately before disk writes.
        if inspect_disk(plan['disk']['path']) != plan['disk']:
            raise ValueError('target changed while waiting for installation lock')
        work = Path(tempfile.mkdtemp(prefix='void-installer-', dir='/run'))
        cleanup.callback(remove_empty_directory, work)
        def mount(device, target, options=None):
            target.mkdir(parents=True, exist_ok=True)
            if target.parent == work:
                cleanup.callback(remove_empty_directory, target)
            run(['mount', *(['-o', options] if options else []), device, target])
            cleanup.callback(run, ['umount', target])
        source = work / 'source'
        mount(source_image, source, 'loop,ro')
        if not (source / 'etc/void-release').is_file() or not (source / 'boot/vmlinuz-linux-lts').is_file():
            raise RuntimeError('live payload failed validation before disk modification')
        if plan['username'] != 'void' and any(
                line.partition(':')[0] == plan['username']
                for line in (source / 'etc/passwd').read_text().splitlines()):
            raise ValueError('account already exists in the live image; choose another user name')
        if inspect_disk(plan['disk']['path']) != plan['disk']:
            raise ValueError('target changed during source validation')
        started = time.monotonic()
        disk = plan['disk']['path']
        print('VOID_INSTALL:PARTITION ' + disk, flush=True)
        table = ('label: gpt\nunit: sectors\n\n'
                 'start=1MiB,size=2MiB,type=21686148-6449-6E6F-744E-656564454649,name=VOID-BIOS\n'
                 'start=3MiB,size=512MiB,type=U,name=VOID-ESP\n'
                 'start=515MiB,type=L,name=VOID-ROOT\n')
        run(['sfdisk', '--wipe', 'always', '--wipe-partitions', 'always', disk], input=table)
        run(['udevadm', 'settle', '--timeout=20'])
        esp, device = partition_path(disk, 2), partition_path(disk, 3)
        run(['mkfs.fat', '-F', '32', '-n', 'VOIDESP', esp])
        run(['mkfs.btrfs', '-f', '-L', 'VOIDROOT', device])
        top = work / 'top'
        mount(device, top, 'subvolid=5')
        for name in SUBVOLUMES:
            run(['btrfs', 'subvolume', 'create', top / name])
        target = work / 'target'
        mount(device, target, 'subvol=@,compress=zstd:1,noatime')
        for name, location in list(SUBVOLUMES.items())[1:]:
            mount(device, target / location.lstrip('/'), 'subvol=' + name + ',compress=zstd:1,noatime')
        print('VOID_INSTALL:COPY_ROOT', flush=True)
        run(['cp', '--archive', '--one-file-system', str(source) + '/.', target], timeout=1800)
        mount(esp, target / 'boot/efi', 'umask=0077')
        filesystem_uuid = run(['blkid', '-s', 'UUID', '-o', 'value', device], capture=True).strip()
        esp_uuid = run(['blkid', '-s', 'UUID', '-o', 'value', esp], capture=True).strip()
        if not re.fullmatch(r'[a-f0-9-]{36}', filesystem_uuid) or not re.fullmatch(r'[A-Fa-f0-9-]+', esp_uuid):
            raise RuntimeError('invalid filesystem UUID after formatting')
        fstab = ''.join(f'UUID={filesystem_uuid} {location} btrfs subvol={name},compress=zstd:1,noatime 0 0\n'
                        for name, location in SUBVOLUMES.items())
        root_write(target, 'etc/fstab', fstab + f'UUID={esp_uuid} /boot/efi vfat umask=0077 0 2\n')
        print('VOID_INSTALL:CONFIGURE', flush=True)
        chroot = configure_target(target, plan, password)
        password = None
        print('VOID_INSTALL:BOOTLOADERS', flush=True)
        chroot('grub-install', '--target=i386-pc', '--recheck', disk)
        chroot('grub-install', '--target=x86_64-efi', '--efi-directory=/boot/efi',
               '--bootloader-id=VOID', '--removable', '--no-nvram', '--recheck')
        root_write(target, 'boot/grub/grub.cfg', boot_config(filesystem_uuid))
        for artifact in ('boot/vmlinuz-linux-lts','boot/initramfs-linux-lts.img',
                         'boot/efi/EFI/BOOT/BOOTX64.EFI','boot/grub/i386-pc/core.img'):
            if not (target/artifact).is_file() or not (target/artifact).stat().st_size:
                raise RuntimeError('Boot artifact missing: '+artifact)
        receipt = dict(schema_version=1, recorded_utc=datetime.now(timezone.utc).isoformat(),
            state='installed_awaiting_reboot_test', plan=plan, filesystem_uuid=filesystem_uuid,
            bootloaders=['i386-pc', 'x86_64-efi fallback'], seconds=round(time.monotonic()-started, 3),
            source='VOID Linux live squashfs; upstream licenses retained',
            limitations=['no disk encryption', 'Secure Boot not verified', 'physical hardware not certified'])
        root_write(target, 'etc/void-install.json', json.dumps(receipt, indent=2) + '\n')
        run(['sync'])
        run(['btrfs', 'subvolume', 'snapshot', '-r', target, target / '.snapshots/initial'])
        run(['sync'])
    print('VOID_INSTALL:SUCCESS_REBOOT_REQUIRED', flush=True)
    return receipt


def review_installation(plan):
    disk = plan['disk']
    print('\nReview installation')
    print(f"Disk      {disk['path']}  ({disk['bytes'] / 1024**3:.1f} GiB)")
    print(f"Model     {json.dumps(disk['model'])}    Serial  {json.dumps(disk['serial'])}")
    print('Current partitions  ' + (', '.join(disk['existing_partitions']) or 'none'))
    print(f"Account   {plan['username']}@{plan['hostname']}    Time zone  {plan['timezone']}")
    print('New GPT layout')
    for entry in plan['layout']:
        size = f"{entry['size_mib']} MiB" if 'size_mib' in entry else 'remaining space'
        print(f"  {entry['number']}  {entry['purpose']}  ({size})")
    print('Disk encryption is disabled. Dual boot is unsupported.')
    print('\n' + plan['operation'])
    print(plan['confirmation'], flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['disks', 'plan', 'install', 'wizard'])
    parser.add_argument('--disk')
    parser.add_argument('--username', default='void')
    parser.add_argument('--hostname', default='void-workstation')
    parser.add_argument('--timezone', default='UTC')
    parser.add_argument('--confirm', help='exact ERASE phrase from plan; omission asks interactively')
    parser.add_argument('--password-stdin', action='store_true', help='read password on stdin; never use an argv password')
    args = parser.parse_args()
    console = args.action == 'wizard' and os.environ.get('VOID_INSTALLER_CONSOLE') == '1'
    try:
        if args.action == 'wizard':
            if args.confirm is not None or args.password_stdin or not sys.stdin.isatty():
                raise ValueError('wizard requires an interactive terminal and manual confirmation')
            print('VOID OS | Whole-disk installation')
            print('Choose an unmounted disk of at least 16 GiB. All its data will be erased.')
            print('Nothing is written until you confirm the plan and enter your password twice.')
            if console:
                print('Press Enter at the disk prompt to open the live desktop instead.')
            print(run(['lsblk', '--tree', '--output', 'PATH,TYPE,SIZE,MODEL,SERIAL,RO,MOUNTPOINTS'], capture=True))
            args.disk = input('Whole disk path (blank cancels): ').strip()
            if not args.disk:
                print('Installation cancelled. No disk changes made.')
                return
            args.username = input('New account name: ').strip()
            args.hostname = input(f'Computer name [{args.hostname}]: ').strip() or args.hostname
            args.timezone = input(f'Time zone, e.g. Asia/Tehran [{args.timezone}]: ').strip() or args.timezone
        if args.action == 'disks':
            print(run(['lsblk', '--bytes', '--json', '--tree', '--output', 'PATH,TYPE,SIZE,MODEL,SERIAL,RO,MOUNTPOINTS'], capture=True))
            return
        if not args.disk:
            raise ValueError('--disk is required')
        plan = make_plan(inspect_disk(args.disk), args.username, args.hostname, args.timezone)
        if args.action == 'wizard':
            review_installation(plan)
        else:
            print(json.dumps(plan, indent=2), flush=True)
        if args.action == 'plan':
            return
        confirmation = args.confirm
        if confirmation is None:
            confirmation = input('Type the full ERASE phrase above (blank cancels): ')
            if not confirmation and args.action == 'wizard':
                print('Installation cancelled. No disk changes made.')
                return
        if confirmation != plan['confirmation']:
            raise ValueError('confirmation does not match; no disk changes made')
        if args.password_stdin:
            password = sys.stdin.readline().removesuffix('\n')
        else:
            password = getpass.getpass('New account password (at least 12 characters): ')
            if password != getpass.getpass('Repeat password: '):
                raise ValueError('passwords do not match')
        install(plan, confirmation, password)
        if args.action == 'wizard':
            print('Installation complete. Restart and remove the boot medium to start VOID OS from disk.')
            if console:
                input('Press Enter to open the live desktop. You can restart from its power menu. ')
    except (OSError, RuntimeError, ValueError, KeyError, subprocess.TimeoutExpired, EOFError) as error:
        print(f'VOID installer: {error}', file=sys.stderr)
        if console and sys.stdin.isatty() and not isinstance(error, EOFError):
            input('Press Enter to open the live desktop and retry from Install VOID OS. ')
        parser.exit(2)


if __name__ == '__main__':
    main()
