/* The sections of a Cortex-M program, after the MEMORY that
   lib/std/start/cortex_m.nox writes from the chip's memory. In flash: the
   vector table first, then code and constants. In RAM, at its top: `.data`
   (and `.ramfunc` code), copied from flash by the prelude's Reset_Handler
   between `_sdata` and `_edata`; `.bss`, zeroed between `_sbss` and
   `_ebss`; `.noinit`, left as it is (RAM that keeps its value across a
   reset). The stack starts right below them (`_estack`) and grows down,
   toward the start of RAM (flip-link's layout): a stack that runs out goes
   past the start of RAM, a fault on most chips, instead of writing over
   the statics (docs/reference/safety.md, U9). Other sections in RAM need
   a linker script of the program's own (`-T`). */
ENTRY(Reset_Handler)
SECTIONS {
    .text : {
        KEEP(*(.vector_table))
        *(.text*)
        *(.rodata*)
        . = ALIGN(4);
    } > FLASH
    .ARM.exidx : { *(.ARM.exidx*) } > FLASH
    /* where the statics start: as high as they fit, 8-byte aligned (the
       stack's alignment) or more if a static needs it */
    _statics_align = MAX(MAX(MAX(ALIGNOF(.data), ALIGNOF(.bss)), ALIGNOF(.noinit)), 8);
    .data ((ORIGIN(RAM) + LENGTH(RAM) - SIZEOF(.data) - SIZEOF(.bss) - SIZEOF(.noinit)) & ~(_statics_align - 1)) : {
        _sdata = .;
        *(.ramfunc*)
        *(.data*)
        . = ALIGN(MAX(ALIGNOF(.bss), 8));
        _edata = .;
    } > RAM AT > FLASH
    _sidata = LOADADDR(.data);
    .bss (NOLOAD) : {
        _sbss = .;
        *(.bss*)
        *(COMMON)
        . = ALIGN(MAX(ALIGNOF(.noinit), 8));
        _ebss = .;
    } > RAM
    .noinit (NOLOAD) : {
        *(.noinit*)
        . = ALIGN(8);
    } > RAM
    _estack = ADDR(.data);
}
