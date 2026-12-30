"""Build original Windows PE32+ samples and a small kernel32.dll using LLVM."""
import argparse
from pathlib import Path
import subprocess

SAMPLES = ("hello", "files", "badptr", "fault", "hang")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    out = args.output.resolve()
    if root / "build" not in out.parents:
        parser.error("output must be below build/")
    out.mkdir(parents=True, exist_ok=True)
    def run(*command):
        subprocess.run(list(map(str, command)), check=True)
    source = root / "apps/win32"
    run("nasm", "-f", "win64", source / "kernel32.asm", "-o", out / "kernel32.obj")
    run("lld-link", "/dll", "/noentry", "/nodefaultlib", "/machine:x64",
        "/timestamp:0", f"/def:{source / 'kernel32.def'}", f"/out:{out / 'kernel32.dll'}",
        f"/implib:{out / 'kernel32.lib'}", out / "kernel32.obj")
    for name in SAMPLES:
        run("clang", "--target=x86_64-pc-windows-msvc", "-O1", "-ffreestanding",
            "-fno-stack-protector", "-fno-asynchronous-unwind-tables", "-mno-sse",
            "-mno-sse2", "-Wall", "-Wextra", "-Werror", "-c", source / f"{name}.c",
            "-o", out / f"{name}.obj")
        run("lld-link", "/nodefaultlib", "/entry:mainCRTStartup", "/subsystem:console",
            "/machine:x64", "/timestamp:0", f"/out:{out / (name + '.exe')}",
            out / f"{name}.obj", out / "kernel32.lib")
    lines = ["bits 64", "section .rodata", "align 16"]
    for name, filename in [("runtime", "kernel32.dll"), *((n, n + ".exe") for n in SAMPLES)]:
        lines += [f"global win_{name}_start, win_{name}_end", f"win_{name}_start:",
                  f'incbin "{(out / filename).as_posix()}"', f"win_{name}_end:", "align 16"]
    lines += ["section .note.GNU-stack noalloc noexec nowrite progbits"]
    (out / "embedded.asm").write_text("\n".join(lines) + "\n")
    (out / ".stamp").touch()
    print("Built native Windows x64 PE samples and original ABI runtime")


if __name__ == "__main__":
    main()
