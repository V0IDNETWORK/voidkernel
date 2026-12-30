# Native userspace and transactional ELF loading

Status: designed / research; implementation is limited to the current state below.

## Current state
ELF/syscall/process prototypes are not safe or active. No ring-3/EL0 process runs.

## Required research
ELF64/PT_LOAD, ABI startup/TLS/auxv, user-copy fault fixups, versioned syscall errors, linking and loader rollback. Primary source index: [research](../../research/SOURCES.md).

## Architectural decisions
Static ET_EXEC for one native ABI first. Reject unsupported ET_DYN/interpreters/architectures until relocations and runtime dependencies are implemented.

## Exact files and components affected
kernel/elf.c; include/kernel/elf.h; sys/syscall.c; proc/process.c; new user/crt/; new user/libc/; new user/init/; new user/shell/; new tests/unit/elf/. Paths marked new are proposed, not existing implementations.

## Implementation tasks
Validate all offsets with subtraction; filesz<=memsz; canonical user bounds/W^X/entry; transactionally allocate/map; user-copy; entry trampoline; exit/reap; CRT; init/shell/utilities/env.

## Dependencies
memory-protection, scheduling and minimal security-capabilities.

## Security implications
No arbitrary virtual mapping, executable writable segment or kernel pointer; clean up all pages/handles on any failure.

## Testing requirements
ELF malformed corpus/ASan fuzzing; every allocation-failure point; wrong ABI, overlapping segments, unsupported relocation; user fault isolation and repeat launches.

## Acceptance criteria
Static native hello executes unprivileged, reports bounded output, faults safely and exits leak-free; unsafe binary cannot change kernel memory.

## Potential failure scenarios
Arithmetic wrap, partial map dangling after free, kernel unmapped on CR3 switch, invalid user stack or return context.

## Rollback strategy
Land changes in small independently tested steps after recording the baseline.
Keep a build-selectable previous implementation until this feature's tests pass;
never enable a weaker security path as a runtime fallback. Revert the feature
activation and its source changes if regression gates fail, preserve diagnostics,
and restore any persistent image only from a verified pre-test snapshot. Tests
use disposable guest data; no physical firmware or user disk is modified.
