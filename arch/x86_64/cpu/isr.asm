; =============================================================================
; arch/x86_64/cpu/isr.asm
;
; Interrupt Service Routine stubs for all 256 IDT vectors
;
; Each stub must:
;   1. Push a dummy error code (0) for exceptions that don't push one
;   2. Push the vector number
;   3. Save all general-purpose registers (GPRs)
;   4. Call interrupt_dispatch(interrupt_frame_t *frame)
;   5. Restore all GPRs
;   6. Clean up stack (vector + error code)
;   7. Return from interrupt (IRETQ)
;
; Stack layout when interrupt_dispatch is called (matches interrupt_frame_t):
;
;   [pushed by CPU on interrupt]
;   +0   SS          (only on ring change)
;   +8   RSP         (only on ring change)
;   +16  RFLAGS
;   +24  CS
;   +32  RIP
;   [pushed by our stub]
;   +40  error_code  (real or dummy 0)
;   +48  vector
;   [pushed by our macro]
;   +56  RAX
;   +64  RBX
;   +72  RCX
;   +80  RDX
;   +88  RBP
;   +96  RDI
;   +104 RSI
;   +112 R8
;   +120 R9
;   +128 R10
;   +136 R11
;   +144 R12
;   +152 R13
;   +160 R14
;   +168 R15
;
; Author: V0IDNETWORK <ilianothingg@gmail.com>
; License: MIT
; =============================================================================

bits 64
section .text

extern interrupt_dispatch

; Save the exact frame pointer in a callee-saved register, align the call
; stack independently, and restore it before popping the original registers.
%macro CALL_DISPATCH 0
    mov rbx, rsp
    mov rdi, rbx
    and rsp, -16
    cld
    call interrupt_dispatch
    mov rsp, rbx
%endmacro

; =============================================================================
; Macro: SAVE_REGS
; Push all general-purpose registers in the order matching interrupt_frame_t
; =============================================================================
%macro SAVE_REGS 0
    push rax
    push rbx
    push rcx
    push rdx
    push rbp
    push rdi
    push rsi
    push r8
    push r9
    push r10
    push r11
    push r12
    push r13
    push r14
    push r15
%endmacro

; =============================================================================
; Macro: RESTORE_REGS
; Pop all general-purpose registers in reverse order
; =============================================================================
%macro RESTORE_REGS 0
    pop r15
    pop r14
    pop r13
    pop r12
    pop r11
    pop r10
    pop r9
    pop r8
    pop rsi
    pop rdi
    pop rbp
    pop rdx
    pop rcx
    pop rbx
    pop rax
%endmacro

; =============================================================================
; Macro: ISR_NOERR vec
; For exceptions that do NOT push an error code automatically.
; We push a dummy error code of 0 first, then the vector number.
; =============================================================================
%macro ISR_NOERR 1
global isr%1
isr%1:
    push qword 0        ; Dummy error code
    push qword %1       ; Vector number
    SAVE_REGS
    CALL_DISPATCH
    RESTORE_REGS
    add rsp, 16         ; Pop vector + error code
    iretq
%endmacro

; =============================================================================
; Macro: ISR_ERR vec
; For exceptions that DO push an error code automatically.
; The CPU has already pushed: RIP, CS, RFLAGS, [RSP, SS], then error code.
; We only push the vector number.
; =============================================================================
%macro ISR_ERR 1
global isr%1
isr%1:
    push qword %1       ; Vector number (error code already on stack from CPU)
    SAVE_REGS
    CALL_DISPATCH
    RESTORE_REGS
    add rsp, 16         ; Pop vector + error code
    iretq
%endmacro

; =============================================================================
; Macro: IRQ_STUB irq, vec
; Hardware IRQ stubs — identical structure to ISR_NOERR
; The stub sends EOI in interrupt_dispatch (idt.c)
; =============================================================================
%macro IRQ_STUB 2
global irq%1
irq%1:
    push qword 0        ; Dummy error code
    push qword %2       ; Vector number (IRQ_BASE + irq)
    SAVE_REGS
    CALL_DISPATCH
    RESTORE_REGS
    add rsp, 16
    iretq
%endmacro

; =============================================================================
; CPU Exception Stubs (Vectors 0-31)
;
; The following exceptions push an error code (CPU does it automatically):
;   8  (DF), 10 (TS), 11 (NP), 12 (SS), 13 (GP), 14 (PF), 17 (AC), 21 (CP)
;
; All others do NOT push an error code, so we push dummy 0.
; =============================================================================

ISR_NOERR  0    ; #DE  Divide Error
ISR_NOERR  1    ; #DB  Debug
ISR_NOERR  2    ;      NMI
ISR_NOERR  3    ; #BP  Breakpoint
ISR_NOERR  4    ; #OF  Overflow
ISR_NOERR  5    ; #BR  Bound Range Exceeded
ISR_NOERR  6    ; #UD  Invalid Opcode
ISR_NOERR  7    ; #NM  Device Not Available
ISR_ERR    8    ; #DF  Double Fault         (error code = 0, always)
ISR_NOERR  9    ;      Coprocessor Segment Overrun (legacy)
ISR_ERR   10    ; #TS  Invalid TSS
ISR_ERR   11    ; #NP  Segment Not Present
ISR_ERR   12    ; #SS  Stack Segment Fault
ISR_ERR   13    ; #GP  General Protection Fault
ISR_ERR   14    ; #PF  Page Fault
ISR_NOERR 15    ;      Reserved
ISR_NOERR 16    ; #MF  x87 FPU Exception
ISR_ERR   17    ; #AC  Alignment Check
ISR_NOERR 18    ; #MC  Machine Check
ISR_NOERR 19    ; #XM  SIMD Floating Point
ISR_NOERR 20    ; #VE  Virtualization
ISR_ERR   21    ; #CP  Control Protection
ISR_NOERR 22
ISR_NOERR 23
ISR_NOERR 24
ISR_NOERR 25
ISR_NOERR 26
ISR_NOERR 27
ISR_NOERR 28
ISR_ERR   29    ; #VC
ISR_ERR   30    ; #SX
ISR_NOERR 31

; =============================================================================
; Hardware IRQ Stubs (Vectors 32-47)
; IRQ0-15 remapped to INT 32-47 by pic_remap()
; =============================================================================

IRQ_STUB  0, 32   ; IRQ0  → INT 32  (PIT Timer)
IRQ_STUB  1, 33   ; IRQ1  → INT 33  (PS/2 Keyboard)
IRQ_STUB  2, 34   ; IRQ2  → INT 34  (PIC Cascade)
IRQ_STUB  3, 35   ; IRQ3  → INT 35  (COM2)
IRQ_STUB  4, 36   ; IRQ4  → INT 36  (COM1)
IRQ_STUB  5, 37   ; IRQ5  → INT 37  (LPT2)
IRQ_STUB  6, 38   ; IRQ6  → INT 38  (Floppy)
IRQ_STUB  7, 39   ; IRQ7  → INT 39  (LPT1 / Spurious Master)
IRQ_STUB  8, 40   ; IRQ8  → INT 40  (RTC)
IRQ_STUB  9, 41   ; IRQ9  → INT 41
IRQ_STUB 10, 42   ; IRQ10 → INT 42
IRQ_STUB 11, 43   ; IRQ11 → INT 43
IRQ_STUB 12, 44   ; IRQ12 → INT 44  (PS/2 Mouse)
IRQ_STUB 13, 45   ; IRQ13 → INT 45  (FPU)
IRQ_STUB 14, 46   ; IRQ14 → INT 46  (ATA Primary)
IRQ_STUB 15, 47   ; IRQ15 → INT 47  (ATA Secondary / Spurious Slave)

; =============================================================================
; Syscall Gate (INT 0x80 = vector 128)
; =============================================================================
global isr128
isr128:
    push qword 0
    push qword 128
    SAVE_REGS
    CALL_DISPATCH
    RESTORE_REGS
    add rsp, 16
    iretq

; =============================================================================
; Spurious Interrupt (vector 255)
; Just IRET — no EOI needed for a spurious interrupt
; =============================================================================
global isr255
isr255:
    push qword 0
    push qword 255
    SAVE_REGS
    CALL_DISPATCH
    RESTORE_REGS
    add rsp, 16
    iretq
