"""On-demand local inventory and policy evidence. Never loads drivers or changes settings."""
import argparse
import json
from pathlib import Path
import platform
import subprocess
import time


def read(path):
    try:
        return path.read_text(errors='replace')[:512].strip()
    except OSError:
        return None


def hardware(root=Path('/sys')):
    rows = []
    for bus in ('pci', 'usb', 'platform', 'virtio', 'thunderbolt', 'sdio'):
        for path in sorted((root/'bus'/bus/'devices').glob('*')):
            driver = path/'driver'
            module = driver/'module'
            rows.append(dict(bus=bus, address=path.name,
                vendor=read(path/'vendor') or read(path/'idVendor'),
                product=read(path/'device') or read(path/'idProduct'),
                model=read(path/'product'), device_class=read(path/'class'),
                driver=driver.resolve().name if driver.exists() else None,
                module=module.resolve().name if module.exists() else None,
                status='Driver Loaded' if driver.exists() else 'Untested',
                tested=False))
    classes = {}
    for key in ('drm','net','bluetooth','sound','input','video4linux','nvme','block','tty','power_supply'):
        classes[key] = []
        for path in sorted((root/'class'/key).glob('*')):
            if key == 'tty' and not path.name.startswith(('ttyUSB','ttyACM')):
                continue
            if key == 'block' and path.name.startswith(('loop','ram')):
                continue
            classes[key].append(dict(name=path.name, model=read(path/'device/model') or read(path/'device/name'),
                                     state=read(path/'status') or read(path/'operstate'),
                                     wireless=(path/'wireless').exists(), modes=(read(path/'modes') or '').splitlines()))
    return dict(architecture=platform.machine(), kernel=platform.release(), cpu=platform.processor() or platform.machine(),
                board=read(root/'class/dmi/id/board_name'), firmware=read(root/'class/dmi/id/bios_version'),
                boot='UEFI' if (root/'firmware/efi').exists() else 'EFI not observed', devices=rows, classes=classes)


def security(proc=Path('/proc/sys')):
    evidence=[]
    for name, expected in [('kernel/randomize_va_space','2'),('kernel/dmesg_restrict','1'),
                           ('kernel/kptr_restrict','2'),('fs/protected_hardlinks','1'),('fs/protected_symlinks','1')]:
        value=read(proc/name)
        evidence.append(dict(setting=name, observed=value, expected=expected,
            status='Unknown' if value is None else 'Match' if value==expected else 'Review',
            guidance='Review the effective sysctl and local policy before changing it.'))
    for unit in ('apparmor','nftables','NetworkManager','tor'):
        try:
            result=subprocess.run(['/usr/bin/systemctl','is-active',unit+'.service'],capture_output=True,text=True,timeout=3)
            value=result.stdout.strip() or 'Unknown'
        except (OSError,subprocess.TimeoutExpired):
            value='Unknown'
        evidence.append(dict(service=unit, state=value, guidance='Service state alone does not verify enforcement.'))
    return evidence


def benchmark():
    def cpu():
        values=list(map(int,Path('/proc/stat').read_text().splitlines()[0].split()[1:9]))
        return sum(values),sum(values[3:5])
    total,idle=cpu()
    start=time.monotonic()
    time.sleep(1)
    end,rest=cpu()
    mem={s.split(':')[0]:int(s.split()[1]) for s in Path('/proc/meminfo').read_text().splitlines()}
    return dict(seconds=time.monotonic()-start,used_kib=mem['MemTotal']-mem['MemAvailable'],
                cpu_percent=100*(1-(rest-idle)/(end-total)) if end>total else None,
                kernel=platform.release(), architecture=platform.machine())


if __name__=='__main__':
    operations={'hardware':hardware,'security':security,'benchmark':benchmark}
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('section',choices=operations)
    print(json.dumps(operations[parser.parse_args().section](),indent=2))
