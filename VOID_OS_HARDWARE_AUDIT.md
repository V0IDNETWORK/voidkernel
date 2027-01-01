# Hardware audit

Date: 2027-01-01. This cycle did not boot VOID on physical hardware.

| Environment / capability | Evidence | Status |
|---|---|---|
| Windows host / Ubuntu WSL | Commands and source tests executed | Engineering environment only |
| QEMU/KVM | Executable and /dev/kvm present | No new guest boot |
| Prior RC5 q35/VirtIO | Existing docs/testing/RC5.md | Historical results, not new GNOME validation |
| Intel/AMD CPU, Intel/AMD/NVIDIA graphics | No fresh VOID run | Unknown for this cycle |
| Wi-Fi/Bluetooth/Ethernet adapters | No device operation tested | Unknown |
| Displays/audio/USB/input/laptop power | No physical test | Unknown |
| ARM64 phones | No device-specific boot | Unsupported claim; research only |

Record exact device IDs, firmware/kernel/driver versions, test image hash, performed
operations and failure logs for future compatibility entries. A PCI/device listing
or installed driver package alone does not prove working connectivity or display.
Never install random firmware or replace working drivers for a compatibility badge.
