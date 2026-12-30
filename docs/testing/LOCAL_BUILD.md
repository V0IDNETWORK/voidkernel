# Build and run on Windows or Linux

These commands build VOIDKERNEL itself in Ubuntu/WSL on your computer.
QEMU runs the resulting images with disposable RAM and no host disk attached.
The current deliverable is a bootstrap kernel, not a desktop or application OS.

## Windows PowerShell

From the project directory, with the existing Ubuntu WSL distribution:

~~~powershell
.\Build-VOIDKERNEL.cmd -Validate
.\Run-VOIDKERNEL.cmd
~~~

The build script produces all implemented targets: x86_64, AArch64 and
RISC-V 64. Use -Arch x86_64, -Arch aarch64 or -Arch riscv64 for a single target.
The default output directory is build/local. -Validate executes the host
sanitizers, image boot assertions, compiler checks and source/document review.
Read build/local/manifest.json and build/local/logs for exact outcomes.

The default run command opens the x86_64 VGA console through WSLg. The current
console echoes PS/2 input; it does not implement shell commands. Close the
QEMU window to stop the guest. Use -Detach to return to PowerShell immediately.

~~~powershell
.\Run-VOIDKERNEL.cmd -Firmware uefi
.\Run-VOIDKERNEL.cmd -Arch aarch64
.\Run-VOIDKERNEL.cmd -Arch riscv64
~~~

AArch64 and RISC-V currently have serial-only consoles and run in the terminal.
For those terminal guests, Ctrl+C stops the foreground QEMU process. They have
no keyboard shell, user runtime or desktop. The launcher uses 128 MiB and one
CPU; these are the tested bring-up configurations, not hardware support claims.

## Linux or Ubuntu/WSL terminal

~~~sh
python3 tools/build_local.py --validate
python3 tools/run_local.py
python3 tools/run_local.py --arch aarch64
python3 tools/run_local.py --arch riscv64
~~~

Install the packages in [required toolchains](../../VOIDKERNEL_REQUIRED_TOOLCHAINS.md).
The RISC-V binary is shipped by qemu-system-riscv on Ubuntu 26.04; some earlier
distributions include it in qemu-system-misc. The binary required by make check
is qemu-system-riscv64. QEMU's default OpenSBI firmware is used for RISC-V.

## Implemented boot targets

| Architecture | Artifact | QEMU target | Current behavior |
|---|---|---|---|
| x86_64 | build/local/x86_64/voidkernel.iso | PC BIOS or OVMF UEFI | Frame allocator, guarded bootstrap VMM operations, exceptions, PIT, PS/2 text echo |
| AArch64 | build/local/aarch64/voidkernel.bin | virt, cortex-a53 | Stack/BSS, exception-level report, PL011 serial, DTB magic, idle |
| RISC-V 64 | build/local/riscv64/voidkernel.elf | virt, rv64, OpenSBI | Single-hart S-mode entry, stack/BSS, NS16550 serial, DTB magic, idle |

ELF and map files are also retained for debugging; ARM/RISC-V raw .bin files
are included where built. A raw RISC-V .bin is not the supported launcher input;
its ELF load/entry addresses provide the OpenSBI next-stage placement.

These three builds do not imply support for every ISA, PC, phone or board.
Additional architectures require their own entry ABI, toolchain target,
platform drivers and executable tests. No host bootloader or firmware is changed.

See the [recorded local review](LOCAL_BUILD_2026-12-30.md) and
[historical verification](VERIFICATION.md).
