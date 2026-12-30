"""Read real Linux proc/sysfs state. Missing capabilities are explicit, not fabricated."""
from datetime import datetime
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
from zoneinfo import ZoneInfo, available_timezones


def command(argv, timeout=5):
    if not shutil.which(argv[0]):
        return dict(available=False, error='command unavailable', command=argv[0])
    try:
        completed = subprocess.run(argv, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                   timeout=timeout, check=False)
        return dict(available=completed.returncode == 0, exit_code=completed.returncode,
                    output=completed.stdout[:100000], error=completed.stderr[:2000])
    except (OSError, subprocess.TimeoutExpired) as error:
        return dict(available=False, error=str(error))


def read(path, limit=16384):
    try:
        with open(path) as stream:
            return stream.read(limit).strip()
    except OSError:
        return None


class LinuxSystem:
    api_version = 1
    platform_id = 'linux-desktop'
    capabilities = ['metrics', 'interfaces', 'hardware', 'timezones', 'packages.read', 'local_diagnostics']

    def __init__(self):
        self.previous_cpu = None
        self.previous_network = {}

    def snapshot(self):
        fields = (read('/proc/stat') or '').splitlines()
        numbers = [int(v) for v in fields[0].split()[1:9]] if fields else []
        total = sum(numbers); idle = sum(numbers[3:5]); cpu = None
        if self.previous_cpu and total > self.previous_cpu[0]:
            cpu = round(100 * (1 - (idle - self.previous_cpu[1]) / (total - self.previous_cpu[0])), 1)
        self.previous_cpu = total, idle
        memory = {}
        for line in (read('/proc/meminfo') or '').splitlines():
            key, value = line.split(':', 1); memory[key] = int(value.strip().split()[0]) * 1024
        load = read('/proc/loadavg')
        disk = shutil.disk_usage('/')
        return dict(kernel=platform.release(), architecture=platform.machine(), cpu_percent=cpu,
                    cpu_count=os.cpu_count(), ram_total=memory.get('MemTotal'), ram_available=memory.get('MemAvailable'),
                    swap_total=memory.get('SwapTotal'), swap_free=memory.get('SwapFree'), load=load,
                    uptime_seconds=float((read('/proc/uptime') or '0').split()[0]),
                    processes=sum(1 for p in Path('/proc').iterdir() if p.name.isdigit()),
                    disk_total=disk.total, disk_free=disk.free, session=os.environ.get('XDG_SESSION_TYPE', 'unknown'))

    def interfaces(self):
        interfaces = []
        for p in sorted(Path('/sys/class/net').glob('*')):
            interfaces.append(dict(name=p.name, state=read(p/'operstate'), mtu=read(p/'mtu'),
                rx_bytes=read(p/'statistics/rx_bytes'), tx_bytes=read(p/'statistics/tx_bytes'),
                rx_errors=read(p/'statistics/rx_errors'), tx_errors=read(p/'statistics/tx_errors'),
                driver=(p/'device/driver').resolve().name if (p/'device/driver').exists() else None))
        return dict(interfaces=interfaces, addresses=command(['ip','-j','address']),
                    routes=command(['ip','-j','route']), dns=command(['resolvectl','status']))

    def hardware(self):
        devices = []
        for p in sorted(Path('/sys/bus/pci/devices').glob('*')):
            devices.append(dict(bus=p.name, vendor=read(p/'vendor'), device=read(p/'device'),
                class_code=read(p/'class'), driver=(p/'driver').resolve().name if (p/'driver').exists() else None,
                status='Driver Loaded' if (p/'driver').exists() else 'Unsupported or no driver bound'))
        batteries = [dict(name=p.name, type=read(p/'type'), status=read(p/'status'),
                         capacity=read(p/'capacity')) for p in Path('/sys/class/power_supply').glob('*')]
        return dict(pci=devices, power=batteries, usb=command(['lsusb']),
                    tested_hardware='Current machine only; enumeration is not a functional device test')

    def packages(self, query=''):
        if not isinstance(query, str) or len(query) > 100 or query.startswith('-'):
            raise ValueError('invalid package query')
        return command(['pacman','-Q',*([query] if query else [])])

    def time(self, identifier):
        if identifier not in available_timezones():
            raise ValueError('unknown IANA timezone')
        now = datetime.now(ZoneInfo(identifier))
        return dict(identifier=identifier, iso=now.isoformat(), abbreviation=now.tzname(),
                    ntp=command(['timedatectl','show','--property=NTPSynchronized','--value']))
