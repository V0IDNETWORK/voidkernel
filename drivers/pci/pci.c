#include <drivers/pci.h>
#include <arch/x86_64/io.h>
#define PCI_LIMIT 64
static pci_device_t devices[PCI_LIMIT];
static size_t count;
static uint32_t config(unsigned bus, unsigned slot, unsigned fn, unsigned offset)
{
    outl(0xCF8, 0x80000000U | bus << 16 | slot << 11 | fn << 8 | (offset & 0xFC));
    return inl(0xCFC);
}
void pci_scan(void)
{
    count = 0;
    for (unsigned bus = 0; bus < 256; ++bus) {
        for (unsigned slot = 0; slot < 32; ++slot) {
            if ((config(bus, slot, 0, 0) & 65535U) == 65535U) { continue; }
            unsigned functions = config(bus, slot, 0, 12) & 0x800000U ? 8 : 1;
            for (unsigned fn = 0; fn < functions; ++fn) {
                uint32_t identity = config(bus, slot, fn, 0);
                if ((identity & 65535U) == 65535U || count == PCI_LIMIT) { continue; }
                uint32_t type = config(bus, slot, fn, 8);
                devices[count++] = (pci_device_t){(uint8_t)bus, (uint8_t)slot, (uint8_t)fn,
                    (uint8_t)(type >> 24), (uint8_t)(type >> 16), (uint16_t)identity, (uint16_t)(identity >> 16)};
            }
        }
    }
}
size_t pci_count(void) { return count; }
const pci_device_t *pci_device(size_t index) { return index < count ? &devices[index] : NULL; }
