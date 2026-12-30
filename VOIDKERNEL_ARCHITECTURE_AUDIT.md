# Architecture audit

The supplied code is a single-address-space, statically linked PC kernel.
Directory layering gives organizational modularity, not memory isolation.
`types.h` embeds x86 I/O and CPU instructions; common process/panic/VMM headers
depend on x86 frame/page-table layouts. Firmware parsing is duplicated in
PMM and framebuffer code. Hardware ownership, allocation ownership, lock
ordering, interrupt state and error propagation are not system-wide contracts.

Boot initialization enables IRQs before process/scheduler/syscall setup, then
replaces timer ownership. Kernel text, RAM, null and device holes share RWX
huge-page mappings. The proposed upper-half user spaces do not include the
actual lower-half kernel. There is no user execution boundary to validate the
claimed user/kernel split. Device discovery assumes PC COM1, VGA, PS/2, PIC
and PIT; none is a smartphone HAL.

## Decisions

1. Retain an incremental modular monolithic kernel for bring-up. It reuses
   actual code and permits simple interrupt/memory debugging. Treat the full
   kernel and linked drivers as trusted. No loadable modules yet.
2. Specify explicit handle-based service interfaces, ownership, quotas and
   revocation before widening user space. Move policy-heavy services to user
   processes after protected address spaces and IPC pass tests. This is a
   proposed evolution, not a claim that a microkernel has been built.
3. Make x86_64 and ARM64 equal design targets with independent entry, context,
   page-table, interrupt, MMIO and firmware adapters. Shared algorithms consume
   normalized ranges/events; do not cast architecture structures across ports.
4. Separate CPU architecture, platform/board, device profile and user experience.
   AArch64 QEMU virt boot does not establish any smartphone support.
5. Require measured budgets on 2 GiB systems; avoid static worst-case tables
   sized for workstation RAM. Do not discard security checks to meet a budget.
6. Compatibility lives in sandboxed runtime services above native execution,
   with per-architecture ABI manifests. ELF/PE recognition is not execution.

Evidence and alternatives: [kernel architecture research](docs/research/kernel-architectures.md).
Full target: [master architecture](VOIDKERNEL_MASTER_ARCHITECTURE.md).
