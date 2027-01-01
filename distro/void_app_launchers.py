"""VOID image launchers and GNOME defaults."""
import subprocess

APPS = {
    'reader': ('Reader', 'void_apps/pdf_reader.py', 'application-pdf'),
    'camera': ('Camera', 'void_apps/vision.py', 'camera-photo'),
    'convert': ('Convert', 'void_convert.py', 'video-x-generic'),
    'installer': ('Installer', 'void_apps/installer.py', 'system-software-install'),
    'center': ('Software Center', 'void_apps/center.py', 'system-software-install'),
}


def put(root, name, data, mode=0o644):
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_symlink():
        raise ValueError('unexpected link at '+name)
    path.write_text(data)
    path.chmod(mode)


def stage_apps(root, project):
    for key, (title, module, icon) in APPS.items():
        if not (root/'usr/share/void'/module).is_file():
            raise ValueError('missing application '+module)
        put(root, 'usr/bin/void-'+key, '#!/bin/sh\nexec /usr/bin/python3 -B /usr/share/void/'+module+' "$@"\n', 0o755)
        put(root, 'usr/share/applications/void-'+key+'.desktop',
            f'[Desktop Entry]\nType=Application\nName=VOID {title}\nExec=/usr/bin/void-{key}\nIcon={icon}\nCategories=Utility;\n')
    put(root, 'etc/xdg/autostart/void-setup.desktop',
        '[Desktop Entry]\nType=Application\nName=VOID Setup\nExec=/usr/bin/void-installer --boot\n')
    put(root, 'usr/bin/void-health', '#!/bin/sh\nexec /usr/bin/python3 -B /usr/share/void/platforms/health.py "$@"\n', 0o755)


def gnome_prerequisites(root):
    for name in ('usr/bin/gnome-shell', 'usr/bin/nautilus', 'usr/bin/gnome-control-center',
                 'usr/lib/systemd/system/gdm.service', 'usr/share/wayland-sessions/gnome.desktop',
                 'usr/bin/Telegram', 'usr/bin/tor', 'usr/bin/torsocks', 'usr/bin/dconf',
                 'usr/bin/torbrowser-launcher', 'usr/lib/systemd/system/bluetooth.service'):
        if not (root/name).is_file():
            raise ValueError('GNOME image prerequisite absent: '+name)


def stage_gnome(root):
    gnome_prerequisites(root)
    put(root, 'etc/gdm/custom.conf', '[daemon]\nAutomaticLoginEnable=True\nAutomaticLogin=void\nDefaultSession=gnome.desktop\n')
    put(root, 'etc/void-desktop', 'gnome\n')
    put(root, 'etc/dconf/profile/user', 'user-db:user\nsystem-db:local\n')
    put(root, 'etc/dconf/db/local.d/20-void', '''[org/gnome/desktop/interface]
color-scheme='prefer-dark'
accent-color='blue'
clock-show-weekday=true
[org/gnome/desktop/background]
picture-uri='file:///usr/share/void/desktop/void.jpg'
picture-uri-dark='file:///usr/share/void/desktop/void.jpg'
picture-options='scaled'
primary-color='#07090e'
[org/gnome/desktop/screensaver]
picture-uri='file:///usr/share/void/desktop/void.jpg'
[org/gnome/desktop/media-handling]
automount=false
automount-open=false
autorun-never=true
[org/gnome/shell]
favorite-apps=['org.gnome.Nautilus.desktop', 'firefox.desktop', 'org.telegram.desktop.desktop', 'org.gnome.Console.desktop', 'void-center.desktop', 'void-glass.desktop']
''')
    put(root, 'etc/xdg/mimeapps.list', '''[Default Applications]
x-scheme-handler/tg=org.telegram.desktop.desktop
x-scheme-handler/http=firefox.desktop
x-scheme-handler/https=firefox.desktop
text/html=firefox.desktop
inode/directory=org.gnome.Nautilus.desktop
''')
    subprocess.run(['chroot', str(root), '/usr/bin/dconf', 'update'], check=True)
    subprocess.run(['systemctl', '--root='+str(root), 'enable', '--force', 'gdm.service'], check=True)
    subprocess.run(['systemctl', '--root='+str(root), 'enable', 'bluetooth.service'], check=True)
    if (root/'usr/lib/systemd/system/power-profiles-daemon.service').is_file():
        subprocess.run(['systemctl', '--root='+str(root), 'enable', 'power-profiles-daemon.service'], check=True)
