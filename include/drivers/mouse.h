/** @file PS/2 three-byte relative pointer. */
#ifndef DRIVERS_MOUSE_H
#define DRIVERS_MOUSE_H
#include <kernel/types.h>
typedef struct { int x, y; bool left; uint64_t sequence; } mouse_state_t;
bool mouse_init(unsigned width, unsigned height);
mouse_state_t mouse_snapshot(void);
bool mouse_available(void);
status_t mouse_set_enabled(bool enabled);
#endif
