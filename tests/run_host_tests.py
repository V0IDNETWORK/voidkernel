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
