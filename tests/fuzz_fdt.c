#include <boot/fdt.h>
int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size);
int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size)
{ fdt_layout_t info; (void)fdt_layout(data, size, &info); return 0; }
