# VOIDKERNEL source audit

Scope: every original file in the [73-file inventory](docs/testing/original-inventory.json),
including all headers, assembly, C, README files, policy documents, scripts,
CI and issue templates. Original hashes and a local recovery archive were
captured before source modifications. No history or earlier conversation
artifacts were available. Findings below are source inspection unless an
executable check is named. Severity describes impact and exposure separately.

| ID | Severity | Original location and finding | Disposition |
|---|---|---|---|
| S01 | Blocker | `include/kernel/types.h`: `bool` conflicts with selected C23 mode; size/printf typedefs disagree with LP64 formats | Compiler-derived types; C17 pinned; C23 migration remains explicit |
| S02 | Blocker | `include/lib/stdio.h`: unavailable `stdarg.h` with `-nostdinc`; `UINT64_MAX` absent for ELF | Builtin va-list declarations, limit macros |
| S03 | Blocker | `Makefile`: `gdt.c`/`gdt.asm`, `isr.c`/`isr.asm` map to identical objects; `.d` files not emitted by compile rule | Distinct `.c.o`/`.asm.o`, `-MMD -MP` |
| S04 | Blocker | `gdt.asm` references static `gdtr` in `gdt.c` | GDTR linkage repaired; image links with no undefined symbols |
| S05 | High | `boot.asm`: `rep stosd` without clearing DF; no long-mode/NX checks | DF cleared; feature checks before MSRs |
| S06 | High | `gdt.c`, `idt.c`: IST1/2/3 selected with all TSS IST pointers zero; TSS G bit set | Dedicated stacks, byte limit; breakpoint test only |
| S07 | High | `isr.asm`: asynchronous C calls have no independent stack alignment; #VC/#SX use wrong error-code stubs | Save frame pointer, align calls; stub classes fixed |
| S08 | High | `mm/pmm.c`: unbounded tag sizes, zero stride division, unchecked region wrap, boot modules not reserved | Bounded common boot adapter, reservation table, malformed-input tests |
| S09 | High | `mm/pmm.c`: arbitrary/reserved/unaligned free allowed, page-zero accounting double decrement, no IRQ exclusion | Separate eligibility/ownership maps and IRQ save/restore |
| S10 | High | PMM promises 512 GiB but boot maps only 1 GiB; direct pointer allocations can fault | Explicit 1 GiB bootstrap allocator cap |
| S11 | High | `mm/vmm.c`: walkers treat huge-page data as child tables and can overwrite mappings | Huge-page mutation rejected; existing mapping rejected; QEMU assertions |
| S12 | High, dormant | New VMM spaces copy upper entries while kernel lives in lower half; switching loses kernel mapping; range mapping lacks transactional rollback | Prototype not exposed to users; higher-half/ownership specification required |
| S13 | Critical if activated | `kernel/elf.c`: unchecked addition and header sizes, filesz greater than memsz, unrestricted virtual addresses, ET_DYN without relocations, incomplete rollback | Removed from trusted boot link; compile-only; complete loader rewrite/verification gate |
| S14 | Critical if user entry exists | `sys/syscall.c`: raw pointers and unbounded strings, negative statuses negated into success, truncating FDs, exit halts CPU | DPL0 gate; dispatch excluded from boot; user-copy/ABI gate |
| S15 | High, dormant | `proc/process.c`: zeroed states are EMBRYO while allocator searches DEAD, so no free slots; incomplete thread trampoline/entry argument; destroy leaks address-space object | Documented prototype; not activated |
| S16 | High, dormant | `sched/scheduler.c`: replaces PIT IRQ handler; inline assembly changes compiler-owned stack/registers; no wake scan; unsafe run-queue membership | Removed from boot; architecture context-switch specification required |
| S17 | Medium | `lib/stdio.c`: empty `kvprintf` emits 1023 uninitialized bytes; panic `%016lx` not understood | Zero-output fix, bounded width, regression tests |
| S18 | Medium | `lib/mem.c`: alignment/size arithmetic wraps, bad alignment accepted, `kfree` no-op | Not in trusted link; bounded reclaiming allocator pending |
| S19 | Medium, dormant | `fs/vfs.c`: overlong path components split instead of rejected; mount truncation and missing node/null/lifetime checks | VFS held behind unit-test/permission/mount lifecycle gate |
| S20 | High if activated | `framebuffer.c`: unchecked tags, dimensions/pitch arithmetic, short-height scroll underflow, color-field shifts, physical mapping assumption | Inactive prototype; serial remains diagnostic path |
| S21 | Medium | `keyboard.c`: busy polling and unsynchronized event consumption; ignores hardware-controller timeout | IRQ-protected consumer, halt wait; controller/discovery still PC-only |
| S22 | Medium | `serial.c`: transmit can hang forever after failed UART init | Bounded transmit; init failure halts boot; no recovery framework yet |
| S23 | Medium, dormant | `net.c`: receive discards all packets; `kfree` leaks; checksum uses native unaligned word casts | Not a network stack; no NIC or reachable external packets |
| S24 | High process risk | CI masks QEMU failures; tool downloads lack authenticated pinned digests; no tests, optional dependency failure | Fail-closed tests/CI; LLVM distro packages used; old cross builder is legacy |

`kernel/log.c` also accepts negative log levels as array indices, and logging
is not SMP/reentrancy safe. This increment bounds the level index; per-CPU
logging and panic recursion handling remain debt. `lib/string.c` uses caller
owned bounds; those APIs do not validate C strings. `memmove` comparison now
uses integer addresses instead of ordering unrelated object pointers.

The README references nonexistent `multiboot2.asm`, `idt.asm`, and misplaced
architecture headers. Changelog claims all 256 stubs, isolated processes,
preemption and complete memory management without tests; those claims have
been superseded by the evidence table. `net.h` provides packet definitions,
not protocol implementations. SMP IPI routines are no-ops.

## Verification coverage

Core parser/PMM/string/format tests run the actual C implementation with host
sinks only for output; no mock is counted as hardware support. Every original
C translation unit compiles in the core or explicit `prototypes` target with
GCC and LLVM. Compilation is not execution proof. BIOS/OVMF boot tests check
memory writes, huge-page guards, exception return, PIT progress and PS/2 echo.
ARM64 has its own boot contract and assertions. Remaining source risks above
are deliberately visible, rather than described as fixed by exclusion.
