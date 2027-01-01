#!/usr/bin/env python3
"""Stage VOID applications and the optional interactive installer on the live root."""
import configparser
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from void_release_check import private
from package_mirrors import configure as configure_mirrors


def stage_installer_console(root):
    # The installer menu entry reserves tty1. Serial and other logins stay independent.
    units = root/'etc/systemd/system'
    wants = units/'multi-user.target.wants'
    wants.mkdir(parents=True, exist_ok=True)
    unit = units/'void-installer.service'
    unit.write_text('''[Unit]
Description=VOID OS guided installation
ConditionKernelCommandLine=archisobasedir=void
ConditionKernelCommandLine=void.installer=1
ConditionPathExists=/dev/tty1
After=systemd-user-sessions.service systemd-vconsole-setup.service
OnSuccess=graphical.target
OnFailure=graphical.target

[Service]
Type=idle
Environment=VOID_INSTALLER_CONSOLE=1
ExecStart=/usr/bin/void-install wizard
StandardInput=tty
StandardOutput=tty
StandardError=tty
TTYPath=/dev/tty1
TTYReset=yes
TTYVHangup=yes
''')
    link = wants/unit.name
    if link.is_symlink():
        link.unlink()
    link.symlink_to('../' + unit.name)


def stage_appearance(root):
    scheme = configparser.ConfigParser(interpolation=None, strict=False)
    scheme.optionxform = str
    with (root/'usr/share/color-schemes/BreezeDark.colors').open() as stream:
        scheme.read_file(stream)
    scheme['General']['ColorScheme'] = 'BreezeDark'
    for group, name, value in [('KDE', 'LookAndFeelPackage', 'org.kde.breezedark.desktop'),
                                ('Icons', 'Theme', 'breeze-dark')]:
        if not scheme.has_section(group):
            scheme.add_section(group)
        scheme[group][name] = value
    account = next(line.split(':') for line in (root/'etc/passwd').read_text().splitlines() if line.startswith('void:'))
    for home, uid, gid in [('etc/skel', 0, 0), ('home/void', int(account[2]), int(account[3]))]:
        config = root/home/'.config'
        config.mkdir(mode=0o700, exist_ok=True)
        with (config/'kdeglobals').open('w') as stream:
            scheme.write(stream, space_around_delimiters=False)
        (config/'plasmarc').write_text('[Theme]\nname=breeze-dark\n')
        for path in (config, config/'kdeglobals', config/'plasmarc'):
            os.chown(path, uid, gid)


def stage(root, project):
    from void_app_launchers import APPS, gnome_prerequisites, stage_apps, stage_gnome
    root = root.resolve()
    if root != Path('/var/tmp/void-os/root.x86_64') or not (root / 'etc/void-release').is_file():
        raise ValueError('only the configured dedicated VOID target root is accepted')
    share = root / 'usr/share/void'
    # Do not inherit ownership/modes from a Windows checkout or ship stale Python modules.
    source = project / 'userland'
    gnome_prerequisites(root)
    for title, module, icon in APPS.values():
        if not (source/module).is_file():
            raise ValueError('application source absent: '+module)
    for tree in (source, share):
        if tree.is_symlink() or any(p.is_symlink() for p in tree.rglob('*')):
            raise ValueError('userland symlinks are not supported')
    configure_mirrors(root)
    if share.exists():
        saved = Path(tempfile.mkdtemp(prefix='previous-userland-', dir=root.parent))
        share.rename(saved/'void')
    share.mkdir(mode=0o755)
    paths = subprocess.check_output(['git', '-c', 'safe.directory='+str(project), '-C', str(project), 'ls-files', '--cached', '--others', '--exclude-standard', '-z'])
    entries = []
    for relative in sorted(set(paths.decode().split('\0')) - {''}):
        path = project / relative
        if private(relative) or path.resolve() != path or not path.is_file():
            raise ValueError('unavailable or private source input; review Git file list')
        payload = path.read_bytes()
        entries.append(dict(path=relative, sha256=hashlib.sha256(payload).hexdigest()))
        if path.is_relative_to(source):
            target = share / path.relative_to(source)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(payload)
    shutil.copyfile(project/'assets/void.jpg', share/'desktop/void.jpg')
    stage_appearance(root)
    stage_installer_console(root)
    stage_apps(root, project)
    stage_gnome(root)
    for name, module in {'void-install': 'void_installer.py', 'void-recovery': 'void_recovery.py', 'vpk': 'vpk.py'}.items():
        path = root / 'usr/bin' / name
        path.write_text('#!/bin/sh\nexec python3 /usr/share/void/' + module + ' "$@"\n')
        path.chmod(0o755)
    # Keep the command-line installer accessible from the application launcher without a privileged GUI daemon.
    launcher = root / 'usr/share/applications/void-install.desktop'
    launcher.write_text('[Desktop Entry]\nType=Application\nName=Install VOID OS\n'
        'Comment=Review and confirm a whole-disk installation in the terminal\n'
        'Exec=/usr/bin/void-installer\nIcon=system-software-install\nCategories=System;\n')
    (launcher.parent/'void-main-tools.desktop').write_text('[Desktop Entry]\nType=Application\nName=VOID Main tools\n'
        'Exec=/usr/bin/void-center\nIcon=applications-utilities\nCategories=Utility;\n')
    # Retain both launchable applications. The control center opens on demand.
    autostart = root / 'etc/xdg/autostart/void-glass.desktop'
    if autostart.exists():
        autostart.unlink()
    provenance = dict(schema_version=1,
        commit=subprocess.check_output(['git', '-c', 'safe.directory='+str(project), '-C', str(project), 'rev-parse', 'HEAD'], text=True).strip(),
        source_state='working tree; release requires matching committed source', files=entries)
    (share / 'source-manifest.json').write_text(json.dumps(provenance, indent=2) + '\n')
    shutil.copyfile(project / 'distro/profiles.json', share / 'legacy-profiles.json')
    for path in [share, *share.rglob('*')]:
        os.chown(path, 0, 0)
        path.chmod(0o755 if path.is_dir() else 0o644)
    print('Staged VOID installer, recovery, vpk compatibility CLI and source hashes', flush=True)


if __name__ == '__main__':
    if os.geteuid() != 0:
        raise SystemExit('root required for target-root staging')
    stage(Path('/var/tmp/void-os/root.x86_64'), Path(__file__).resolve().parents[1])
