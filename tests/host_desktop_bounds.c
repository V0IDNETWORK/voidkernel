/** @file Exercise the real desktop lookup without starting hardware drivers. */
#include <assert.h>
#include <stdio.h>
#include "../kernel/desktop.c"

int main(void)
{
    for (unsigned tool = 0; tool < ARRAY_SIZE(windows); ++tool) {
        assert(window_for_tool(tool) == &windows[tool]);
    }
    assert(window_for_tool(ARRAY_SIZE(windows)) == NULL);
    assert(window_for_tool(ARRAY_SIZE(windows) + 1) == NULL);
    assert(window_for_tool(UINT32_MAX) == NULL);
    puts("PASS: desktop tool lookup rejects out-of-range window indices");
    return 0;
}
