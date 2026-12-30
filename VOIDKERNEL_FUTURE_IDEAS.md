# Future ideas with entry gates

These are research directions, not implementation commitments or features.

| Idea | Why consider it | Required evidence first |
|---|---|---|
| User-space driver/service migration | Reduce privileged fault surface and enable restart | VM, IPC, DMA quiescence, lifecycle and measured overhead |
| Per-CPU / NUMA resource ownership | Improve locality and avoid global contention | Working SMP, topology, contention profiles and cross-node tests |
| Library OS / unikernel deployment | Narrow appliance profile on shared native core | Stable ABI and a concrete workload with measured benefit |
| Dedicated language/compiler | Encode ownership and kernel-specific invariants | Stable native SDK, demonstrated gaps in C/Rust/C++, bootstrap plan |
| Local AI diagnostics | Help explain logs and resource incidents | Unprivileged broker, redaction, audit and explicit sensitive-action grants |
| Capability-aware package/runtime graph | Native and compatibility applications share policy | Transactional packages, handles and provider conformance |
| Reclaimable/compressed memory | Improve working sets on 2 GiB devices | Correct ownership/reclaim, leak diagnostics and measured energy/latency |
| GPU compute and mobile acceleration | Optional local models, media and graphics | Driver isolation, memory budgets, conformance and thermal control |
| Network namespaces and virtual labs | Developer/security profiles with safe isolation | Native network stack, quotas, policy and VM/snapshot correctness |

AI may suggest actions and explain diagnostics but never receives ambient
kernel, keystore, package-manager or device privileges. Run models on demand
with cancellation and memory/CPU/GPU quotas; models must be absent from Core
unless explicitly installed. Do not infer causal fault prediction accuracy
from a few log examples.

Research proposals name a workload, baseline, hypothesis, security boundary,
resource budget, experiment, failure mode and stop criterion. Architectural
ambition is maintained through testable gates rather than unsupported
production or compatibility claims.
