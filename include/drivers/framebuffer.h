/**
 * @file include/drivers/framebuffer.h
 * @brief Linear framebuffer driver interface
 *
 * Supports pixel-level drawing on framebuffer modes provided via
 * Multiboot2 framebuffer tag (VESA/GOP/UEFI linear framebuffer).
 *
 * When GRUB provides a framebuffer, VoidKernel can draw pixels directly
 * to memory instead of using the legacy VGA text buffer.
 *
 * The framebuffer tag (Multiboot2 type 8) provides:
 *   - Physical address of the framebuffer
 *   - Width, height, pitch (bytes per row)
 *   - Bits per pixel (8, 15, 16, 24, 32)
 *   - Color channel masks/positions
 *
 * @author V0IDNETWORK <ilianothingg@gmail.com>
 * @license MIT
 */

#ifndef DRIVERS_FRAMEBUFFER_H
#define DRIVERS_FRAMEBUFFER_H

#include <kernel/types.h>

/* ==========================================================================
 * Framebuffer Information (from Multiboot2 tag type 8)
 * ========================================================================== */

/** Multiboot2 framebuffer tag type */
#define MB2_TAG_FRAMEBUFFER     8

/** Framebuffer type: indexed (palette) */
#define FB_TYPE_INDEXED         0
/** Framebuffer type: RGB direct color */
#define FB_TYPE_RGB             1
/** Framebuffer type: EGA text mode */
#define FB_TYPE_EGA_TEXT        2

/** Color descriptor for RGB framebuffer */
typedef struct {
    uint8_t red_field_pos;      /**< Bit position of red channel LSB */
    uint8_t red_mask_size;      /**< Number of bits in red channel */
    uint8_t green_field_pos;    /**< Bit position of green channel LSB */
    uint8_t green_mask_size;    /**< Number of bits in green channel */
    uint8_t blue_field_pos;     /**< Bit position of blue channel LSB */
    uint8_t blue_mask_size;     /**< Number of bits in blue channel */
} fb_color_info_t;

/** Framebuffer configuration (filled from Multiboot2 or defaults) */
typedef struct {
    phys_addr_t     addr;           /**< Physical base address */
    uint32_t        pitch;          /**< Bytes per row (may include padding) */
    uint32_t        width;          /**< Width in pixels */
    uint32_t        height;         /**< Height in pixels */
    uint8_t         bpp;            /**< Bits per pixel (8/15/16/24/32) */
    uint8_t         type;           /**< FB_TYPE_* */
    fb_color_info_t color;          /**< RGB channel info (for FB_TYPE_RGB) */
    bool            initialized;    /**< true if init was successful */
} fb_info_t;

/* ==========================================================================
 * Color Packing
 * ========================================================================== */

/** Pack RGB values into a 32-bit pixel for a given fb_info */
static inline uint32_t fb_pack_rgb(const fb_info_t *fb,
                                    uint8_t r, uint8_t g, uint8_t b)
{
    uint32_t pixel = 0;
    pixel |= ((uint32_t)(r >> (8 - fb->color.red_mask_size))
              & ((1U << fb->color.red_mask_size) - 1))
             << fb->color.red_field_pos;
    pixel |= ((uint32_t)(g >> (8 - fb->color.green_mask_size))
              & ((1U << fb->color.green_mask_size) - 1))
             << fb->color.green_field_pos;
    pixel |= ((uint32_t)(b >> (8 - fb->color.blue_mask_size))
              & ((1U << fb->color.blue_mask_size) - 1))
             << fb->color.blue_field_pos;
    return pixel;
}

/* Common 32-bit color constants (ARGB, assuming R=16 G=8 B=0) */
#define FB_COLOR_BLACK      0x00000000
#define FB_COLOR_WHITE      0x00FFFFFF
#define FB_COLOR_RED        0x00FF0000
#define FB_COLOR_GREEN      0x0000FF00
#define FB_COLOR_BLUE       0x000000FF
#define FB_COLOR_CYAN       0x0000FFFF
#define FB_COLOR_MAGENTA    0x00FF00FF
#define FB_COLOR_YELLOW     0x00FFFF00
#define FB_COLOR_DARK_GREY  0x00333333
#define FB_COLOR_LIGHT_GREY 0x00AAAAAA

/* ==========================================================================
 * Public API
 * ========================================================================== */

/**
 * @brief Initialize the framebuffer driver from Multiboot2 info
 *
 * Parses the Multiboot2 framebuffer tag and maps the framebuffer
 * into kernel virtual address space.
 *
 * @param mb2_phys  Physical address of the Multiboot2 info structure
 * @return          STATUS_OK if framebuffer found and initialized,
 *                  STATUS_NOT_FOUND if no framebuffer tag present,
 *                  STATUS_ERROR if framebuffer type not supported
 */
status_t fb_init(uint64_t mb2_phys);

/**
 * @brief Get the active framebuffer configuration
 *
 * @return Pointer to fb_info_t (read-only), or NULL if not initialized
 */
const fb_info_t *fb_get_info(void);

/**
 * @brief Write a single pixel to the framebuffer
 *
 * @param x      X coordinate (0 = left)
 * @param y      Y coordinate (0 = top)
 * @param color  Packed pixel value (use fb_pack_rgb() or FB_COLOR_*)
 */
void fb_put_pixel(uint32_t x, uint32_t y, uint32_t color);

/**
 * @brief Fill a rectangular region with a solid color
 *
 * @param x      Left edge
 * @param y      Top edge
 * @param w      Width in pixels
 * @param h      Height in pixels
 * @param color  Fill color
 */
void fb_fill_rect(uint32_t x, uint32_t y, uint32_t w, uint32_t h,
                  uint32_t color);

/**
 * @brief Clear the entire framebuffer to a color
 *
 * @param color  Background color
 */
void fb_clear(uint32_t color);

/**
 * @brief Draw a single character using the built-in 8×16 bitmap font
 *
 * @param x      Left pixel coordinate
 * @param y      Top pixel coordinate
 * @param c      ASCII character to draw
 * @param fg     Foreground (text) color
 * @param bg     Background color
 */
void fb_draw_char(uint32_t x, uint32_t y, char c,
                  uint32_t fg, uint32_t bg);

/**
 * @brief Draw a null-terminated string at pixel coordinates
 *
 * Characters are spaced 8 pixels wide, 16 pixels tall.
 * Newlines advance to the next line.
 *
 * @param x    Starting X pixel
 * @param y    Starting Y pixel
 * @param str  String to draw
 * @param fg   Foreground color
 * @param bg   Background color
 */
void fb_draw_string(uint32_t x, uint32_t y, const char *str,
                    uint32_t fg, uint32_t bg);

/**
 * @brief Scroll the framebuffer up by one character row (16 pixels)
 */
void fb_scroll_up(void);

#endif /* DRIVERS_FRAMEBUFFER_H */
