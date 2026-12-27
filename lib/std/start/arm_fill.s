    mov r12, r0
    uxtb r1, r1
    orr r1, r1, r1, lsl #8
    orr r1, r1, r1, lsl #16
    subs r2, #16
    blo 2f
1:  str r1, [r12], #4
    str r1, [r12], #4
    str r1, [r12], #4
    str r1, [r12], #4
    subs r2, #16
    bhs 1b
2:  adds r2, #12
    bmi 4f
3:  str r1, [r12], #4
    subs r2, #4
    bpl 3b
4:  adds r2, #4
    beq 6f
5:  strb r1, [r12], #1
    subs r2, #1
    bne 5b
6:
