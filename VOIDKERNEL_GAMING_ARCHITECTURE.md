# Gaming architecture

Status: research/design. No GPU acceleration, audio, controller, game runtime
or game has been implemented or tested.

Native gaming requires low-latency input and audio, process scheduling,
reliable clocks, graphics memory and synchronization, display presentation,
shader compilation, resource accounting and sandboxed installation. Begin
with software-rendered native tests after protected processes; add VirtIO GPU
for virtual display experiments, then one documented real GPU family.
Vulkan/OpenGL require functioning userspace and kernel driver contracts,
buffer sharing, fences, command validation and conformance suites.

Windows compatibility would need Wine-like API services plus a compatible
threading/VM/filesystem/graphics foundation. Proton adds a Linux/Steam/Wine
ecosystem and translation dependencies; it is not a kernel executable loader.
DirectX translation research includes D3D-to-Vulkan dependencies, shader
compiler licenses, GPU feature coverage and synchronization semantics. On
ARM64, CPU translation such as FEX/Box64 is an additional layer and presently
depends on Linux host functionality that VOIDKERNEL does not provide.

Steam and anti-cheat compatibility require platform, vendor and policy
support. Kernel drivers and DRM services cannot be assumed portable. Do not
promise universal Windows game compatibility or bypass those protections.

Measure native and translated workloads separately: FPS distribution, p95/p99
frame time, stutter, input-to-present latency, audio underruns, GPU utilization,
shader-cache behavior and resident memory on 2/4/8/16 GiB systems. Game launchers
and libraries are optional packages; background downloads obey power and
I/O policy. Sources: [runtime research](docs/research/SOURCES.md).
