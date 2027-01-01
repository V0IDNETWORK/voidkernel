#!/usr/bin/env python3
"""Real QEMU ISO/install/reboot/recovery acceptance. Attaches only a fresh task-owned virtual disk."""
import argparse
import base64
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shlex
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import uuid
from void_release_check import GateError, recovery_target

PROJECT = Path(__file__).resolve().parents[1]

def iso_digest(path):
    with path.open('rb') as stream:
        digest = hashlib.file_digest(stream, 'sha256', _bufsize=65536).hexdigest()
        if hasattr(os, 'POSIX_FADV_DONTNEED'):
            os.posix_fadvise(stream.fileno(), 0, 0, os.POSIX_FADV_DONTNEED)
    return digest


def copy_media(source, destination):
    checksum = hashlib.sha256()
    with source.open('rb') as incoming, destination.open('xb') as outgoing:
        while block := incoming.read(8*1024*1024):
            checksum.update(block)
            outgoing.write(block)
        outgoing.flush()
        os.fsync(outgoing.fileno())
    actual = checksum.hexdigest()
    if iso_digest(destination) != actual:
        raise RuntimeError('Linux media copy failed checksum verification')
    destination.chmod(0o444)
    return actual


class Guest:
    def __init__(self, runtime, output, disk, seed, iso, firmware, memory):
        self.runtime, self.output = runtime, output
        self.socket_path = runtime / 'serial.sock'
        self.qmp = runtime / 'qmp.sock'
        self.serial_text = ''
        self.cursor = 0
        self.condition = threading.Condition()
        self.serial_log = (output / 'serial.log').open('wb')
        self.error_log = (output / 'qemu.log').open('wb')
        command = ['qemu-system-x86_64', '-machine', 'q35', '-accel', 'kvm', '-cpu', 'host',
            '-m', str(memory), '-smp', '2', '-display', 'none', '-no-reboot', '-monitor', 'none',
            '-device', 'virtio-gpu-pci', '-device', 'qemu-xhci', '-device', 'usb-tablet',
            '-nic', 'user,model=virtio-net-pci',
            '-drive', 'file='+str(disk)+',if=none,id=target_disk,format=qcow2',
            '-device', 'virtio-blk-pci,drive=target_disk,serial=VOID_ACCEPTANCE',
            '-device', 'virtio-scsi-pci,id=qa_scsi',
            '-drive', 'file='+str(seed)+',if=none,id=qa_seed,media=cdrom,format=raw,readonly=on',
            '-device', 'scsi-cd,drive=qa_seed,bus=qa_scsi.0',
            '-serial', 'unix:'+str(self.socket_path)+',server=on,wait=on',
            '-qmp', 'unix:'+str(self.qmp)+',server=on,wait=off']
        if iso:
            command += ['-cdrom', str(iso), '-boot', 'order=d']
        else:
            command += ['-boot', 'order=c']
        if firmware == 'uefi':
            variables = runtime / 'vars.fd'
            shutil.copyfile('/usr/share/OVMF/OVMF_VARS_4M.fd', variables)
            command += ['-drive', 'if=pflash,format=raw,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M.fd',
                        '-drive', 'if=pflash,format=raw,file='+str(variables)]
        self.command = command
        self.started = time.monotonic()
        self.process = subprocess.Popen(command, stdout=self.error_log, stderr=subprocess.STDOUT)
        self.connection = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        deadline = time.monotonic()+20
        while True:
            try:
                self.connection.connect(str(self.socket_path))
                break
            except (FileNotFoundError, ConnectionRefusedError):
                if self.process.poll() is not None or time.monotonic() > deadline:
                    raise RuntimeError('QEMU serial startup failed; inspect '+str(output/'qemu.log'))
                time.sleep(.1)
        self.control_captured = False
        self.reader = threading.Thread(target=self.read, daemon=True)
        self.reader.start()

    def read(self):
        try:
            while data := self.connection.recv(65536):
                self.serial_log.write(data)
                self.serial_log.flush()
                with self.condition:
                    self.serial_text += data.decode('utf-8', errors='replace')
                    self.condition.notify_all()
                if not self.control_captured and 'VOID_QA:CONTROL_READY' in self.serial_text:
                    self.control_captured = True
                    try:
                        self.screenshot('control-center.png')
                    except (OSError, RuntimeError) as error:
                        print('Control Center screenshot unavailable:', error, flush=True)
        except OSError:
            pass

    def expect(self, expression, timeout=300):
        deadline = time.monotonic()+timeout
        with self.condition:
            while True:
                match = re.search(expression, self.serial_text[self.cursor:])
                if match:
                    start = self.cursor
                    self.cursor += match.end()
                    return self.serial_text[start:self.cursor], match
                if self.process.poll() is not None:
                    raise RuntimeError('QEMU exited while awaiting '+expression+'; inspect '+str(self.output/'serial.log'))
                if time.monotonic() >= deadline:
                    raise TimeoutError('guest timed out awaiting '+expression+'; inspect '+str(self.output/'serial.log'))
                self.condition.wait(min(.5, max(.01, deadline-time.monotonic())))

    def send(self, text):
        # Input is never recorded by this harness. Echo is disabled before credentials other than live login.
        self.connection.sendall(text.encode())

    def login(self, username, password):
        self.expect(r'login: ?$')
        self.send(username+'\n')
        self.expect(r'Password: ?$')
        self.send(password+'\n')
        self.expect(r'[\$#] ')
        self.send("stty -echo; printf '\\nVOID_QA:ECHO_OFF\\n'\n")
        self.expect(r'\nVOID_QA:ECHO_OFF\r?\n')
        self.send("sudo -S -p VOID_QA:SUDO bash --noprofile --norc\n")
        self.expect('VOID_QA:SUDO')
        self.send(password+'\n')
        self.expect(r'# ')
        self.send("stty -echo; export TERM=dumb SYSTEMD_COLORS=0 SYSTEMD_URLIFY=0; unset PROMPT_COMMAND; PS1='VOID_QA# '; printf '\\nVOID_QA:ROOT_READY\\n'\n")
        self.expect(r'\nVOID_QA:ROOT_READY\r?\n')
        self.boot_login_seconds = round(time.monotonic()-self.started, 3)

    def command_run(self, command, timeout=300, password=None):
        identity = uuid.uuid4().hex
        self.send(command+"; code=$?; printf '\\nVOID_QA:END "+identity+" %s\\n' \"$code\"\n")
        if password is not None:
            _, prompt = self.expect(r'(VOID_QA:PASSWORD_INPUT\r?\n|VOID_QA:END '+identity+r' (\d+)\r?\n)', timeout)
            if prompt.group(2) is not None:
                raise RuntimeError('guest command exited before password input; exit '+prompt.group(2))
            self.send(password+'\n')
        text, match = self.expect(r'\nVOID_QA:END '+identity+r' (\d+)\r?\n', timeout)
        return int(match.group(1)), text

    def qmp_request(self, name, arguments=None):
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as connection:
            connection.settimeout(20)
            connection.connect(str(self.qmp))
            stream = connection.makefile('rwb')
            json.loads(stream.readline())
            def request(operation, parameters=None):
                stream.write(json.dumps(dict(execute=operation, arguments=parameters or {})).encode()+b'\n')
                stream.flush()
                while True:
                    value = json.loads(stream.readline())
                    if 'error' in value:
                        raise RuntimeError(str(value['error']))
                    if 'return' in value:
                        return value['return']
            request('qmp_capabilities')
            return request(name, arguments)

    def screenshot(self, name='desktop.png'):
        self.qmp_request('screendump', dict(filename=str(self.output/name), format='png'))

    def graphical_login(self, password):
        code, _ = self.command_run('systemctl is-active display-manager')
        if code:
            raise RuntimeError('display manager not active')
        code, _ = self.command_run('test "$(cat /etc/void-desktop 2>/dev/null)" = gnome')
        gnome = code == 0
        greeter = 'pgrep -G gdm -x gnome-shell >/dev/null' if gnome else 'pgrep -u sddm -f "^(/usr/bin/)?sddm-greeter" >/dev/null'
        # A serial login can finish long before SDDM presents its first frame.
        from PIL import Image
        deadline = time.monotonic()+150
        while time.monotonic() < deadline:
            code, _ = self.command_run(greeter)
            if not code:
                self.screenshot('login-screen.png')
                with Image.open(self.output/'login-screen.png') as frame:
                    thumb = frame.convert('L').resize((128, 80))
                    if sum(thumb.histogram()[100:]) > 50:
                        time.sleep(3)
                        break
            time.sleep(2)
        else:
            raise RuntimeError('no rendered display-manager greeter, graphical credentials withheld')
        if gnome:
            self.qmp_request('send-key', dict(keys=[dict(type='qcode', data='ret')], **{'hold-time': 60}))
            time.sleep(2)
            self.screenshot('password-screen.png')
        for letter in password+'\n':
            shifted = letter.isupper() or letter == '_'
            key = 'ret' if letter == '\n' else 'minus' if letter in '-_' else letter.lower()
            keys = ([dict(type='qcode', data='shift')] if shifted else []) + [dict(type='qcode', data=key)]
            self.qmp_request('send-key', dict(keys=keys, **{'hold-time': 35}))
            time.sleep(.08)
        deadline = time.monotonic()+150
        while time.monotonic() < deadline:
            code, _ = self.command_run('pgrep -u voidqa -x '+('gnome-shell' if gnome else 'plasmashell')+' >/dev/null')
            if not code:
                return
            time.sleep(2)
        self.screenshot('login-failed.png')
        raise RuntimeError('desktop did not start after graphical login')

    def reboot(self):
        self.send('systemctl reboot\n')
        if self.process.wait(timeout=90) != 0:
            raise RuntimeError('QEMU exited abnormally during reboot')
        self.reader.join(timeout=3)
        if 'reboot: Restarting system' not in self.serial_text[self.cursor:]:
            raise RuntimeError('guest reboot marker missing')

    def close(self):
        if self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=15)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait(timeout=10)
        self.connection.close()
        self.reader.join(timeout=3)
        self.serial_log.close()
        self.error_log.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--iso', type=Path, required=True)
    parser.add_argument('--mode', choices=['baseline', 'install'], default='install')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--memory', type=int, default=2304)
    parser.add_argument('--backing-path', type=Path)
    parser.add_argument('--resume-report', type=Path)
    parser.add_argument('--start-phase', choices=['installed','restore','recovered'], default='installed')
    args = parser.parse_args()
    iso, output = args.iso.resolve(), args.output.resolve()
    if PROJECT/'build' not in output.parents or output.exists():
        parser.error('choose a new output directory below this project build directory')
    if not iso.is_file() or not 2048 <= args.memory <= 3072:
        parser.error('existing ISO and 2048..3072 MiB memory required')
    if not os.access('/dev/kvm', os.R_OK|os.W_OK):
        parser.error('KVM is required for these measured acceptance runs')
    sys.path.insert(0, str(PROJECT/'distro'))
    from build_space import is_windows_volume
    if 'microsoft' in Path('/proc/sys/kernel/osrelease').read_text().lower():
        if args.backing_path is None or not is_windows_volume(args.backing_path):
            parser.error('WSL requires the verified physical Windows --backing-path')
    capacity = [dict(path=str(path), available_bytes=shutil.disk_usage(path).free,
                     required_bytes=22*1024**3+iso.stat().st_size)
                for path in [Path('/var/tmp'), *([args.backing_path] if args.backing_path else [])]]
    if any(entry['available_bytes'] < entry['required_bytes'] for entry in capacity):
        parser.error('insufficient physical capacity for a 20 GiB disposable VM and safety margin')
    output.mkdir(parents=True)
    inherited = None
    if args.resume_report:
        previous_path = args.resume_report.resolve()
        if PROJECT/'build' not in previous_path.parents or args.mode != 'install':
            parser.error('resume requires an install report in project build/')
        inherited = json.loads(previous_path.read_text())
        disk = Path(inherited['retained_virtual_disk'])
        secret = disk.parent/'login-secret'
        if (disk.resolve() != disk or disk.parent.parent != Path('/var/tmp') or disk.name != 'target.qcow2'
                or not re.fullmatch('void-acceptance-[a-z0-9_]+',disk.parent.name)
                or not disk.is_file() or secret.is_symlink() or not secret.is_file()
                or any(f.stat().st_uid != os.geteuid() for f in (disk.parent,disk,secret))
                or any(f.stat().st_mode & 0o077 for f in (disk.parent,secret))):
            parser.error('resume only accepts a retained task-owned disk')
        if inherited['vm']['ram_mib'] != args.memory or inherited['iso_sha256'] != iso_digest(iso):
            parser.error('resume requires the same ISO bytes and VM memory')
        runtime = disk.parent
        password = (runtime/'login-secret').read_text()
        run_root = Path(tempfile.mkdtemp(prefix='resume-', dir=runtime))
    else:
        runtime = Path(tempfile.mkdtemp(prefix='void-acceptance-', dir='/var/tmp'))
        run_root = runtime
        disk = runtime/'target.qcow2'
        subprocess.run(['qemu-img', 'create', '-f', 'qcow2', str(disk), '20G'], check=True, stdout=subprocess.DEVNULL)
        password = secrets.token_hex(16)
        secret_fd = os.open(runtime/'login-secret', os.O_WRONLY|os.O_CREAT|os.O_EXCL, 0o600)
        with os.fdopen(secret_fd, 'w') as secret_stream:
            secret_stream.write(password)
    seed = run_root/'qa-seed.iso'
    seed_root = run_root/'seed'
    seed_root.mkdir()
    for name in ('acceptance_guest.py', 'firefox_acceptance.py', 'application_acceptance.py'):
        shutil.copyfile(PROJECT/'distro'/name, seed_root/name)
    subprocess.run(['xorriso', '-as', 'mkisofs', '-quiet', '-V', 'VOID_QA', '-o', str(seed), str(seed_root)],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    source_iso = iso
    if is_windows_volume(iso.parent):
        iso = run_root/'media.iso'
        print('Copying and verifying ISO on Linux storage before VM I/O', flush=True)
        checksum = copy_media(source_iso, iso)
    else:
        checksum = iso_digest(iso)
    report = dict(schema_version=2, recorded_utc=datetime.now(timezone.utc).isoformat(),
        mode=args.mode, iso=str(iso), source_iso=str(source_iso), iso_sha256=checksum,
        vm=dict(machine='q35', accelerator='kvm', vcpus=2, ram_mib=args.memory, gpu='virtio-gpu-pci',
                network='QEMU user NAT; no inbound ports', disk='new task-owned 20 GiB qcow2'),
        retained_virtual_disk=str(disk), phases=[], passed=False, capacity_preflight=capacity,
        limitations=['Linux Arch-derived track', 'physical hardware and Secure Boot not verified',
                     'screenshots require visual review; process checks alone do not prove GUI usability'])
    manifest = output/'report.json'
    phases = [('baseline', 'bios', True, 'void', 'void-live')] if args.mode == 'baseline' else [
        ('install', 'bios', True, 'void', 'void-live'),
        ('installed', 'bios', False, 'voidqa', password),
        ('restore', 'uefi', True, 'void', 'void-live'),
        ('recovered', 'uefi', False, 'voidqa', password)]
    if inherited:
        report['resumed_from'] = str(args.resume_report)
        report['vm']['disk'] = 'retained task-owned qcow2, partial rerun only'
        phases = phases[[p[0] for p in phases].index(args.start_phase):]
    try:
        for phase, firmware, live, username, login_password in phases:
            print('RUN '+phase+' / '+firmware+' / '+('ISO' if live else 'installed disk without live ISO'), flush=True)
            phase_out = output/phase
            phase_out.mkdir()
            phase_runtime = run_root/phase
            phase_runtime.mkdir()
            record = dict(phase=phase, firmware=firmware, live_iso_attached=live, passed=False)
            report['phases'].append(record)
            manifest.write_text(json.dumps(report, indent=2)+'\n')
            guest = Guest(phase_runtime, phase_out, disk, seed, iso if live else None, firmware, args.memory)
            try:
                guest.login(username, login_password)
                record['boot_to_authenticated_serial_login_seconds'] = guest.boot_login_seconds
                if not live:
                    guest.graphical_login(password)
                mount = 'mkdir -p /run/void-qa-seed && mount -o ro /dev/disk/by-label/VOID_QA /run/void-qa-seed'
                code, text = guest.command_run(mount)
                if code:
                    raise RuntimeError('could not mount read-only QA seed')
                command = 'python3 -u /run/void-qa-seed/acceptance_guest.py '+shlex.quote(phase)
                if phase == 'restore':
                    command += ' ' + shlex.quote(recovery_target(report, inherited))
                code, text = guest.command_run(command, timeout=2600 if phase in ('install','installed') else 600,
                                                password=password if phase == 'install' else None)
                results = re.findall(r'VOID_QA:RESULT (\{[^\r\n]+\})', text)
                if not results:
                    raise RuntimeError('guest did not produce a completed result record; exit '+str(code))
                record['guest'] = json.loads(results[-1])
                for filename, payload in re.findall(r'VOID_QA:ARTIFACT (firefox-https[.]png|software-center[.]png|installer-disks[.]png) ([A-Za-z0-9+/=]+)', text):
                    if len(payload) > 12*1024*1024:
                        raise RuntimeError('oversized guest artifact')
                    pixels = base64.b64decode(payload, validate=True)
                    if not pixels.startswith(bytes([137,80,78,71,13,10,26,10])):
                        raise RuntimeError('invalid browser PNG artifact')
                    (phase_out/filename).write_bytes(pixels)
                record['exit_code'] = code
                guest.screenshot()
                record['passed'] = code == 0 and record['guest']['passed']
                record['qemu_command'] = guest.command
                manifest.write_text(json.dumps(report, indent=2)+'\n')
                print(('PASS ' if record['passed'] else 'FAIL ')+phase, flush=True)
                guest.reboot()
                record['reboot_requested_and_vm_reset'] = True
                if not record['passed']:
                    raise RuntimeError('guest acceptance failed in '+phase)
            finally:
                guest.close()
                manifest.write_text(json.dumps(report, indent=2)+'\n')
        report['passed'] = all(p['passed'] for p in report['phases'])
    except (GateError, OSError, ValueError, RuntimeError, TimeoutError, subprocess.TimeoutExpired, KeyboardInterrupt) as error:
        report['error'] = str(error)
        print('FAIL '+str(error), flush=True)
    finally:
        manifest.write_text(json.dumps(report, indent=2)+'\n')
    print('Evidence: '+str(manifest), flush=True)
    if not report['passed']:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
