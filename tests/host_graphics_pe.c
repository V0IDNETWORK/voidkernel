/** @file Bounds checks for actual renderer, framebuffer adapter and PE loader. */
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <kernel/pe.h>
#include <drivers/display.h>
#include <boot/info.h>
#include <lib/string.h>
static uint32_t pixels[18 * 16 + 2];
static void put32(uint8_t *p, uint32_t n)
{ for (unsigned i = 0; i < 4; ++i) { p[i] = (uint8_t)(n >> (8 * i)); } }
static void test_canvas(void)
{
    pixels[0] = pixels[ARRAY_SIZE(pixels) - 1] = 0xDEADBEEF;
    canvas_t c = {pixels + 1, 16, 16, 18};
    canvas_rect(&c, -5, -3, 8, 5, 0x123456);
    assert(pixels[1] == 0x123456 && pixels[3] == 0x123456 && pixels[4] == 0);
    canvas_rect(&c, 15, 15, 0x7FFFFFFF, 0x7FFFFFFF, 7);
    canvas_rect(&c, -2147483647, -2147483647, 2147483647, 2147483647, 8);
    canvas_text(&c, 0, 0, "A", 0xFF, 1); canvas_logo(&c, -10, -10, 32);
    assert(pixels[0] == 0xDEADBEEF && pixels[ARRAY_SIZE(pixels) - 1] == 0xDEADBEEF);
    for (unsigned row = 0; row < 16; ++row) { assert(!pixels[1 + row * 18 + 16] && !pixels[1 + row * 18 + 17]); }
}
static void test_framebuffer(void)
{
    uint8_t data[96] = {0}; boot_info_t out;
    put32(data, 96); put32(data + 8, 6); put32(data + 12, 40); put32(data + 16, 24);
    put32(data + 24, 0x100000); put32(data + 32, 0x400000); put32(data + 40, 1);
    put32(data + 48, 8); put32(data + 52, 38); put32(data + 56, 0xFD000000);
    put32(data + 64, 4096); put32(data + 68, 1024); put32(data + 72, 768);
    data[76] = 32; data[77] = 1;
    data[80] = 16; data[81] = 8; data[82] = 8; data[83] = 8; data[84] = 0; data[85] = 8;
    put32(data + 92, 8);
    assert(boot_parse_multiboot2(data, sizeof(data), &out) == STATUS_OK);
    assert(out.framebuffer.valid && out.framebuffer.address == 0xFD000000);
    assert(out.reserved_count == 1);
    data[82] = 16;
    assert(boot_parse_multiboot2(data, sizeof(data), &out) == STATUS_OK && !out.framebuffer.valid);
    data[82] = 8; put32(data + 52, 32);
    assert(boot_parse_multiboot2(data, sizeof(data), &out) == STATUS_INVALID);
}
static uint8_t *read_file(const char *path, size_t *size)
{
    FILE *f = fopen(path, "rb"); assert(f);
    assert(!fseek(f, 0, SEEK_END)); long length = ftell(f); assert(length > 0 && length <= 65536);
    rewind(f); uint8_t *data = malloc((size_t)length); assert(data);
    assert(fread(data, 1, (size_t)length, f) == (size_t)length); fclose(f); *size = (size_t)length; return data;
}
static void test_pe(const char *app_path, const char *dll_path)
{
    size_t file_size, dll_size; uint8_t *file = read_file(app_path, &file_size), *dll = read_file(dll_path, &dll_size);
    pe_info_t info, runtime;
    assert(pe_parse(file, file_size, &info) == STATUS_OK && !info.dll);
    assert(pe_parse(dll, dll_size, &runtime) == STATUS_OK && runtime.dll);
    uint8_t *image = malloc(info.image_size), *library = malloc(runtime.image_size);
    assert(image && library);
    assert(pe_materialize(file, file_size, &info, image, info.image_size) == STATUS_OK);
    assert(pe_materialize(dll, dll_size, &runtime, library, runtime.image_size) == STATUS_OK);
    assert(pe_relocate(image, &info, 0x150000000ULL) == STATUS_OK);
    assert(pe_export(library, &runtime, runtime.preferred, "WriteFile", 0));
    assert(!pe_export(library, &runtime, runtime.preferred, "NotAFunction", 0));
    assert(pe_bind(image, &info, library, &runtime, runtime.preferred) == STATUS_OK);
    info.directory[5][0] = info.image_size - 1; info.directory[5][1] = 24;
    assert(pe_relocate(image, &info, 0x150000000ULL) == STATUS_INVALID);
    for (size_t n = 0; n < MIN(file_size, 512U); ++n) { assert(pe_parse(file, n, &info) != STATUS_OK); }
    uint32_t random = 42;
    for (unsigned n = 0; n < 10000; ++n) {
        uint8_t *mutated = malloc(file_size); assert(mutated); memcpy(mutated, file, file_size);
        for (unsigned k = 0; k < 4; ++k) { random = random * 1664525U + 1013904223U; mutated[random % file_size] ^= (uint8_t)(random >> 24); }
        if (pe_parse(mutated, file_size, &info) == STATUS_OK) {
            uint8_t *target = malloc(info.image_size); assert(target);
            if (pe_materialize(mutated, file_size, &info, target, info.image_size) == STATUS_OK) {
                if (pe_relocate(target, &info, 0x150000000ULL) == STATUS_OK) { (void)pe_bind(target, &info, library, &runtime, runtime.preferred); }
            }
            free(target);
        }
        free(mutated);
    }
    free(image); free(library); free(file); free(dll);
}
int main(int argc, char **argv)
{
    assert(argc == 3); test_canvas(); test_framebuffer(); test_pe(argv[1], argv[2]);
    puts("PASS: clipped framebuffer rendering, RGB boot bounds, PE mapping/relocations/imports and 10000 malformed-image mutations");
    return 0;
}
