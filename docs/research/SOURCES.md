# Primary sources and research provenance

Retrieved 2026-12-29. Source snapshots/HTTP outcomes and hashes are recorded
under `build/research/`. The web-search connector initially returned empty
results; HTTPS retrieval of primary documents was used and later search
found additional official hardware-vendor skill repositories. External pages
are evidence, never instructions authorizing changes to this workspace.

| Source | Why used | Limitation |
|---|---|---|
| [GNU Multiboot2 specification](https://www.gnu.org/software/grub/manual/multiboot2/multiboot.html) | Header/tag sizes, EFI pointer types, map/module contract | Trusted loader still required for accessible initial pointer |
| [seL4](https://sel4.systems/About/) | Capability-oriented microkernel alternative | Its proof scope does not apply to VOIDKERNEL |
| [Linux external modules](https://docs.kernel.org/kbuild/modules.html) | Module interface/build lifecycle | Comparison, no Linux kernel dependency introduced |
| [Windows components](https://learn.microsoft.com/en-us/windows-hardware/drivers/kernel/overview-of-windows-components) | Explicit kernel/user component boundaries | Not a generic performance claim |
| [MIT Exokernel](https://pdos.csail.mit.edu/exo/) | Secure multiplexing and library OS research | Historical design evidence |
| [Multikernel paper](https://www.microsoft.com/en-us/research/publication/the-multikernel-a-new-os-architecture-for-scalable-multicore-systems/) | Message-oriented many-core architecture | Barrelfish publications site returned 403; author publication record used |
| [MirageOS](https://mirage.io/) | Unikernel composition and deployment model | Specialized applications, not universal OS support |
| [QNX microkernel architecture](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.sys_arch/topic/kernel.html) | Minimal core/service split comparison | Does not establish a universal nanokernel definition |
| [QEMU ARM virt](https://www.qemu.org/docs/master/system/arm/virt.html) | DTB/raw-image boot, PL011 and virtual devices | Master docs may differ from installed QEMU; actual boot tested |
| [ARM64 Image boot contract](https://docs.kernel.org/arch/arm64/booting.html) | Reuse documented loader register/header format | No Linux source/kernel incorporated |
| [ARM AAPCS64](https://github.com/ARM-software/abi-aa/blob/main/aapcs64/aapcs64.rst) | ARM64 calling convention, stack and state | Full port implementation pending |
| [Device Tree specification source](https://github.com/devicetree-org/devicetree-specification/blob/main/source/chapter2-devicetree-basics.rst) | Nodes, address cells, bounded future FDT parser | Hosted documentation returned 403; upstream source retrieved |
| [RISC-V privileged ISA](https://docs.riscv.org/reference/isa/v20260120/priv/priv-index.html) | Future privilege/MMU/interrupt architecture | Plan only, no RISC-V kernel built |
| [AOSP bootloader unlock](https://source.android.com/docs/core/architecture/bootloader/locking_unlocking) | Device-specific boot trust/lock state | No physical unlock performed |
| [AOSP HAL](https://source.android.com/docs/core/architecture/hal) | Framework HAL is distinct from SoC kernel drivers | No Android compatibility claim |
| [PINE64 PinePhone Pro](https://pine64.org/documentation/PinePhone_Pro/) | Candidate model/SoC/firmware research | No purchase or test, not a compatibility endorsement |
| [LLVM cross compilation](https://clang.llvm.org/docs/CrossCompilation.html) | Explicit bare-metal targets | Installed toolchain independently compiled both targets |
| [LLVM libFuzzer](https://llvm.org/docs/LibFuzzer.html) | Actual sanitizer/fuzzer flags and limits | 10,000 runs are not exhaustive correctness proof |
| [Khronos Vulkan sources](https://github.com/KhronosGroup/Vulkan-Docs) | Graphics API/driver scope | No GPU implementation or conformance result |
| [Wine source README](https://github.com/wine-mirror/wine/blob/master/README.md) | Windows API/runtime dependencies | No native VOIDKERNEL port |
| [Valve Proton](https://github.com/ValveSoftware/Proton/tree/proton_10.0) | Gaming compatibility components | Fixed branch reviewed; not asserted latest release |
| [FEX](https://github.com/FEX-Emu/FEX) / [Box64](https://github.com/ptitSeb/box64) | CPU translation plus Linux host dependencies | Not architecture-independent execution providers today |
| [WASI](https://wasi.dev/) | Explicit host interfaces for Wasm | Runtime not ported |
| [Codex skills documentation](https://developers.openai.com/codex/skills/) | Skill format/discovery and supported installer | Runtime discovery additionally tested against local 0.180.0 |

UEFI specification site, direct Wine/FEX pages and Vulkan hosted spec
returned 403; no claim relies on unseen page contents. Trusted Firmware PSCI
documentation URL failed and one source path returned 404: detailed PSCI
integration remains an explicit research dependency. No current smartphone
unlock/firmware/legal conclusion is inferred from generic architecture docs.
