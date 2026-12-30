/* QEMU virt raw kernel contract: x0=DTB, MMU off. Boot CPU only. */
.section .text.boot, "ax"
.global _start
.type _start, %function
_start:
    b .Lentry
    nop
    .quad 0x80000
    .quad __image_size
    .quad 0
    .quad 0, 0, 0
    .long 0x644d5241
    .long 0
.Lentry:
    msr daifset, #0xf
    mov x20, x0
    adrp x1, __bss_start
    add x1, x1, :lo12:__bss_start
    adrp x2, __bss_end
    add x2, x2, :lo12:__bss_end
1:  cmp x1, x2
    b.hs 2f
    str xzr, [x1], #8
    b 1b
2:  adrp x1, __stack_top
    add x1, x1, :lo12:__stack_top
    mov sp, x1
    mov x0, x20
    bl arm64_main
3:  wfi
    b 3b
