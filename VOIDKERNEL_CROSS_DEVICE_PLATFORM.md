# Shared cross-device platform

One kernel object model, native ABI versioning scheme, package identity, IPC,
permissions, filesystem/service APIs and resource-accounting model support
Desktop, Laptop, Tablet and Mobile experiences. CPU architecture, board model,
optional packages and UI policy are independent dimensions. A device profile
does not imply a new kernel fork.

| Dimension | Shared foundation | Adaptation |
|---|---|---|
| Execution | Processes, handles, sandbox, runtime broker | Architecture-specific code/ABI packages |
| Graphics/input | Surfaces, focus, timestamped events, accessibility | Pointer/keyboard vs contacts/gestures, density/orientation |
| Power | Device state graph, quotas, wake sources | Battery/thermal governors and firmware operations |
| Applications | Common lifecycle and service protocols | Resizable layouts, foreground/background policy |
| Network | Socket/object policy, credentials, routing | Ethernet/Wi-Fi/cellular costs and roaming policy |
| Updates | Authenticated metadata and atomic activation | Board firmware chain, recovery and rollback storage |

Expose features by capability negotiation, not by `if phone` branches in
common kernel code. Services advertise protocol versions and available
hardware. Apps handle missing cameras, radios, touch, GPU acceleration and
power-management features explicitly. Resources are accounted by object owner
across IPC and shared buffers.

Test profiles separately: x86 desktop VM, laptop VM policy simulation, ARM64
virt, selected development board, tablet and smartphone. Simulated battery or
touch inputs validate policy logic only; they do not verify actual controllers
or battery life. The same functional suite should run where a port reaches
the relevant implementation gate, with skipped features visibly reported.
