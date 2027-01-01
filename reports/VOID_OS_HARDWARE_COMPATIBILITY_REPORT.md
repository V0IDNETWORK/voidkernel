# Hardware verification boundary

2027-01-01. Only the historical virtual platform was freshly boot-observed:
QEMU q35, KVM host CPU, two vCPUs, 2 GiB RAM, virtio VGA and USB tablet, BIOS mode.
It reached the prior graphical desktop. No new image was tested on physical hardware.

| Capability | This cycle |
|---|---|
| Virtual baseline graphical boot | Observed in preserved historical ISO |
| Current GNOME graphics/audio/network | Not verified |
| Intel/AMD/NVIDIA physical GPU | Not tested |
| Wi-Fi/Bluetooth adapters | Not tested; no model certification |
| Laptop battery/suspend, touchpad, camera | Not tested |
| External displays/USB storage/firmware | Not tested |
| ARM/mobile | Unsupported as a certified product target |

Installed driver packages or device lists cannot upgrade those statuses. No
driver was downloaded, blacklisted, unloaded or replaced by this patch. The full
hardware compatibility matrix remains a release gate, not a marketing promise.
