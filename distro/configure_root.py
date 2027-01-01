#!/usr/bin/env python3
"""Configure only the dedicated VOID Linux target and build its original userland."""
import atexit
import os
from pathlib import Path
import shutil
import subprocess
from package_mirrors import configure as configure_mirrors


def main():
    if os.geteuid()!=0:raise SystemExit('root required')
    root=Path('/var/tmp/void-os/root.x86_64')
    project=Path(__file__).resolve().parents[1]
    if not (root/'usr/bin/pacman').is_file():raise SystemExit('bootstrap root missing')
    configure_mirrors(root)
    mounted=not os.path.ismount(root)
    if mounted:
        subprocess.run(['mount','--bind',str(root),str(root)],check=True)
        atexit.register(subprocess.run,['umount',str(root)],check=False)
    def chroot(*argv,**kw):
        return subprocess.run(['arch-chroot',str(root),*argv],check=True,**kw)
    def put(path,text,mode=0o644):
        target=root/path.lstrip('/');target.parent.mkdir(parents=True,exist_ok=True)
        if target.is_symlink():target.unlink()
        target.write_text(text);target.chmod(mode)
    chroot('pacman','-S','--needed','--noconfirm','mkinitcpio-archiso','pciutils','usbutils','python-pillow','plasma-systemmonitor','kde-gtk-config','breeze-gtk')
    share=root/'usr/share/void'
    shutil.copytree(project/'userland',share,dirs_exist_ok=True)
    shutil.copyfile(project/'assets/void.jpg',share/'desktop/void.jpg')
    put('/usr/bin/vpm','#!/bin/sh\nexec python3 /usr/share/void/vpm.py "$@"\n',0o755)
    put('/usr/bin/void-glass','#!/bin/sh\nexec python3 /usr/share/void/desktop/app.py "$@"\n',0o755)
    put('/etc/void-release','VOID OS 0.2 development / V0IDNETWORK / Arch-derived Linux\n')
    put('/etc/os-release','NAME="VOID OS"\nPRETTY_NAME="VOID OS Development"\nID=voidos\nID_LIKE=arch\nVERSION_ID="0.2"\nHOME_URL="https://github.com/V0IDNETWORK/voidkernel"\nLOGO=void\n')
    put('/etc/hostname','void-workstation\n')
    put('/etc/locale.gen','en_US.UTF-8 UTF-8\nfa_IR.UTF-8 UTF-8\n')
    chroot('locale-gen')
    put('/etc/locale.conf','LANG=en_US.UTF-8\n')
    put('/etc/machine-id','')
    chroot('ln','-sf','/usr/share/zoneinfo/Asia/Tehran','/etc/localtime')
    users=(root/'etc/passwd').read_text()
    if not any(line.startswith('void:') for line in users.splitlines()):
        chroot('useradd','-m','-u','1000','-G','wheel,video,audio','-s','/bin/bash','void')
    chroot('chpasswd',input='void:void-live\n',text=True)
    chroot('passwd','-l','root')
    put('/etc/sudoers.d/10-void-live','%wheel ALL=(ALL:ALL) ALL\n',0o440)
    put('/etc/sddm.conf.d/void-live.conf','[Autologin]\nUser=void\nSession=plasma.desktop\nRelogin=false\n[Theme]\nCurrent=breeze\n')
    put('/etc/xdg/autostart/void-glass.desktop','[Desktop Entry]\nType=Application\nName=VOID Glass\nExec=void-glass\nOnlyShowIn=KDE;\n')
    put('/usr/share/applications/void-glass.desktop','[Desktop Entry]\nType=Application\nName=VOID Glass Control\nExec=void-glass\nIcon=utilities-system-monitor\nCategories=System;Settings;\n')
    put('/etc/xdg/mimeapps.list','[Default Applications]\nx-scheme-handler/http=firefox.desktop\nx-scheme-handler/https=firefox.desktop\ntext/html=firefox.desktop\n')
    put('/etc/xdg/kdeglobals','[General]\nColorScheme=BreezeDark\n[Icons]\nTheme=breeze-dark\n[KDE]\nSingleClick=false\n')
    put('/etc/xdg/kwinrc','[Plugins]\nblurEnabled=true\ncontrastEnabled=true\n[Effect-blur]\nBlurStrength=4\nNoiseStrength=2\n[Desktops]\nNumber=4\nRows=1\n[Compositing]\nAnimationSpeed=0.8\n')
    put('/etc/NetworkManager/conf.d/void.conf','[main]\ndns=systemd-resolved\n')
    put('/etc/systemd/journald.conf.d/void.conf','[Journal]\nStorage=volatile\nRuntimeMaxUse=64M\nSystemMaxUse=128M\nMaxRetentionSec=7day\n')
    put('/etc/nftables.conf','''#!/usr/bin/nft -f
flush ruleset
table inet void_filter {
 chain input { type filter hook input priority 0; policy drop;
  iif lo accept
  ct state established,related accept
  ct state invalid drop
  ip protocol icmp accept
  meta l4proto ipv6-icmp accept
  udp sport 67 udp dport 68 accept
  udp sport 547 udp dport 546 accept
 }
 chain forward { type filter hook forward priority 0; policy drop; }
 chain output { type filter hook output priority 0; policy accept; }
}
''')
    for service in ('NetworkManager','systemd-resolved','sddm','chronyd','nftables','apparmor'):
        chroot('systemctl','enable',service)
    chroot('systemctl','set-default','graphical.target')
    chroot('cmake','-S','/usr/share/void/desktop','-B','/var/cache/void-effects-build','-DCMAKE_INSTALL_PREFIX=/usr')
    chroot('cmake','--build','/var/cache/void-effects-build','-j2')
    chroot('cmake','--install','/var/cache/void-effects-build')
    put('/etc/mkinitcpio.conf.d/void-live.conf','MODULES=(virtio_pci virtio_blk virtio_scsi virtio_net virtio_gpu sr_mod isofs loop squashfs overlay)\nHOOKS=(base udev microcode modconf archiso block filesystems keyboard)\nCOMPRESSION="zstd"\n')
    kernel_dirs=list((root/'usr/lib/modules').glob('*'))
    kernels=[p.name for p in kernel_dirs if (p/'vmlinuz').exists()]
    if len(kernels)!=1:raise SystemExit('Expected exactly one installed Linux LTS kernel')
    chroot('mkinitcpio','-k',kernels[0],'-g','/boot/void-live-initramfs.img')
    print('Configured VOID Linux target with real userland, KWin and live initramfs')


if __name__=='__main__':main()
