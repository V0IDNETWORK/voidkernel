#!/usr/bin/env python3
"""Check local VOID media, source and installation evidence offline. Never publishes.

On Linux with xorriso and squashfs-tools, pass --iso and --report. Keep the
builder's SHA256SUMS.txt and manifest.json alongside the ISO. A successful check
still requires separate signature, package licensing and hardware review.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
DESKTOP = {'desktop_wayland', 'idle_and_command_launch_measurements',
           'network_address_and_route', 'dns', 'https', 'package_inventory_integrity',
           'package_signature_policy', 'package_manager_doctor', 'firewall',
           'python_runtime', 'compiler_and_program_execution', 'visible_firefox_verified_https'}
PHASES = {
    'install': ('bios', True, {'live_wayland', 'whole_disk_install'}),
    'installed': ('bios', False, DESKTOP | {'installed_account_isolation',
                  'package_install_run_update_remove', 'profile_and_collection_lifecycle',
                  'snapshot_capture_and_independence'}),
    'restore': ('uefi', True, {'offline_restore'}),
    'recovered': ('uefi', False, DESKTOP | {'restored_system_boot_and_file'}),
}


class GateError(Exception):
    pass


def require(ok, reason):
    if not ok:
        raise GateError(reason)


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def command(*args):
    return subprocess.check_output(args, cwd=ROOT, stderr=subprocess.PIPE, timeout=120)


def verify_artifacts(iso, actual):
    folder = iso.parent
    sums = (folder / 'SHA256SUMS.txt').read_text(encoding='utf-8').splitlines()
    manifest_path = folder / 'manifest.json'
    metadata = json.loads(manifest_path.read_bytes())
    require(metadata['schema_version'] == 1 and metadata['architecture'] == 'x86_64',
            'Unexpected build manifest schema or architecture')
    files = {iso.name: actual, 'boot/vmlinuz': digest(folder/'boot/vmlinuz'),
             'boot/initramfs.img': digest(folder/'boot/initramfs.img')}
    expected = [f'{sha}  {name}' for name, sha in files.items()]
    expected.append(f'{digest(manifest_path)}  manifest.json')
    require(sorted(sums) == sorted(expected), 'Export checksum mismatch or incomplete file list')
    records = metadata['artifacts']
    require(len(records) == len(files) and {r['path'] for r in records} == files.keys(),
            'Incomplete or ambiguous artifact manifest')
    for item in records:
        name = item['path']
        require(item['sha256'] == files[name] and item['bytes'] == (folder/name).stat().st_size,
                'Export size or hash does not match build manifest')


def recovery_target(*reports):
    for report in reports:
        if not report:
            continue
        for phase in report['phases']:
            if phase['phase'] != 'installed':
                continue
            require(phase['passed'] is True, 'Failed installed phase cannot supply recovery target')
            matches = [check['detail'] for check in phase['guest']['checks']
                       if check['name'] == 'failed_upgrade_recovery_point' and check['status'] == 'PASS']
            require(len(matches) == 1, 'Missing or ambiguous recovery point')
            detail = matches[0]
            name = detail.get('snapshot')
            require(isinstance(name, str) and re.fullmatch('pre-update-[0-9a-f]{32}', name) and
                    all(detail.get(k) is True for k in ('pacman_failed','inventory_preserved','retry_blocked')),
                    'Unverified recovery point')
            return name
    raise GateError('No installed phase with recovery evidence')


def verify_report(report, actual):
    require(type(report['schema_version']) is int and report['schema_version'] in (1, 2) and
            report['mode'] == 'install' and
            report['passed'] is True and 'resumed_from' not in report and 'error' not in report,
            'A successful fresh installation run is required')
    require(report['iso_sha256'] == actual, 'QEMU ran different ISO bytes')
    require([p['phase'] for p in report['phases']] == list(PHASES), 'Incomplete phase sequence')
    for phase in report['phases']:
        name = phase['phase']
        firmware, live, required = PHASES[name]
        if report['schema_version'] == 2 and name == 'installed':
            required = required | {'failed_upgrade_recovery_point', 'on_demand_control_center_cost'}
        guest = phase['guest']
        require(phase['firmware'] == firmware and phase['live_iso_attached'] is live and
                ('-cdrom' in phase['qemu_command']) == live and phase['passed'] is True and
                phase['exit_code'] == 0 and phase['reboot_requested_and_vm_reset'] is True and
                guest['phase'] == name and guest['passed'] is True, f'Invalid boot evidence for {name}')
        checks = guest['checks']
        names = {c['name'] for c in checks}
        require(required <= names and len(names) == len(checks) and
                all(c['status'] == 'PASS' for c in checks), f'Missing or failed checks in {name}')
        if report['schema_version'] == 2:
            details = {c['name']: c.get('detail') for c in checks}
            if name == 'restore':
                require(details['offline_restore']['snapshot'] == recovery_target(report),
                        'Restored snapshot differs from the failed upgrade recovery point')
            elif name == 'recovered':
                require(all(details['restored_system_boot_and_file'].get(k) is True for k in
                            ('package_database_ok', 'restored_file', 'live_kernel_commandline_absent')),
                        'Missing recovered system evidence')


def private(path):
    p = Path(path.lower())
    return (bool({'.ssh', '.gnupg', '.aws', '.git'} & set(p.parts)) or
            p.name.startswith(('codex-session-', '.env.', 'ssh_host_')) or
            p.name in {'.env', '.netrc', '.git-credentials', 'login-secret', 'id_ed25519', 'id_rsa'} or
            p.suffix in {'.key', '.p12', '.pfx', '.pem', '.qcow2'})


def verify_sources(iso):
    # xorriso supplies the 2048-byte block offset. Reject multiple extents.
    # unsquashfs reads only metadata and the source inventory, without mounting.
    fs = '/void/x86_64/airootfs.sfs'
    table = command('xorriso', '-indev', str(iso), '-find', fs, '-exec', 'report_lba', '--')
    matches = re.findall(rb'^File data lba:\s*0\s*,\s*(\d+)\s*,', table, re.M)
    require(len(matches) == 1 and table.count(b'File data lba:') == 1, 'Expected one SquashFS extent')
    options = ('unsquashfs', '-processors', '1', '-o', str(int(matches[0]) * 2048))
    manifest = json.loads(command(*options, '-cat', str(iso), 'usr/share/void/source-manifest.json'))
    files = manifest['files']
    expected = {f['path']: f['sha256'] for f in files}
    require(manifest['schema_version'] == 1 and len(expected) == len(files) and expected,
            'Source manifest is empty, ambiguous or unsupported')
    require(not any(map(private, expected)), 'Private file name in embedded source inventory')
    listing = command(*options, '-ls', str(iso)).decode('utf-8').splitlines()
    paths = [s.removeprefix('squashfs-root/') for s in listing if s.startswith('squashfs-root/')]
    require('usr/share/void/source-manifest.json' in paths, 'Missing ISO file inventory')
    for path in paths:
        # The base image contains an empty root/.ssh directory. Every entry within it is still rejected.
        if path != 'root/.ssh' and path.startswith(('usr/share/void/', 'root/', 'home/', 'etc/ssh/')):
            require(not private(path), 'Private file name in image')
        require(not path.startswith(('etc/pacman.d/gnupg/private-keys-v1.d/',
                                     'etc/pacman.d/gnupg/openpgp-revocs.d/')),
                'Pacman signing material in image')
    git = ('git', '--no-optional-locks')
    commit = command(*git, 'rev-parse', 'HEAD').decode().strip()
    require(manifest['commit'] == commit, 'Source commit differs from ISO')
    tracked = set(command(*git, 'ls-tree', '-r', '--name-only', '-z', 'HEAD').decode().split('\0')) - {''}
    require(not any(map(private, tracked)), 'Private file name in Git tree')
    require(not command(*git, 'status', '--porcelain', '--untracked-files=all'),
            'Git checkout contains uncommitted or untracked changes')
    require(tracked == expected.keys(), 'Git and ISO source file lists differ')
    for name in tracked:
        path = ROOT / name
        require(path.resolve() == path and path.is_file() and digest(path) == expected[name],
                'Source file differs from embedded inventory or is a symlink')
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--iso', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args()
    iso = args.iso.resolve()
    try:
        actual = digest(iso)
    except OSError:
        raise SystemExit('FAIL cannot read ISO')
    print('ISO SHA256', actual)
    failures = 0
    for title, check in [('artifacts', lambda: verify_artifacts(iso, actual)),
                         ('acceptance', lambda: verify_report(json.loads(args.report.read_bytes()), actual)),
                         ('provenance and private filenames', lambda: verify_sources(iso))]:
        try:
            check()
            print('PASS', title)
        except (GateError, OSError, ValueError, KeyError, TypeError, AttributeError,
                subprocess.SubprocessError) as exc:
            # Never echo report data, source contents or guest credentials.
            print('FAIL', title, str(exc) if isinstance(exc, GateError) else type(exc).__name__)
            failures += 1
    print('Offline checks only. Review signing, third-party licensing and hardware separately.')
    raise SystemExit(int(bool(failures)))


if __name__ == '__main__':
    main()
