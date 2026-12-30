# VOIDKERNEL native kernel design

Status: development source, 2026-12-30. This document describes the independent
research kernel. The Linux desktop uses its own Linux kernel and userland.

## Boot and memory

x86_64 enters long mode through Multiboot2/GRUB, normalizes bounded firmware memory
and RGB framebuffer records, initializes GDT/TSS/IDT/PIC/PIT and reserves its
kernel, boot data, framebuffer and allocation metadata. The physical allocator
currently uses only eligible frames below the 1 GiB identity-map limit.
Kernel identity mappings remain supervisor RWX, including address zero; this is
an outstanding hardening limitation. User mappings enforce writable/executable
separation and NX stacks. No SMP or general process scheduler is enabled.

A coalescing allocator manages a 4 MiB physical allocation for GUI/RAMFS objects.
IRQ guards protect current single-CPU operations. This is not an SMP heap.
The RAM filesystem holds directories and bounded files; contents are volatile.

## User execution

The x64 PE runtime creates a private address space with supervisor-only kernel
mappings and user image/stack mappings. A TSS interrupt stack and interrupt 0x80
provide checked user transitions. User-pointer copies validate mapped ranges and
permissions. Exceptions terminate the current user task; a PIT deadline contains
a noncooperative sample. Five original local PE samples exercise these paths.
Only one synchronous PE process runs at a time. See [EXE compatibility](EXE_COMPATIBILITY.md).

Older ELF, scheduler, network and VFS prototypes remain available as separately
compiled research code. Their presence does not establish runtime support.

## Other architecture ports

ARM64 QEMU virt uses EL1 vectors, GICv2 and the architectural physical timer.
RISC-V QEMU virt uses OpenSBI, S-mode traps and SBI timer requests. Both validate
bounded FDT memory data, exercise a limited frame pool and heap/RAMFS, and provide
serial shell commands. Their flat-address implementation has no equivalent user
isolation, GUI or Linux ABI. See [architecture status](SUPPORTED_ARCHITECTURES.md).

## Verification and remaining gates

Host GCC/Clang sanitizer tests cover allocation, RAMFS, framebuffer clipping and
PE parsing/loading. QEMU tests cover real interrupts, exception return and native
GUI input. The final manifest records each particular run; historical results
are not a substitute for regression after a source change.
Persistent storage, native networking, SMP, general threads, IPC and a complete
syscall/process model remain development work.
