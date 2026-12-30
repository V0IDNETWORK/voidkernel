; One synchronous ring-3 process. IRQs use a separate TSS kernel stack.
bits 64
section .bss
align 8
saved_rsp: resq 1
saved_cr3: resq 1
section .text
global user_enter
global user_leave
; SysV: RIP=rdi, user RSP=rsi, CR3=rdx. Returns exit code to suspended caller.
user_enter:
    push rbp
    push rbx
    push r12
    push r13
    push r14
    push r15
    mov [rel saved_rsp], rsp
    mov rax, cr3
    mov [rel saved_cr3], rax
    mov cr3, rdx
    mov ax, 0x23
    mov ds, ax
    mov es, ax
    push qword 0x23
    push rsi
    push qword 0x202
    push qword 0x1b
    push rdi
    xor eax, eax
    xor ebx, ebx
    xor ecx, ecx
    xor edx, edx
    xor edi, edi
    xor esi, esi
    xor ebp, ebp
    xor r8d, r8d
    xor r9d, r9d
    xor r10d, r10d
    xor r11d, r11d
    xor r12d, r12d
    xor r13d, r13d
    xor r14d, r14d
    xor r15d, r15d
    iretq
; Abandons the interrupt stack and restores only the trusted suspended caller.
user_leave:
    cli
    mov rax, [rel saved_cr3]
    mov cr3, rax
    mov ax, 0x10
    mov ds, ax
    mov es, ax
    mov ss, ax
    mov rsp, [rel saved_rsp]
    mov rax, rdi
    pop r15
    pop r14
    pop r13
    pop r12
    pop rbx
    pop rbp
    sti
    ret
section .note.GNU-stack noalloc noexec nowrite progbits
