; =============================================================================
; arch/x86_64/boot/boot.asm
;
; VoidKernel x86_64 Boot Entry Point
;
; This file is the first code that executes after GRUB2 loads our kernel.
; GRUB boots us in 32-bit protected mode (as required by Multiboot2).
; Our job here is to:
;
;   1. Validate the Multiboot2 magic number
;   2. Save the Multiboot2 info pointer (for later use)
;   3. Set up initial 32-bit GDT
;   4. Enable PAE (Physical Address Extension) — required for long mode
;   5. Set up minimal identity-mapped page tables (PML4 → PDPT → PD → PT)
;   6. Enable long mode (IA-32e mode) via EFER MSR
;   7. Enable paging (which activates long mode)
;   8. Far-jump to 64-bit code segment
;   9. Call kernel_main()
;
; Author: V0IDNETWORK <ilianothingg@gmail.com>
; License: MIT
; =============================================================================

; -----------------------------------------------------------------------------
; Multiboot2 Header Constants
; -----------------------------------------------------------------------------
MULTIBOOT2_MAGIC        equ 0xE85250D6   ; Magic number written in header
MULTIBOOT2_ARCH_I386    equ 0            ; 32-bit protected mode
MULTIBOOT2_HEADER_LEN   equ (mb2_header_end - mb2_header_start)
MULTIBOOT2_CHECKSUM     equ -(MULTIBOOT2_MAGIC + MULTIBOOT2_ARCH_I386 + MULTIBOOT2_HEADER_LEN)

; Multiboot2 boot magic — what GRUB puts in EAX when it loads us
MULTIBOOT2_BOOTLOADER_MAGIC equ 0x36D76289

; -----------------------------------------------------------------------------
; CPU Control Register Bits
; -----------------------------------------------------------------------------
CR0_PROTECTED_MODE      equ (1 << 0)    ; CR0.PE  - Protected mode enable
CR0_PAGING              equ (1 << 31)   ; CR0.PG  - Paging enable

CR4_PAE                 equ (1 << 5)    ; CR4.PAE - Physical Address Extension

; Extended Feature Enable Register (MSR 0xC0000080)
EFER_MSR                equ 0xC0000080
EFER_LONG_MODE_ENABLE   equ (1 << 8)    ; EFER.LME - Long mode enable

; -----------------------------------------------------------------------------
; Page Table Entry Flags
; -----------------------------------------------------------------------------
PAGE_PRESENT            equ (1 << 0)    ; Page is present
PAGE_WRITABLE           equ (1 << 1)    ; Page is writable
PAGE_USER               equ (1 << 2)    ; User-accessible (ring 3)
PAGE_HUGE               equ (1 << 7)    ; 2MB huge page (in PD level)

; -----------------------------------------------------------------------------
; Kernel Stack Size
; -----------------------------------------------------------------------------
KERNEL_STACK_SIZE       equ 0x10000     ; 64 KiB stack

; =============================================================================
; Multiboot2 Header Section
; MUST be within the first 32768 bytes of the kernel ELF
; =============================================================================
section .multiboot2
align 8
mb2_header_start:
    dd MULTIBOOT2_MAGIC                 ; Magic number
    dd MULTIBOOT2_ARCH_I386             ; Architecture (32-bit)
    dd MULTIBOOT2_HEADER_LEN            ; Header length
    dd MULTIBOOT2_CHECKSUM              ; Checksum

    ; --- Console flags: supports EGA text; serial-only firmware is allowed ---
    align 8
    dw 4                                ; Tag type: console flags
    dw 1                                ; Optional: UEFI may have no EGA console
    dd 12                               ; Size of this tag
    dd 2                                ; EGA text supported; console not required

    ; --- Optional RGB framebuffer request; serial fallback remains usable ---
    align 8
    dw 5
    dw 1
    dd 20
    dd 1024
    dd 768
    dd 32

    ; --- End tag (required) ---
    align 8
    dw 0                                ; Tag type: end
    dw 0                                ; Flags
    dd 8                                ; Size
mb2_header_end:

; =============================================================================
; BSS Section — Uninitialized data (zeroed by loader)
; =============================================================================
section .bss
align 4096

; Initial page tables (one PML4, one PDPT, one PD — 2MB pages for first 1GB)
pml4_table:     resb 4096              ; Page Map Level 4
pdpt_table:     resb 4096              ; Page Directory Pointer Table
pd_table:       resb 4096              ; Page Directory (2MB huge pages)

; Kernel stack
kernel_stack_bottom:
    resb KERNEL_STACK_SIZE
kernel_stack_top:
global kernel_stack_top

; =============================================================================
; Read-Only Data Section
; =============================================================================
section .rodata

; 32-bit GDT — needed briefly before we switch to 64-bit GDT in kernel
gdt32:
    ; Null descriptor
    dq 0
    ; Code segment: base=0, limit=0xFFFFF, G=1, D/B=1, P=1, DPL=0, type=code
    dq 0x00CF9A000000FFFF
    ; Data segment: base=0, limit=0xFFFFF, G=1, D/B=1, P=1, DPL=0, type=data
    dq 0x00CF92000000FFFF
gdt32_end:

gdt32_descriptor:
    dw (gdt32_end - gdt32 - 1)         ; Limit
    dd gdt32                            ; Base (32-bit address)

; 64-bit GDT — loaded after entering long mode
gdt64:
    dq 0                                ; Null descriptor (required)
    ; Code segment: L=1 (64-bit), P=1, DPL=0, type=code execute/read
    dq 0x00AF9A000000FFFF
    ; Data segment: P=1, DPL=0, type=data read/write
    dq 0x00AF92000000FFFF
gdt64_end:

gdt64_descriptor:
    dw (gdt64_end - gdt64 - 1)         ; Limit
    dq gdt64                            ; Base (64-bit address)

; GDT selector offsets
GDT32_CODE_SEL  equ 0x08
GDT32_DATA_SEL  equ 0x10
GDT64_CODE_SEL  equ 0x08
GDT64_DATA_SEL  equ 0x10

; =============================================================================
; 32-bit Boot Text Section
; GRUB lands us here — this is 32-bit protected mode code
; =============================================================================
section .boot
bits 32
global _start

_start:
    ; -------------------------------------------------------------------------
    ; Step 0: Disable interrupts immediately
    ; We will re-enable them after full kernel initialization
    ; -------------------------------------------------------------------------
    cli
    cld                                 ; C/string ABI requires DF clear

    ; -------------------------------------------------------------------------
    ; Step 1: Validate Multiboot2 magic
    ; EAX = magic number from bootloader
    ; EBX = physical address of Multiboot2 info structure
    ; -------------------------------------------------------------------------
    cmp eax, MULTIBOOT2_BOOTLOADER_MAGIC
    jne .boot_error_no_multiboot

    ; Save Multiboot2 info pointer (EBX) — we'll pass it to kernel_main later
    ; We save it to a known memory location since we'll change stack soon
    mov [multiboot2_info_ptr], ebx

    ; -------------------------------------------------------------------------
    ; Step 2: Set up the 32-bit GDT (flat memory model)
    ; -------------------------------------------------------------------------
    lgdt [gdt32_descriptor]
    mov ax, GDT32_DATA_SEL
    mov ds, ax
    mov es, ax
    mov fs, ax
    mov gs, ax
    mov ss, ax

    ; -------------------------------------------------------------------------
    ; Step 3: Set up temporary stack
    ; -------------------------------------------------------------------------
    mov esp, kernel_stack_top

    ; Validate required CPU facilities before touching long-mode MSRs.
    pushfd
    pop eax
    mov ecx, eax
    xor eax, (1 << 21)
    push eax
    popfd
    pushfd
    pop eax
    push ecx
    popfd
    xor eax, ecx
    test eax, (1 << 21)
    jz .boot_error_no_multiboot
    mov eax, 1
    cpuid
    test edx, (1 << 6)                  ; PAE
    jz .boot_error_no_multiboot
    mov eax, 0x80000000
    cpuid
    cmp eax, 0x80000001
    jb .boot_error_no_multiboot
    mov eax, 0x80000001
    cpuid
    and edx, (1 << 29) | (1 << 20)       ; Long mode and NX required
    cmp edx, (1 << 29) | (1 << 20)
    jne .boot_error_no_multiboot

    ; -------------------------------------------------------------------------
    ; Step 4: Build initial page tables
    ;
    ; We identity-map the first 1 GiB of physical memory using 2MB huge pages:
    ;   Virtual 0x0000_0000 → Physical 0x0000_0000 (first 1 GiB)
    ;
    ; Table hierarchy: PML4[0] → PDPT[0] → PD[0..511]
    ;
    ; Each PD entry maps a 2MB region.
    ; -------------------------------------------------------------------------

    ; Clear all three tables to zero first
    mov edi, pml4_table
    mov ecx, (3 * 4096) / 4            ; 3 pages / 4 bytes per dword
    xor eax, eax
    rep stosd

    ; PML4[0] → PDPT (physical address of pdpt_table)
    mov eax, pdpt_table
    or  eax, (PAGE_PRESENT | PAGE_WRITABLE)
    mov [pml4_table], eax

    ; PDPT[0] → PD (physical address of pd_table)
    mov eax, pd_table
    or  eax, (PAGE_PRESENT | PAGE_WRITABLE)
    mov [pdpt_table], eax

    ; Fill PD with 512 entries, each covering 2MB (huge pages)
    ; Entry N covers physical range [N * 2MB, (N+1) * 2MB)
    mov edi, pd_table
    mov eax, (PAGE_PRESENT | PAGE_WRITABLE | PAGE_HUGE)
    mov ecx, 512                        ; 512 entries × 2MB = 1 GiB
.fill_pd:
    mov [edi], eax
    add eax, 0x200000                   ; Next 2MB boundary
    add edi, 8                          ; Move to next 8-byte PD entry
    loop .fill_pd

    ; -------------------------------------------------------------------------
    ; Step 5: Load PML4 into CR3
    ; -------------------------------------------------------------------------
    mov eax, pml4_table
    mov cr3, eax

    ; -------------------------------------------------------------------------
    ; Step 6: Enable PAE (Physical Address Extension)
    ; PAE is required before enabling long mode
    ; -------------------------------------------------------------------------
    mov eax, cr4
    or  eax, CR4_PAE
    mov cr4, eax

    ; -------------------------------------------------------------------------
    ; Step 7: Enable Long Mode via EFER MSR
    ; EFER.LME (bit 8) enables long mode (takes effect when paging enabled)
    ; -------------------------------------------------------------------------
    mov ecx, EFER_MSR
    rdmsr                               ; Read EFER into EDX:EAX
    or  eax, EFER_LONG_MODE_ENABLE
    wrmsr                               ; Write back

    ; -------------------------------------------------------------------------
    ; Step 8: Enable paging — this activates long mode
    ; After this instruction, we are in 64-bit "compatibility mode" until
    ; we perform a far jump to a 64-bit code segment
    ; -------------------------------------------------------------------------
    mov eax, cr0
    or  eax, (CR0_PROTECTED_MODE | CR0_PAGING)
    mov cr0, eax

    ; -------------------------------------------------------------------------
    ; Step 9: Load the 64-bit GDT and far-jump to 64-bit code
    ; The far jump flushes the instruction pipeline and switches the CPU
    ; into full 64-bit mode
    ; -------------------------------------------------------------------------
    lgdt [gdt64_descriptor]
    jmp GDT64_CODE_SEL:.long_mode_entry ; Far jump: selector:offset

.boot_error_no_multiboot:
    mov word [0xB8000], 0x4F45           ; Early fatal marker E
    ; Multiboot2 magic check failed — hang forever
    ; (No VGA driver yet, so we can't print an error)
    hlt
    jmp .boot_error_no_multiboot

; =============================================================================
; 64-bit Long Mode Entry
; We are now in full 64-bit mode
; =============================================================================
bits 64
default abs
section .text

.long_mode_entry:
    ; -------------------------------------------------------------------------
    ; Set up 64-bit segment registers
    ; In 64-bit mode, CS is automatically set by the far jump
    ; DS, ES, FS, GS, SS should be set to the data selector
    ; -------------------------------------------------------------------------
    mov ax, GDT64_DATA_SEL
    mov ds, ax
    mov es, ax
    mov fs, ax
    mov gs, ax
    mov ss, ax

    ; -------------------------------------------------------------------------
    ; Set up 64-bit stack
    ; RSP must be 16-byte aligned before calling C functions (ABI requirement)
    ; -------------------------------------------------------------------------
    mov rsp, kernel_stack_top
    and rsp, ~0xF                       ; Ensure 16-byte alignment

    ; -------------------------------------------------------------------------
    ; Pass Multiboot2 info pointer to kernel_main
    ; System V AMD64 ABI: first argument in RDI
    ; -------------------------------------------------------------------------
    xor rdi, rdi
    mov edi, [multiboot2_info_ptr]      ; Load saved MB2 pointer (32-bit physical)

    ; -------------------------------------------------------------------------
    ; Call the C kernel entry point
    ; This should never return. If it does, we halt.
    ; -------------------------------------------------------------------------
    extern kernel_main
    call kernel_main

    ; -------------------------------------------------------------------------
    ; Unreachable: kernel_main returned unexpectedly — halt the CPU
    ; -------------------------------------------------------------------------
.hang:
    cli
    hlt
    jmp .hang

; =============================================================================
; Data Section — Storage for Multiboot2 info pointer
; =============================================================================
section .data

global multiboot2_info_ptr
multiboot2_info_ptr:
    dd 0                                ; 32-bit physical address of MB2 struct
