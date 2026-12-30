"""Run a previously built kernel in QEMU without attaching any host disk."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--arch", choices=("x86_64", "aarch64", "riscv64"), default="x86_64")
    parser.add_argument("--firmware", choices=("bios", "uefi"), default="bios")
    parser.add_argument("--build-root", default="build/local")
    parser.add_argument("--headless", action="store_true")
    parser.add_argument("--detach", action="store_true")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    os.chdir(root)
    directory = Path(args.build_root).resolve()
    if root / "build" not in directory.parents:
        parser.error("build-root must be a directory below build/")
    suffix = {"x86_64": "iso", "aarch64": "bin", "riscv64": "elf"}[args.arch]
    image = directory / args.arch / f"voidkernel.{suffix}"
    if not image.is_file():
        parser.error(f"Missing image: {image}; run scripts/build-local.ps1 first")
    if args.headless and args.detach:
        parser.error("use foreground headless mode or a detached GUI")
    if args.arch != "x86_64" and args.firmware == "uefi":
        parser.error("UEFI is currently tested only for x86_64")
    # UART-only ports need a serial terminal rather than a blank VGA window.
    headless = args.headless or args.arch != "x86_64"
    if headless and args.detach:
        parser.error("detached graphical execution is currently x86_64-only")
    runtime = Path(tempfile.mkdtemp(prefix=f"voidkernel-{args.arch}-"))
    command = [f"qemu-system-{args.arch}", "-accel", "tcg", "-m", "128M", "-smp", "1",
               "-name", f"VOIDKERNEL {args.arch} - local build", "-nic", "none", "-no-reboot",
               "-monitor", "none"]
    if args.arch == "x86_64":
        command += ["-machine", "pc", "-cpu", "qemu64", "-cdrom", str(image)]
        if args.firmware == "uefi":
            variables = runtime / "OVMF_VARS.fd"
            shutil.copyfile("/usr/share/OVMF/OVMF_VARS_4M.fd", variables)
            command += ["-drive", "if=pflash,format=raw,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M.fd",
                        "-drive", f"if=pflash,format=raw,file={variables}"]
    else:
        cpu = "cortex-a53" if args.arch == "aarch64" else "rv64"
        command += ["-M", "virt", "-cpu", cpu, "-kernel", str(image)]
        if args.arch == "riscv64":
            command += ["-bios", "default"]
    if headless:
        command += ["-display", "none", "-serial", "stdio"]
    else:
        log = directory / f"{args.arch}-visible.serial.log"
        command += ["-display", "gtk,gl=off", "-serial", f"file:{log}",
                    "-qmp", f"unix:{runtime / 'qmp.sock'},server=on,wait=off"]
    if args.detach:
        pidfile = runtime / "qemu.pid"
        command += ["-daemonize", "-pidfile", str(pidfile)]
    try:
        subprocess.run(command, check=True)
        if args.detach:
            state = {"architecture": args.arch, "pid": int(pidfile.read_text()),
                     "qmp_socket": str(runtime / "qmp.sock"), "command": command}
            (directory / f"{args.arch}-running.json").write_text(json.dumps(state, indent=2))
            print(f"QEMU running: PID {state['pid']}; close its window to stop")
    finally:
        if not args.detach:
            shutil.rmtree(runtime)


if __name__ == "__main__":
    main()
