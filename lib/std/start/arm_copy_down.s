    add r1, r2
    add r12, r0, r2
    subs r2, #4
    blo 2f
1:  ldr r3, [r1, #-4]!
    str r3, [r12, #-4]!
    subs r2, #4
    bhs 1b
2:  adds r2, #4
    beq 4f
3:  ldrb r3, [r1, #-1]!
    strb r3, [r12, #-1]!
    subs r2, #1
    bne 3b
4:
