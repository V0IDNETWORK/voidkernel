"""Collect actual host core source coverage; never call it kernel coverage."""
from pathlib import Path
import os
import subprocess

directory = Path("build/coverage")
directory.mkdir(parents=True, exist_ok=True)
binary = directory / "host-core"
raw = directory / "host.profraw"
profile = directory / "host.profdata"
sources = ["tests/host_core.c", "kernel/boot_info.c", "mm/pmm.c",
           "lib/string.c", "lib/stdio.c"]
subprocess.run(["clang", "-std=gnu17", "-O0", "-g", "-fno-builtin",
                "-fprofile-instr-generate", "-fcoverage-mapping",
                "-DVOIDKERNEL_HOST_TEST", "-Iinclude", *sources, "-o", str(binary)],
               check=True)
environment = dict(os.environ, LLVM_PROFILE_FILE=str(raw.resolve()))
subprocess.run([str(binary.resolve())], env=environment, check=True)
subprocess.run(["llvm-profdata", "merge", "-sparse", str(raw), "-o", str(profile)], check=True)
report = subprocess.check_output(["llvm-cov", "report", str(binary),
                                  f"-instr-profile={profile}", *sources[1:]], text=True)
(directory / "summary.txt").write_text(report)
subprocess.run(["llvm-cov", "show", str(binary), f"-instr-profile={profile}",
                "-format=html", f"-output-dir={directory / 'html'}", *sources[1:]],
               check=True, stdout=subprocess.DEVNULL)
print(report)
