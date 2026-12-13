# Global assembly for tests/lang/assembly.nox (x86-64, gcc's AT&T syntax).
# No arguments, so it is the same in the System V and Windows conventions.
    .text
    .globl nox_test_answer
nox_test_answer:
    movl $42, %eax
    ret
