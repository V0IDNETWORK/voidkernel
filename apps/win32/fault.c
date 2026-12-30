#include "api.h"
void mainCRTStartup(void)
{
    *(volatile unsigned long long *)0x100000 = 0;
    ExitProcess(99);
}
