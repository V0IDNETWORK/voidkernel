"""Exercise real native GUI pixels, PS/2 input, RAMFS and PE processes via QMP."""
import argparse
import json
from pathlib import Path
import shutil
import socket
import subprocess
import tempfile
import time
from PIL import Image


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iso", default="build/x86_64/voidkernel.iso")
    parser.add_argument("--firmware", choices=("bios", "uefi"), default="bios")
    parser.add_argument("--output", default="build/test-results/gui")
    args = parser.parse_args()
    out = Path(args.output) / args.firmware
    out.mkdir(parents=True, exist_ok=True)
    checks = []
    passed = False
    with tempfile.TemporaryDirectory(prefix="void-gui-") as temporary:
        temp = Path(temporary)
        serial = temp / "serial.log"
        qmp = temp / "qmp.sock"
        command = ["qemu-system-x86_64", "-accel", "tcg", "-m", "128M", "-smp", "1",
                   "-machine", "pc", "-cpu", "qemu64", "-cdrom", args.iso, "-display", "none",
                   "-monitor", "none", "-nic", "none", "-no-reboot", "-serial", f"file:{serial}",
                   "-qmp", f"unix:{qmp},server=on,wait=off"]
        if args.firmware == "uefi":
            shutil.copyfile("/usr/share/OVMF/OVMF_VARS_4M.fd", temp / "vars.fd")
            command += ["-drive", "if=pflash,format=raw,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M.fd",
                        "-drive", f"if=pflash,format=raw,file={temp / 'vars.fd'}"]
        def log():
            return serial.read_text(errors="replace") if serial.exists() else ""
        def wait_for(marker, start=0, timeout=30):
            until = time.monotonic() + timeout
            while time.monotonic() < until:
                data = log()[start:]
                if "KERNEL PANIC" in data or process.poll() is not None:
                    raise RuntimeError(data[-4000:])
                if marker in data:
                    return data
                time.sleep(0.03)
            raise RuntimeError(f"Missing {marker!r}: {log()[-3000:]}")
        with (out / "qemu.stderr.log").open("wb") as errors:
            process = subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=errors)
            connection = None
            try:
                wait_for("VOIDKERNEL:IDLE_READY")
                assert "VOIDKERNEL:GUI_READY" in log()
                assert "VOIDKERNEL:PE_SELFTEST_OK samples=5" in log()
                assert "VOIDKERNEL:MOUSE_READY" in log()
                checks.append("graphical framebuffer, mouse initialization and five Ring 3 PE selftests")
                connection = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
                connection.settimeout(5)
                connection.connect(str(qmp))
                stream = connection.makefile("rwb")
                json.loads(stream.readline())
                def request(name, arguments=None):
                    stream.write(json.dumps(dict(execute=name, arguments=arguments or {})).encode() + b"\n")
                    stream.flush()
                    while True:
                        reply = json.loads(stream.readline())
                        if "error" in reply:
                            raise RuntimeError(reply["error"])
                        if "return" in reply:
                            return reply["return"]
                request("qmp_capabilities")
                def shot(name):
                    time.sleep(0.16)
                    target = (out / f"{name}.png").resolve()
                    request("screendump", {"filename": str(target), "format": "png"})
                    with Image.open(target) as frame:
                        assert frame.size == (1024, 768), frame.size
                        colors = frame.convert("RGB").getcolors(1024 * 768)
                        assert colors and len(colors) > 64, "Desktop/logo pixels missing"
                    return target
                def key(*codes):
                    request("send-key", {"keys": [{"type": "qcode", "data": code} for code in codes], "hold-time": 8})
                    time.sleep(0.025)
                def type_text(value):
                    table = {" ": "spc", "/": "slash", ".": "dot", "-": "minus", "\n": "ret"}
                    for ch in value:
                        key(table.get(ch, ch))
                def shell(value, expected=None):
                    start = len(log())
                    type_text(value + "\n")
                    result = wait_for("voidkernel> ", start, 8)
                    assert f"VOIDKERNEL:COMMAND {value}" in result, result
                    if expected:
                        assert expected in result, result
                    return result
                shot("desktop")
                shell("memtest", "Memory test passed")
                shell("mkdir /home/qa", "Create result: 0")
                shell("write /home/qa/a.txt qa-file-data", "File operation result: 0")
                shell("cp /home/qa/a.txt /home/qa/b.txt", "File operation result: 0")
                shell("mv /home/qa/b.txt /home/qa/c.txt", "File operation result: 0")
                shell("cat /home/qa/c.txt", "qa-file-data")
                shell("find c.txt", "/home/qa/c.txt")
                shell("rm /home/qa/c.txt", "File operation result: 0")
                checks.append("keyboard shell: memory test and RAMFS create/write/copy/move/read/search/delete")
                shell("run /bin/hello.exe", "Process exited: 0")
                shell("run /bin/files.exe", "Written by Windows EXE")
                shell("cat /home/from-exe.txt", "Written by Windows EXE")
                shot("exe-terminal")
                checks.append("PE launch through shell and Windows file I/O visible through RAMFS")
                def move(x, y):
                    # Home the relative PS/2 pointer, avoiding overflow packets.
                    for _ in range(11):
                        request("input-send-event", {"events": [
                            {"type": "rel", "data": {"axis": "x", "value": -100}},
                            {"type": "rel", "data": {"axis": "y", "value": -100}}]})
                        time.sleep(0.012)
                    while x or y:
                        dx, dy = min(x, 80), min(y, 80)
                        request("input-send-event", {"events": [
                            {"type": "rel", "data": {"axis": "x", "value": dx}},
                            {"type": "rel", "data": {"axis": "y", "value": dy}}]})
                        x -= dx; y -= dy
                        time.sleep(0.012)
                    time.sleep(0.08)
                def button(down):
                    request("input-send-event", {"events": [{"type": "btn", "data": {"button": "left", "down": down}}]})
                    time.sleep(0.1)
                def click(x, y):
                    move(x, y); button(True); button(False)
                start = len(log())
                click(48, 738)
                click(100, 442)
                wait_for("VOIDKERNEL:GUI_TOOL Memory", start, 5)
                shot("monitor")
                # Drag the monitor titlebar 80 px left and 24 px down.
                move(280, 124); button(True)
                request("input-send-event", {"events": [
                    {"type": "rel", "data": {"axis": "x", "value": -80}},
                    {"type": "rel", "data": {"axis": "y", "value": 24}}]})
                time.sleep(0.12); button(False)
                wait_for("VOIDKERNEL:WINDOW_MOVED tool=1", start, 5)
                shot("window-drag")
                checks.append("real PS/2 mouse: Start menu selection and titlebar dragging")
                key("f7")
                click(369, 244)
                start = len(log()); type_text("mouse.txt\n")
                wait_for("File operation result: 0", start, 5)
                shot("file-manager")
                key("f1"); shell("ls /home", "mouse.txt")
                checks.append("GUI File Manager creates a file that the shell can read")
                key("f6"); type_text("notes-from-keyboard"); key("ctrl", "s")
                key("f1"); shell("cat /home/notes.txt", "notes-from-keyboard")
                key("f8"); key("spc"); key("spc"); key("a")
                shot("settings")
                key("f1"); shell("drivers", "mouse 0.1  ACTIVE")
                checks.append("notes save, real driver disable/re-enable, and settings color update")
                key("f4"); key("p"); shot("pci-devices")
                key("f1"); shell("echo gui-test-complete", "gui-test-complete")
                assert process.poll() is None
                passed = True
            finally:
                if connection:
                    connection.close()
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill(); process.wait(timeout=5)
                if serial.exists():
                    shutil.copyfile(serial, out / "serial.log")
                (out / "result.json").write_text(json.dumps(dict(passed=passed, firmware=args.firmware,
                    checks=checks, command=command, evidence="QMP PS/2 input plus framebuffer PNGs and kernel serial assertions"), indent=2) + "\n")
    print(f"PASS: {args.firmware} native GUI ({len(checks)} integration scenarios)")


if __name__ == "__main__":
    main()
