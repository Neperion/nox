    .syntax unified
    .thumb
    @ quotient r0, remainder r1. The divisor r1 moves up, four bits at a
    @ time and then one, until it is more than half of r0; the bit in r2
    @ moves down with it, and falls out at its end when the quotient is whole.
    @ stack 0: __aeabi_uidiv __aeabi_uidivmod
    .pushsection .text.__aeabi_uidivmod, "ax", %progbits
    .global __aeabi_uidivmod
    .global __aeabi_uidiv
    .thumb_func
__aeabi_uidiv:
    .thumb_func
__aeabi_uidivmod:
    cmp r1, #0
    beq 8f
    movs r2, #1
    lsls r2, r2, #31
    lsrs r3, r0, #4
    b 2f
1:  lsls r1, r1, #4
    lsrs r2, r2, #4
2:  cmp r1, r3
    bls 1b
    lsrs r3, r0, #1
    b 4f
3:  lsls r1, r1, #1
    lsrs r2, r2, #1
4:  cmp r1, r3
    bls 3b
    b 6f
5:  lsrs r1, r1, #1
6:  cmp r0, r1
    blo 7f
    subs r0, r0, r1
7:  adcs r2, r2, r2
    bcc 5b
    mov r1, r0
    mov r0, r2
    bx lr
8:  udf #254
    .size __aeabi_uidivmod, . - __aeabi_uidivmod
    .popsection
    @ The signs aside: the remainder has the dividend's.
    @ stack 16: __aeabi_idiv __aeabi_idivmod
    .pushsection .text.__aeabi_idivmod, "ax", %progbits
    .global __aeabi_idivmod
    .global __aeabi_idiv
    .thumb_func
__aeabi_idiv:
    .thumb_func
__aeabi_idivmod:
    push {r4, r5, r6, lr}
    asrs r4, r0, #31
    asrs r5, r1, #31
    eors r0, r4
    subs r0, r0, r4
    eors r1, r5
    subs r1, r1, r5
    bl __aeabi_uidivmod
    eors r5, r4
    eors r0, r5
    subs r0, r0, r5
    eors r1, r4
    subs r1, r1, r4
    pop {r4, r5, r6, pc}
    .size __aeabi_idivmod, . - __aeabi_idivmod
    .popsection
    @ stack 40: __aeabi_ldivmod
    .pushsection .text.__aeabi_ldivmod, "ax", %progbits
    .global __aeabi_ldivmod
    .thumb_func
__aeabi_ldivmod:
    push {r4, r5, r6, lr}
    asrs r4, r1, #31
    asrs r5, r3, #31
    eors r0, r4
    eors r1, r4
    subs r0, r0, r4
    sbcs r1, r4
    eors r2, r5
    eors r3, r5
    subs r2, r2, r5
    sbcs r3, r5
    bl __aeabi_uldivmod
    eors r2, r4
    eors r3, r4
    subs r2, r2, r4
    sbcs r3, r4
    eors r4, r5
    eors r0, r4
    eors r1, r4
    subs r0, r0, r4
    sbcs r1, r4
    pop {r4, r5, r6, pc}
    .size __aeabi_ldivmod, . - __aeabi_ldivmod
    .popsection
