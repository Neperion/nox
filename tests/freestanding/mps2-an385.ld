/* The memory of QEMU's mps2-an385 board (a Cortex-M3), where the tests of
   tests/freestanding/ run: 4 MB of code memory at 0, 4 MB of RAM at
   0x20000000. The start-up code of compiler/prelude.c wants the names
   below (`_estack`, `_sidata`, `_sdata`, `_edata`, `_sbss`, `_ebss`) and
   `.vector_table` first; it copies and clears whole words, which a
   Cortex-M0 only does where they start. */
MEMORY {
    FLASH (rx)  : ORIGIN = 0x00000000, LENGTH = 4M
    RAM   (rwx) : ORIGIN = 0x20000000, LENGTH = 4M
}
ENTRY(Reset_Handler)
SECTIONS {
    .text : {
        KEEP(*(.vector_table))
        *(.text*)
        *(.rodata*)
    } > FLASH
    .ARM.exidx : { *(.ARM.exidx*) } > FLASH
    _sidata = LOADADDR(.data);
    .data : { _sdata = .; *(.data*) . = ALIGN(4); _edata = .; } > RAM AT > FLASH
    .bss (NOLOAD) : { _sbss = .; *(.bss*) *(COMMON) . = ALIGN(4); _ebss = .; } > RAM
    _estack = ORIGIN(RAM) + LENGTH(RAM);
}
