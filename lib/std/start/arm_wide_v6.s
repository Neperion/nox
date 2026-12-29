    .syntax unified
    .thumb
    @ Numbers of 64 bits: r1:r0 by r3:r2, the quotient in r1:r0, what is
    @ left in r3:r2.
    @ stack 20: __aeabi_uldivmod
    .pushsection .text.__aeabi_uldivmod, "ax", %progbits
    .global __aeabi_uldivmod
    .thumb_func
__aeabi_uldivmod:
    push {r4, r5, r6, r7, lr}
    cmp r3, #0
    bne 1f
    cmp r2, #0
    beq 6f
    cmp r1, #0
    bne 1f
    @ both have 32 bits
    mov r1, r2
    bl __aeabi_uidivmod
    mov r2, r1
    movs r1, #0
    movs r3, #0
    pop {r4, r5, r6, r7, pc}
    @ What is left in r5:r4 (never more than half of what fits before it is
    @ doubled), as many bits of the quotient to go as r6 says. Those of the
    @ number move out of r1:r0 at the top, past zeros eight at a time, and
    @ the quotient's move in at the bottom.
1:  movs r4, #0
    movs r5, #0
    movs r6, #64
2:  lsrs r7, r1, #24
    bne 3f
    lsls r1, r1, #8
    lsrs r7, r0, #24
    orrs r1, r7
    lsls r0, r0, #8
    subs r6, #8
    bne 2b
    b 5f
3:  adds r0, r0, r0
    adcs r1, r1
    adcs r4, r4
    adcs r5, r5
    mov r7, r5
    cmp r4, r2
    sbcs r7, r3
    blo 4f
    subs r4, r4, r2
    sbcs r5, r3
    adds r0, #1
4:  subs r6, #1
    bne 3b
5:  mov r2, r4
    mov r3, r5
    pop {r4, r5, r6, r7, pc}
6:  udf #254
    .size __aeabi_uldivmod, . - __aeabi_uldivmod
    .popsection
    @ The low 64 bits of r1:r0 times r3:r2, in r1:r0.
    @ stack 12: __aeabi_lmul
    .pushsection .text.__aeabi_lmul, "ax", %progbits
    .global __aeabi_lmul
    .thumb_func
__aeabi_lmul:
    push {r4, r5, lr}
    muls r1, r2
    muls r3, r0
    adds r1, r1, r3
    lsrs r3, r0, #16
    lsrs r4, r2, #16
    uxth r0, r0
    uxth r2, r2
    mov r5, r3
    muls r5, r4
    adds r1, r1, r5
    mov r5, r0
    muls r5, r2
    muls r0, r4
    muls r3, r2
    lsls r4, r0, #16
    lsrs r0, r0, #16
    adds r4, r4, r5
    adcs r1, r0
    lsls r0, r3, #16
    lsrs r3, r3, #16
    adds r0, r0, r4
    adcs r1, r3
    pop {r4, r5, pc}
    .size __aeabi_lmul, . - __aeabi_lmul
    .popsection
