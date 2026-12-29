    mov r12, r0
    uxtb r1, r1
    lsls r3, r1, #8
    orrs r1, r3
    lsls r3, r1, #16
    orrs r1, r3
1:  lsls r3, r0, #30
    beq 2f
    subs r2, #1
    blo 7f
    strb r1, [r0]
    adds r0, #1
    b 1b
2:  subs r2, #16
    blo 4f
3:  stmia r0!, {r1}
    stmia r0!, {r1}
    stmia r0!, {r1}
    stmia r0!, {r1}
    subs r2, #16
    bhs 3b
4:  adds r2, #12
    bmi 6f
5:  stmia r0!, {r1}
    subs r2, #4
    bpl 5b
6:  adds r2, #4
    beq 7f
8:  strb r1, [r0]
    adds r0, #1
    subs r2, #1
    bne 8b
7:  mov r0, r12
