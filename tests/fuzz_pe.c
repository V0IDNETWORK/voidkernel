#include <kernel/pe.h>
#include <stdlib.h>
int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size);
int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size)
{
    pe_info_t info;
    if (pe_parse(data, size, &info) == STATUS_OK) {
        uint8_t *image = malloc(info.image_size);
        if (image) {
            if (pe_materialize(data, size, &info, image, info.image_size) == STATUS_OK) {
                (void)pe_relocate(image, &info, 0x150000000ULL);
                (void)pe_export(image, &info, 0x150000000ULL, "WriteFile", 0);
                (void)pe_bind(image, &info, image, &info, 0x150000000ULL);
            }
            free(image);
        }
    }
    return 0;
}
