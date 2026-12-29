    .syntax unified
    .thumb
    @ Numbers of 64 bits: r1:r0 by r3:r2, the quotient in r1:r0, what is
    @ left in r3:r2.
    @ stack 24: __aeabi_uldivmod
    .pushsection .text.__aeabi_uldivmod, "ax", %progbits
    .global __aeabi_uldivmod
    .thumb_func
__aeabi_uldivmod:
    cmp r3, #0
    bne 5f
    cbz r2, 9f
    cbnz r1, 1f
    @ both have 32 bits
    mov r12, r0
    udiv r0, r0, r2
    mls r2, r0, r2, r12
    bx lr
9:  udf #254
    @ A divisor of 32 bits: the upper half first, then what is left with
    @ the lower half, 16 bits of the quotient at a time. For that the
    @ divisor moves up until its highest bit is set (r12 places): then the
    @ quotient of the upper halves is at most 2 too large.
1:  push {r4, r5, r6, r7, r8, lr}
    udiv r8, r1, r2
    mls r1, r8, r2, r1
    clz r12, r2
    lsl r2, r2, r12
    lsl r1, r1, r12
    rsb r3, r12, #32
    lsr r3, r0, r3
    orrs r1, r3
    lsl r0, r0, r12
    lsrs r4, r2, #16
    uxth r5, r2
    movs r7, #2
2:  udiv r6, r1, r4
    mls r1, r6, r4, r1
    lsrs r3, r0, #16
    orr r1, r3, r1, lsl #16
    mul r3, r6, r5
3:  cmp r1, r3
    bhs 4f
    subs r6, #1
    adds r1, r1, r2
    bcc 3b
4:  subs r1, r1, r3
    orr r0, r6, r0, lsl #16
    subs r7, #1
    bne 2b
    lsr r2, r1, r12
    movs r3, #0
    mov r1, r8
    pop {r4, r5, r6, r7, r8, pc}
    @ A larger one: the quotient has as many bits as the divisor can move
    @ up (r5), and one; they are found one at a time.
5:  push {r4, r5, r6, r7, lr}
    movs r4, #0
    clz r6, r1
    clz r5, r3
    subs r5, r5, r6
    blo 7f
    lsls r3, r5
    rsb r6, r5, #32
    lsr r6, r2, r6
    orrs r3, r6
    lsls r2, r5
6:  subs r6, r0, r2
    sbcs r7, r1, r3
    itt hs
    movhs r0, r6
    movhs r1, r7
    adcs r4, r4
    lsrs r3, r3, #1
    rrx r2, r2
    subs r5, #1
    bpl 6b
7:  mov r2, r0
    mov r3, r1
    mov r0, r4
    movs r1, #0
    pop {r4, r5, r6, r7, pc}
    .size __aeabi_uldivmod, . - __aeabi_uldivmod
    .popsection
    @ The low 64 bits of r1:r0 times r3:r2, in r1:r0.
    @ stack 0: __aeabi_lmul
    .pushsection .text.__aeabi_lmul, "ax", %progbits
    .global __aeabi_lmul
    .thumb_func
__aeabi_lmul:
    mul r1, r1, r2
    mla r1, r0, r3, r1
    umull r0, r2, r0, r2
    add r1, r2
    bx lr
    .size __aeabi_lmul, . - __aeabi_lmul
    .popsection
