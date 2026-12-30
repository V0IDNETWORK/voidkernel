# VOID compatibility boundaries

| Runtime/target | Current state | What must not be inferred |
|---|---|---|
| Native research x86_64 | original RAMFS tools and bounded Ring 3 PE32+ AMD64 subset | full Linux ABI, all Windows EXEs or persistent user environment |
| Native ARM64/RISC-V | QEMU serial/memory/exception/interrupt foundations | x86 PE execution, phone support or desktop parity |
| Linux Desktop x86_64 | dedicated Linux LTS/Arch-derived package root and desktop source | final ISO/installer, application or physical hardware acceptance |
| Ubuntu/Kali | independent rootless Podman/APT backends in source | completed three-source guest acceptance or GUI app export |
| Flatpak/AppImage | Flatpak package present; complete app acceptance pending | installed/working application merely from a catalog entry |
| Android/Linux Mobile | future per-device roadmap | one universal image, certified Redmi Note 9/POCO M3 hardware or native Arch packages in Android root |

VOID OS Desktop obtains Linux compatibility by booting an actual Linux kernel.
The research kernel does not host that Linux environment. Linux containers require
Linux kernel interfaces and isolate userlands; they do not implement those
interfaces on an incomplete native kernel or translate CPU instruction sets.

VPM keeps Arch native and Ubuntu/Kali isolated. Containers have separate libraries,
package databases and source keyrings. Host display/audio/clipboard/file sharing
and desktop entries require explicit integration/permissions and remain separate
gates; the current source does not mount the user's home into these environments.

The native PE implementation uses original API shims and locally compiled samples.
It does not contain Wine/ReactOS/Windows code. See the exact API list, image limits,
unsupported executable features and test outcomes in
[EXE_COMPATIBILITY.md](EXE_COMPATIBILITY.md). Any future Wine integration would be
a distinct Linux package/runtime with its own license and application tests.

Architecture status belongs to [SUPPORTED_ARCHITECTURES.md](SUPPORTED_ARCHITECTURES.md).
An installed package is not necessarily executable on another CPU; future VPM
catalog classification must record source and architecture from real metadata.
See [VPM](VOID_PACKAGE_MANAGER.md), [repositories](VOID_REPOSITORIES.md),
[Core/platform architecture](docs/architecture/PLATFORM_ABSTRACTION.md) and
[mobile device matrices](docs/mobile/DEVICE_COMPATIBILITY.md).
