    movs r3, r0
    orrs r3, r1
    lsls r3, r3, #30
    bne 3f
1:  subs r2, #4
    blo 2f
    ldmia r0!, {r3}
    mov r12, r3
    ldmia r1!, {r3}
    cmp r12, r3
    beq 1b
    subs r0, #4
    subs r1, #4
2:  adds r2, #4
3:  subs r2, #1
    blo 5f
4:  ldrb r3, [r0]
    mov r12, r3
    ldrb r3, [r1]
    adds r0, #1
    adds r1, #1
    cmp r12, r3
    bne 6f
    subs r2, #1
    bhs 4b
5:  movs r0, #0
    b 7f
6:  mov r0, r12
    subs r0, r0, r3
7:
