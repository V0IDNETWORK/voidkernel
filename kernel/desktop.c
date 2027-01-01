/** @file VOID native desktop. Tools read real kernel state; notes are RAM-only. */
#include <kernel/desktop.h>
#include <kernel/init.h>
#include <kernel/pe.h>
#include <proc/user.h>
#include <fs/ramfs.h>
#include <mm/heap.h>
#include <drivers/pci.h>
#include <drivers/device.h>
#include <drivers/display.h>
#include <drivers/keyboard.h>
#include <drivers/mouse.h>
#include <drivers/timer.h>
#include <kernel/log.h>
#include <mm/pmm.h>
#include <hal/cpu.h>
#include <lib/stdio.h>
#include <lib/string.h>
#define BG 0x101113U
#define PANEL 0x181A1EU
#define TEXT 0xF2F4F8U
#define MUTED 0xA9B0BCU
#define BLUE 0x70A5FFU
#define GREEN 0x75E6B1U
#define BORDER 0x343840U
#define LINE_COUNT 22
#define LINE_SIZE 86
static const char *names[] = {"Terminal", "Memory", "Processor", "Drivers", "Applications", "Notes", "Files", "Settings"};
static unsigned active;
static char history[LINE_COUNT][LINE_SIZE];
static unsigned lines;
static char input[72], notes[768];
static size_t input_len, notes_len;
static char vendor[13], brand[49];
static canvas_t *canvas;
static void cpuid(uint32_t leaf, uint32_t *a, uint32_t *b, uint32_t *c, uint32_t *d)
{
    __asm__ volatile("cpuid" : "=a"(*a), "=b"(*b), "=c"(*c), "=d"(*d) : "a"(leaf), "c"(0));
}
static void cpu_info(void)
{
    uint32_t a, b, c, d;
    cpuid(0, &a, &b, &c, &d);
    memcpy(vendor, &b, 4); memcpy(vendor + 4, &d, 4); memcpy(vendor + 8, &c, 4);
    cpuid(0x80000000U, &a, &b, &c, &d);
    if (a >= 0x80000004U) {
        for (unsigned n = 0; n < 3; ++n) {
            cpuid(0x80000002U + n, &a, &b, &c, &d);
            memcpy(brand + n * 16, &a, 4); memcpy(brand + n * 16 + 4, &b, 4);
            memcpy(brand + n * 16 + 8, &c, 4); memcpy(brand + n * 16 + 12, &d, 4);
        }
    } else { memcpy(brand, "Brand string unavailable", 25); }
}
static void text(int x, int y, const char *s, uint32_t color)
{ canvas_text(canvas, x, y, s, color, 1); }
static void say(const char *s)
{
    if (lines == LINE_COUNT) {
        memmove(history, history + 1, sizeof(history) - sizeof(history[0])); --lines;
    }
    ksnprintf(history[lines++], LINE_SIZE, "%s", s);
    klog_raw(s); klog_raw("\n");
}
static void memory_line(char *buf, size_t size)
{
    pmm_stats_t stats; pmm_get_stats(&stats);
    ksnprintf(buf, size, "RAM: %lu KiB free / %lu KiB managed",
              stats.free_bytes / 1024, stats.total_bytes / 1024);
}
static void memory_test(void)
{
    phys_addr_t page = pmm_alloc_frame();
    if (!page) { say("Memory test: no free frame."); return; }
    volatile uint64_t *p = (volatile uint64_t *)page;
    bool good = true;
    for (size_t n = 0; n < PAGE_SIZE / 8; ++n) { p[n] = 0xAA55AA55AA55AA55ULL ^ n; }
    for (size_t n = 0; n < PAGE_SIZE / 8; ++n) {
        if (p[n] != (0xAA55AA55AA55AA55ULL ^ n)) { good = false; }
    }
    pmm_free_frame(page);
    say(good ? "Memory test passed: 4096 bytes verified and released." : "Memory test FAILED.");
}

typedef struct { int x, y, w, h; bool open, visible; } window_t;
static window_t windows[ARRAY_SIZE(names)];
static unsigned zorder[ARRAY_SIZE(names)];
static window_t *window_for_tool(unsigned tool)
{
    if (tool >= ARRAY_SIZE(windows)) { return NULL; }
    return &windows[tool];
}
static bool start_menu, map_view, pci_view, cursor_blink = true;
static unsigned cpu_percent, cwd_node;
static char cwd[256] = "/home", toast[100], file_form[72], file_filter[40];
static uint64_t toast_until;
static int dragging = -1, drag_x, drag_y, selected = -1, clipboard = -1, file_action;
static size_t form_len;
static uint32_t accent = 0x70A5FFU;
static void notify(const char *message)
{
    ksnprintf(toast, sizeof(toast), "%s", message); toast_until = timer_get_ticks() + 5 * TIMER_HZ;
    KLOG_INFO("VOIDKERNEL:NOTIFY %s", message);
}
static bool node_path(unsigned node, char *buffer, size_t size)
{
    unsigned parts[RAMFS_NODES], count = 0;
    const ramfs_node_t *f;
    while (node) {
        f = ramfs_node(node); if (!f || count == RAMFS_NODES) { return false; }
        parts[count++] = node; node = f->parent;
    }
    if (size < 2) { return false; }
    buffer[0] = '/'; buffer[1] = 0;
    while (count) {
        f = ramfs_node(parts[--count]);
        if (!f || strlen(buffer) + strlen(f->name) + 2 > size) { return false; }
        if (strlen(buffer) > 1) { strcat(buffer, "/"); }
        strcat(buffer, f->name);
    }
    return true;
}
static bool path_for(const char *name, char *path, size_t size)
{
    int n = name[0] == '/' ? ksnprintf(path, size, "%s", name) :
        ksnprintf(path, size, "%s%s%s", cwd, !strcmp(cwd, "/") ? "" : "/", name);
    return n >= 0 && (size_t)n < size;
}
static void focus_window(unsigned tool)
{
    if (tool >= ARRAY_SIZE(windows)) { return; }
    active = tool; windows[tool].open = windows[tool].visible = true;
    unsigned at = 0;
    while (at < ARRAY_SIZE(zorder) && zorder[at] != tool) { ++at; }
    for (; at + 1 < ARRAY_SIZE(zorder); ++at) { zorder[at] = zorder[at + 1]; }
    zorder[ARRAY_SIZE(zorder) - 1] = tool;
    KLOG_INFO("VOIDKERNEL:GUI_TOOL %s", names[tool]);
}
static void print_lines(const char *s)
{
    while (*s) {
        char line[LINE_SIZE]; size_t n = 0;
        while (*s && *s != '\n' && n < sizeof(line) - 1) {
            unsigned char ch = (unsigned char)*s++; line[n++] = ch >= 32 && ch <= 126 ? (char)ch : '.';
        }
        if (*s == '\n') { ++s; }
        line[n] = 0; say(line);
    }
}
static void run_app(const char *path)
{
    char buf[LINE_SIZE]; int code = user_run(path);
    print_lines(user_output());
    ksnprintf(buf, sizeof(buf), "Process exited: %d", code); say(buf); notify(buf);
}
static void list_directory(unsigned directory)
{
    char buf[LINE_SIZE];
    for (unsigned n = 1; n < RAMFS_NODES; ++n) {
        const ramfs_node_t *f = ramfs_node(n);
        if (f && f->parent == directory) {
            ksnprintf(buf, sizeof(buf), "%s %s  %lu bytes", f->directory ? "[dir]" : "[file]", f->name, (uint64_t)f->size);
            say(buf);
        }
    }
}
static void file_result(status_t result)
{
    char buf[80]; ksnprintf(buf, sizeof(buf), "File operation result: %d", result);
    notify(buf); selected = -1;
}
static void show_file(unsigned node)
{
    const ramfs_node_t *f = ramfs_node(node); if (!f) { return; }
    if (f->directory) {
        cwd_node = node; (void)node_path(node, cwd, sizeof(cwd)); selected = -1; return;
    }
    char path[256]; (void)node_path(node, path, sizeof(path));
    const char *extension = strrchr(f->name, '.');
    if (extension && !strcmp(extension, ".exe")) { focus_window(0); run_app(path); return; }
    char preview[769]; size_t length = MIN(f->size, sizeof(preview) - 1);
    for (size_t n = 0; n < length; ++n) {
        uint8_t ch = f->data[n]; preview[n] = ch == '\n' || (ch >= 32 && ch <= 126) ? (char)ch : '.';
    }
    preview[length] = 0; print_lines(preview); focus_window(0);
}
static void execute(void)
{
    char buf[LINE_SIZE], command[sizeof(input)], *args[5] = {0};
    ksnprintf(buf, sizeof(buf), "void> %s", input); say(buf);
    KLOG_INFO("VOIDKERNEL:COMMAND %s", input);
    memcpy(command, input, input_len + 1);
    unsigned argc = 0; char *p = command;
    while (*p && argc < ARRAY_SIZE(args)) {
        while (*p == ' ') { ++p; }
        if (!*p) { break; }
        args[argc++] = p;
        while (*p && *p != ' ') { ++p; }
        if (*p) { *p++ = 0; }
    }
    char path[256], second[256];
    if (!argc) { input_len = 0; input[0] = 0; klog_raw("voidkernel> "); return; }
    if (!strcmp(args[0], "help")) {
        say("help about mem memmap memtest cpu uptime irq pci ps drivers apps clear");
        say("pwd cd ls cat touch mkdir rm cp mv find write echo run pe driver");
        say("run /bin/hello.exe   run /bin/files.exe   Ctrl+L: clear");
    } else if (!strcmp(args[0], "about")) {
        say("VOIDKERNEL / V0IDNETWORK - native x86_64 graphical OS development");
        say("Single CPU, isolated x64 PE processes, volatile RAM filesystem.");
    } else if (!strcmp(args[0], "mem")) {
        memory_line(buf, sizeof(buf)); say(buf);
        ksnprintf(buf, sizeof(buf), "Kernel heap available: %lu bytes", (uint64_t)heap_available()); say(buf);
    } else if (!strcmp(args[0], "memmap")) {
        const boot_info_t *b = kernel_boot_info();
        for (size_t n = 0; n < b->region_count; ++n) {
            ksnprintf(buf, sizeof(buf), "%lx + %lx  %s", b->regions[n].base, b->regions[n].length,
                b->regions[n].type == BOOT_MEMORY_AVAILABLE ? "available" : "reserved"); say(buf);
        }
    } else if (!strcmp(args[0], "memtest")) { memory_test();
    } else if (!strcmp(args[0], "cpu")) { say(vendor); say(brand);
    } else if (!strcmp(args[0], "uptime")) {
        ksnprintf(buf, sizeof(buf), "Uptime: %lu seconds (%lu PIT ticks)", timer_get_ticks() / TIMER_HZ, timer_get_ticks()); say(buf);
    } else if (!strcmp(args[0], "ps")) {
        user_stats_t s = user_stats(); say("Kernel thread: desktop / synchronous PE dispatch / one CPU");
        ksnprintf(buf, sizeof(buf), "PE processes launched=%lu completed=%lu last_exit=%d", s.launched, s.completed, s.last_exit); say(buf);
    } else if (!strcmp(args[0], "irq")) {
        for (unsigned n = 0; n < 16; ++n) {
            ksnprintf(buf, sizeof(buf), "IRQ%u: %lu", n, interrupt_count(IRQ_BASE + n)); say(buf);
        }
        ksnprintf(buf, sizeof(buf), "Win32 syscall boundary: %lu calls", interrupt_count(SYSCALL_VECTOR)); say(buf);
    } else if (!strcmp(args[0], "pci")) {
        for (size_t n = 0; n < pci_count(); ++n) {
            const pci_device_t *d = pci_device(n);
            ksnprintf(buf, sizeof(buf), "%u:%u.%u vendor=%x device=%x class=%x:%x", d->bus, d->slot, d->function,
                d->vendor, d->device, d->class_code, d->subclass); say(buf);
        }
    } else if (!strcmp(args[0], "drivers")) {
        for (size_t n = 0; n < device_count(); ++n) {
            device_info_t d = device_info(n);
            ksnprintf(buf, sizeof(buf), "%s %s  %s  status=%d", d.name, d.version, d.active ? "ACTIVE" : "INACTIVE", d.error); say(buf);
        }
    } else if (!strcmp(args[0], "driver") && argc == 3) {
        if (strcmp(args[1], "start") && strcmp(args[1], "stop")) { say("driver start|stop <name>"); }
        else { int result = device_set(args[2], !strcmp(args[1], "start"));
            ksnprintf(buf, sizeof(buf), "Driver lifecycle result: %d", result); say(buf); notify(buf); }
    } else if (!strcmp(args[0], "run") && argc == 2) {
        if (!strchr(args[1], '/')) { ksnprintf(path, sizeof(path), "/bin/%s", args[1]); }
        else { (void)path_for(args[1], path, sizeof(path)); }
        run_app(path);
    } else if (!strcmp(args[0], "apps") || !strcmp(args[0], "exe")) {
        list_directory((unsigned)ramfs_lookup("/bin"));
        say("PE32+ x64, 13 limited KERNEL32 APIs. No general Windows compatibility.");
    } else if (!strcmp(args[0], "pe") && argc == 2) {
        (void)path_for(args[1], path, sizeof(path)); int node = ramfs_lookup(path); pe_info_t info;
        const ramfs_node_t *f = node >= 0 ? ramfs_node((unsigned)node) : NULL;
        int result = f ? pe_parse(f->data, f->size, &info) : STATUS_NOT_FOUND;
        if (result == STATUS_OK) {
            ksnprintf(buf, sizeof(buf), "PE32+ x64: %u sections, image=%u, entry=%x", info.section_count, info.image_size, info.entry); say(buf);
        } else { ksnprintf(buf, sizeof(buf), "PE rejected: %d", result); say(buf); }
    } else if (!strcmp(args[0], "pwd")) { say(cwd);
    } else if (!strcmp(args[0], "ls")) {
        (void)path_for(argc > 1 ? args[1] : ".", path, sizeof(path)); int node = ramfs_lookup(path);
        if (node >= 0 && ramfs_node((unsigned)node)->directory) { list_directory((unsigned)node); }
        else { say("Directory not found."); }
    } else if (!strcmp(args[0], "cd") && argc == 2) {
        (void)path_for(args[1], path, sizeof(path)); int node = ramfs_lookup(path);
        if (node >= 0 && ramfs_node((unsigned)node)->directory) { cwd_node = (unsigned)node; (void)node_path(cwd_node, cwd, sizeof(cwd)); }
        else { say("Directory not found."); }
    } else if (!strcmp(args[0], "cat") && argc == 2) {
        (void)path_for(args[1], path, sizeof(path)); int node = ramfs_lookup(path);
        const ramfs_node_t *f = node >= 0 ? ramfs_node((unsigned)node) : NULL;
        if (!f || f->directory) { say("File not found."); }
        else { size_t limit = MIN(f->size, 4096U); char data[4097];
            for (size_t n = 0; n < limit; ++n) { uint8_t ch = f->data[n]; data[n] = ch == '\n' || (ch >= 32 && ch <= 126) ? (char)ch : '.'; }
            data[limit] = 0; print_lines(data); }
    } else if ((!strcmp(args[0], "touch") || !strcmp(args[0], "mkdir")) && argc == 2) {
        (void)path_for(args[1], path, sizeof(path)); int result = ramfs_create(path, !strcmp(args[0], "mkdir"));
        ksnprintf(buf, sizeof(buf), "Create result: %d", result >= 0 ? 0 : result); say(buf);
    } else if (!strcmp(args[0], "rm") && argc == 2) {
        (void)path_for(args[1], path, sizeof(path)); file_result(ramfs_remove(path));
    } else if ((!strcmp(args[0], "cp") || !strcmp(args[0], "mv")) && argc == 3) {
        (void)path_for(args[1], path, sizeof(path)); (void)path_for(args[2], second, sizeof(second));
        file_result(!strcmp(args[0], "cp") ? ramfs_copy(path, second) : ramfs_move(path, second));
    } else if (!strcmp(args[0], "find") && argc == 2) {
        for (unsigned n = 1; n < RAMFS_NODES; ++n) {
            const ramfs_node_t *f = ramfs_node(n);
            if (f && strstr(f->name, args[1]) && node_path(n, path, sizeof(path))) { say(path); }
        }
    } else if (!strcmp(args[0], "write") && argc >= 3) {
        (void)path_for(args[1], path, sizeof(path)); int node = ramfs_lookup(path);
        if (node < 0) { node = ramfs_create(path, false); }
        const char *data = input + (args[2] - command);
        int result = node < 0 ? node : ramfs_truncate((unsigned)node);
        if (!result) { result = ramfs_write((unsigned)node, 0, data, strlen(data)); }
        file_result(result);
    } else if (!strcmp(args[0], "clear")) { lines = 0;
    } else if (!strncmp(input, "echo ", 5)) { say(input + 5);
    } else { say("Unknown command or invalid arguments. Type help."); }
    input_len = 0; input[0] = 0; klog_raw("voidkernel> ");
}
void desktop_splash(void)
{
    canvas_t *c = display_canvas();
    if (!c) { return; }
    canvas_rect(c, 0, 0, (int)c->width, (int)c->height, 0);
    canvas_logo(c, (int)c->width / 2 - 120, (int)c->height / 2 - 170, 240);
    canvas_text(c, (int)c->width / 2 - 104, (int)c->height / 2 + 96,
                "V0IDNETWORK / VOIDKERNEL", TEXT, 1);
    canvas_text(c, (int)c->width / 2 - 116, (int)c->height / 2 + 132,
                "Checking memory and interrupts", MUTED, 1);
    display_present();
}
static void detail(int y, const char *label, const char *value, uint32_t color)
{ text(16, y, label, MUTED); text(16, y + 24, value, color); }
static bool file_visible(unsigned n)
{
    const ramfs_node_t *f = ramfs_node(n);
    return f && n && f->parent == cwd_node && (!file_filter[0] || strstr(f->name, file_filter));
}
static void render_app(unsigned tool)
{
    int w = (int)canvas->width, h = (int)canvas->height;
    char buf[120];
    canvas_rect(canvas, 0, 0, w, h, PANEL);
    if (tool == 0) {
        text(16, 14, "Kernel shell / type help / Ctrl+L clears", MUTED);
        int visible = (h - 112) / 22;
        int start = (int)lines > visible ? (int)lines - visible : 0;
        for (int n = start; n < (int)lines; ++n) { text(16, 54 + (n - start) * 22, history[n], TEXT); }
        canvas_rect(canvas, 16, h - 58, w - 32, 1, BORDER);
        text(16, h - 40, "void>", accent); text(72, h - 40, input, TEXT);
        if (!cursor_blink || timer_get_ticks() % TIMER_HZ < TIMER_HZ / 2) {
            canvas_rect(canvas, 72 + (int)input_len * 8, h - 40, 8, 16, accent);
        }
    } else if (tool == 1) {
        pmm_stats_t s; pmm_get_stats(&s);
        text(16, 14, "System monitor  /  M: toggle physical memory map", accent);
        if (map_view) {
            const boot_info_t *b = kernel_boot_info();
            text(16, 48, "PHYSICAL BASE       LENGTH             FIRMWARE TYPE", MUTED);
            for (size_t n = 0; n < b->region_count && n < (size_t)((h - 100) / 24); ++n) {
                ksnprintf(buf, sizeof(buf), "%016lx   %016lx   %s", b->regions[n].base, b->regions[n].length,
                    b->regions[n].type == BOOT_MEMORY_AVAILABLE ? "available" : "reserved");
                text(16, 80 + (int)n * 24, buf, TEXT);
            }
        } else {
            ksnprintf(buf, sizeof(buf), "%u%%  /  PIT sampling over one second", cpu_percent);
            detail(54, "CPU ACTIVE TIME (ESTIMATE)", buf, accent);
            ksnprintf(buf, sizeof(buf), "%lu / %lu KiB free", s.free_bytes / 1024, s.total_bytes / 1024);
            detail(124, "PHYSICAL MEMORY", buf, GREEN);
            int available = s.total_bytes ? (int)(s.free_bytes * (uint64_t)(w - 32) / s.total_bytes) : 0;
            canvas_rect(canvas, 16, 180, w - 32, 8, BORDER); canvas_rect(canvas, 16, 180, available, 8, GREEN);
            ksnprintf(buf, sizeof(buf), "PIT %lu / keyboard %lu / mouse %lu", interrupt_count(IRQ_TIMER),
                interrupt_count(IRQ_KEYBOARD), interrupt_count(IRQ_MOUSE)); detail(214, "INTERRUPTS", buf, TEXT);
            user_stats_t u = user_stats();
            ksnprintf(buf, sizeof(buf), "%lu completed PE processes / last exit %d", u.completed, u.last_exit);
            detail(284, "TASKS", buf, TEXT);
            ksnprintf(buf, sizeof(buf), "%lu KiB free / one kernel event thread", (uint64_t)heap_available() / 1024);
            detail(354, "KERNEL HEAP", buf, TEXT);
            text(16, h - 32, "Kernel running / single CPU / supervisor bootstrap limit: 1 GiB", MUTED);
        }
    } else if (tool == 2) {
        detail(30, "VENDOR", vendor, accent); detail(108, "PROCESSOR", brand, TEXT);
        detail(186, "KERNEL", "x86_64 long mode / single CPU", TEXT);
        detail(264, "APPLICATIONS", "Isolated Ring 3 PE32+ / private page tables / W^X", GREEN);
        detail(342, "DISPATCH", "One user process at a time / two-second time limit", TEXT);
        text(16, h - 32, "SMP, arbitrary Windows apps and general multitasking are unavailable.", MUTED);
    } else if (tool == 3) {
        text(16, 14, "Driver registry  /  P: PCI devices  /  Space: toggle mouse", accent);
        if (pci_view) {
            text(16, 52, "BUS:SLOT.FN   VENDOR:DEVICE    CLASS:SUBCLASS", MUTED);
            for (size_t n = 0; n < pci_count() && n < (size_t)((h - 112) / 28); ++n) {
                const pci_device_t *d = pci_device(n);
                ksnprintf(buf, sizeof(buf), "%u:%u.%u        %04x:%04x        %02x:%02x", d->bus, d->slot, d->function,
                    d->vendor, d->device, d->class_code, d->subclass); text(16, 88 + (int)n * 28, buf, TEXT);
            }
        } else {
            text(16, 52, "DRIVER       VERSION     STATE          DETAIL", MUTED);
            for (size_t n = 0; n < device_count(); ++n) {
                device_info_t d = device_info(n); int y = 88 + (int)n * 28;
                text(16, y, d.name, TEXT); text(120, y, d.version, MUTED);
                text(216, y, d.active ? "ACTIVE" : "INACTIVE", d.active ? GREEN : MUTED);
                text(328, y, d.description, MUTED);
            }
        }
        text(16, h - 32, "PCI discovery does not imply a storage, USB, network or audio driver.", MUTED);
    } else if (tool == 4) {
        text(16, 14, "Windows x64 PE applications / double-click a sample to run", accent);
        static const char *apps[] = {"hello.exe", "files.exe", "badptr.exe", "fault.exe", "hang.exe"};
        static const char *desc[] = {"Console output / relocated image", "File write/read / DLL lookup / clock",
            "Invalid syscall pointer is rejected", "Kernel-memory access is contained", "Infinite loop is terminated after 2 s"};
        for (unsigned n = 0; n < 5; ++n) {
            int y = 58 + (int)n * 66;
            canvas_rect(canvas, 16, y - 8, w - 32, 54, BG);
            text(32, y, apps[n], TEXT); text(32, y + 22, desc[n], MUTED);
            text(w - 104, y + 10, "RUN >", accent);
        }
        text(16, 414, "13 limited KERNEL32 exports / original local no-CRT samples", GREEN);
        text(16, h - 32, "No compatibility with arbitrary Windows software is claimed.", MUTED);
    } else if (tool == 5) {
        text(16, 14, "Scratchpad / Ctrl+S saves to /home/notes.txt in RAMFS", accent);
        unsigned col = 0, row = 0, columns = (canvas->width - 32) / 8;
        for (size_t n = 0; n < notes_len; ++n) {
            if (notes[n] == '\n' || col == columns) { col = 0; ++row; }
            if (notes[n] == '\n') { continue; }
            char ch[] = {notes[n], 0};
            if (56 + row * 22 < canvas->height - 64) { text(16 + (int)col * 8, 56 + (int)row * 22, ch, TEXT); }
            ++col;
        }
        ksnprintf(buf, sizeof(buf), "%lu / 767 characters - volatile storage", (uint64_t)notes_len);
        text(16, h - 32, buf, MUTED);
    } else if (tool == 6) {
        ksnprintf(buf, sizeof(buf), "RAMFS  %s", cwd); text(16, 14, buf, accent);
        static const char *buttons[] = {"Up", "New", "Folder", "Copy", "Paste", "Rename", "Delete", "Find"};
        for (unsigned n = 0; n < 8; ++n) {
            canvas_rect(canvas, 16 + (int)n * 88, 46, 80, 30, BG);
            text(24 + (int)n * 88, 54, buttons[n], TEXT);
        }
        text(16, 94, "NAME                                      TYPE      BYTES", MUTED);
        unsigned row = 0;
        for (unsigned n = 1; n < RAMFS_NODES; ++n) {
            if (!file_visible(n)) { continue; }
            const ramfs_node_t *f = ramfs_node(n);
            int y = 126 + (int)row++ * 24;
            if (y > h - 108) { break; }
            if ((int)n == selected) { canvas_rect(canvas, 8, y - 4, w - 16, 24, 0x17263CU); }
            text(16, y, f->name, (int)n == selected ? accent : TEXT);
            text(360, y, f->directory ? "DIR" : "FILE", MUTED);
            ksnprintf(buf, sizeof(buf), "%lu", (uint64_t)f->size); text(440, y, buf, MUTED);
        }
        if (file_action) {
            static const char *prompts[] = {"", "New file: ", "New folder: ", "Rename: ", "Find: "};
            ksnprintf(buf, sizeof(buf), "%s%s_", prompts[file_action], file_form); text(16, h - 64, buf, accent);
        } else { text(16, h - 64, "Enter / double-click: open   N: new   R: rename   Del: delete", MUTED); }
        text(16, h - 32, "RAM only. Files are erased when the virtual machine stops.", MUTED);
    } else {
        detail(32, "APPEARANCE / A TO CHANGE", accent == 0x70A5FFU ? "Electric blue / black" : "Cyan / black", accent);
        detail(112, "POINTER / SPACE TO TOGGLE", mouse_available() ? "PS/2 mouse enabled" : "PS/2 mouse disabled", TEXT);
        detail(192, "CURSOR / B TO TOGGLE", cursor_blink ? "Blink enabled" : "Solid cursor", TEXT);
        detail(272, "STORAGE", "Volatile RAM filesystem / no host disks attached", TEXT);
        detail(352, "KEYBOARD", "F1-F8: tools  /  Tab: next  /  Esc: close menu", TEXT);
        text(16, h - 32, "Preferences last until reboot. Text input currently uses ASCII.", MUTED);
    }
}
static void render(mouse_state_t mouse)
{
    canvas_t *screen = display_canvas(); if (!screen) { return; }
    canvas = screen;
    int w = (int)screen->width, h = (int)screen->height;
    char buf[120];
    canvas_rect(screen, 0, 0, w, h, 0x080A0DU);
    canvas_logo(screen, 22, 4, 156);
    text(28, 166, "V0IDNETWORK", TEXT); text(28, 190, "VOIDKERNEL", MUTED);
    static const unsigned shortcuts[] = {0, 6, 1};
    for (unsigned n = 0; n < 3; ++n) {
        int y = 262 + (int)n * 92;
        canvas_rect(screen, 36, y, 36, 30, 0x17263CU);
        canvas_rect(screen, 43, y + 8, 22, 2, accent);
        canvas_rect(screen, 43, y + 15, 14, 2, accent);
        text(28, y + 42, names[shortcuts[n]], MUTED);
    }
    text(w - 256, 28, "LOCAL / SINGLE CPU", MUTED);
    text(w - 256, 52, "NATIVE KERNEL WORKSPACE", accent);
    for (unsigned layer = 0; layer < ARRAY_SIZE(zorder); ++layer) {
        unsigned tool = zorder[layer]; window_t *win = window_for_tool(tool);
        if (!win || !win->open || !win->visible) { continue; }
        canvas = screen;
        canvas_rect(screen, win->x + 6, win->y + 8, win->w, win->h, 0);
        canvas_rect(screen, win->x, win->y, win->w, win->h, BORDER);
        canvas_rect(screen, win->x + 1, win->y + 1, win->w - 2, 32, tool == active ? 0x252C37U : 0x202226U);
        text(win->x + 16, win->y + 10, names[tool], tool == active ? accent : TEXT);
        ksnprintf(buf, sizeof(buf), "F%u", tool + 1); text(win->x + win->w - 104, win->y + 10, buf, MUTED);
        text(win->x + win->w - 56, win->y + 10, "_", TEXT);
        text(win->x + win->w - 28, win->y + 10, "x", TEXT);
        canvas_t view = {screen->pixels + (size_t)(win->y + 34) * screen->width + (unsigned)win->x + 1,
            (unsigned)win->w - 2, (unsigned)win->h - 35, screen->width};
        canvas = &view; render_app(tool);
    }
    canvas = screen;
    if (start_menu) {
        int sy = h - 430;
        canvas_rect(screen, 16, sy, 268, 374, BORDER); canvas_rect(screen, 17, sy + 1, 266, 372, PANEL);
        text(32, sy + 18, "VOID / WORKSPACE", accent);
        for (unsigned n = 0; n < ARRAY_SIZE(names); ++n) { text(36, sy + 60 + (int)n * 36, names[n], TEXT); }
    }
    canvas_rect(screen, 0, h - 48, w, 48, 0);
    canvas_rect(screen, 12, h - 40, 84, 32, 0x17263CU); text(24, h - 30, "V  START", accent);
    int tab = 112;
    for (unsigned n = 0; n < ARRAY_SIZE(windows); ++n) {
        if (!windows[n].open) { continue; }
        if (n == active && windows[n].visible) { canvas_rect(screen, tab, h - 4, 84, 2, accent); }
        char name[11]; ksnprintf(name, sizeof(name), "%s", names[n]); text(tab + 4, h - 30, name, n == active ? TEXT : MUTED);
        tab += 90;
    }
    ksnprintf(buf, sizeof(buf), "%lus", timer_get_ticks() / TIMER_HZ); text(w - 72, h - 30, buf, GREEN);
    if (toast[0] && timer_get_ticks() < toast_until) {
        canvas_rect(screen, w - 572, h - 112, 552, 48, BORDER);
        canvas_rect(screen, w - 571, h - 111, 550, 46, PANEL);
        canvas_rect(screen, w - 572, h - 112, 3, 48, accent);
        char shown[62]; ksnprintf(shown, sizeof(shown), "%s", toast); text(w - 552, h - 96, shown, TEXT);
    }
    if (mouse_available()) {
        for (int n = 0; n < 16; ++n) {
            canvas_rect(screen, mouse.x, mouse.y + n, n / 2 + 1, 1, 0);
            if (n > 1) { canvas_rect(screen, mouse.x + 1, mouse.y + n, MAX(n / 2 - 1, 1), 1, TEXT); }
        }
    }
    display_present();
}
static void file_form_commit(void)
{
    char path[256], source[256]; status_t result = STATUS_INVALID;
    if (file_action == 4) { ksnprintf(file_filter, sizeof(file_filter), "%s", file_form); result = STATUS_OK; }
    else if (form_len && !strchr(file_form, '/')) {
        (void)path_for(file_form, path, sizeof(path));
        if (file_action == 1 || file_action == 2) {
            int node = ramfs_create(path, file_action == 2); result = node < 0 ? node : STATUS_OK;
        } else if (file_action == 3 && selected > 0 && node_path((unsigned)selected, source, sizeof(source))) {
            result = ramfs_move(source, path);
        }
    }
    file_result(result); file_action = 0; form_len = 0; file_form[0] = 0;
}
static void file_button(unsigned button)
{
    char path[256], source[256];
    if (button == 0) {
        const ramfs_node_t *f = ramfs_node(cwd_node);
        if (f) { cwd_node = f->parent; (void)node_path(cwd_node, cwd, sizeof(cwd)); }
        selected = -1; file_filter[0] = 0;
    } else if (button == 1 || button == 2 || button == 5 || button == 7) {
        if (button == 5 && selected < 0) { notify("Select a file to rename."); return; }
        file_action = button == 1 ? 1 : button == 2 ? 2 : button == 5 ? 3 : 4;
        form_len = 0; file_form[0] = 0;
    } else if (button == 3) { clipboard = selected; notify(clipboard >= 0 ? "File copied to clipboard." : "Select a file first.");
    } else if (button == 4) {
        const ramfs_node_t *f = clipboard > 0 ? ramfs_node((unsigned)clipboard) : NULL;
        if (!f || f->directory) { notify("Copy a regular file first."); return; }
        char name[RAMFS_NAME]; ksnprintf(name, sizeof(name), "copy-%s", f->name);
        (void)path_for(name, path, sizeof(path)); (void)node_path((unsigned)clipboard, source, sizeof(source));
        file_result(ramfs_copy(source, path));
    } else if (button == 6) {
        if (selected > 0 && node_path((unsigned)selected, path, sizeof(path))) { file_result(ramfs_remove(path)); }
        else { notify("Select a file first."); }
    }
}
static bool key(kbd_event_t e)
{
    if (!e.pressed) { return false; }
    if (e.scancode >= 0x3B && e.scancode <= 0x42) { focus_window(e.scancode - 0x3B); return true; }
    if (e.scancode == 1) { start_menu = false; file_action = 0; return true; }
    if (e.ascii == '\t') { focus_window((active + 1) % ARRAY_SIZE(names)); return true; }
    if (active == 1 && e.ascii == 'm') { map_view = !map_view; return true; }
    if (active == 3 || active == 7) {
        if (active == 3 && e.ascii == 'p') { pci_view = !pci_view; return true; }
        if (e.ascii == ' ') { int result = device_set("mouse", !mouse_available());
            notify(result == STATUS_OK ? "Pointer preference updated." : "Pointer is unavailable."); return true; }
        if (active == 7 && e.ascii == 'a') { accent = accent == 0x70A5FFU ? 0x66E1F1U : 0x70A5FFU; return true; }
        if (active == 7 && e.ascii == 'b') { cursor_blink = !cursor_blink; return true; }
    }
    if (active == 6) {
        if (file_action) {
            if (e.ascii == '\n') { file_form_commit(); }
            else if (e.ascii == '\b' && form_len) { file_form[--form_len] = 0; }
            else if (e.ascii >= 32 && form_len < sizeof(file_form) - 1) { file_form[form_len++] = e.ascii; file_form[form_len] = 0; }
            return true;
        }
        if (e.ascii == 'n') { file_button(1); }
        else if (e.ascii == 'r') { file_button(5); }
        else if (e.scancode == 0x53) { file_button(6); }
        else if (e.ascii == '\n' && selected > 0) { show_file((unsigned)selected); }
        else if (e.scancode == 0x50 || e.scancode == 0x48) {
            if (e.scancode == 0x50) {
                for (unsigned n = (unsigned)MAX(selected + 1, 1); n < RAMFS_NODES; ++n) { if (file_visible(n)) { selected = (int)n; break; } }
            } else {
                for (int n = selected - 1; n > 0; --n) { if (file_visible((unsigned)n)) { selected = n; break; } }
            }
        }
        return true;
    }
    if (!e.ascii) { return false; }
    if (active == 5) {
        if ((e.modifiers & KBD_MOD_CTRL) && e.ascii == 's') {
            int node = ramfs_lookup("/home/notes.txt"); if (node < 0) { node = ramfs_create("/home/notes.txt", false); }
            status_t result = node < 0 ? node : ramfs_truncate((unsigned)node);
            if (!result) { result = ramfs_write((unsigned)node, 0, notes, notes_len); }
            notify(result == STATUS_OK ? "Notes saved to /home/notes.txt (RAM only)." : "Could not save notes."); return true;
        }
        if (e.ascii == '\b' && notes_len) { notes[--notes_len] = 0; }
        else if ((e.ascii >= 32 || e.ascii == '\n') && notes_len < sizeof(notes) - 1) { notes[notes_len++] = e.ascii; notes[notes_len] = 0; }
        return true;
    }
    if (active != 0) { return false; }
    if ((e.modifiers & KBD_MOD_CTRL) && e.ascii == 'l') { lines = 0; return true; }
    char echo[] = {e.ascii, 0}; klog_raw(echo);
    if (e.ascii == '\n') { execute(); }
    else if (e.ascii == '\b') { if (input_len) { input[--input_len] = 0; } }
    else if (e.ascii >= 32 && input_len < sizeof(input) - 1) { input[input_len++] = e.ascii; input[input_len] = 0; }
    return true;
}
static void pointer(mouse_state_t m, bool press, bool release)
{
    canvas_t *screen = display_canvas(); if (!screen) { return; }
    int h = (int)screen->height;
    if (release) { if (dragging >= 0) { KLOG_INFO("VOIDKERNEL:WINDOW_MOVED tool=%d", dragging); } dragging = -1; }
    if (dragging >= 0 && m.left) {
        window_t *win = &windows[dragging];
        win->x = CLAMP(m.x - drag_x, 0, (int)screen->width - win->w);
        win->y = CLAMP(m.y - drag_y, 0, h - 50 - win->h); return;
    }
    if (!press) { return; }
    if (m.y >= h - 48) {
        if (m.x >= 12 && m.x < 96) { start_menu = !start_menu; return; }
        int tab = 112;
        for (unsigned n = 0; n < ARRAY_SIZE(windows); ++n) {
            if (!windows[n].open) { continue; }
            if (m.x >= tab && m.x < tab + 90) { focus_window(n); return; } tab += 90;
        }
        return;
    }
    if (start_menu && m.x >= 16 && m.x < 284 && m.y >= h - 370 && m.y < h - 82) {
        unsigned n = (unsigned)(m.y - (h - 370)) / 36;
        if (n < ARRAY_SIZE(names)) { focus_window(n); start_menu = false; } return;
    }
    start_menu = false;
    for (unsigned layer = ARRAY_SIZE(zorder); layer-- > 0;) {
        unsigned tool = zorder[layer]; window_t *win = window_for_tool(tool);
        if (!win || !win->open || !win->visible || m.x < win->x || m.x >= win->x + win->w || m.y < win->y || m.y >= win->y + win->h) { continue; }
        focus_window(tool);
        int x = m.x - win->x, y = m.y - win->y;
        if (y < 34) {
            if (x >= win->w - 36) { win->open = win->visible = false; notify("Window closed."); }
            else if (x >= win->w - 68) { win->visible = false; }
            else { dragging = (int)tool; drag_x = x; drag_y = y; }
            return;
        }
        y -= 34; --x;
        if (tool == 6) {
            if (y >= 46 && y < 76 && x >= 16 && x < 720) { file_button((unsigned)(x - 16) / 88); return; }
            if (y >= 122 && y < win->h - 140) {
                unsigned row = (unsigned)(y - 122) / 24, at = 0;
                static int last_node = -1; static uint64_t last_click;
                for (unsigned n = 1; n < RAMFS_NODES; ++n) {
                    if (!file_visible(n)) { continue; }
                    if (at++ == row) {
                        selected = (int)n;
                        if (last_node == selected && timer_get_ticks() - last_click < TIMER_HZ / 2) { show_file(n); last_node = -1; }
                        else { last_node = selected; last_click = timer_get_ticks(); }
                        return;
                    }
                }
            }
        } else if (tool == 4 && y >= 50 && y < 380) {
            unsigned n = (unsigned)(y - 50) / 66;
            static const char *paths[] = {"/bin/hello.exe", "/bin/files.exe", "/bin/badptr.exe", "/bin/fault.exe", "/bin/hang.exe"};
            if (n < ARRAY_SIZE(paths)) { focus_window(0); run_app(paths[n]); }
        }
        return;
    }
    static const unsigned shortcuts[] = {0, 6, 1};
    for (unsigned n = 0; n < 3; ++n) {
        int y = 262 + (int)n * 92;
        if (m.x >= 20 && m.x < 160 && m.y >= y && m.y < y + 66) { focus_window(shortcuts[n]); return; }
    }
}
NORETURN void desktop_run(void)
{
    cpu_info(); canvas = display_canvas(); cwd_node = (unsigned)ramfs_lookup("/home");
    unsigned sw = canvas ? canvas->width : 1024, sh = canvas ? canvas->height : 768;
    for (unsigned n = 0; n < ARRAY_SIZE(windows); ++n) {
        int width = MIN(792, (int)sw - 64), height = MIN(560, (int)sh - 112);
        windows[n] = (window_t){MIN(204 + (int)n * 16, (int)sw - width - 8),
            MIN(100 + (int)n * 12, (int)sh - height - 56), width, height, false, false}; zorder[n] = n;
    }
    focus_window(0);
    say("VOIDKERNEL native command workspace.");
    say("Type help. F1-F8 opens tools. Files are held in RAM.");
    if (canvas) { klog_raw("VOIDKERNEL:GUI_READY\n"); }
    klog_raw("VOIDKERNEL:IDLE_READY\nvoidkernel> ");
    bool dirty = true, previous_left = false;
    uint64_t last_phase = UINT64_MAX, last_mouse = 0, last_sample = timer_get_ticks(), last_idle = timer_idle_ticks(), last_paint = 0;
    for (;;) {
        kbd_event_t e; while (keyboard_poll(&e)) { dirty |= key(e); }
        mouse_state_t mouse = mouse_snapshot();
        if (mouse.sequence != last_mouse) {
            pointer(mouse, mouse.left && !previous_left, !mouse.left && previous_left);
            previous_left = mouse.left; last_mouse = mouse.sequence; dirty = true;
        }
        uint64_t now = timer_get_ticks(), idle = timer_idle_ticks();
        if (now - last_sample >= TIMER_HZ) {
            uint64_t total = now - last_sample, unused = MIN(idle - last_idle, total);
            cpu_percent = (unsigned)((total - unused) * 100 / total); last_sample = now; last_idle = idle;
        }
        uint64_t phase = now / (TIMER_HZ / 2);
        if (phase != last_phase) { last_phase = phase; dirty = true; }
        if (dirty && (now - last_paint >= 2 || !last_paint)) { render(mouse); dirty = false; last_paint = now; }
        cpu_disable_interrupts();
        if (keyboard_has_event() || mouse_snapshot().sequence != last_mouse) { cpu_enable_interrupts(); continue; }
        timer_mark_idle(true); cpu_wait_interrupt(); timer_mark_idle(false);
    }
}
