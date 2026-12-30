# Security policy

VOIDKERNEL is a research/bootstrap kernel. No release is currently certified
for hostile workloads, production data or real hardware. Present trust
boundaries and unfixed activation blockers are documented in
[security audit](VOIDKERNEL_SECURITY_AUDIT.md) and
[security model](VOIDKERNEL_SECURITY_MODEL.md).

Verified PC behavior includes bounded boot parsing, frame ownership checks,
exception/PIT/keyboard paths in QEMU, and host memory-safety regressions.
Dedicated exception stacks exist; only the breakpoint-return path is
integration tested. NX support is enabled, but bootstrap mappings remain
RWX and include page zero. User isolation, safe syscalls, Secure Boot,
capabilities, encrypted storage and sandboxed applications are not implemented.

Prototype syscall/ELF/process/scheduler paths are excluded from boot. The
INT 0x80 gate is DPL0 until safe protected execution is established.
Compiler/sanitizer success is not a security proof. No hardware support or
service restart security claim should be inferred from a data structure.

Report potential vulnerabilities privately to **ilianothingg@gmail.com**,
subject `[SECURITY] VoidKernel: <brief description>`. Include affected source
or artifact hash, build/firmware/emulator versions, minimal reproducer,
observed impact and proposed mitigation. Do not include live secrets.
Do not open a public issue for undisclosed exploitable vulnerabilities.

Reports are reviewed against actual reachability and implementation state.
Do not promise a response deadline, fixed version or supported tagged release
without an active maintainer commitment. Coordinated disclosure and clear
credit remain project goals.
