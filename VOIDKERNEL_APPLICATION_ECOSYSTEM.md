# Application ecosystem

The first application target is a static native ELF program linked against a
small VOIDKERNEL runtime and versioned syscall/IPC stubs. C17 and assembly
are the initial systems baseline; C++, Rust and other languages need a
documented runtime/allocator/unwind/TLS contract before support is claimed.
No user program executes in the current validated foundation.

Packages should declare identifier/version, publisher, architectures, ABI
versions, executable hashes, dependencies, resource budgets, service exports
and requested permissions. Installation validates metadata and signatures
through reviewed libraries, stages content, resolves versions, then commits
atomically. Removal and rollback must not strand active service handles.

The SDK exposes device-independent application lifecycle, files, networking,
audio, input, surfaces, notifications and permission requests. Desktop and
mobile applications share service protocols; layouts adapt to size, input,
density and orientation. Background execution, focus and energy policy remain
system-controlled. Plan a testable widget/text stack with keyboard navigation,
screen readers, scaling, localization, Persian shaping and RTL.

POSIX is an optional compatibility personality. Start with file descriptors,
read/write, process startup, clocks and poll-like waiting where they fit the
native model. `fork`, signals and full POSIX conformance need separate
requirements and tests. Sharing syscall numbers with Linux does not implement
Linux's ABI. Android ART/Binder/framework/vendor HAL and Linux/Windows API
compatibility are separate long-term runtime projects. Web apps need a
ported browser engine and sandbox, not just HTTP support.

Package-manager and compatibility research must include dependency conflicts,
license/redistribution limits, upgrade recovery and per-package test suites.
See [runtime framework](VOIDKERNEL_APPLICATION_RUNTIME.md).
