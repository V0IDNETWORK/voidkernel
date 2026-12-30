/* x86_64 physical bootstrap image; virtual and physical addresses are equal. */
OUTPUT_FORMAT(elf64-x86-64)
ENTRY(_start)
PHDRS {
    text PT_LOAD FLAGS(5);
    rodata PT_LOAD FLAGS(4);
    data PT_LOAD FLAGS(6);
    stack PT_GNU_STACK FLAGS(6);
}
SECTIONS {
    . = 0x100000;
    __kernel_start = .;
    .multiboot2 : ALIGN(8) { KEEP(*(.multiboot2)) } :text
    .boot : ALIGN(4096) { *(.boot) } :text
    .text : ALIGN(4096) { *(.text .text.*) } :text
    .rodata : ALIGN(4096) { *(.rodata .rodata.*) } :rodata
    .data : ALIGN(4096) { *(.data .data.*) } :data
    .bss (NOLOAD) : ALIGN(4096) {
        __bss_start = .; *(COMMON) *(.bss .bss.*) __bss_end = .;
    } :data
    __kernel_end = ALIGN(4096);
    __kernel_size = __kernel_end - __kernel_start;
    /DISCARD/ : { *(.comment) *(.note*) *(.eh_frame*) *(.gcc_except_table*) }
    ASSERT(__kernel_end < 0x40000000, "kernel exceeds bootstrap mapping")
}
