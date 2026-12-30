#include "api.h"
static const char path[] = "/home/from-exe.txt";
static const char value[] = "Written by Windows EXE through WriteFile.\n";
void mainCRTStartup(void)
{
    DWORD done = 0;
    HANDLE f = CreateFileA(path, 0x40000000UL, 0, 0, 2, 0x80, 0);
    if (f == (HANDLE)-1 || !WriteFile(f, value, sizeof(value) - 1, &done, 0) ||
        done != sizeof(value) - 1 || !CloseHandle(f)) { ExitProcess(2); }
    f = CreateFileA(path, 0x80000000UL, 0, 0, 3, 0x80, 0);
    char buffer[80];
    if (f == (HANDLE)-1 || !ReadFile(f, buffer, sizeof(buffer), &done, 0)) { ExitProcess(3); }
    if (done != sizeof(value) - 1) { ExitProcess(4); }
    for (DWORD n = 0; n < done; ++n) { if (buffer[n] != value[n]) { ExitProcess(5); } }
    (void)CloseHandle(f);
    if (!WriteFile(GetStdHandle((DWORD)-11), buffer, done, &done, 0)) { ExitProcess(6); }
    HANDLE module = LoadLibraryA("kernel32.dll");
    if (!module || !GetProcAddress(module, "WriteFile") || !FreeLibrary(module)) { ExitProcess(7); }
    QWORD before = GetTickCount64(); Sleep(30);
    ExitProcess(GetTickCount64() >= before + 20 && GetCurrentProcessId() != 0 ? 0 : 8);
}
