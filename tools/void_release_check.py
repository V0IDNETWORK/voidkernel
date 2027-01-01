#!/usr/bin/env python3
"""Check local VOID media, source and installation evidence offline. Never publishes.

On Linux with xorriso and squashfs-tools, pass --iso and --report. Keep the
builder's SHA256SUMS.txt and manifest.json alongside the ISO. A successful check
still requires separate signature, package licensing and hardware review.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import statistics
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


def verify_boot_command(invocation, firmware, live, iso):
    require(isinstance(invocation, list) and invocation and
            all(isinstance(argument, str) for argument in invocation) and
            Path(invocation[0]).name == 'qemu-system-x86_64', 'Expected a QEMU argument list')
    singleton = {'-machine': 'q35', '-accel': 'kvm', '-cpu': 'host', '-smp': '2',
                 '-display': 'none', '-monitor': 'none',
                 '-nic': 'user,model=virtio-net-pci', '-boot': 'order=d' if live else 'order=c'}
    allowed = set(singleton) | {'-m', '-serial', '-qmp', '-drive', '-device', '-cdrom'}
    options = {}
    index = 1
    while index < len(invocation):
        flag = invocation[index]
        if flag == '-no-reboot':
            value = ''
            index += 1
        else:
            require(flag in allowed and index + 1 < len(invocation),
                    'Unsupported or incomplete QEMU option')
            value = invocation[index + 1]
            require(value and not value.startswith('-'), 'Missing QEMU option value')
            index += 2
        options.setdefault(flag, []).append(value)
    require(all(options.get(flag) == [value] for flag, value in singleton.items()) and
            options.get('-no-reboot') == [''], 'Contradictory QEMU boot configuration')
    require(all(len(options.get(flag, [])) == 1 for flag in ('-m', '-serial', '-qmp')) and
            options['-m'][0].isdigit() and int(options['-m'][0]) > 0,
            'Missing or ambiguous QEMU runtime configuration')
    require(options.get('-cdrom', []) == ([iso] if live else []), 'QEMU media differs from tested ISO')
    devices = ['virtio-gpu-pci', 'qemu-xhci', 'usb-tablet',
               'virtio-blk-pci,drive=target_disk,serial=VOID_ACCEPTANCE',
               'virtio-scsi-pci,id=qa_scsi', 'scsi-cd,drive=qa_seed,bus=qa_scsi.0']
    require(options.get('-device') == devices, 'Unsupported QEMU device configuration')
    drives = options.get('-drive', [])
    require(len(drives) == (4 if firmware == 'uefi' else 2), 'Unexpected QEMU storage or firmware')
    require(re.fullmatch(r'file=/[^,]+[.]qcow2,if=none,id=target_disk,format=qcow2', drives[0]) and
            re.fullmatch(r'file=/[^,]+/qa-seed[.]iso,if=none,id=qa_seed,media=cdrom,format=raw,readonly=on', drives[1]),
            'Only the acceptance disk and read-only QA seed are supported')
    if firmware == 'uefi':
        require(drives[2] == 'if=pflash,format=raw,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M.fd' and
                re.fullmatch(r'if=pflash,format=raw,file=/[^,]+/vars[.]fd', drives[3]),
                'Missing or contradictory UEFI firmware evidence')
    return drives[0].split(',', 1)[0].removeprefix('file=')


def measurement_number(value):
    if type(value) not in (int, float) or value < 0:
        return False
    try:
        return math.isfinite(value)
    except OverflowError:
        return False


def verify_measurements(detail):
    require(isinstance(detail, dict), 'Missing measurement record')
    samples = detail.get('samples')
    require(isinstance(samples, list) and len(samples) == 10, 'Missing idle samples')
    for sample in samples:
        require(isinstance(sample, dict) and measurement_number(sample.get('cpu_percent')) and
                sample['cpu_percent'] <= 100 and
                type(sample.get('memory_used_bytes')) is int and
                type(sample.get('memory_total_bytes')) is int and
                0 <= sample['memory_used_bytes'] <= sample['memory_total_bytes'] and
                0 < sample['memory_total_bytes'] < 2**64, 'Invalid idle sample')
    require(measurement_number(detail.get('cpu_mean_percent')) and detail['cpu_mean_percent'] <= 100 and
            measurement_number(detail.get('memory_used_median_bytes')) and
            measurement_number(detail.get('uptime_seconds')), 'Invalid measurement summary')
    require(math.isclose(detail['cpu_mean_percent'], statistics.mean(
                sample['cpu_percent'] for sample in samples), rel_tol=1e-9, abs_tol=1e-7) and
            math.isclose(detail['memory_used_median_bytes'], statistics.median(
                sample['memory_used_bytes'] for sample in samples), rel_tol=1e-9, abs_tol=1e-7),
            'Measurement summary contradicts samples')
    launches = detail.get('command_launch')
    require(isinstance(launches, dict) and set(launches) == {'true', 'python', 'shell'},
            'Missing command launch measurements')
    for launch in launches.values():
        require(isinstance(launch, dict) and measurement_number(launch.get('median_ms')) and
                isinstance(launch.get('samples_ms'), list) and len(launch['samples_ms']) == 7 and
                all(measurement_number(value) for value in launch['samples_ms']),
                'Invalid command launch measurements')
        require(math.isclose(launch['median_ms'], statistics.median(launch['samples_ms']),
                             rel_tol=1e-9, abs_tol=1e-7), 'Command launch median contradicts samples')


def verify_report(report, actual):
    require(type(report['schema_version']) is int and report['schema_version'] == 2 and
            report['mode'] == 'install' and
            report['passed'] is True and 'resumed_from' not in report and 'error' not in report,
            'A successful fresh installation run is required')
    require(report['iso_sha256'] == actual, 'QEMU ran different ISO bytes')
    require(isinstance(report.get('iso'), str) and report['iso'], 'Missing tested ISO path')
    require([p['phase'] for p in report['phases']] == list(PHASES), 'Incomplete phase sequence')
    targets = {}
    for phase in report['phases']:
        name = phase['phase']
        firmware, live, required = PHASES[name]
        if name == 'installed':
            required = required | {'failed_upgrade_recovery_point', 'on_demand_control_center_cost'}
        guest = phase['guest']
        invocation = phase['qemu_command']
        require(isinstance(invocation, list) and invocation and
                all(isinstance(argument, str) for argument in invocation) and
                Path(invocation[0]).name == 'qemu-system-x86_64',
                f'Expected a QEMU argument list for {name}')
        require(phase['firmware'] == firmware and phase['live_iso_attached'] is live and
                invocation.count('-cdrom') == int(live) and phase['passed'] is True and
                type(phase['exit_code']) is int and phase['exit_code'] == 0 and
                phase['reboot_requested_and_vm_reset'] is True and
                guest['phase'] == name and guest['passed'] is True, f'Invalid boot evidence for {name}')
        if live:
            media = invocation.index('-cdrom') + 1
            require(media < len(invocation) and invocation[media] == report['iso'],
                    f'QEMU media differs from the tested ISO path for {name}')
        targets[name] = verify_boot_command(invocation, firmware, live, report['iso'])
        checks = guest['checks']
        names = {c['name'] for c in checks}
        require(required <= names and len(names) == len(checks) and
                all(c['status'] == 'PASS' for c in checks), f'Missing or failed checks in {name}')
        for check in checks:
            detail = check.get('detail')
            require('error' not in check and isinstance(detail, (dict, list, str)) and detail and
                    (not isinstance(detail, dict) or
                     ('error' not in detail and detail.get('passed', True) is True)),
                    f'Missing or contradictory check detail in {name}')
        details = {c['name']: c['detail'] for c in checks}
        if name in {'installed', 'recovered'}:
            verify_measurements(details['idle_and_command_launch_measurements'])
        if name == 'installed':
            isolation = details['installed_account_isolation']
            require(isinstance(isolation, dict) and
                    all(isolation.get(key) is True for key in
                        ('live_account_removed', 'root_locked', 'graphical_login_required')),
                    'Missing installed account isolation evidence')
            lifecycle = details['package_install_run_update_remove']
            require(isinstance(lifecycle, dict) and lifecycle.get('package') == 'tree',
                    'Missing package lifecycle evidence')
            operations = lifecycle.get('operations')
            require(isinstance(operations, list) and len(operations) == 3 and
                    all(isinstance(operation, dict) for operation in operations) and
                    [operation.get('action') for operation in operations] == ['install', 'update', 'remove'] and
                    all(type(operation.get('exit_code')) is int and operation['exit_code'] == 0
                        for operation in operations), 'Invalid package lifecycle results')
            cost = details['on_demand_control_center_cost']
            require(isinstance(cost, dict), 'Missing Control Center cost evidence')
            verify_measurements(cost.get('idle'))
            verify_measurements(cost.get('control_center_running'))
        if report['schema_version'] == 2:
            details = {c['name']: c.get('detail') for c in checks}
            if name == 'restore':
                require(details['offline_restore']['snapshot'] == recovery_target(report),
                        'Restored snapshot differs from the failed upgrade recovery point')
            elif name == 'recovered':
                require(all(details['restored_system_boot_and_file'].get(k) is True for k in
                            ('package_database_ok', 'restored_file', 'live_kernel_commandline_absent')),
                        'Missing recovered system evidence')
    require(targets['install'] == targets['installed'] and targets['restore'] == targets['recovered'],
            'Installation or restoration booted a different virtual disk')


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
