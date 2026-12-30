/** @file Restricted Windows x64 ABI runtime with checked user copies and W^X. */
#include <proc/user.h>
#include <kernel/pe.h>
#include <kernel/log.h>
#include <kernel/panic.h>
#include <arch/x86_64/gdt.h>
#include <mm/pmm.h>
#include <mm/vmm.h>
#include <mm/heap.h>
#include <fs/ramfs.h>
#include <drivers/timer.h>
#include <hal/cpu.h>
#include <lib/string.h>
#include <lib/stdio.h>
#define APP_BASE 0x150000000ULL
#define DLL_BASE 0x180000000ULL
#define STACK_BASE 0x700000000ULL
#define STACK_PAGES 16
#define MAX_PAGES 560
extern uint8_t kernel_stack_top[];
extern const uint8_t win_runtime_start[], win_runtime_end[], win_hello_start[], win_hello_end[];
extern const uint8_t win_files_start[], win_files_end[], win_badptr_start[], win_badptr_end[];
extern const uint8_t win_fault_start[], win_fault_end[], win_hang_start[], win_hang_end[];
extern int user_enter(uint64_t entry, uint64_t stack, uint64_t cr3);
extern NORETURN void user_leave(int code);
typedef struct { uint64_t va, pa, flags; } user_page_t;
typedef struct { bool used, read, write; unsigned node; size_t position; } file_handle_t;
static user_page_t pages[MAX_PAGES];
static size_t page_count;
static file_handle_t handles[16];
static vmm_space_t *space;
static uint8_t irq_stack[32768] ALIGNED(16);
static user_stats_t stats;
static uint64_t deadline, pid;
static uint32_t last_error, dll_refs;
static char output[2048];
static size_t output_size;
static uint8_t *dll_image;
static pe_info_t dll_info;
static bool copy_user(uint64_t ptr, void *buffer, size_t size, bool to_user)
{
    if (ptr > UINT64_MAX - size) { return false; }
    uint8_t *bytes = buffer;
    while (size) {
        user_page_t *page = NULL;
        for (size_t n = 0; n < page_count; ++n) {
            if ((ptr & ~(PAGE_SIZE - 1)) == pages[n].va) { page = &pages[n]; break; }
        }
        if (!page || (to_user && !(page->flags & PTE_WRITABLE))) { return false; }
        size_t offset = ptr & (PAGE_SIZE - 1), chunk = MIN(size, PAGE_SIZE - offset);
        void *physical = (void *)(page->pa + offset);
        if (to_user) { memcpy(physical, bytes, chunk); } else { memcpy(bytes, physical, chunk); }
        bytes += chunk; ptr += chunk; size -= chunk;
    }
    return true;
}
static bool user_span(uint64_t ptr, size_t size, bool write)
{
    if (ptr > UINT64_MAX - size) { return false; }
    while (size) {
        bool found = false;
        for (size_t n = 0; n < page_count; ++n) {
            if ((ptr & ~(PAGE_SIZE - 1)) == pages[n].va && (!write || (pages[n].flags & PTE_WRITABLE))) {
                found = true; break;
            }
        }
        if (!found) { return false; }
        size_t chunk = MIN(size, PAGE_SIZE - (ptr & (PAGE_SIZE - 1)));
        size -= chunk; ptr += chunk;
    }
    return true;
}
static bool user_string(uint64_t ptr, char *buffer, size_t capacity)
{
    for (size_t n = 0; n < capacity; ++n) {
        if (ptr > UINT64_MAX - n || !copy_user(ptr + n, buffer + n, 1, false)) { return false; }
        if (!buffer[n]) { return true; }
        if ((unsigned char)buffer[n] < 32 || (unsigned char)buffer[n] > 126) { return false; }
    }
    return false;
}
static status_t map_page(uint64_t va, uint64_t flags, const void *contents)
{
    if (page_count == MAX_PAGES) { return STATUS_NO_MEMORY; }
    uint64_t pa = pmm_alloc_frame(); if (!pa) { return STATUS_NO_MEMORY; }
    if (contents) { memcpy((void *)pa, contents, PAGE_SIZE); }
    else { memset((void *)pa, 0, PAGE_SIZE); }
    status_t result = vmm_map_page(space, va, pa, flags);
    if (result != STATUS_OK) { pmm_free_frame(pa); return result; }
    pages[page_count++] = (user_page_t){va, pa, flags}; return STATUS_OK;
}
static status_t map_image(const uint8_t *image, const pe_info_t *info, uint64_t base)
{
    for (uint32_t at = 0; at < info->image_size; at += PAGE_SIZE) {
        uint64_t flags = PTE_USER_RO | PTE_NO_EXEC;
        bool needed = at < info->header_size;
        for (unsigned n = 0; n < info->section_count; ++n) {
            const pe_section_t *s = &info->sections[n];
            if (at >= s->rva && at - s->rva < s->size) {
                needed = true;
                if (s->flags & 0x80000000U) { flags |= PTE_WRITABLE; }
                if (s->flags & 0x20000000U) { flags &= ~PTE_NO_EXEC; }
            }
        }
        if (needed) {
            status_t result = map_page(base + at, flags, image + at);
            if (result != STATUS_OK) { return result; }
        }
    }
    return STATUS_OK;
}
static void fail_api(interrupt_frame_t *f, uint32_t error)
{ last_error = error; f->rax = 0; }
static bool stack_argument(interrupt_frame_t *f, unsigned index, uint64_t *value)
{ return f->rsp <= UINT64_MAX - 40 - index * 8 && copy_user(f->rsp + 40 + index * 8, value, 8, false); }
static file_handle_t *file_handle(uint64_t value)
{ return value >= 0x100 && value < 0x110 && handles[value - 0x100].used ? &handles[value - 0x100] : NULL; }
static void syscall_handler(interrupt_frame_t *f)
{
    if (!stats.active || (f->cs & 3) != 3) { f->rax = (uint64_t)STATUS_PERM; return; }
    uint64_t id = f->rax;
    if (id == 1) {
        f->rax = (uint32_t)f->rcx == (uint32_t)-11 ? 1 : UINT64_MAX;
        if (f->rax == UINT64_MAX) { last_error = 6; }
    } else if (id == 2 || id == 8) {
        uint64_t overlapped; uint32_t done = 0;
        size_t count = (uint32_t)f->r8;
        if (!stack_argument(f, 0, &overlapped) || overlapped || count > 4096) { fail_api(f, 87); return; }
        if (!f->r9 || !user_span(f->r9, 4, true) || !user_span(f->rdx, count, id == 8)) { fail_api(f, 998); return; }
        uint8_t data[4096];
        file_handle_t *handle = file_handle(f->rcx);
        if (id == 2) {
            if (!copy_user(f->rdx, data, count, false)) { fail_api(f, 998); return; }
            if (f->rcx == 1) {
                for (size_t n = 0; n < count; ++n) {
                    char ch = (char)data[n];
                    if ((ch >= 32 && ch <= 126) || ch == '\n' || ch == '\t') {
                        if (output_size < sizeof(output) - 1) { output[output_size++] = ch; }
                        char s[] = {ch, 0}; klog_raw(s);
                    }
                }
                output[output_size] = 0;
            } else if (handle && handle->write) {
                if (ramfs_write(handle->node, handle->position, data, count) != STATUS_OK) { fail_api(f, 112); return; }
                handle->position += count;
            } else { fail_api(f, 6); return; }
            done = (uint32_t)count;
        } else {
            if (!handle || !handle->read) { fail_api(f, 6); return; }
            const ramfs_node_t *node = ramfs_node(handle->node);
            if (!node || handle->position > node->size) { fail_api(f, 6); return; }
            count = MIN(count, node->size - handle->position);
            if (count && !copy_user(f->rdx, node->data + handle->position, count, true)) { fail_api(f, 998); return; }
            handle->position += count; done = (uint32_t)count;
        }
        (void)copy_user(f->r9, &done, 4, true); f->rax = 1;
    } else if (id == 3) { user_leave((int)(uint32_t)f->rcx);
    } else if (id == 4) { f->rax = timer_get_ms();
    } else if (id == 5) {
        uint64_t ms = (uint32_t)f->rcx;
        if (ms > 500) { fail_api(f, 87); return; }
        uint64_t target = timer_get_ms() + ms;
        cpu_enable_interrupts();
        while (timer_get_ms() < target) { cpu_halt(); }
        cpu_disable_interrupts(); f->rax = 0;
    } else if (id == 6) { f->rax = pid;
    } else if (id == 7) {
        char path[256]; uint64_t disposition, attributes, template_file;
        if (!user_string(f->rcx, path, sizeof(path)) || !stack_argument(f, 0, &disposition) ||
            !stack_argument(f, 1, &attributes) || !stack_argument(f, 2, &template_file)) { fail_api(f, 998); f->rax = UINT64_MAX; return; }
        uint32_t access = (uint32_t)f->rdx;
        if (f->r9 || template_file || (access & ~0xC0000000U) || !access || f->r8 > 7 ||
            (attributes != 0 && attributes != 0x80) || (disposition != 2 && disposition != 3)) {
            fail_api(f, 87); f->rax = UINT64_MAX; return;
        }
        if (disposition == 2 && !(access & 0x40000000U)) { fail_api(f, 5); f->rax = UINT64_MAX; return; }
        int node = ramfs_lookup(path);
        if (node < 0 && disposition == 2) { node = ramfs_create(path, false); }
        if (node < 0 || ramfs_node((unsigned)node)->directory) { fail_api(f, 2); f->rax = UINT64_MAX; return; }
        for (unsigned n = 0; n < ARRAY_SIZE(handles); ++n) {
            if (!handles[n].used) {
                if (disposition == 2) { (void)ramfs_truncate((unsigned)node); }
                handles[n] = (file_handle_t){true, (access & 0x80000000U) != 0,
                    (access & 0x40000000U) != 0, (unsigned)node, 0};
                f->rax = 0x100 + n; return;
            }
        }
        fail_api(f, 4); f->rax = UINT64_MAX;
    } else if (id == 9) {
        file_handle_t *handle = file_handle(f->rcx);
        if (!handle) { fail_api(f, 6); return; }
        handle->used = false; f->rax = 1;
    } else if (id == 10) { f->rax = last_error;
    } else if (id == 11) {
        char name[128];
        if (!user_string(f->rcx, name, sizeof(name))) { fail_api(f, 998); return; }
        for (size_t n = 0; name[n]; ++n) {
            if (name[n] >= 'A' && name[n] <= 'Z') { name[n] = (char)(name[n] + 'a' - 'A'); }
        }
        if (strcmp(name, "kernel32.dll")) { fail_api(f, 126); return; }
        ++dll_refs; f->rax = DLL_BASE;
    } else if (id == 12) {
        char name[128];
        if (f->rcx != DLL_BASE) { fail_api(f, 6); return; }
        bool by_ordinal = f->rdx < 65536;
        if (!by_ordinal && !user_string(f->rdx, name, sizeof(name))) { fail_api(f, 998); return; }
        f->rax = pe_export(dll_image, &dll_info, DLL_BASE, by_ordinal ? NULL : name, (unsigned)f->rdx);
        if (!f->rax) { last_error = 127; }
    } else if (id == 13) {
        if (f->rcx != DLL_BASE || dll_refs <= 1) { fail_api(f, 6); return; }
        --dll_refs; f->rax = 1;
    } else { fail_api(f, 120); }
}
static void add_file(const char *path, const uint8_t *start, const uint8_t *end)
{
    int node = ramfs_create(path, false);
    ASSERT(node >= 0 && ramfs_write((unsigned)node, 0, start, (size_t)(end - start)) == STATUS_OK);
}
void user_runtime_init(void)
{
    idt_register_handler(SYSCALL_VECTOR, syscall_handler);
    add_file("/system/kernel32.dll", win_runtime_start, win_runtime_end);
    add_file("/bin/hello.exe", win_hello_start, win_hello_end);
    add_file("/bin/files.exe", win_files_start, win_files_end);
    add_file("/bin/badptr.exe", win_badptr_start, win_badptr_end);
    add_file("/bin/fault.exe", win_fault_start, win_fault_end);
    add_file("/bin/hang.exe", win_hang_start, win_hang_end);
}
int user_run(const char *path)
{
    if (stats.active) { return STATUS_BUSY; }
    int file = ramfs_lookup(path), runtime = ramfs_lookup("/system/kernel32.dll");
    if (file < 0 || runtime < 0) { return STATUS_NOT_FOUND; }
    const ramfs_node_t *app = ramfs_node((unsigned)file), *dll = ramfs_node((unsigned)runtime);
    pe_info_t app_info; int result = pe_parse(app->data, app->size, &app_info);
    if (result != STATUS_OK || app_info.dll) { return result == STATUS_OK ? STATUS_INVALID : result; }
    result = pe_parse(dll->data, dll->size, &dll_info);
    if (result != STATUS_OK || !dll_info.dll || dll_info.entry) { return STATUS_NOT_IMPL; }
    dll_image = heap_alloc(dll_info.image_size);
    uint8_t *app_image = heap_alloc(app_info.image_size);
    if (!dll_image || !app_image) { heap_free(dll_image); heap_free(app_image); return STATUS_NO_MEMORY; }
    page_count = 0; space = NULL; output_size = 0; output[0] = 0;
    result = pe_materialize(dll->data, dll->size, &dll_info, dll_image, dll_info.image_size);
    if (result == STATUS_OK) { result = pe_relocate(dll_image, &dll_info, DLL_BASE); }
    if (result == STATUS_OK && dll_info.directory[1][1]) { result = STATUS_NOT_IMPL; }
    /* The original runtime is position independent. Apps with no relocations retain their preferred base. */
    uint64_t app_base = app_info.directory[5][1] ? APP_BASE : app_info.preferred;
    if (app_base < 0x100000000ULL || app_base > 0x170000000ULL || (app_base & 65535)) { result = STATUS_INVALID; }
    if (result == STATUS_OK) { result = pe_materialize(app->data, app->size, &app_info, app_image, app_info.image_size); }
    if (result == STATUS_OK) { result = pe_relocate(app_image, &app_info, app_base); }
    if (result == STATUS_OK) { result = pe_bind(app_image, &app_info, dll_image, &dll_info, DLL_BASE); }
    if (result == STATUS_OK) { space = vmm_create_space(); if (!space) { result = STATUS_NO_MEMORY; } }
    if (result == STATUS_OK) { result = map_image(dll_image, &dll_info, DLL_BASE); }
    if (result == STATUS_OK) { result = map_image(app_image, &app_info, app_base); }
    for (unsigned n = 0; result == STATUS_OK && n < STACK_PAGES; ++n) {
        result = map_page(STACK_BASE + n * PAGE_SIZE, PTE_USER_RW | PTE_NO_EXEC, NULL);
    }
    if (result == STATUS_OK) {
        uint64_t sp = STACK_BASE + STACK_PAGES * PAGE_SIZE - 40;
        uint64_t return_address = pe_export(dll_image, &dll_info, DLL_BASE, "ExitProcess", 0);
        if (!return_address || !copy_user(sp, &return_address, 8, true)) { result = STATUS_INVALID; }
        else {
            memset(handles, 0, sizeof(handles)); last_error = 0; dll_refs = 1;
            ++stats.launched; pid = stats.launched; stats.active = true;
            ksnprintf(stats.last_path, sizeof(stats.last_path), "%s", path);
            deadline = timer_get_ticks() + 2 * TIMER_HZ;
            gdt_set_kernel_stack((uint64_t)irq_stack + sizeof(irq_stack));
            KLOG_INFO("VOIDKERNEL:PE_ENTER path=%s pid=%lu base=%lx ring=3", path, pid, app_base);
            result = user_enter(app_base + app_info.entry, sp, space->pml4_phys);
            stats.active = false; ++stats.completed; stats.last_exit = result;
            gdt_set_kernel_stack((uint64_t)kernel_stack_top);
            KLOG_INFO("VOIDKERNEL:PE_EXIT pid=%lu code=%d", pid, result);
        }
    }
    if (space) { vmm_destroy_space(space); space = NULL; }
    for (size_t n = 0; n < page_count; ++n) { pmm_free_frame(pages[n].pa); }
    page_count = 0; heap_free(app_image); heap_free(dll_image); dll_image = NULL;
    return result;
}
bool user_interrupt(interrupt_frame_t *frame)
{
    if (!stats.active || (frame->cs & 3) != 3) { return false; }
    if (frame->vector < 32) {
        KLOG_WARN("VOIDKERNEL:USER_REJECTED vector=%lu rip=%lx", frame->vector, frame->rip);
        user_leave(128 + (int)frame->vector);
    }
    if (frame->vector == IRQ_TIMER && timer_get_ticks() >= deadline) {
        KLOG_WARN("VOIDKERNEL:USER_TIMEOUT pid=%lu", pid);
        user_leave(124);
    }
    return false;
}
const char *user_output(void) { return output; }
user_stats_t user_stats(void) { return stats; }
void user_selftest(void)
{
    pmm_stats_t before, after; pmm_get_stats(&before);
    ASSERT(user_run("/bin/hello.exe") == 0);
    ASSERT(strstr(output, "Hello from a real Windows") != NULL);
    ASSERT(user_run("/bin/files.exe") == 0);
    int file = ramfs_lookup("/home/from-exe.txt"); ASSERT(file > 0);
    ASSERT(ramfs_node((unsigned)file)->size > 0);
    ASSERT(user_run("/bin/badptr.exe") == 0);
    ASSERT(user_run("/bin/fault.exe") == 142);
    ASSERT(user_run("/bin/hang.exe") == 124);
    pmm_get_stats(&after); ASSERT(before.free_frames == after.free_frames);
    KLOG_INFO("VOIDKERNEL:PE_SELFTEST_OK samples=5 ring=3 isolation=checked relocation=checked");
}
