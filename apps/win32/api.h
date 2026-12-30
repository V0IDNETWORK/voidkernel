/** @file Windows x64 API declarations for locally compiled no-CRT samples. */
#ifndef VOID_SAMPLE_WINAPI_H
#define VOID_SAMPLE_WINAPI_H
typedef unsigned long DWORD;
typedef unsigned long long QWORD;
typedef void *HANDLE;
#define IMPORT __declspec(dllimport)
IMPORT HANDLE GetStdHandle(DWORD id);
IMPORT int WriteFile(HANDLE file, const void *data, DWORD size, DWORD *written, void *overlapped);
IMPORT __declspec(noreturn) void ExitProcess(DWORD code);
IMPORT QWORD GetTickCount64(void);
IMPORT void Sleep(DWORD milliseconds);
IMPORT DWORD GetCurrentProcessId(void);
IMPORT HANDLE CreateFileA(const char *name, DWORD access, DWORD share, void *security,
                          DWORD disposition, DWORD attributes, HANDLE template_file);
IMPORT int ReadFile(HANDLE file, void *data, DWORD size, DWORD *read, void *overlapped);
IMPORT int CloseHandle(HANDLE handle);
IMPORT DWORD GetLastError(void);
IMPORT HANDLE LoadLibraryA(const char *name);
IMPORT void *GetProcAddress(HANDLE module, const char *name);
IMPORT int FreeLibrary(HANDLE module);
#endif
