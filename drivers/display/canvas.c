/** @file Clipped software drawing. All colors are 0xRRGGBB. */
#include <drivers/display.h>
#include "font8x16.h"
#include "void_logo.h"
void canvas_rect(canvas_t *c, int x, int y, int w, int h, uint32_t color)
{
    if (!c || !c->pixels || w <= 0 || h <= 0) { return; }
    int64_t right = (int64_t)x + w, bottom = (int64_t)y + h;
    if (x < 0) { x = 0; }
    if (y < 0) { y = 0; }
    if (right > c->width) { right = c->width; }
    if (bottom > c->height) { bottom = c->height; }
    for (int64_t row = y; row < bottom; ++row) {
        for (int64_t col = x; col < right; ++col) {
            c->pixels[(size_t)row * (c->stride ? c->stride : c->width) + (size_t)col] = color;
        }
    }
}
void canvas_text(canvas_t *c, int x, int y, const char *s, uint32_t color, unsigned scale)
{
    if (!c || !s || scale == 0 || scale > 4 || x < 0 || y < 0) { return; }
    for (; *s && (unsigned)x + 8 * scale <= c->width; ++s, x += (int)(8 * scale)) {
        unsigned ch = (unsigned char)*s;
        if (ch < 32 || ch > 126) { ch = '?'; }
        for (unsigned row = 0; row < 16; ++row) {
            uint8_t bits = builtin_font[ch - 32][row];
            for (unsigned col = 0; col < 8; ++col) {
                if (bits & (0x80U >> col)) {
                    canvas_rect(c, x + (int)(col * scale), y + (int)(row * scale),
                                (int)scale, (int)scale, color);
                }
            }
        }
    }
}
void canvas_logo(canvas_t *c, int x, int y, unsigned size)
{
    if (size == 0 || size > 512) { return; }
    for (unsigned row = 0; row < size; ++row) {
        for (unsigned col = 0; col < size; ++col) {
            uint8_t v = void_logo[(row * VOID_LOGO_SIZE / size) * VOID_LOGO_SIZE +
                                 col * VOID_LOGO_SIZE / size];
            canvas_rect(c, x + (int)col, y + (int)row, 1, 1, (uint32_t)v * 0x010101U);
        }
    }
}
