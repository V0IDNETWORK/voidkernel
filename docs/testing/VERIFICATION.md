# Observed verification — 2026-12-29

These are executed local results, not remote CI or physical-device results.
Environment: Ubuntu 26.04 WSL2; QEMU 10.2.1 TCG; LLVM 21.1.8, GCC 15.2, NASM
3.01; actual package manifest under [toolchain](../toolchain/host-packages.tsv).

## Baseline before source edits

73 original files / 425,121 bytes; no Git metadata or runnable tests supplied.
Default make failed on the bool typedef under selected C23 mode. GNU C17
override exposed missing stdarg.h under -nostdinc. make test had no target.
make check failed for missing cross GCC and wrongly counted optional doxygen.
No original kernel or hardware functionality was counted as verified.
Original hashes: [inventory](original-inventory.json). A recovery archive
remains local at build/audit/original-source.tar.gz.

## Executed checks

| Check | Result / actual assertion |
|---|---|
| LLVM bare-metal x86 and ARM builds | Pass with -Wall -Wextra -Werror; linked with no undefined symbols |
| All original C units via core/prototypes | LLVM and GCC compile; prototype runtime behavior is unverified |
| Independent GCC x86 ELF build | Pass; not just a syntax-only compilation |
| Host core GCC + Clang ASan/UBSan | Pass: malformed boot tags/strides/EFI/modules, reservation/ownership/free/alignment/exhaustion, formatting/memmove regressions |
| x86 BIOS, 128 MiB | Pass: boot, real frame write/free, huge-page guards/query, int3 return, PIT ticks, QMP PS/2 echo |
| x86 OVMF UEFI, 128 MiB | Same pass; private pflash VARS; headless serial only |
| x86 BIOS + OVMF, 2 GiB | Same pass; PMM intentionally manages only frames below 1 GiB |
| ARM64 virt cortex-a53, 128 MiB | Pass: raw Image/BSS/stack/EL1 serial, DTB header, idle; no IRQ/MMU/scheduler |
| Negative boot harness | Blank ISO rejected despite seeded stale success log |
| Parser libFuzzer + ASan/UBSan | 10,000 seeded iterations, no reported fault; finite campaign only |
| cppcheck | No reported errors for new boot parser and PMM; not whole-kernel static certification |
| shellcheck / Python compileall | Dependency script and local Python syntax pass |
| llvm-dwarfdump --verify | Both actual x86 and ARM ELFs: no structural errors |
| Toolchain object probes | ELF objects identify x86-64, AArch64 and RISC-V; RISC-V has no kernel port |
| GDB multiarch / LLDB | Read x86 kernel_main and ARM arm64_main symbols |
| Codex skills/list | dwarf-expert and variant-analysis enabled for exact project cwd |

The automated validation runner's [15-check record](evidence/validation-summary.json)
and logs preserve the core run. Additional negative-harness, coverage and
toolchain smoke checks were then executed and preserved separately.
`tools/run_validation.py` now includes those checks for subsequent sessions.
`make test` includes the negative harness. The GitHub Actions definition was
updated but was not run remotely because this workspace has no Git history
or configured remote repository.

## Coverage and measurements

Actual host line coverage: boot parser 92.05%, PMM 98.15%, string 54.76%,
formatter 64.71%. Branch coverage is respectively 61.76%, 82.61%, 38.75%,
27.66%. This identifies test gaps; it is not whole-kernel or hardware coverage.
[Raw coverage summary](evidence/host-coverage.txt); interactive HTML is local
at build/coverage/html/.

Initial repaired x86 linker footprint was 245,760 bytes (240 KiB), including
stacks/BSS/alignment. `size` reported text 27,851, data 272, BSS 203,200 in the
observed image; ELF file bytes include debug sections and differ from runtime
footprint. PMM metadata is 65,536 bytes, compared with the old 16,777,216-byte
static bitmap. ARM image is a much smaller serial-only workload and must not
be compared as a full kernel performance result. Artifact file sizes and
SHA-256 values are in [artifact manifest](evidence/artifacts.json).

JSON records retain host seconds to serial markers; under TCG these include
firmware/emulation/I/O overhead and are not native boot benchmarks. No
syscall/context latency, throughput, GPU, app launch, idle OS RAM or battery
result is available. No claim meets the future 256–512 MiB idle target merely
because a small kernel boots in little RAM.

## Known unverified areas

User/EL0 isolation, W^X/null guards, active process/scheduler/ELF/syscalls,
SMP/APIC/ARM GIC/MMU, real storage/NIC/GPU/audio/USB/mobile controllers,
secure boot, OTA/recovery, Linux/Windows/Android runtimes and physical devices.
Exception IST stacks are allocated but NMI/DF/MCE fault injection is pending.
VGA pixels/visible layout were not inspected. Current unsupported prototypes
remain documented activation risks, not fixed subsystems.
