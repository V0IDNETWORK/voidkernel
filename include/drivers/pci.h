/** @file PCI configuration mechanism #1 discovery, without claiming device drivers. */
#ifndef DRIVERS_PCI_H
#define DRIVERS_PCI_H
#include <kernel/types.h>
typedef struct { uint8_t bus, slot, function, class_code, subclass; uint16_t vendor, device; } pci_device_t;
void pci_scan(void);
size_t pci_count(void);
const pci_device_t *pci_device(size_t index);
#endif
