# VOID GLASS design and implementation

Identity: V0IDNETWORK. Direction: VOID - ENTER THE UNKNOWN.
Use coherent near-black surfaces, bright electric blue/cyan, accessible text and
focus states, restrained glow and deliberate transparency. ARCTIC is a coherent
light alternative. Effects must preserve readability and response time.

## Current implementation

The native x86_64 desktop is a clipped, double-buffered software framebuffer GUI
with the supplied silver logo in boot and desktop. It is not a GPU compositor and
does not claim KWin-style blur or certified frame rate.

The Linux track uses Plasma/KWin/Wayland for window management and compositor
integration. userland/desktop contains the original Qt/QML control application;
the KWindowEffects bridge requests blur and checks compositor availability.
Offscreen rendering tests QML loading/rendering only. Actual KWin blur, guest
interaction and performance need independent QEMU/hardware evidence.

VOID Glass Control currently changes its own palette and preferences. Complete
Plasma/GTK/terminal/icon/dock/boot propagation is not implemented. The ten palettes
are VOID BLACK, CYBERPUNK, GHOST, MATRIX, PHANTOM, NEON BLUE, CRIMSON, ARCTIC,
OBSIDIAN and QUANTUM. Core tests check text/muted/accent contrast against surfaces.

| Profile | Current application behavior |
|---|---|
| Ultra Visual | motion and compositor blur requested; 750 ms metric refresh |
| Balanced, default | motion and blur requested; 1000 ms refresh |
| Performance | motion/blur off; 2000 ms refresh |
| Reduced Motion | motion off; blur requested; 1000 ms refresh |
| Low Graphics | motion/blur off, opaque background; 3000 ms refresh |

These preferences do not tune CPU governors, kernel scheduling, GPU clocks or
background services. GPU acceleration cannot be inferred from an available blur
API, especially with software rendering in QEMU.

## Remaining design gates

The fully custom floating dock/shell, system-wide Theme Studio import/export,
animated boot/login integration, complete icon family, dynamic wallpapers and
full-system effects remain planned. Existing controls must keep actual behavior;
never add dead buttons or invented system values to suggest completion.

Use adaptive layouts and keyboard focus; keep desktop windows outside Core.
Measure frame time, input latency, startup and memory on Balanced before tuning
Ultra Visual. Validate reduced motion, high contrast and low-resource fallback.
See [GUI_DESIGN.md](GUI_DESIGN.md), [desktop gates](docs/roadmap/VOID_DESKTOP_IMPLEMENTATION_PLAN.md)
and [shared theme/Core boundaries](docs/architecture/VOID_CORE.md).
