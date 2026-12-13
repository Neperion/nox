# Linked from the command line by tests/lang/assembly_files.nox
# (x86-64, gcc's AT&T syntax). No arguments: the same in the System V and
# Windows conventions.
    .text
    .globl nox_test_seven
nox_test_seven:
    movl $7, %eax
    ret
