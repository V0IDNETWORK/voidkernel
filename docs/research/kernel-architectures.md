# Kernel architecture decision study

Date: 2026-12-29. Qualitative engineering assessment for this codebase; no
cross-kernel performance benchmark was performed. Source annotations in
[SOURCES.md](SOURCES.md) separate published design evidence from our judgments.

## Approaches

Traditional monolithic kernels keep scheduling, VM, filesystems, networking
and drivers in one privileged address space. Modular monolithic kernels add
explicit interfaces and optionally dynamic modules without removing that
shared fault domain. Linux's external-module documentation demonstrates that
build and symbol/version contracts are required; VOIDKERNEL should begin
with static subsystem registration and explicit init/teardown ownership.
Dynamic code loading adds relocation, authenticity, symbol lifetime and
unload/quiescence problems and is not an initial requirement.

Microkernels move services/drivers outside the minimal scheduling, address
space and IPC core. seL4 supplies concrete capability-based isolation and
verification evidence, but its guarantees do not transfer to an unrelated
C prototype. User drivers need interrupt delegation, safe DMA, revocable
MMIO and restart protocols. IPC performance depends on message size, call
frequency, mapping/copy policy and scheduler behavior; there is no justified
universal overhead percentage for VOIDKERNEL.

Hybrid is a placement description, not a standardized architecture with
automatic benefits. Microsoft's component documentation shows explicit
user/kernel services and interfaces. A proposed VOIDKERNEL hybrid direction
must name each privileged component, message boundary and failure model.
Moving a service requires protected processes before any isolation claim.

MIT's exokernel work separates secure resource multiplexing from application
abstractions supplied by library OSes. It offers specialization but pushes
resource coordination, sharing and application/runtime complexity outward.
This is useful for future explicit buffer/resource APIs, not a shortcut to
the requested general-purpose multi-user environment.

Nanokernel has no single implementation contract across literature/products.
Here it means a minimal hardware interrupt/context/scheduling substrate, not
a full OS architecture. A tiny substrate still needs VM, policy, services
and device lifecycle. Use minimal architecture primitives as a design
discipline without adopting the label as a complete product decision.

Barrelfish's multikernel treats cores as a distributed system with explicit
messages and replicated state. Its published results motivate topology-aware
design, but do not establish that a dual-core 2 GiB phone benefits from a
distributed kernel. Adopt per-CPU ownership and bounded cross-CPU messages
when SMP is measured; postpone distributed VM/resource replication.

MirageOS specializes a library OS and application into a deployment image.
Unikernels suit narrow services/appliances with small composition, but are
poor primary matches for arbitrary multi-user apps, drivers and desktop/phone
experiences. Consider isolated appliance workloads as a later deployment
profile, not the only execution model.

## Comparison for VOIDKERNEL

Ratings are relative judgments for the present team/code, not universal
claims. HW breadth always depends on actual drivers and firmware.

| Approach | Performance | Security | Reliability | Maintainability | HW compatibility effort | Scalability | Development complexity | Debugging | Extensibility |
|---|---|---|---|---|---|---|---|---|---|
| Traditional monolithic | Direct calls, shared caches | Large privileged TCB | Shared driver failures | Coupling grows | Drivers integrate directly | Shared-state contention risk | Lowest initial | One image, corruption spreads | Requires discipline |
| Modular monolithic | Direct calls; lifecycle cost | Same address-space trust | Component contracts help, no fault wall | Good if interfaces enforced | Existing PC code reusable | Per-CPU design feasible | Manageable incremental | Straightforward bring-up | Good static subsystem evolution |
| Microkernel | IPC path must be measured | Small core; DMA caveat | Restartable services if protocol correct | Strong interface boundary | User driver framework costly | IPC/topology dependent | High initial substrate cost | Distributed service tracing | Strong explicit protocols |
| Hybrid | Placement dependent | Only actual isolated parts benefit | Mixed fault domains | Can become two API models | Both driver models possible | Design dependent | High boundary/lifecycle cost | Cross-domain tracing | High if contracts coherent |
| Exokernel | Specialization potential | Secure resource checks essential | LibOS correctness varies | LibOS duplication burden | Low-level policy exposure | Resource ownership can help | High ecosystem burden | App and kernel co-debugging | High for specialists |
| Minimal nanokernel substrate | Little mechanism overhead | Small substrate, incomplete system | Upper layer dependent | Tiny base, large integration burden | All upper drivers still needed | Undefined until completed | Small base, full OS cost remains | Good early, unclear full system | Requires additional architecture |
| Multikernel | Message/topology dependent | Core separation not app isolation | Distributed recovery complexity | State replication complexity | Heterogeneity explicit | Research strength at many cores | Very high now | Distributed race/failure tracing | Promising later |
| Unikernel | Static specialization potential | Small tailored image; single-app trust | App/library fault domain | Per-image dependency updates | Platform-specific libraries | Scale by instances | Poor fit to broad app ecosystem | Specialized image tooling | Narrow purpose |

## Recommendation and reconsideration gate

Choose modular monolithic foundation because the actual tree already uses
direct calls and lacks safe VM/process execution. Add capability-oriented
objects and service protocols from the outset. Isolate policy and complex
parsers when user execution/IPC exist; keep placement reversible behind
protocols, not shared mutable driver structs.

Reassess at v0.4 using identical native workloads on x86_64/ARM64: syscall/IPC
tails, page faults, driver crash containment, restart time, memory per service
and 2 GiB idle/workload budgets. Migrate one service experimentally and
compare before changing the architecture classification. No choice can
substitute for page ownership, lock ordering or driver tests.
