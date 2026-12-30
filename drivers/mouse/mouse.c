/** @file Bounded PS/2 controller initialization and IRQ12 packet decoding. */
#include <drivers/mouse.h>
#include <arch/x86_64/io.h>
#include <arch/x86_64/idt.h>
#include <hal/cpu.h>
static mouse_state_t state;
static unsigned bound_x, bound_y;
static uint8_t packet[3], count;
static bool ready, initialized;
static bool writable(void)
{
    for (unsigned n = 0; n < 100000; ++n) {
        if (!(inb(0x64) & 2)) { return true; }
        cpu_pause();
    }
    return false;
}
static bool command(uint8_t value)
{
    if (!writable()) { return false; }
    outb(0x64, value); return true;
}
static bool data(uint8_t value)
{
    if (!writable()) { return false; }
    outb(0x60, value); return true;
}
static bool read_reply(uint8_t *value, bool auxiliary)
{
    for (unsigned n = 0; n < 100000; ++n) {
        uint8_t s = inb(0x64);
        if (s & 1) {
            uint8_t v = inb(0x60);
            if (!!(s & 0x20) == auxiliary) { *value = v; return true; }
        }
        cpu_pause();
    }
    return false;
}
static bool mouse_command(uint8_t value)
{
    uint8_t reply;
    return command(0xD4) && data(value) && read_reply(&reply, true) && reply == 0xFA;
}
static void mouse_irq(interrupt_frame_t *frame)
{
    (void)frame;
    uint8_t status = inb(0x64);
    if ((status & 0x21) != 0x21) { return; }
    uint8_t value = inb(0x60);
    if (status & 0xC0) { count = 0; return; }
    if (count == 0 && !(value & 8)) { return; }
    packet[count++] = value;
    if (count != 3) { return; }
    count = 0;
    if (packet[0] & 0xC0) { return; }
    int dx = (int)packet[1] - ((packet[0] & 0x10) ? 256 : 0);
    int dy = (int)packet[2] - ((packet[0] & 0x20) ? 256 : 0);
    state.x += dx; state.y -= dy;
    if (state.x < 0) { state.x = 0; }
    if (state.y < 0) { state.y = 0; }
    if ((unsigned)state.x >= bound_x) { state.x = (int)bound_x - 1; }
    if ((unsigned)state.y >= bound_y) { state.y = (int)bound_y - 1; }
    state.left = (packet[0] & 1) != 0;
    ++state.sequence;
}
bool mouse_init(unsigned width, unsigned height)
{
    uint8_t config;
    if (!width || !height) { return false; }
    bound_x = width; bound_y = height;
    state.x = (int)width / 2; state.y = (int)height / 2;
    if (!command(0xA8) || !command(0x20) || !read_reply(&config, false) ||
        !command(0x60) || !data((config | 2U) & ~0x20U) ||
        !mouse_command(0xF6) || !mouse_command(0xF4)) { return false; }
    idt_register_handler(IRQ_BASE + 12, mouse_irq);
    outb(0xA1, inb(0xA1) & ~(1U << 4));
    ready = true; initialized = true;
    return true;
}
bool mouse_available(void) { return ready; }
mouse_state_t mouse_snapshot(void)
{
    uint64_t flags = cpu_irq_save();
    mouse_state_t copy = state;
    cpu_irq_restore(flags);
    return copy;
}

status_t mouse_set_enabled(bool enabled)
{
    if (!initialized) { return STATUS_NOT_IMPL; }
    uint64_t flags = cpu_irq_save();
    uint8_t mask = inb(0xA1);
    outb(0xA1, enabled ? mask & ~(1U << 4) : mask | (1U << 4));
    count = 0; ready = enabled;
    if (enabled) {
        for (unsigned n = 0; n < 64; ++n) {
            if ((inb(0x64) & 0x21) != 0x21) { break; }
            (void)inb(0x60);
        }
    }
    cpu_irq_restore(flags); return STATUS_OK;
}
