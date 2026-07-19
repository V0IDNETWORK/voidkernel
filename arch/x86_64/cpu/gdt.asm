; =============================================================================
; arch/x86_64/cpu/gdt.asm
;
; GDT flush helpers — reloads segment registers after LGDT
;
; After loading a new GDT, segment registers still hold stale values
; pointing into the old GDT. We must:
;   - Reload DS, ES, FS, GS, SS with the new data selector
;   - Reload CS with the new code selector
;
; CS cannot be set directly with MOV in x86 — it can only be updated via:
;   - Far JMP  (jmp selector:offset)
;   - Far CALL
;   - Far RET  (retfq — pop RIP and CS from stack)
;   - IRETQ    (pop RIP, CS, RFLAGS, RSP, SS from stack)
;
; We use the "far return" (RETFQ) trick: push the new CS and a target
; address onto the stack, then RETFQ to "return" to that address with
; CS updated.
;
; Author: V0IDNETWORK <ilianothingg@gmail.com>
; License: MIT
; =============================================================================

section .text
bits 64

; =============================================================================
; gdt_flush(code_selector: rdi, data_selector: rsi)
;
; System V AMD64 ABI:
;   RDI = code_selector (new CS value, e.g. 0x08)
;   RSI = data_selector (new DS/ES/SS value, e.g. 0x10)
;
; Steps:
;   1. Load GDTR (already set in gdtr variable by C code via LGDT)
;      Wait — we actually do LGDT from C using inline asm... let's do it here.
;   2. Push CS (code_selector) and a label onto the stack
;   3. RETFQ to reload CS
;   4. Reload all other segment registers
; =============================================================================
global gdt_flush
extern gdtr                             ; The gdtr variable from gdt.c

gdt_flush:
    ; Load the new GDT descriptor register
    lgdt [rel gdtr]                     ; Load GDTR (48-bit: limit + 64-bit base)

    ; Set up a far return to reload CS:
    ; Push the new code selector (CS) and the return address (.reload_cs label)
    ; Stack layout for RETFQ: [RSP+0]=RIP, [RSP+8]=CS
    lea  rax, [rel .reload_cs]          ; Target address after far return
    push rdi                            ; Push new CS (code_selector)
    push rax                            ; Push return address
    retfq                               ; Far return: pops RIP and CS

.reload_cs:
    ; Now CS holds the new code selector.
    ; Reload all data segment registers with the data selector (RSI).
    mov ax, si                          ; AX = data_selector
    mov ds, ax
    mov es, ax
    mov fs, ax
    mov gs, ax
    mov ss, ax

    ret

; =============================================================================
; tss_flush(tss_selector: di)
;
; Load the TSS descriptor selector into the Task Register (TR).
; The LTR instruction loads TR from a GDT selector.
; This can only be done from ring 0 (kernel mode).
;
; RDI = tss_selector (e.g. 0x28 for GDT index 5)
; =============================================================================
global tss_flush

tss_flush:
    ltr di                              ; Load Task Register with TSS selector
    ret
