# Where the loader enters: a stack of the program's own, then Nox.
        .section .start, "ax", @progbits
        .globl  start
start:
        xorl    %ebp, %ebp
        leaq    boot_stack_top(%rip), %rsp
        call    nox_start
        ud2

        .section .bss
        .balign 16
        .skip   65536
boot_stack_top:
