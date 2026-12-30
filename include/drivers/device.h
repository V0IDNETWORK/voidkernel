/** @file Driver registry with explicit states and lifecycle constraints. */
#ifndef DRIVERS_DEVICE_H
#define DRIVERS_DEVICE_H
#include <kernel/types.h>
typedef struct { const char *name, *version, *description; bool active, managed; status_t error; } device_info_t;
size_t device_count(void);
device_info_t device_info(size_t index);
status_t device_set(const char *name, bool enabled);
#endif
