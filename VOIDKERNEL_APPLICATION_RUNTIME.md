# Unified application execution framework

Status: designed. Place the format/runtime broker in an ordinary restricted
service; the kernel accepts only validated native process construction
operations through its object/VM APIs.

Pipeline: identify bounded format → determine CPU/ABI and package identity →
resolve versioned dependencies → select a native loader/runtime/translation
provider → evaluate permission/resource policy → construct restricted
processes and handles → start → monitor → report exit/crash and release
resources. Each step returns structured failure and is cancellable.

A provider manifest states supported format/architecture/ABI versions,
required services, sandbox constraints, JIT requirement and cost class.
Providers cannot grant themselves capabilities or silently download/execute
dependencies. The package manager supplies authenticated staged objects;
the policy broker independently authorizes requested access. Executable
mapping requires immutable verified content and W^X; JIT uses an explicit
write-to-execute transition policy.

Process startup defines argument/environment size limits, UTF-8 handling,
stack alignment, aux data, TLS and inherited handle rights. A crash monitor
collects bounded metadata/core data according to privacy policy, not arbitrary
secrets. Accounts charge shared memory, page tables, pinned buffers, CPU,
threads and runtime helper processes to the originating application.

First acceptance: a static native test prints through a bounded syscall,
accesses only its granted resources, faults without killing the kernel and
exits with every page/handle reclaimed. Then implement multi-process IPC
and dependency-aware dynamic loading. Foreign runtimes are optional packages
with their own conformance suites and measured translation overhead.
