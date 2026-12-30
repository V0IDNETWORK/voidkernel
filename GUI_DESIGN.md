# VOID graphical interfaces

Identity: V0IDNETWORK. Dark mode uses near-black surfaces, bright electric blue
or cyan accents, readable foregrounds and visible focus. The supplied silver VOID
logo is preserved in assets/void.jpg and embedded for native boot/desktop use.

## Native kernel desktop

The x86_64 framebuffer desktop is software rendered. It has a taskbar, Start menu,
focus/z-order, movable/minimizable/closable windows and real PS/2 input. Tools:
Terminal, Memory, Processor, Drivers, Applications, Notes, Files and Settings.

Metrics come from the kernel allocators, PIT/IRQ counters, PCI enumeration and PE
runtime. CPU activity is an idle-tick estimate. Files and Notes use volatile RAMFS.
File Manager supports folder navigation, creation, copy/paste, rename, deletion,
search and opening; the shell additionally supports path-based move operations.

The renderer is clipped and double buffered. It limits redraw cadence and does
not claim GPU blur, a general compositor or 60 FPS certification. BIOS and UEFI
QMP tests inject keyboard/mouse input and assert both pixels and kernel events.

## Linux desktop direction and current implementation

Plasma/KWin/Wayland provide desktop window management and compositor effects.
The original Qt/QML VOID Glass Control application implements System Pulse,
NetScope inspection, Driver Center inspection, Package Studio actions, ten theme
palettes, performance/motion preferences, IANA timezone selection and local logs.
Its asynchronous worker keeps network/hardware subprocesses off the GUI thread.
The small KWindowEffects bridge requests compositor blur and reports availability.

Current ten-theme selection changes this VOID application; system-wide Plasma,
GTK, dock, terminal and boot theme propagation remains a separate implementation
gate. Offscreen QML rendering validates the application, not independent guest
boot or actual KWin effects. Guest screenshots and tests must establish those.

A fully custom floating shell, mobile launcher, GPU performance certification,
Theme Studio import/export and system-wide effect controls are not completed.
Use the [desktop plan](docs/roadmap/VOID_DESKTOP_IMPLEMENTATION_PLAN.md) for gates.
