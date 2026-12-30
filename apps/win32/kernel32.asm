; Tiny original user-mode Windows ABI DLL. No third-party runtime code.
bits 64
section .text
%macro API 2
global %1
%1:
    mov eax, %2
    int 0x80
    ret
%endmacro
API GetStdHandle, 1
API WriteFile, 2
API ExitProcess, 3
API GetTickCount64, 4
API Sleep, 5
API GetCurrentProcessId, 6
API CreateFileA, 7
API ReadFile, 8
API CloseHandle, 9
API GetLastError, 10
API LoadLibraryA, 11
API GetProcAddress, 12
API FreeLibrary, 13
