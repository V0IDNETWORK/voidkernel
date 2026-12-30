/* OpenSBI owns the first 2 MiB of QEMU virt RAM. */
OUTPUT_ARCH(riscv)
ENTRY(_start)
PHDRS { text PT_LOAD FLAGS(5); data PT_LOAD FLAGS(6); }
SECTIONS {
    . = 0x80200000;
    __kernel_start = .;
    .text : ALIGN(4096) { KEEP(*(.text.boot)) *(.text .text.*) } :text
    .rodata : ALIGN(4096) { *(.rodata .rodata.*) *(.srodata .srodata.*) } :text
    .data : ALIGN(4096) {
        PROVIDE(__global_pointer$ = . + 0x800);
        *(.data .data.*) *(.sdata .sdata.*)
    } :data
    .bss (NOLOAD) : ALIGN(4096) {
        __bss_start = .; *(.bss .bss.*) *(.sbss .sbss.*) *(COMMON)
        . = ALIGN(16); . += 32768; __stack_top = .;
        __bss_end = .;
    } :data
    __kernel_end = .;
    /DISCARD/ : { *(.comment) *(.note*) *(.eh_frame*) }
    ASSERT(__kernel_end < 0x88000000, "kernel exceeds 128 MiB virt RAM")
}
