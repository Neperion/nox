// Where the loader enters: a stack of the program's own, then Nox.
        .section .start, "ax", @progbits
        .globl  start
start:
        mov     x29, #0
        adrp    x0, boot_stack_top
        add     sp, x0, :lo12:boot_stack_top
        bl      nox_start
        brk     #1

        .section .bss
        .balign 16
        .skip   65536
boot_stack_top:
