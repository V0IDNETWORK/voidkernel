ENTRY(_start)
PHDRS { text PT_LOAD FLAGS(5); data PT_LOAD FLAGS(6); }
SECTIONS {
    . = 0x40080000;
    __kernel_start = .;
    .text : ALIGN(4096) { KEEP(*(.text.boot)) *(.text .text.*) } :text
    .rodata : ALIGN(4096) { *(.rodata .rodata.*) } :text
    .data : ALIGN(4096) { *(.data .data.*) } :data
    .bss (NOLOAD) : ALIGN(4096) {
        __bss_start = .; *(.bss .bss.*) *(COMMON)
        . = ALIGN(16); . += 32768; __stack_top = .;
        __bss_end = .;
    } :data
    __kernel_end = .;
    __image_size = __kernel_end - __kernel_start;
    /DISCARD/ : { *(.comment) *(.note*) *(.eh_frame*) }
}
