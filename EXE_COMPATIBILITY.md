# Windows executable compatibility

## Implemented native x86_64 subset

VOIDKERNEL executes a deliberately small PE32+ AMD64 subset in Ring 3. These are
real locally compiled Windows-format binaries, not an ELF rename or kernel-mode
function call. Original API stubs and samples are in apps/win32; build them with
tools/build_winapps.py using Clang, LLD and NASM. No Windows binaries, Wine or
ReactOS code are copied into this runtime.

The bounded loader checks headers/sections/directories, materializes images,
applies DIR64 relocations and resolves named or ordinal imports against the
provided KERNEL32.dll. It validates user image permissions and a guarded NX stack.
Unsupported TLS callbacks, .NET, delay imports, forwarded exports, x86 PE32 and
other machine types are rejected. Limits include 1 MiB mapped image, 32 sections,
64 KiB source file, 16 handles and 4 KiB per file/console call.

| API | Implemented scope |
|---|---|
| GetStdHandle | Standard output/error handles |
| WriteFile, ReadFile | Bounded console output and RAMFS file I/O |
| CreateFileA | Absolute RAMFS paths; restricted open/create flags |
| CloseHandle, GetLastError | Process-local handles and errors |
| ExitProcess, GetCurrentProcessId | Synchronous process lifecycle |
| GetTickCount64, Sleep | PIT time; Sleep capped at 500 ms |
| LoadLibraryA, GetProcAddress, FreeLibrary | Provided KERNEL32 module only |

Dynamic loading does not load arbitrary third-party DLLs. The process deadline is
two seconds; no CRT, Windows GUI, registry, COM, sockets or full Win32 environment
is provided. ANSI paths are a limited subset, not full Windows path semantics.

## Actual sample acceptance

| Locally built sample | Expected result |
|---|---|
| hello.exe | Console output, relocated absolute pointer, exit 0 |
| files.exe | RAMFS create/write/read; module/export APIs; exit 0 |
| badptr.exe | Reject kernel-address pointer; exit 0 when rejection succeeds |
| fault.exe | User page fault contained; exit 142 |
| hang.exe | Timer deadline terminates process; exit 124 |

Boot checks require all five outcomes and unchanged physical-frame availability.
GUI tests launch samples through the real terminal and read their files back.
ARM64 and RISC-V ports do not execute PE applications. A Linux desktop Wine option
would be a separate package/runtime track; it is not implied by this native subset.

A parser inspection result alone never means a Windows application can run.
