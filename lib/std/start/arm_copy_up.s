    mov r12, r0
    subs r2, #16
    blo 2f
1:  ldr r3, [r1], #4
    str r3, [r12], #4
    ldr r3, [r1], #4
    str r3, [r12], #4
    ldr r3, [r1], #4
    str r3, [r12], #4
    ldr r3, [r1], #4
    str r3, [r12], #4
    subs r2, #16
    bhs 1b
2:  adds r2, #12
    bmi 4f
3:  ldr r3, [r1], #4
    str r3, [r12], #4
    subs r2, #4
    bpl 3b
4:  adds r2, #4
    beq 6f
5:  ldrb r3, [r1], #1
    strb r3, [r12], #1
    subs r2, #1
    bne 5b
6:
