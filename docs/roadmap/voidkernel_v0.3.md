# v0.3: isolated native userspace and services

## Current state
No safe user entry, IPC, init, mounted filesystem or executable runtime exists.
Old ELF/syscall/VFS/process implementations are audited prototypes.

## Required research
ELF/ABI/CRT/TLS, safe uaccess/fault recovery, handle rights/revocation, bounded
IPC, service recovery and minimal libc/POSIX semantics.

## Architectural decisions
Static native ELF first; reject unsupported dynamic loading. Version native
ABI independently of Linux numbers. Processes own VM/handles; threads own
execution. User init and policy services communicate through explicit protocols.

## Exact files and components affected
`kernel/elf.c`, `sys/syscall.c`, `proc/process.c`, `fs/vfs.c`, new
`kernel/handle.c`, `kernel/ipc.c`, `user/crt/`, `user/libc/`, `user/init/`,
`user/shell/`, `services/`, `fs/tmpfs/`, `tests/unit/elf/`, `tests/security/`.

## Implementation tasks
Transactional ELF validator/loader; bounded copy-in/out; protected EL0/ring3
entry; exit/reaper; handles/quotas; IPC/waits; init/log/config/device/time
services; RAM filesystem; simple shell, utilities and environment.

## Dependencies
v0.2 acceptance plus native-runtime, security-capabilities, ipc-services and
storage-filesystems RAM subset. No dynamic drivers or arbitrary foreign apps.

## Security implications
Malformed binaries and pointers cannot alter kernel mappings. Rights are
attenuated, revoked and generation checked. Faults terminate only the owning
process. No permissive fallback when capability/loader validation fails.

## Testing requirements
ELF fuzz/rollback corpus, all allocation failure points, syscall pointer faults,
cross-process access denial, stale handles, IPC cancellation and service crash
restart, repeated process lifecycle with page/handle counts restored.

## Acceptance criteria
Native program prints, uses RAM files/IPC and exits on both architectures; a
hostile program cannot escape permissions or halt the kernel; init recovers
one failed service within bounded retries.

## Potential failure scenarios
Dangling partial ELF mappings, leaked process pages, reused endpoint replies,
privilege expansion via handle transfer, startup dependency cycle.

## Rollback strategy
Disable the new native execution path and restore v0.2 artifacts if any
isolation invariant fails; preserve reproducer corpus and rejected image hash.
