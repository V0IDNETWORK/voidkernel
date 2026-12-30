"""Verify target object generation and symbol tools, not OS architecture support."""
from pathlib import Path
import json
import subprocess

directory = Path("build/toolchain-smoke")
directory.mkdir(parents=True, exist_ok=True)
source = directory / "probe.c"
source.write_text("unsigned long probe(unsigned long x) { return x + 1; }\n")
results = []
for arch, machine in (("x86_64", "Advanced Micro Devices X86-64"),
                      ("aarch64", "AArch64"), ("riscv64", "RISC-V")):
    binary = directory / f"{arch}.o"
    command = ["clang", f"--target={arch}-none-elf", "-std=c17",
               "-ffreestanding", "-fno-stack-protector", "-c", str(source),
               "-o", str(binary)]
    subprocess.run(command, check=True)
    header = subprocess.check_output(["llvm-readelf", "-h", str(binary)], text=True)
    if machine not in header:
        raise SystemExit(f"Wrong object machine for {arch}")
    results.append({"architecture": arch, "machine": machine,
                    "scope": "compile-only object probe, not kernel support"})
for tool, arguments in (("gdb-multiarch", ["-batch", "build/x86_64/voidkernel.elf",
                                          "-ex", "info address kernel_main"]),
                        ("lldb", ["--batch", "-o",
                                  "target create build/aarch64/voidkernel.elf",
                                  "-o", "image lookup -n arm64_main"])):
    text = subprocess.check_output([tool, *arguments], text=True)
    results.append({"tool": tool, "operation": "read local symbols", "output": text.strip()})
report = Path("build/test-results/toolchain-smoke.json")
report.parent.mkdir(parents=True, exist_ok=True)
report.write_text(json.dumps(results, indent=2))
print("PASS: x86/ARM64/RISC-V object targets and GDB/LLDB symbol access")
