/** @file In-memory boot-data parser fuzz target. No privileged execution. */
#include <boot/info.h>
int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size);
int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size)
{
    boot_info_t info;
    (void)boot_parse_multiboot2(data, size, &info);
    return 0;
}
