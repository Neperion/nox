    movs r3, r0
    eors r3, r1
    lsls r3, r3, #30
    bne 5f
1:  adds r3, r0, r2
    lsls r3, r3, #30
    beq 2f
    subs r2, #1
    blo 7f
    ldrb r3, [r1, r2]
    strb r3, [r0, r2]
    b 1b
2:  subs r2, #4
    blo 4f
3:  ldr r3, [r1, r2]
    str r3, [r0, r2]
    subs r2, #4
    bhs 3b
4:  adds r2, #4
5:  subs r2, #1
    blo 7f
6:  ldrb r3, [r1, r2]
    strb r3, [r0, r2]
    subs r2, #1
    bhs 6b
7:
