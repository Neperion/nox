    subs r2, #4
    blo 2f
1:  ldr r3, [r0], #4
    ldr r12, [r1], #4
    cmp r3, r12
    bne 4f
    subs r2, #4
    bhs 1b
2:  adds r2, #4
    beq 5f
3:  ldrb r3, [r0], #1
    ldrb r12, [r1], #1
    cmp r3, r12
    bne 6f
    subs r2, #1
    bne 3b
5:  movs r0, #0
    b 7f
4:  rev r3, r3
    rev r12, r12
    cmp r3, r12
6:  ite lo
    movlo r0, #-1
    movhs r0, #1
7:
