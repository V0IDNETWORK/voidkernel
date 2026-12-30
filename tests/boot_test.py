"""Fail-closed, bounded QEMU serial assertions with isolated UEFI variable state."""
import argparse
import json
from pathlib import Path
import shutil
import socket
import subprocess
import tempfile
import time


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--arch", choices=("x86_64", "aarch64", "riscv64"), default="x86_64")
    parser.add_argument("--firmware", choices=("bios", "uefi"), default="bios")
    parser.add_argument("--iso", default="build/x86_64/voidkernel.iso")
    parser.add_argument("--kernel")
    parser.add_argument("--output", default="build/test-results")
    parser.add_argument("--memory", default="128M")
    parser.add_argument("--timeout", type=float, default=25)
    parser.add_argument("--ovmf-code", default="/usr/share/OVMF/OVMF_CODE_4M.fd")
    parser.add_argument("--ovmf-vars", default="/usr/share/OVMF/OVMF_VARS_4M.fd")
    args = parser.parse_args()
    if args.arch != "x86_64":
        args.firmware = "raw" if args.arch == "aarch64" else "opensbi"
        if args.kernel is None:
            suffix = "bin" if args.arch == "aarch64" else "elf"
            args.kernel = f"build/{args.arch}/voidkernel.{suffix}"
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    name = f"{args.arch}-{args.firmware}-{args.memory}"
    log = output / f"{name}.serial.log"
    errors = output / f"{name}.stderr.log"
    command = [f"qemu-system-{args.arch}", "-accel", "tcg", "-m", args.memory,
               "-smp", "1",
               "-display", "none", "-monitor", "none", "-serial", f"file:{log}",
               "-no-reboot", "-nic", "none"]
    required = [f"VOIDKERNEL:BOOT_READY arch={args.arch}", "VOIDKERNEL:IDLE_READY"]
    qemu_version = subprocess.check_output([command[0], "--version"], text=True).splitlines()[0]
    with tempfile.TemporaryDirectory(prefix="voidkernel-boot-") as directory:
        # Use the native temporary filesystem. A unique path also prevents a
        # previous run's markers from being accepted before QEMU opens serial.
        live_log = Path(directory) / "serial.log"
        qmp_path = Path(directory) / "qmp.sock"
        command[command.index(f"file:{log}")] = f"file:{live_log}"
        if args.arch == "x86_64":
            if not Path(args.iso).is_file():
                raise SystemExit(f"Missing ISO: {args.iso}")
            command += ["-machine", "pc", "-cpu", "qemu64", "-cdrom", args.iso]
            command += ["-qmp", f"unix:{qmp_path},server=on,wait=off"]
            required += ["VOIDKERNEL:PMM_OK", "VOIDKERNEL:VMM_GUARDS_OK", "VOIDKERNEL:EXCEPTION_OK",
                         "VOIDKERNEL:TIMER_OK", "VOIDKERNEL:PE_SELFTEST_OK samples=5",
                         "VOIDKERNEL:GUI_READY", f"firmware={args.firmware.upper()}"]
            if args.firmware == "uefi":
                variables = Path(directory) / "OVMF_VARS.fd"
                shutil.copyfile(args.ovmf_vars, variables)
                command += ["-drive", f"if=pflash,format=raw,readonly=on,file={args.ovmf_code}",
                            "-drive", f"if=pflash,format=raw,file={variables}"]
        else:
            if not Path(args.kernel).is_file():
                raise SystemExit(f"Missing {args.arch} kernel: {args.kernel}")
            cpu = "cortex-a53" if args.arch == "aarch64" else "rv64"
            command += ["-M", "virt", "-cpu", cpu, "-kernel", args.kernel]
            if args.arch == "riscv64":
                command += ["-bios", "default"]
            required += ["VOIDKERNEL:DTB_HEADER_OK", "VOIDKERNEL:DTB_LAYOUT_OK",
                         "VOIDKERNEL:PORT_MEMORY_OK", "VOIDKERNEL:PORT_RAMFS_OK",
                         "VOIDKERNEL:PORT_EXCEPTION_OK", "VOIDKERNEL:PORT_IRQ_OK"]
        start = time.monotonic()
        success = False
        text = ""
        with errors.open("wb") as error_file:
            process = subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=error_file)
            try:
                while time.monotonic() - start < args.timeout:
                    text = live_log.read_text(errors="replace") if live_log.exists() else ""
                    if process.poll() is not None:
                        raise RuntimeError(f"QEMU exited early: {errors.read_text()}")
                    if "PANIC" in text or "FAULT" in text:
                        raise RuntimeError(f"Kernel failed: {text}")
                    if all(marker in text for marker in required):
                        marker_seconds = time.monotonic() - start
                        if args.arch == "x86_64":
                            with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as qmp:
                                qmp.settimeout(3)
                                qmp.connect(str(qmp_path))
                                with qmp.makefile("rwb") as stream:
                                    json.loads(stream.readline())
                                    stream.write(b'{"execute":"qmp_capabilities"}\n')
                                    stream.flush()
                                    while "return" not in json.loads(stream.readline()):
                                        pass
                                    # Navigation keys must not leak keypad digits into text input.
                                    for qcode in ("up", "a"):
                                        request = {"execute": "send-key", "arguments": {
                                            "keys": [{"type": "qcode", "data": qcode}]}}
                                        stream.write(json.dumps(request).encode() + b'\n')
                                        stream.flush()
                                        while True:
                                            reply = json.loads(stream.readline())
                                            if "error" in reply:
                                                raise RuntimeError(reply["error"])
                                            if "return" in reply:
                                                break
                            # Capture the actual emulated display, including headless runs.
                            with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as screen:
                                screen.settimeout(3)
                                screen.connect(str(qmp_path))
                                with screen.makefile("rwb") as stream:
                                    json.loads(stream.readline())
                                    for request in ({"execute": "qmp_capabilities"},
                                        {"execute": "screendump", "arguments": {
                                            "filename": str((output / f"{name}.png").resolve()),
                                            "format": "png"}}):
                                        stream.write(json.dumps(request).encode() + b'\n')
                                        stream.flush()
                                        while True:
                                            reply = json.loads(stream.readline())
                                            if "error" in reply:
                                                raise RuntimeError(reply["error"])
                                            if "return" in reply:
                                                break
                            keyboard_deadline = time.monotonic() + 3
                            while time.monotonic() < keyboard_deadline:
                                text = live_log.read_text(errors="replace")
                                if "voidkernel> a" in text:
                                    break
                                time.sleep(0.05)
                            else:
                                raise RuntimeError("PS/2 key did not reach the serial echo")
                        time.sleep(0.25)
                        text = live_log.read_text(errors="replace")
                        if process.poll() is not None or "PANIC" in text:
                            raise RuntimeError("Guest failed immediately after boot markers")
                        success = True
                        break
                    time.sleep(0.05)
                if not success:
                    missing = [marker for marker in required if marker not in text]
                    raise RuntimeError(f"Missing boot markers: {missing}; log={log}")
            finally:
                if process.poll() is None:
                    process.terminate()
                    try:
                        process.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait(timeout=5)
                if live_log.exists():
                    shutil.copyfile(live_log, log)
                result = {"passed": success, "arch": args.arch, "firmware": args.firmware,
                          "memory": args.memory, "command": command,
                          "seconds_to_markers": round(marker_seconds, 3) if success else None,
                          "measurement": "host wall time incl. firmware under TCG, not a benchmark",
                          "required": required, "qemu_version": qemu_version}
                result["keyboard_echo_tested"] = success and args.arch == "x86_64"
                (output / f"{name}.json").write_text(json.dumps(result, indent=2))
        print(f"PASS: {name} ({result['seconds_to_markers']} s to serial markers)")


if __name__ == "__main__":
    main()
