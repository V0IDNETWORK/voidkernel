# Local build and source review — 2026-12-30

VOIDKERNEL was built and run on this Windows computer using its Ubuntu 26.04
WSL2 environment. x86_64, AArch64 and RISC-V 64 images passed their actual QEMU
boot assertions. This is a bootstrap prerelease, not a complete application OS
or a production/hardware-support claim.

## Files and review scope

A pre-change recovery archive and hashes preserve all 217 supplied project
files under build/local-20261230/source-before.tar.gz and source-before.json.
The maintained source, headers, assembly, Makefile, CI, scripts, JSON, docs and
existing evidence were reviewed. The repeatable full-tree inventory is
build/local/file-review.json: each file is read and hashed; Python AST, JSON,
Bash syntax, local Markdown links and credential-pattern checks are recorded.
Generated build caches, downloaded third-party skill research, Python bytecode
and Git metadata are excluded from the maintained project-file count.

All 28 C translation units were checked with cppcheck warning, performance and
portability checks. Both LLVM and GCC compiled the entire x86 core/prototype
set with the configured warnings treated as errors. A clean static result is
not a memory-safety or functional proof for the excluded prototypes.

The requested modern-c-cpp-standards and test-before-deploy guidance was used.
The project explicitly pins freestanding GNU C17 and target ABIs. The supplied
Kotlin/Retrofit, React/UI, Flutter/Django/WEMBO, SEO/schema/site, Instagram and
video skills have no matching application here. Named webapp-testing,
ui-ux-pro-max, ui-styling and TRTC skill files were absent from both local skill
roots; they are not prerequisites for this kernel, so no unrelated skills or
applications were installed.

## Bugs reproduced and fixed

- PS/2 extended navigation codes were interpreted using the keypad ASCII
  table. A real QMP Up-then-A input produced voidkernel> 8a. The driver now
  separates extended navigation codes and fake Print Screen Shift codes.
  The real boot harness checks that Up-then-A produces only voidkernel> a.
- The Multiboot2 header requested a graphics framebuffer while the active
  output driver requires EGA text. The visible QEMU window stayed black while
  serial boot succeeded. The header now declares optional EGA console support,
  and BIOS GRUB output requests text mode. The actual emulated VGA screenshot
  was inspected; it displays the boot log and prompt. OVMF remains serial-only.
- Recursive ARM64 tests inherited a caller's BUILD_DIR, risking output reuse
  across incompatible architectures. ARM64 and RISC-V tests now select explicit
  per-architecture directories and LLVM targets.
- Windows launchers now invoke WSL executables directly to preserve Windows
  paths. The .cmd entry points use a process-scoped PowerShell execution policy;
  the machine-wide policy is unchanged.

## Remaining activation blockers

These are present source defects or missing implementations, not regressions
introduced by this change. The affected prototypes remain excluded from the
trusted boot image, so no user-program reachability is claimed.

| Severity before activation | Location | Concrete failure and effect |
|---|---|---|
| High | kernel/elf.c:118, :142, :187 | Addition-based metadata bounds can wrap; filesz is not bounded by memsz; partial mapping failure frees frames while prior mappings remain. A malformed image or mapping failure can corrupt memory. |
| High | mm/vmm.c:131 | New spaces copy only upper PML4 entries while the running kernel uses a lower-half identity map. Switching to an otherwise empty new space would remove executing kernel/stack mappings. |
| High | sys/syscall.c:37, :54, :149 | Negative status constants are negated into positive results; user buffers and strings are dereferenced directly. These APIs require safe-copy and coherent error contracts before any user gate. |
| High | drivers/framebuffer/framebuffer.c:295, :324 | The legacy raw-tag walker does not validate remaining span or minimum tag size. A zero-size tag can stall it, and truncated metadata can be read outside the boot span. |
| High | sched/scheduler.c:207, :286 | Scheduler registration replaces the PIT owner; no sleep-wake queue is implemented and context switching remains a prototype. Enabling it would break timer progress and scheduling semantics. |
| High | arch/x86_64/boot/boot.asm | The first GiB, including null, remains supervisor RWX; no user isolation or section/page permission enforcement is claimed. |

Storage filesystems, networking, application execution, SMP, protected user
mode, graphics, mobile drivers and physical machines remain outside this
verified bootstrap scope. The x86 PMM manages only frames below 1 GiB even in
the 2 GiB guests. ARM64/RISC-V are serial-only independent bring-up images.

## Executed evidence

The [machine-readable local manifest](evidence/local-20261230/manifest.json)
contains exact commands, exit codes, elapsed host times and artifact hashes.
All 21 recorded checks passed. After the visible-console fix, the changed x86
image, DWARF data, GCC link and all four BIOS/UEFI configurations were rerun;
unchanged host sanitizer, ARM64 and RISC-V results were retained explicitly.

| Verification | Actual result |
|---|---|
| Three architecture builds | LLVM linked x86_64, AArch64 and RISC-V 64; no undefined symbols |
| DWARF verification | All three ELF debug structures passed llvm-dwarfdump --verify |
| x86 BIOS and OVMF, 128 MiB and 2 GiB | Boot, PMM write/free, VMM guards, int3 return, PIT, Up/A PS/2 regression passed |
| AArch64 QEMU virt/cortex-a53, 128 MiB | Stack/BSS path, EL report, PL011, DTB-header marker and idle passed |
| RISC-V QEMU virt/rv64/OpenSBI, 128 MiB | Single-hart S-mode entry, stack/BSS path, NS16550, DTB-header marker and idle passed |
| GCC and Clang ASan/UBSan host tests | Boot bounds, PMM reservations/ownership/exhaustion, formatting and memmove regressions passed |
| Seeded parser fuzzing | 10,000 iterations completed without a reported sanitizer fault; finite campaign |
| Negative boot harness | A blank ISO failed despite a seeded stale success log |
| Whole-tree C static check | 28 C files checked; no reported warning/performance/portability errors |
| Source/docs/scripts | Full-tree format/link/credential-pattern checks, documentation spec checker, Bash and PowerShell syntax checks passed |
| Visible BIOS output | [Real QEMU VGA screenshot](evidence/local-20261230/x86_64-bios-128M.png) inspected; readable log/prompt |

Host: Linux 6.18.33.2-microsoft-standard-WSL2 with glibc 2.43. QEMU 10.2.1 uses
TCG, so recorded elapsed times include host/emulator/firmware overhead and are
not native-hardware performance results. No load/soak, physical-device,
pen-test or production-readiness claim is made.

## Reproduce and use

~~~powershell
.\Build-VOIDKERNEL.cmd -Validate
.\Run-VOIDKERNEL.cmd
.\Run-VOIDKERNEL.cmd -Arch aarch64
.\Run-VOIDKERNEL.cmd -Arch riscv64
~~~

Use the ZIP release for the project plus tested images. Architecture archives
contain their respective ELF/raw/ISO/map artifacts and boot evidence. Checksums
are included. Commands and current platform limits are in
[local build instructions](LOCAL_BUILD.md).

The original upstream Git history is preserved; generated build products are
release assets rather than repository source. Any remote CI result is reported
separately from these executed local results. Release recommendation: suitable
as an explicitly limited bootstrap prerelease; not ready for production or
hostile workloads.
