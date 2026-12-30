/** @file Shared heap, RAMFS, page-pool and shell bring-up for flat-address virt ports. */
#include <hal/virt.h>
#include <hal/cpu.h>
#include <mm/heap.h>
#include <fs/ramfs.h>
#include <lib/string.h>
static uint8_t heap_memory[1024 * 1024] ALIGNED(16);
static uint8_t page_pool[64][4096] ALIGNED(4096);
static uint64_t page_bits;
void port_puts(const char *s) { while (*s) { port_putchar(*s++); } }
void port_number(uint64_t value, unsigned base)
{ char buf[65]; uint64_to_str(value, buf, (uint8_t)base); port_puts(buf); }
static NORETURN void fail(const char *s)
{ port_puts("VOIDKERNEL:PORT_PANIC "); port_puts(s); port_puts("\n"); for (;;) { cpu_halt(); } }
static int page_alloc(void)
{
    uint64_t flags = cpu_irq_save();
    for (unsigned n = 0; n < 64; ++n) {
        if (!(page_bits & (1ULL << n))) { page_bits |= 1ULL << n; cpu_irq_restore(flags); return (int)n; }
    }
    cpu_irq_restore(flags); return STATUS_NO_MEMORY;
}
static void page_free(unsigned n)
{ if (n < 64) { uint64_t f = cpu_irq_save(); page_bits &= ~(1ULL << n); cpu_irq_restore(f); } }
void port_initialize(uint64_t dtb, uint64_t minimum_base, uint64_t minimum_end, fdt_layout_t *layout)
{
    if (dtb < minimum_base || dtb > minimum_end - 40 || (dtb & 7) ||
        fdt_layout((const void *)dtb, minimum_end - dtb, layout) != STATUS_OK ||
        layout->ram_base != minimum_base || layout->ram_size < minimum_end - minimum_base) { fail("Invalid virt device tree"); }
    port_puts("VOIDKERNEL:DTB_HEADER_OK\nVOIDKERNEL:DTB_LAYOUT_OK ram=");
    port_number(layout->ram_size / (1024 * 1024), 10); port_puts(" MiB\n");
    if (heap_init(heap_memory, sizeof(heap_memory)) != STATUS_OK) { fail("Heap initialization"); }
    ramfs_init();
    int allocated[64];
    for (unsigned n = 0; n < 64; ++n) {
        allocated[n] = page_alloc(); if (allocated[n] < 0) { fail("Page allocation"); }
        volatile uint64_t *p = (volatile uint64_t *)page_pool[allocated[n]];
        p[0] = 0x564F494400000000ULL + n; p[511] = ~p[0];
        if (p[0] != 0x564F494400000000ULL + n || p[511] != ~p[0]) { fail("Physical memory probe"); }
    }
    if (page_alloc() != STATUS_NO_MEMORY) { fail("Page pool exhaustion"); }
    for (unsigned n = 0; n < 64; ++n) { page_free((unsigned)allocated[n]); }
    if (page_bits) { fail("Page pool ownership"); }
    int file = ramfs_create("/home/port.txt", false);
    if (file < 0 || ramfs_write((unsigned)file, 0, "virt-port", 9) != STATUS_OK ||
        ramfs_copy("/home/port.txt", "/home/copy.txt") != STATUS_OK ||
        ramfs_move("/home/copy.txt", "/home/moved.txt") != STATUS_OK ||
        ramfs_remove("/home/moved.txt") != STATUS_OK) { fail("RAMFS operations"); }
    port_puts("VOIDKERNEL:PORT_MEMORY_OK pool=64-pages heap=1-MiB\nVOIDKERNEL:PORT_RAMFS_OK\n");
}
static void execute(char *line)
{
    char *args[4] = {0}; unsigned argc = 0; char *p = line;
    while (*p && argc < 4) {
        while (*p == ' ') { ++p; } if (!*p) { break; }
        args[argc++] = p; while (*p && *p != ' ') { ++p; } if (*p) { *p++ = 0; }
    }
    if (!argc) { return; }
    if (!strcmp(args[0], "help")) {
        port_puts("help mem uptime ls cat touch mkdir rm cp mv exe\nAbsolute RAMFS paths are required.\n");
    } else if (!strcmp(args[0], "mem")) {
        port_puts("Free kernel heap bytes: "); port_number(heap_available(), 10); port_puts("\n64-page bootstrap pool; MMU is not enabled.\n");
    } else if (!strcmp(args[0], "uptime")) {
        port_puts("Timer ticks: "); port_number(port_ticks(), 10); port_puts("\n");
    } else if (!strcmp(args[0], "ls")) {
        int parent = ramfs_lookup(argc > 1 ? args[1] : "/home");
        for (unsigned n = 1; parent >= 0 && n < RAMFS_NODES; ++n) {
            const ramfs_node_t *f = ramfs_node(n);
            if (f && f->parent == (unsigned)parent) { port_puts(f->name); port_puts(f->directory ? "/\n" : "\n"); }
        }
    } else if (!strcmp(args[0], "cat") && argc == 2) {
        int n = ramfs_lookup(args[1]); const ramfs_node_t *f = n >= 0 ? ramfs_node((unsigned)n) : NULL;
        if (!f || f->directory) { port_puts("File not found\n"); }
        else {
            for (size_t i = 0; i < f->size && i < 4096; ++i) {
                uint8_t ch = f->data[i]; port_putchar(ch == '\n' || (ch >= 32 && ch <= 126) ? (char)ch : '.');
            }
            port_putchar('\n');
        }
    } else if ((!strcmp(args[0], "touch") || !strcmp(args[0], "mkdir")) && argc == 2) {
        int result = ramfs_create(args[1], !strcmp(args[0], "mkdir")); port_puts(result >= 0 ? "Created\n" : "Create failed\n");
    } else if (!strcmp(args[0], "rm") && argc == 2) {
        port_puts(ramfs_remove(args[1]) == STATUS_OK ? "Removed\n" : "Remove failed\n");
    } else if ((!strcmp(args[0], "cp") || !strcmp(args[0], "mv")) && argc == 3) {
        int result = !strcmp(args[0], "cp") ? ramfs_copy(args[1], args[2]) : ramfs_move(args[1], args[2]);
        port_puts(result == STATUS_OK ? "Completed\n" : "Operation failed\n");
    } else if (!strcmp(args[0], "exe")) { port_puts("PE32+ execution is currently x86_64-only. No CPU emulator is included.\n"); }
    else { port_puts("Unknown command. Type help.\n"); }
}
NORETURN void port_shell(const char *arch)
{
    port_puts("VOIDKERNEL:BOOT_READY arch="); port_puts(arch); port_puts(" platform=qemu-virt\n");
    port_puts("VOIDKERNEL:IDLE_READY\nvoidkernel> ");
    char input[128]; size_t length = 0;
    for (;;) {
        int ch = port_getchar();
        if (ch < 0) { cpu_halt(); continue; }
        if (ch == '\r' || ch == '\n') {
            port_putchar('\n'); input[length] = 0; execute(input); length = 0; port_puts("voidkernel> ");
        } else if ((ch == 8 || ch == 127) && length) { --length; port_puts("\b \b"); }
        else if (ch >= 32 && ch <= 126 && length < sizeof(input) - 1) { input[length++] = (char)ch; port_putchar((char)ch); }
    }
}
