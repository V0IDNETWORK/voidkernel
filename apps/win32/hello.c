#include "api.h"
static const char message[] = "Hello from a real Windows x64 PE executable!\n";
static const char *volatile relocated = message;
void mainCRTStartup(void)
{
    DWORD written = 0;
    HANDLE out = GetStdHandle((DWORD)-11);
    int ok = WriteFile(out, (const char *)relocated, sizeof(message) - 1, &written, 0);
    ExitProcess(ok && written == sizeof(message) - 1 ? 0 : 1);
}
