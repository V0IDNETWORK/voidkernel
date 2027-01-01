#!/usr/bin/env python3
"""Explicit local QEMU acceptance probes, read from a read-only QA seed. Never shipped as a startup service."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import pwd
import re
import socket
import statistics
import subprocess
import sys
import time
import urllib.request

sys.path.insert(0, '/usr/share/void')


def command(argv, timeout=90):
    result = subprocess.run(argv, text=True, capture_output=True, timeout=timeout, check=False)
    if result.returncode:
        raise RuntimeError('command failed: '+str(argv[:2])+' '+result.stderr[-1500:])
    return result.stdout


def qa_disk():
    vendor = Path('/sys/class/dmi/id/sys_vendor').read_text().strip()
    if vendor not in {'QEMU', 'Bochs'}:
        raise RuntimeError('automated destructive QA only runs on a QEMU guest')
    serial = command(['lsblk', '-dn', '-o', 'SERIAL', '/dev/vda']).strip()
    if serial != 'VOID_ACCEPTANCE':
        raise RuntimeError('the uniquely designated acceptance disk is missing')
    return '/dev/vda'


def desktop(username):
    account = pwd.getpwnam(username)
    runtime = Path('/run/user')/str(account.pw_uid)
    marker = Path('/etc/void-desktop')
    gnome = marker.is_file() and marker.read_text().strip() == 'gnome'
    processes = ('gnome-shell',) if gnome else ('kwin_wayland', 'plasmashell')
    deadline = time.monotonic()+150
    while time.monotonic() < deadline:
        sockets = [p.name for p in runtime.glob('wayland-*') if p.is_socket()]
        if sockets and all(subprocess.run(['pgrep', '-u', str(account.pw_uid), '-x', name],
                                          stdout=subprocess.DEVNULL).returncode == 0
                           for name in processes):
            break
        time.sleep(2)
    if not sockets:
        raise RuntimeError('Wayland session socket unavailable')
    for process in processes:
        command(['pgrep', '-u', str(account.pw_uid), '-x', process])
    sessions = json.loads(command(['loginctl', 'list-sessions', '--json=short']))
    matching = [s for s in sessions if str(s.get('uid')) == str(account.pw_uid)]
    types = [command(['loginctl', 'show-session', s['session'], '-p', 'Type', '--value']).strip() for s in matching]
    if 'wayland' not in types:
        raise RuntimeError('no real Wayland login session')
    return dict(user=username, compositor='mutter' if gnome else 'kwin_wayland',
                shell='gnome-shell' if gnome else 'plasmashell', session_types=types, wayland_sockets=sockets)


def metrics():
    def cpu():
        values = list(map(int, Path('/proc/stat').read_text().splitlines()[0].split()[1:9]))
        return sum(values), sum(values[3:5])
    samples = []
    for _ in range(10):
        before = cpu()
        time.sleep(1)
        after = cpu()
        memory = {line.split(':')[0]:int(line.split()[1])*1024 for line in Path('/proc/meminfo').read_text().splitlines()}
        samples.append(dict(cpu_percent=100*(1-(after[1]-before[1])/max(1,after[0]-before[0])),
            memory_used_bytes=memory['MemTotal']-memory['MemAvailable'], memory_total_bytes=memory['MemTotal']))
    launches = {}
    for name, argv in {'true':['true'], 'python':['python3', '-c', 'pass'], 'shell':['bash', '-c', 'true']}.items():
        timings = []
        for _ in range(7):
            start = time.monotonic_ns()
            command(argv)
            timings.append((time.monotonic_ns()-start)/1000000)
        launches[name] = dict(median_ms=statistics.median(timings), samples_ms=timings)
    return dict(scope='10 one-second samples after desktop settling; not a Kali/Arch comparison',
        samples=samples, cpu_mean_percent=statistics.mean(s['cpu_percent'] for s in samples),
        memory_used_median_bytes=statistics.median(s['memory_used_bytes'] for s in samples),
        command_launch=launches, uptime_seconds=float(Path('/proc/uptime').read_text().split()[0]))


def failed_upgrade():
    """Withhold networking from one real Pacman invocation in the disposable VM."""
    qa_disk()
    journal = Path('/var/lib/void-vpm')
    previous = set(journal.glob('*.json'))
    snapshots = set(Path('/.snapshots').glob('pre-update-*'))
    packages = command(['pacman', '-Q'])
    probe = Path('/etc/void-recovery-probe')
    probe.write_text('before failed upgrade\n')
    result = subprocess.run(['unshare', '--net', '--', 'vpk', 'upgrade'], input='y\n'*8,
                            text=True, capture_output=True, timeout=240, check=False)
    new = set(journal.glob('*.json')) - previous
    if result.returncode != 2 or len(new) != 1:
        raise RuntimeError('expected one failed offline upgrade transaction')
    record = json.loads(new.pop().read_text())
    name = record['rollback']['snapshot']
    snapshot = Path('/.snapshots') / name
    if (record['state'] != 'failed' or not record['recovery_required'] or record['action'] != 'upgrade'
            or record['error'] != 'command failed: pacman' or not re.fullmatch('pre-update-[0-9a-f]{32}', name)
            or set(Path('/.snapshots').glob('pre-update-*')) - snapshots != {snapshot}
            or command(['btrfs','property','get',str(snapshot),'ro']).strip() != 'ro=true'
            or command(['pacman', '-Q']) != packages
            or (snapshot/'etc/void-recovery-probe').read_bytes() != probe.read_bytes()):
        raise RuntimeError('offline failure did not preserve the expected state')
    probe.write_text('after failed upgrade\n')
    retry = subprocess.run(['vpk', 'update'], input='', text=True, capture_output=True, timeout=90, check=False)
    if (retry.returncode != 2 or 'requires reconciliation' not in retry.stderr
            or set(Path('/.snapshots').glob('pre-update-*')) != snapshots | {snapshot}
            or json.loads(command(['vpk','doctor']))['native_recovery_required'] != [record['id']]):
        raise RuntimeError('follow-up changes were not blocked')
    return dict(snapshot=name, pacman_failed=True, inventory_preserved=True, retry_blocked=True)


def applications(username):
    runtime = Path('/run/user')/str(pwd.getpwnam(username).pw_uid)
    sockets = [entry.name for entry in runtime.glob('wayland-*') if entry.is_socket()]
    if not sockets:
        raise RuntimeError('application journey requires a real Wayland session')
    output = command(['runuser', '-u', username, '--', 'env', 'XDG_SESSION_TYPE=wayland',
        'XDG_RUNTIME_DIR='+str(runtime), 'WAYLAND_DISPLAY='+sockets[0],
        'DBUS_SESSION_BUS_ADDRESS=unix:path='+str(runtime/'bus'),
        'python3', '-u', '/run/void-qa-seed/application_acceptance.py'], timeout=180)
    for line in output.splitlines():
        if line.startswith('VOID_QA:ARTIFACT '):
            print(line, flush=True)
    return json.loads(next(line for line in reversed(output.splitlines()) if line.startswith('{')))


def main():
    phase = sys.argv[1]
    report = dict(phase=phase, recorded_utc=datetime.now(timezone.utc).isoformat(), checks=[], passed=False)
    def check(name, operation):
        start = time.monotonic()
        print('VOID_QA:BEGIN '+name, flush=True)
        try:
            detail = operation()
            report['checks'].append(dict(name=name, status='PASS', seconds=round(time.monotonic()-start,3), detail=detail))
            print('VOID_QA:PASS '+name, flush=True)
            return detail
        except Exception as error:
            report['checks'].append(dict(name=name, status='FAIL', seconds=round(time.monotonic()-start,3), error=str(error)))
            print('VOID_QA:FAIL '+name+' '+str(error), flush=True)
            return None
    if os.geteuid() != 0 or not Path('/etc/void-release').is_file():
        raise RuntimeError('root in VOID Linux guest required')
    username = 'void' if phase in {'baseline','install','restore'} else 'voidqa'
    if phase == 'install':
        import void_installer
        disk = qa_disk()
        record = void_installer.inspect_disk(disk)
        if record['existing_partitions']:
            raise RuntimeError('automatic installation requires a fresh empty disk')
        plan = void_installer.make_plan(record, 'voidqa', 'void-acceptance', 'UTC')
        print('VOID_QA:REVIEWED_INSTALL_PLAN '+json.dumps(plan), flush=True)
        print('VOID_QA:PASSWORD_INPUT', flush=True)
        password = sys.stdin.readline().removesuffix('\n')
        check('live_wayland', lambda:desktop(username))
        check('live_graphical_applications', lambda:applications(username))
        check('whole_disk_install', lambda:void_installer.install(plan, plan['confirmation'], password))
        password = None
    elif phase == 'restore':
        import void_recovery
        disk = qa_disk()
        snapshot = sys.argv[2]
        if not re.fullmatch('pre-update-[0-9a-f]{32}', snapshot):
            raise RuntimeError('expected the failed upgrade snapshot from this run')
        preview = void_recovery.restore(disk, snapshot)
        print('VOID_QA:REVIEWED_RESTORE_PLAN '+json.dumps(preview), flush=True)
        check('offline_restore', lambda:void_recovery.restore(disk, snapshot, preview['confirmation']))
    else:
        check('desktop_wayland', lambda:desktop(username))
        check('graphical_applications', lambda:applications(username))
        time.sleep(20)
        check('idle_and_command_launch_measurements', metrics)
        if phase == 'installed':
            def control_center_cost():
                import signal
                uid = pwd.getpwnam(username).pw_uid
                runtime = Path('/run/user')/str(uid)
                sockets = [p.name for p in runtime.glob('wayland-*') if p.is_socket()]
                before = metrics()
                process = subprocess.Popen(['runuser','-u',username,'--','env',
                    'XDG_SESSION_TYPE=wayland','XDG_RUNTIME_DIR='+str(runtime),'WAYLAND_DISPLAY='+sockets[0],
                    'DBUS_SESSION_BUS_ADDRESS=unix:path='+str(runtime/'bus'),'void-glass'],
                    stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
                try:
                    time.sleep(15)
                    if process.poll() is not None:
                        raise RuntimeError('control center did not stay running')
                    print('VOID_QA:CONTROL_READY', flush=True)
                    during = metrics()
                finally:
                    if process.poll() is None:
                        os.killpg(process.pid,signal.SIGTERM)
                        try:
                            process.wait(timeout=10)
                        except subprocess.TimeoutExpired:
                            os.killpg(process.pid,signal.SIGKILL)
                            process.wait(timeout=5)
                return dict(scope='same running guest; on-demand application before/while-open samples; no cross-OS superiority claim',
                    idle=before,control_center_running=during,
                    memory_difference_bytes=during['memory_used_median_bytes']-before['memory_used_median_bytes'],
                    cpu_difference_percentage_points=during['cpu_mean_percent']-before['cpu_mean_percent'])
            check('on_demand_control_center_cost', control_center_cost)
        def addresses():
            data = json.loads(command(['ip', '-j', 'address']))
            if not any(a['family']=='inet' for n in data if n['ifname']!='lo' for a in n.get('addr_info', [])):
                raise RuntimeError('no non-loopback IPv4 address')
            routes = json.loads(command(['ip', '-j', 'route']))
            if not any(r.get('dst')=='default' for r in routes):
                raise RuntimeError('no default route')
            return dict(addresses=data, routes=routes)
        check('network_address_and_route', addresses)
        check('dns', lambda:socket.getaddrinfo('example.com', 443))
        def https():
            with urllib.request.urlopen('https://example.com/', timeout=45) as response:
                data = response.read(512*1024)
                if response.status != 200 or b'Example Domain' not in data:
                    raise RuntimeError('unexpected HTTPS response')
                return dict(status=response.status, url=response.url, certificate_verification=True)
        check('https', https)
        shell_package = 'gnome-shell' if Path('/etc/void-desktop').is_file() else 'kwin'
        check('package_inventory_integrity', lambda:command(['pacman','-Qk','linux-lts',shell_package,'python','gcc','nftables']))
        import vpm
        check('package_signature_policy', vpm.signature_guard)
        check('package_manager_doctor', lambda:command(['vpk','doctor']) if Path('/usr/bin/vpk').exists() else command(['vpm','doctor']))
        def firewall():
            rules = json.loads(command(['nft','-j','list','table','inet','void_filter']))['nftables']
            policies = {e['chain']['hook']:e['chain'].get('policy') for e in rules
                        if 'chain' in e and 'hook' in e['chain']}
            if any(policies.get(k) != 'drop' for k in ('input','forward')):
                raise RuntimeError('missing default drop policy')
            return policies
        check('firewall', firewall)
        check('python_runtime', lambda:command(['python3','-c','import ssl; assert sum(range(10)) == 45; print(ssl.OPENSSL_VERSION)']))
        def c_program():
            Path('/tmp/void-acceptance.c').write_text('#include <stdio.h>\nint main(void){puts("VOID compiler acceptance");return 0;}\n')
            command(['gcc','/tmp/void-acceptance.c','-o','/tmp/void-acceptance-app'])
            if command(['/tmp/void-acceptance-app']).strip() != 'VOID compiler acceptance':
                raise RuntimeError('unexpected program output')
            return 'compiled and executed C in the running guest'
        check('compiler_and_program_execution', c_program)
        def browser_https():
            uid = pwd.getpwnam(username).pw_uid
            runtime = Path('/run/user')/str(uid)
            sockets = [p.name for p in runtime.glob('wayland-*') if p.is_socket()]
            if not sockets:
                raise RuntimeError('no Wayland session for Firefox')
            output = command(['runuser', '-u', username, '--', 'env',
                'XDG_RUNTIME_DIR='+str(runtime), 'WAYLAND_DISPLAY='+sockets[0],
                'DBUS_SESSION_BUS_ADDRESS=unix:path='+str(runtime/'bus'), 'MOZ_ENABLE_WAYLAND=1',
                'python3', '-u', '/run/void-qa-seed/firefox_acceptance.py'], timeout=180)
            for line in output.splitlines():
                if line.startswith('VOID_QA:ARTIFACT '):
                    print(line, flush=True)
            return json.loads(next(line for line in reversed(output.splitlines()) if line.startswith('{')))
        check('visible_firefox_verified_https', browser_https)
        if phase == 'installed':
            def account_isolation():
                if Path('/etc/sddm.conf.d/void-live.conf').exists():
                    raise RuntimeError('live autologin survived installation')
                gdm = Path('/etc/gdm/custom.conf')
                if gdm.is_file() and re.search(r'^\s*AutomaticLoginEnable\s*=\s*True\s*$', gdm.read_text(), re.M | re.I):
                    raise RuntimeError('GDM live autologin survived installation')
                share = Path('/usr/share/void')
                for entry in [share, *share.rglob('*')]:
                    metadata = entry.lstat()
                    if entry.is_symlink() or metadata.st_uid != 0 or metadata.st_mode & 0o022:
                        raise RuntimeError('unsafe installed userland permissions')
                shadow = Path('/etc/shadow').read_text().splitlines()
                if not next(s for s in shadow if s.startswith('root:')).split(':')[1].startswith('!'):
                    raise RuntimeError('root account is not locked')
                if any(s.startswith('void:') for s in shadow):
                    raise RuntimeError('known live account survived installation')
                return dict(account=username, live_account_removed=True, root_locked=True, graphical_login_required=True)
            check('installed_account_isolation', account_isolation)
            def package_lifecycle():
                query = subprocess.run(['pacman','-Qq','tree'],capture_output=True,text=True,check=False)
                if query.returncode == 0:
                    raise RuntimeError('lifecycle probe requires tree to be absent initially')
                records = []
                versions = command(['pacman','-Q','linux-lts','pacman']).splitlines()
                previous = set(Path('/.snapshots').glob('pre-update-*'))
                for action in ('install','update','remove'):
                    argv = ['vpk',action]+(['tree'] if action != 'update' else [])
                    start = time.monotonic()
                    result = subprocess.run(argv,input='y\n'*8,text=True,capture_output=True,timeout=600,check=False)
                    if result.returncode:
                        raise RuntimeError('vpk '+action+' failed: '+(result.stderr+result.stdout)[-2000:])
                    if action == 'install':
                        if 'tree' not in command(['tree', '--version']):
                            raise RuntimeError('installed package did not execute')
                    details = dict(action=action,exit_code=result.returncode,seconds=round(time.monotonic()-start,3))
                    if action == 'install':
                        details['version'] = command(['pacman','-Q','tree']).strip()
                        command(['vpk','verify','tree'])
                    if action == 'update':
                        new = set(Path('/.snapshots').glob('pre-update-*')) - previous
                        if len(new) != 1:
                            raise RuntimeError('full update did not create exactly one new snapshot')
                        snap = new.pop()
                        if command(['btrfs','property','get',str(snap),'ro']).strip() != 'ro=true':
                            raise RuntimeError('update snapshot is writable')
                        details.update(snapshot=snap.name, readonly=True, versions_before=versions,
                            versions_after=command(['pacman','-Q','linux-lts','pacman']).splitlines())
                    records.append(details)
                if subprocess.run(['pacman','-Qq','tree'],capture_output=True,check=False).returncode == 0:
                    raise RuntimeError('removed package remains installed')
                return dict(package='tree',backend='Pacman/libalpm via vpk',operations=records)
            check('package_install_run_update_remove', package_lifecycle)
            def collection_lifecycle():
                before = set(command(['pacman','-Qq']).splitlines())
                info = json.loads(command(['vpk','profile','info','daily']))
                status = json.loads(command(['runuser','-u',username,'--','vpk','profile','status','daily']))
                if ('system.base' not in info['collections'] or status['desired'] != info['packages']
                        or status['ownership'] != {'status':'private'}
                        or set(status['missing']) != set(info['packages']) - before):
                    raise RuntimeError('daily status differs from package inventory or discloses ownership')
                actions = []
                for action in ('install','remove'):
                    completed = subprocess.run(['vpk','collection',action,'security.integrity'],
                        input='y\n'*8,text=True,capture_output=True,timeout=300,check=False)
                    if completed.returncode:
                        raise RuntimeError('collection '+action+' failed: '+completed.stderr[-2000:])
                    if action == 'install':
                        if 'tree' in before or 'tree' not in command(['tree','--version']):
                            raise RuntimeError('collection failed to install a new runnable program')
                        command(['vpk','verify','tree'])
                    status = json.loads(command(['vpk','collection','status','security.integrity']))
                    owned = status['ownership']['acquired']
                    if (owned != (['tree'] if action == 'install' else [])
                            or ('tree' in status['installed']) != (action == 'install')):
                        raise RuntimeError('collection ownership or installed package mismatch')
                    actions.append(dict(action=action,exit_code=completed.returncode,acquired=owned))
                after = set(command(['pacman','-Qq']).splitlines())
                if before != after:
                    raise RuntimeError('collection cycle altered pre-existing package inventory')
                return dict(collection='security.integrity',actions=actions,preexisting_packages_preserved=True)
            check('profile_and_collection_lifecycle', collection_lifecycle)
            def snapshots():
                import void_recovery
                probe = Path('/etc/void-recovery-probe')
                if probe.exists() or Path('/.snapshots/acceptance').exists():
                    raise RuntimeError('recovery probe requires a fresh installed guest')
                probe.write_text('before snapshot\n')
                created = void_recovery.create('acceptance')
                probe.write_text('after snapshot\n')
                if (probe.read_text() != 'after snapshot\n' or
                        Path('/.snapshots/acceptance/etc/void-recovery-probe').read_text() != 'before snapshot\n'):
                    raise RuntimeError('snapshot did not preserve the original file')
                return created
            check('snapshot_capture_and_independence', snapshots)
            check('failed_upgrade_recovery_point', failed_upgrade)
        if phase == 'recovered':
            def restored_file():
                if Path('/etc/void-recovery-probe').read_text() != 'before failed upgrade\n':
                    raise RuntimeError('restored system did not recover the original file')
                if json.loads(command(['vpk','doctor']))['native_recovery_required']:
                    raise RuntimeError('restored root inherited unresolved package records')
                command(['pacman','-Dk'])
                if 'archisobasedir=void' in Path('/proc/cmdline').read_text():
                    raise RuntimeError('booted live media instead of restored disk')
                return dict(restored_file=True, live_kernel_commandline_absent=True, package_database_ok=True)
            check('restored_system_boot_and_file', restored_file)
    report['passed'] = bool(report['checks']) and all(c['status']=='PASS' for c in report['checks'])
    print('VOID_QA:RESULT '+json.dumps(report), flush=True)
    raise SystemExit(0 if report['passed'] else 1)


if __name__ == '__main__':
    main()
