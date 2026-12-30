/** @file Bounded software framebuffer renderer; x86 boot backend. */
#ifndef DRIVERS_DISPLAY_H
#define DRIVERS_DISPLAY_H
#include <boot/info.h>
typedef struct { uint32_t *pixels; unsigned width, height, stride; } canvas_t;
void canvas_rect(canvas_t *c, int x, int y, int w, int h, uint32_t color);
void canvas_text(canvas_t *c, int x, int y, const char *s, uint32_t color, unsigned scale);
void canvas_logo(canvas_t *c, int x, int y, unsigned size);
bool display_init(const boot_framebuffer_t *info);
canvas_t *display_canvas(void);
void display_present(void);
#endif
