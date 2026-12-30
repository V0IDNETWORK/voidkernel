/* QEMU virt + OpenSBI: S-mode, a0=hart ID, a1=DTB. One hart only. */
.section .text.boot, "ax"
.global _start
.type _start, @function
_start:
    csrw sie, zero
    csrci sstatus, 2
    bnez a0, .Lpark
    .option push
    .option norelax
    la gp, __global_pointer$
    .option pop
    mv s0, a0
    mv s1, a1
    la t0, __bss_start
    la t1, __bss_end
.Lzero:
    bgeu t0, t1, .Lstack
    sd zero, 0(t0)
    addi t0, t0, 8
    j .Lzero
.Lstack:
    la sp, __stack_top
    andi sp, sp, -16
    mv a0, s0
    mv a1, s1
    call riscv64_main
.Lpark:
    wfi
    j .Lpark
.size _start, . - _start
