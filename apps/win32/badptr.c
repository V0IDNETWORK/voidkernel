#include "api.h"
void mainCRTStartup(void)
{
    DWORD written;
    int result = WriteFile(GetStdHandle((DWORD)-11), (void *)0x100000, 4, &written, 0);
    ExitProcess(!result && GetLastError() == 998 ? 0 : 1);
}
