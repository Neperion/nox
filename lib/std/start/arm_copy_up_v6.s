    mov r12, r0
    movs r3, r0
    eors r3, r1
    lsls r3, r3, #30
    bne 5f
1:  lsls r3, r0, #30
    beq 2f
    subs r2, #1
    blo 7f
    ldrb r3, [r1]
    strb r3, [r0]
    adds r1, #1
    adds r0, #1
    b 1b
2:  subs r2, #16
    blo 4f
3:  ldmia r1!, {r3}
    stmia r0!, {r3}
    ldmia r1!, {r3}
    stmia r0!, {r3}
    ldmia r1!, {r3}
    stmia r0!, {r3}
    ldmia r1!, {r3}
    stmia r0!, {r3}
    subs r2, #16
    bhs 3b
4:  adds r2, #12
    bmi 6f
8:  ldmia r1!, {r3}
    stmia r0!, {r3}
    subs r2, #4
    bpl 8b
6:  adds r2, #4
5:  subs r2, #1
    blo 7f
9:  ldrb r3, [r1]
    strb r3, [r0]
    adds r1, #1
    adds r0, #1
    subs r2, #1
    bhs 9b
7:  mov r0, r12
