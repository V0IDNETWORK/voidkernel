"""Compile and execute host core tests with two compilers and sanitizers."""
from pathlib import Path
import subprocess

output = Path("build/host")
output.mkdir(parents=True, exist_ok=True)
sources = ["tests/host_core.c", "kernel/boot_info.c", "mm/pmm.c",
           "lib/string.c", "lib/stdio.c"]
for compiler in ("gcc", "clang"):
    binary = output / f"core-{compiler}"
    command = [compiler, "-std=gnu17", "-O1", "-g", "-Wall", "-Wextra",
               "-Werror", "-Wno-format-zero-length", "-fno-builtin",
               "-DVOIDKERNEL_HOST_TEST", "-Iinclude",
               "-fsanitize=address,undefined", "-fno-omit-frame-pointer",
               *sources, "-o", str(binary)]
    subprocess.run(command, check=True)
    subprocess.run([str(binary.resolve())], check=True, timeout=30)
    print(f"PASS: {compiler} ASan+UBSan", flush=True)

for compiler in ("gcc", "clang"):
    binary = output / f"services-{compiler}"
    subprocess.run([compiler, "-std=gnu17", "-O1", "-g", "-Wall", "-Wextra", "-Werror",
        "-fno-builtin", "-DVOIDKERNEL_HOST_TEST", "-Iinclude", "-fsanitize=address,undefined",
        "-fno-omit-frame-pointer", "tests/host_services.c", "mm/heap.c", "fs/ramfs.c",
        "lib/string.c", "-o", str(binary)], check=True)
    subprocess.run([str(binary.resolve())], check=True, timeout=30)

subprocess.run(["python3", "tools/build_winapps.py", "--output", "build/host/winapps"], check=True)
for compiler in ("gcc", "clang"):
    binary = output / f"graphics-pe-{compiler}"
    subprocess.run([compiler, "-std=gnu17", "-O1", "-g", "-Wall", "-Wextra", "-Werror",
        "-fno-builtin", "-DVOIDKERNEL_HOST_TEST", "-Iinclude", "-fsanitize=address,undefined",
        "-fno-omit-frame-pointer", "tests/host_graphics_pe.c", "kernel/pe.c", "kernel/boot_info.c",
        "drivers/display/canvas.c", "lib/string.c", "-o", str(binary)], check=True)
    subprocess.run([str(binary.resolve()), "build/host/winapps/hello.exe", "build/host/winapps/kernel32.dll"],
                   check=True, timeout=60)
subprocess.run(["python3", "tests/test_exeinfo.py"], check=True)

for compiler in ("gcc", "clang"):
    binary = output / f"desktop-bounds-{compiler}"
    subprocess.run([compiler, "-std=gnu17", "-O1", "-g", "-Wall", "-Wextra", "-Werror",
        "-fno-builtin", "-ffunction-sections", "-fdata-sections", "-Iinclude",
        "-fsanitize=address,undefined", "-fno-omit-frame-pointer",
        "tests/host_desktop_bounds.c", "-Wl,--gc-sections", "-o", str(binary)], check=True)
    subprocess.run([str(binary.resolve())], check=True, timeout=30)
