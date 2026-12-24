/* A program without an OS, where a kernel's script would put it: code
   first, what it writes last. */
ENTRY(start)

SECTIONS
{
    . = 0x400000;
    __load_start = .;
    .text : { KEEP(*(.start)) *(.text .text.*) }
    . = ALIGN(65536);
    .rodata : { *(.rodata .rodata.*) }
    . = ALIGN(65536);
    .data : {
        *(.data .data.*)
        . = ALIGN(8);
        __table_start = .;
        KEEP(*(.table))
        __table_end = .;
    }
    __load_end = .;
    .bss : ALIGN(16) { *(.bss .bss.*) *(COMMON) }
    __end = .;
    /DISCARD/ : { *(.eh_frame) *(.note .note.*) *(.comment) }
}
