#include <drivers/device.h>
#include <drivers/mouse.h>
#include <drivers/display.h>
#include <lib/string.h>
static const device_info_t devices[] = {
    {"serial", "0.1", "16550 COM1 / kernel log", true, false, 0},
    {"pic", "0.1", "8259 / interrupt dispatch", true, false, 0},
    {"timer", "0.1", "8254 PIT / 100 Hz", true, false, 0},
    {"keyboard", "0.1", "PS/2 Set 1 / IRQ1", true, false, 0},
    {"display", "0.1", "32-bit RGB / software rendering", false, false, 0},
    {"mouse", "0.1", "PS/2 three-byte / IRQ12", false, true, 0},
    {"pci", "0.1", "PCI configuration discovery", true, false, 0},
    {"ramfs", "0.1", "Volatile in-memory filesystem", true, false, 0},
    {"storage", "none", "Persistent storage unavailable", false, false, STATUS_NOT_IMPL},
    {"usb", "none", "USB host stack unavailable", false, false, STATUS_NOT_IMPL},
    {"audio", "none", "Audio driver unavailable", false, false, STATUS_NOT_IMPL},
    {"network", "none", "Network stack unavailable", false, false, STATUS_NOT_IMPL}
};
size_t device_count(void) { return ARRAY_SIZE(devices); }
device_info_t device_info(size_t index)
{
    device_info_t result = {0};
    if (index >= ARRAY_SIZE(devices)) { return result; }
    result = devices[index];
    if (!strcmp(result.name, "mouse")) { result.active = mouse_available(); }
    if (!strcmp(result.name, "display")) { result.active = display_canvas() != NULL; }
    return result;
}
status_t device_set(const char *name, bool enabled)
{
    if (!name) { return STATUS_INVALID; }
    if (!strcmp(name, "mouse")) { return mouse_set_enabled(enabled); }
    for (size_t n = 0; n < ARRAY_SIZE(devices); ++n) {
        if (!strcmp(name, devices[n].name)) { return devices[n].error ? STATUS_NOT_IMPL : STATUS_BUSY; }
    }
    return STATUS_NOT_FOUND;
}
