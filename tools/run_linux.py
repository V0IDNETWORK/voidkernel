#!/usr/bin/env python3
"""Launch the VOID Linux live ISO in QEMU without attaching a host disk."""
import argparse
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import tempfile
import time


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--iso',default='build/linux/void-os-linux-x86_64-20261230.iso')
    parser.add_argument('--firmware',choices=['bios','uefi'],default='bios')
    parser.add_argument('--accel',choices=['kvm','tcg'],default='kvm')
    parser.add_argument('--memory',type=int,default=2048)
    parser.add_argument('--headless',action='store_true')
    parser.add_argument('--detach',action='store_true')
    parser.add_argument('--qa-direct',action='store_true',help='Explicit QA kernel/initrd boot using the same ISO rootfs; does not test GRUB')
    args=parser.parse_args()
    project=Path(__file__).resolve().parents[1];os.chdir(project)
    iso=Path(args.iso).resolve()
    if not iso.is_file():parser.error('build the Linux ISO first')
    if not 1536<=args.memory<=8192:parser.error('memory must be 1536..8192 MiB')
    runtime=Path(tempfile.mkdtemp(prefix='void-linux-'))
    out=project/'build/linux';out.mkdir(parents=True,exist_ok=True)
    label=('qa-direct' if args.qa_direct else args.firmware)
    serial=out/(label+'.serial.log');errors=out/(label+'.qemu.log')
    command=['qemu-system-x86_64','-machine','q35','-accel',args.accel,
        '-cpu','host' if args.accel=='kvm' else 'max','-m',str(args.memory),'-smp','2',
        '-name','VOID OS / V0IDNETWORK / '+label,'-cdrom',str(iso),'-boot','d',
        '-device','virtio-gpu-pci','-device','qemu-xhci','-device','usb-tablet',
        '-nic','user,model=virtio-net-pci','-monitor','none','-no-reboot',
        '-serial','file:'+str(serial),'-qmp','unix:'+str(runtime/'qmp.sock')+',server=on,wait=off',
        '-display','none' if args.headless else 'gtk,gl=off']
    if args.firmware=='uefi':
        shutil.copyfile('/usr/share/OVMF/OVMF_VARS_4M.fd',runtime/'vars.fd')
        command+=['-drive','if=pflash,format=raw,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M.fd',
            '-drive','if=pflash,format=raw,file='+str(runtime/'vars.fd')]
    if args.qa_direct:
        root=project/'build/linux/boot'
        command+=['-kernel',str(root/'vmlinuz'),'-initrd',str(root/'initramfs.img'),
            '-append','archisobasedir=void archisolabel=VOID_20261230 cow_spacesize=768M copytoram=n console=tty0 console=ttyS0,115200n8 void.qa=1 lsm=landlock,lockdown,yama,integrity,apparmor,bpf']
    if args.detach:command+=['-daemonize','-pidfile',str(runtime/'qemu.pid')]
    with errors.open('wb') as stream:
        result=subprocess.run(command,stdout=stream,stderr=subprocess.STDOUT)
    if result.returncode:
        raise SystemExit(errors.read_text(errors='replace'))
    if args.detach:
        state=dict(pid=int((runtime/'qemu.pid').read_text()),qmp_socket=str(runtime/'qmp.sock'),
            serial=str(serial),command=command,firmware=args.firmware,qa_direct=args.qa_direct,
            scope='Live emulated x86_64 system; no host storage attached')
        (out/(label+'-running.json')).write_text(json.dumps(state,indent=2)+'\n')
        print('QEMU running: '+str(state['pid'])+'; state '+str(out/(label+'-running.json')))
    else:
        shutil.rmtree(runtime)


if __name__=='__main__':main()
