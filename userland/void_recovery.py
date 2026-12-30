#!/usr/bin/env python3
"""Btrfs system snapshots and offline restore for a VOID Linux installation."""
import argparse
import ctypes
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
import uuid
from contextlib import ExitStack
from void_installer import inspect_disk, partition_path, remove_empty_directory, run

NAME = re.compile(r'[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}\Z')


def snapshot_name(name):
    if not NAME.fullmatch(name):
        raise ValueError('snapshot name must contain 1..64 letters, digits, underscore or hyphen')
    return name


def installed_guard():
    if os.geteuid() != 0 or not Path('/etc/void-install.json').is_file():
        raise RuntimeError('root privileges and an installed VOID Linux system are required')
    expected_uuid = json.loads(Path('/etc/void-install.json').read_text()).get('filesystem_uuid')
    if not expected_uuid or Path('/.snapshots').is_symlink():
        raise RuntimeError('invalid VOID installation receipt or snapshot directory')
    for path, subvolume in [('/', '/@'), ('/.snapshots', '/@snapshots')]:
        mounts = json.loads(run(['findmnt', '--json', '--mountpoint', path, '--output',
                                 'FSTYPE,FSROOT,UUID'], capture=True))['filesystems']
        if (len(mounts) != 1 or mounts[0].get('fstype') != 'btrfs'
                or mounts[0].get('fsroot') != subvolume or mounts[0].get('uuid') != expected_uuid):
            raise RuntimeError(f'expected {subvolume} mounted at {path} on the installed VOID filesystem')


def create(name):
    snapshot_name(name)
    installed_guard()
    target = Path('/.snapshots') / name
    if target.exists() or target.is_symlink():
        raise ValueError('snapshot already exists')
    run(['sync'])
    run(['btrfs', 'subvolume', 'snapshot', '-r', '/', target])
    run(['btrfs', 'filesystem', 'sync', '/'])
    require_readonly(target)
    return dict(snapshot=name, state='created_readonly', excluded=['home', 'logs', 'package cache', 'ESP'])


def require_readonly(target):
    if run(['btrfs', 'property', 'get', target, 'ro'], capture=True).strip() != 'ro=true':
        raise RuntimeError('expected a read-only Btrfs system snapshot')


def exchange(first, second):
    # Linux renameat2(RENAME_EXCHANGE) swaps both directory names in one filesystem operation.
    # Refuse unsupported kernels/filesystems instead of falling back to a two-rename boot gap.
    libc = ctypes.CDLL(None, use_errno=True)
    function = getattr(libc, 'renameat2', None)
    if function is None:
        raise RuntimeError('atomic rename exchange is unavailable')
    function.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint]
    function.restype = ctypes.c_int
    if function(-100, os.fsencode(first), -100, os.fsencode(second), 2) != 0:
        code = ctypes.get_errno()
        raise OSError(code, os.strerror(code))


def restore(disk, name, confirmation=None):
    snapshot_name(name)
    if os.geteuid() != 0 or 'archisobasedir=void' not in Path('/proc/cmdline').read_text().split():
        raise RuntimeError('offline restore requires root in VOID live media')
    record = inspect_disk(disk)
    token = 'RESTORE ' + disk + ' ' + name + ' ' + hashlib.sha256(json.dumps(record, sort_keys=True).encode()).hexdigest()[:24]
    if confirmation != token:
        return dict(action='restore_preview', disk=record, snapshot=name, confirmation=token,
                    effects='Atomically replace system @ with the chosen snapshot; preserve current root, home and logs')
    with ExitStack() as cleanup:
        lockfd = os.open('/run/lock/void-installer.lock', os.O_WRONLY | os.O_CREAT | os.O_NOFOLLOW, 0o600)
        lock = cleanup.enter_context(os.fdopen(lockfd, 'w'))
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if inspect_disk(disk) != record:
            raise ValueError('disk identity changed; request a fresh restore preview')
        top = Path(tempfile.mkdtemp(prefix='void-recovery-', dir='/run'))
        cleanup.callback(remove_empty_directory, top)
        run(['mount', '-o', 'subvolid=5', partition_path(disk, 3), top])
        cleanup.callback(run, ['umount', top])
        source = top / '@snapshots' / name
        if (top / '@').is_symlink() or source.parent.is_symlink():
            raise ValueError('invalid current system root or snapshot directory')
        if source.is_symlink() or not source.is_dir() or not (source / 'etc/void-install.json').is_file():
            raise ValueError('snapshot is not a VOID installed system')
        current = json.loads((top / '@' / 'etc/void-install.json').read_text())
        saved = json.loads((source / 'etc/void-install.json').read_text())
        filesystem_uuid = run(['blkid', '-s', 'UUID', '-o', 'value', partition_path(disk, 3)], capture=True).strip()
        if current['filesystem_uuid'] != filesystem_uuid or saved['filesystem_uuid'] != filesystem_uuid:
            raise ValueError('snapshot does not belong to this filesystem')
        # Both root paths must be genuine subvolumes, not normal directories or symlinks.
        run(['btrfs', 'subvolume', 'show', source], capture=True)
        require_readonly(source)
        run(['btrfs', 'subvolume', 'show', top / '@'], capture=True)
        staged = top / ('@before-restore-' + uuid.uuid4().hex)
        run(['btrfs', 'subvolume', 'snapshot', source, staged])
        run(['btrfs', 'filesystem', 'sync', top])
        exchange(staged, top / '@')
        run(['btrfs', 'filesystem', 'sync', top])
        return dict(action='restored_reboot_required', snapshot=name, preserved_previous_root=staged.name,
                    limits='ESP is not restored; home/log/cache subvolumes are preserved')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['list', 'create', 'restore'])
    parser.add_argument('name', nargs='?')
    parser.add_argument('--disk')
    parser.add_argument('--confirm')
    args = parser.parse_args()
    try:
        if args.action == 'list':
            installed_guard()
            print(run(['btrfs', 'subvolume', 'list', '-s', '/.snapshots'], capture=True))
        elif args.action == 'create':
            print(json.dumps(create(args.name or ''), indent=2))
        else:
            if not args.disk:
                raise ValueError('--disk required')
            print(json.dumps(restore(args.disk, args.name or '', args.confirm), indent=2))
    except (OSError, ValueError, RuntimeError, KeyError) as error:
        parser.exit(2, f'VOID recovery: {error}\n')


if __name__ == '__main__':
    main()
