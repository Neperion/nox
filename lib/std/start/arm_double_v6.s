    .syntax unified
    .thumb
    @ f64 arithmetic for a Cortex-M that has only ARMv6-M's instructions
    @ (Cortex-M0, M0+ and M1): the bits of each in r1:r0 and r3:r2, those of
    @ the result in r1:r0. Rounded to nearest, ties to even. See
    @ arm_float_v6.s; here every operation has pushed r4 to r7 and lr when it
    @ gets to one of the ends the operations share.
    @
    @ nox_round64: the significand in r1:r0 and the 32 bits below it in r6
    @ (not all 0; bit 0 also stands for any bits lost below those), exponent
    @ r4 where bit 20 of r1 is the highest one, up one, because that bit is
    @ added to it; the sign in bit 31 of r12. The significand moves up until
    @ its highest bit is there, then the same as nox_pack64 is for one that
    @ is there already: rounded and put together.
    .pushsection .text.nox_pack64, "ax", %progbits
    .global nox_round64
    .hidden nox_round64
    .thumb_func
nox_round64:
    cmp r1, #0
    bne 2f
    lsrs r1, r0, #11
    lsls r0, r0, #21
    lsrs r7, r6, #11
    orrs r0, r7
    lsls r6, r6, #21
    subs r4, #21
    b nox_round64
1:  subs r4, #1
    adds r6, r6, r6
    adcs r0, r0
    adcs r1, r1
2:  lsls r7, r1, #11
    bpl 1b
    .global nox_pack64
    .hidden nox_pack64
    .thumb_func
nox_pack64:
    ldr r5, 9f
    cmp r4, r5
    bhs 5f
3:  lsls r4, r4, #20
    movs r5, #0
    adds r6, r6, r6
    beq 4f
    adcs r0, r5
    adcs r1, r4
    b nox_sign64
    @ exact, or halfway: to an even one
4:  adcs r5, r5
    ands r5, r0
    adds r0, r0, r5
    adcs r1, r4
    b nox_sign64
5:  blt 6f
    .global nox_inf64
    .hidden nox_inf64
    .thumb_func
nox_inf64:
    movs r0, #0
    ldr r1, 10f
    @ r1 with the sign that r12 has
    .global nox_sign64
    .hidden nox_sign64
    .thumb_func
nox_sign64:
    mov r2, r12
    lsrs r2, r2, #31
    lsls r2, r2, #31
    orrs r1, r2
    pop {r4, r5, r6, r7, pc}
    @ below the normal numbers: fewer bits, by as many as r4 is below 0
6:  negs r4, r4
    cmp r4, #64
    blo 7f
    movs r4, #64
7:  subs r4, #32
    blo 8f
    negs r5, r6
    mov r6, r0
    mov r0, r1
    movs r1, #0
    bcs 11f
    movs r5, #1
    orrs r6, r5
    b 11f
8:  adds r4, #32
11: movs r5, #32
    subs r5, r5, r4
    mov r2, r6
    lsrs r6, r4
    mov r3, r0
    lsls r3, r5
    orrs r6, r3
    lsrs r0, r4
    mov r3, r1
    lsls r3, r5
    orrs r0, r3
    lsrs r1, r4
    movs r4, #0
    lsls r2, r5
    beq 3b
    movs r2, #1
    orrs r6, r2
    b 3b
    .p2align 2
9:  .word 2046
10: .word 0x7FF00000
    .size nox_pack64, . - nox_pack64
    .popsection
    @ The result of an operation on r1:r0 and r3:r2, at least one of them a
    @ NaN: that NaN, quiet; of two, a signaling one first, else the first.
    @ nox_none64: the NaN of an operation that has no result.
    .pushsection .text.nox_nan64, "ax", %progbits
    .global nox_nan64
    .hidden nox_nan64
    .thumb_func
nox_nan64:
    @ (twice the upper half, and one if the lower isn't 0: a NaN is above
    @ what an infinite one has)
    movs r7, #1
    lsls r7, r7, #21
    negs r7, r7
    cmp r0, #1
    mov r4, r1
    adcs r4, r4
    cmp r4, r7
    bls 1f
    lsls r4, r1, #12
    bpl 2f
    cmp r2, #1
    mov r4, r3
    adcs r4, r4
    cmp r4, r7
    bls 2f
    lsls r4, r3, #12
    bmi 2f
1:  mov r0, r2
    mov r1, r3
2:  movs r2, #1
    lsls r2, r2, #19
    orrs r1, r2
    pop {r4, r5, r6, r7, pc}
    .global nox_none64
    .hidden nox_none64
    .thumb_func
nox_none64:
    movs r0, #0
    ldr r1, 3f
    pop {r4, r5, r6, r7, pc}
    .p2align 2
3:  .word 0x7FF80000
    .size nox_nan64, . - nox_nan64
    .popsection
    @ stack 20: __aeabi_dadd __aeabi_dsub __aeabi_drsub
    .pushsection .text.__aeabi_dadd, "ax", %progbits
    .global __aeabi_drsub
    .thumb_func
__aeabi_drsub:
    push {r4, r5, r6, r7, lr}
    mov r4, r0
    mov r0, r2
    mov r2, r4
    mov r4, r1
    mov r1, r3
    mov r3, r4
    b 1f
    .global __aeabi_dsub
    .thumb_func
__aeabi_dsub:
    push {r4, r5, r6, r7, lr}
1:  movs r7, #1
    lsls r7, r7, #31
    eors r3, r7
    b 2f
    .global __aeabi_dadd
    .thumb_func
__aeabi_dadd:
    push {r4, r5, r6, r7, lr}
    movs r7, #0
    @ the larger first (r7: whether they changed places, in bit 0, and what
    @ the sign of the second was changed with)
2:  lsls r4, r1, #1
    lsls r5, r3, #1
    cmp r4, r5
    bhi 4f
    blo 3f
    cmp r0, r2
    bhs 4f
3:  adds r7, #1
    mov r6, r0
    mov r0, r2
    mov r2, r6
    mov r6, r1
    mov r1, r3
    mov r3, r6
    mov r6, r4
    mov r4, r5
    mov r5, r6
4:  lsrs r4, r4, #21
    adds r6, r4, #1
    lsrs r6, r6, #11
    bne 12f
    mov r12, r1
    mov r7, r1
    eors r7, r3
    asrs r7, r7, #31
    mov lr, r7
    @ the significands from bit 20 of the upper half on; the smaller one
    @ moves down by what its exponent is less, into r6 (lr: -1 if the signs
    @ differ)
    movs r6, #1
    lsls r6, r6, #20
    lsls r1, r1, #12
    lsrs r1, r1, #12
    orrs r1, r6
    lsls r3, r3, #12
    lsrs r3, r3, #12
    lsrs r5, r5, #21
    beq 10f
    orrs r3, r6
5:  subs r5, r4, r5
    subs r4, #1
    cmp r5, #32
    bhs 8f
    @ (turned around by as many, what went over the end is what is below)
    movs r7, #0
    mvns r7, r7
    lsrs r7, r5
    rors r2, r5
    rors r3, r5
    mov r6, r2
    bics r6, r7
    ands r2, r7
    mov r5, r3
    bics r5, r7
    ands r3, r7
    orrs r2, r5
6:  mov r7, lr
    cmp r7, #0
    bne 7f
    adds r0, r0, r2
    adcs r1, r3
    lsrs r7, r1, #21
    beq 9f
    @ into a new bit: down one
    movs r7, #1
    ands r7, r6
    lsrs r6, r6, #1
    orrs r6, r7
    lsls r7, r0, #31
    orrs r6, r7
    lsrs r0, r0, #1
    lsls r7, r1, #31
    orrs r0, r7
    lsrs r1, r1, #1
    adds r4, #1
9:  bl nox_pack64
7:  negs r6, r6
    sbcs r0, r2
    sbcs r1, r3
    bne 13f
    mov r7, r0
    orrs r7, r6
    beq 14f
13: bl nox_round64
14: pop {r4, r5, r6, r7, pc}
    @ 32 places or more: all of the lower half is below, and more
8:  movs r7, #0
    subs r5, #32
    cmp r5, #32
    blo 15f
    movs r5, #31
    movs r3, #0
    movs r2, #0
15: mvns r7, r7
    lsrs r7, r5
    rors r3, r5
    mov r6, r3
    bics r6, r7
    ands r3, r7
    rors r2, r5
    mov r5, r2
    ands r5, r7
    orrs r6, r5
    bics r2, r7
    beq 16f
    movs r5, #1
    orrs r6, r5
16: mov r2, r3
    movs r3, #0
    b 6b
    @ the smaller one is 0 or below the normal numbers
10: movs r5, #1
    cmp r4, #0
    bne 5b
    @ both are: the carry is right as it is (and 0 and -0 make 0)
    mov r1, r12
    mov r7, lr
    cmp r7, #0
    bne 11f
    adds r0, r0, r2
    adcs r1, r3
    pop {r4, r5, r6, r7, pc}
11: subs r0, r0, r2
    sbcs r1, r3
    lsls r7, r1, #1
    orrs r7, r0
    bne 14b
    movs r1, #0
    pop {r4, r5, r6, r7, pc}
    @ the larger one is infinite or a NaN
12: lsls r4, r1, #12
    orrs r4, r0
    bne 17f
    eors r3, r1
    lsls r3, r3, #1
    bne 14b
    bcc 14b
    bl nox_none64
    @ (the two as they were passed)
17: lsrs r7, r7, #1
    bcc 18f
    mov r4, r0
    mov r0, r2
    mov r2, r4
    mov r4, r1
    mov r1, r3
    mov r3, r4
18: lsls r7, r7, #1
    eors r3, r7
    bl nox_nan64
    .size __aeabi_dadd, . - __aeabi_dadd
    .popsection
    @ r0 times r1, all 64 bits of it, in r1:r0 (r2, r3 and r4 change).
    .pushsection .text.nox_mul32, "ax", %progbits
    .global nox_mul32
    .hidden nox_mul32
    .thumb_func
nox_mul32:
    lsrs r2, r0, #16
    lsrs r3, r1, #16
    uxth r0, r0
    uxth r1, r1
    mov r4, r0
    muls r4, r1
    muls r0, r3
    muls r1, r2
    muls r3, r2
    movs r2, #0
    adds r0, r0, r1
    adcs r2, r2
    lsls r2, r2, #16
    adds r3, r3, r2
    lsrs r1, r0, #16
    lsls r0, r0, #16
    adds r0, r0, r4
    adcs r1, r3
    bx lr
    .size nox_mul32, . - nox_mul32
    .popsection
    @ stack 40: __aeabi_dmul
    .pushsection .text.__aeabi_dmul, "ax", %progbits
    .global __aeabi_dmul
    .thumb_func
__aeabi_dmul:
    push {r4, r5, r6, r7, lr}
    movs r7, #1
    bl nox_apart64
    adds r4, r4, r5
    ldr r5, 3f
    subs r4, r4, r5
    @ r1:r0 up to bit 63: the upper 64 bits of the product are the result's
    @ significand, or half of it
    lsls r1, r1, #11
    lsrs r5, r0, #21
    orrs r1, r5
    lsls r0, r0, #11
    push {r0, r1, r2, r3, r4}
    mov r1, r2
    bl nox_mul32
    mov r7, r0
    mov r5, r1
    ldr r0, [sp, #4]
    ldr r1, [sp, #8]
    bl nox_mul32
    movs r6, #0
    adds r5, r5, r0
    adcs r6, r1
    ldr r0, [sp]
    ldr r1, [sp, #12]
    bl nox_mul32
    movs r2, #0
    adds r5, r5, r0
    adcs r6, r1
    adcs r2, r2
    str r2, [sp]
    ldr r0, [sp, #4]
    ldr r1, [sp, #12]
    bl nox_mul32
    ldr r2, [sp]
    ldr r4, [sp, #16]
    add sp, #20
    adds r0, r0, r6
    adcs r1, r2
    mov r6, r5
    cmp r7, #0
    beq 1f
    movs r2, #1
    orrs r6, r2
1:  lsls r7, r1, #11
    bmi 2f
    subs r4, #1
    adds r6, r6, r6
    adcs r0, r0
    adcs r1, r1
2:  bl nox_pack64
    .p2align 2
3:  .word 1021
    .size __aeabi_dmul, . - __aeabi_dmul
    .popsection
    @ The first steps of a product (r7: 1) and a quotient (r7: -1): the
    @ significands of r1:r0 and r3:r2 in their bits 52 to 0, the exponents,
    @ up one, in r4 and r5, the sign of the result in r12. With a 0, an
    @ infinite one or a NaN the result is known: who called the operation
    @ gets it.
    .pushsection .text.nox_apart64, "ax", %progbits
    .global nox_apart64
    .hidden nox_apart64
    .thumb_func
nox_apart64:
    mov r6, r1
    eors r6, r3
    mov r12, r6
    lsls r4, r1, #1
    lsrs r4, r4, #21
    lsls r5, r3, #1
    lsrs r5, r5, #21
    subs r4, #1
    subs r5, #1
    ldr r6, 12f
    cmp r4, r6
    bhs 2f
    cmp r5, r6
    bhs 2f
1:  movs r6, #1
    lsls r6, r6, #20
    lsls r1, r1, #12
    lsrs r1, r1, #12
    orrs r1, r6
    lsls r3, r3, #12
    lsrs r3, r3, #12
    orrs r3, r6
    bx lr
    @ (twice the upper half, and one if the lower isn't 0)
2:  movs r6, #1
    lsls r6, r6, #21
    negs r6, r6
    cmp r0, #1
    mov r4, r1
    adcs r4, r4
    cmp r2, #1
    mov r5, r3
    adcs r5, r5
    cmp r4, r6
    bhi 9f
    cmp r5, r6
    bhi 9f
    beq 6f
    cmp r4, r6
    beq 6f
    cmp r4, #0
    beq 6f
    cmp r5, #0
    beq 6f
    @ below the normal numbers: up until the highest bit is where it is in
    @ the others
    lsrs r4, r4, #21
    subs r4, #1
    bpl 4f
    movs r4, #0
3:  subs r4, #1
    adds r0, r0, r0
    adcs r1, r1
    lsls r6, r1, #11
    bpl 3b
4:  lsrs r5, r5, #21
    subs r5, #1
    bpl 1b
    movs r5, #0
5:  subs r5, #1
    adds r2, r2, r2
    adcs r3, r3
    lsls r6, r3, #11
    bpl 5b
    b 1b
    @ A 0 counts 0, an infinite one 2, any other 1, and what one divides by
    @ the other way around: together 2 has no result, more is infinite and
    @ less is 0.
6:  movs r0, #1
    subs r0, r0, r7
    cmp r5, #0
    beq 7f
    adds r0, r0, r7
    cmp r5, r6
    bne 7f
    adds r0, r0, r7
7:  cmp r4, #0
    beq 8f
    adds r0, #1
    cmp r4, r6
    bne 8f
    adds r0, #1
8:  cmp r0, #2
    beq 10f
    bhi 11f
    movs r0, #0
    movs r1, #0
    bl nox_sign64
9:  bl nox_nan64
10: bl nox_none64
11: bl nox_inf64
    .p2align 2
12: .word 2046
    .size nox_apart64, . - nox_apart64
    .popsection
    @ stack 44: __aeabi_ddiv
    .pushsection .text.__aeabi_ddiv, "ax", %progbits
    .global __aeabi_ddiv
    .thumb_func
__aeabi_ddiv:
    push {r4, r5, r6, r7, lr}
    movs r7, #0
    mvns r7, r7
    bl nox_apart64
    subs r4, r4, r5
    ldr r5, 9f
    adds r4, r4, r5
    @ the first one doubled if it is the smaller: the quotient has 61 bits,
    @ found 12 at a time. Each time it is a little too small, which leaves
    @ less than 8 times the divisor.
    cmp r1, r3
    bhi 2f
    blo 1f
    cmp r0, r2
    bhs 2f
1:  subs r4, #1
    adds r0, r0, r0
    adcs r1, r1
2:  push {r4}
    @ (r7: about 2^31 by the upper 16 bits of the divisor; see
    @ `reciprocal` in arm_float_v6.s)
    lsrs r6, r3, #5
    movs r7, #187
    lsls r7, r7, #9
    subs r7, r7, r6
    .rept 2
    mov r5, r7
    muls r5, r6
    lsrs r5, r5, #16
    muls r5, r7
    lsrs r5, r5, #15
    lsls r7, r7, #1
    subs r7, r7, r5
    .endr
    subs r7, #5
    movs r4, #5
    mov lr, r4
3:  lsrs r4, r1, #8
    muls r4, r7
    lsrs r4, r4, #16
    push {r4}
    lsls r1, r1, #12
    lsrs r5, r0, #20
    orrs r1, r5
    lsls r0, r0, #12
    mov r5, r3
    muls r5, r4
    subs r1, r1, r5
    uxth r5, r2
    muls r5, r4
    lsrs r6, r2, #16
    muls r4, r6
    movs r6, #0
    subs r0, r0, r5
    sbcs r1, r6
    lsls r5, r4, #16
    lsrs r4, r4, #16
    subs r0, r0, r5
    sbcs r1, r4
    mov r4, lr
    subs r4, #1
    mov lr, r4
    bne 3b
    pop {r4}
4:  cmp r1, r3
    bhi 5f
    blo 6f
    cmp r0, r2
    blo 6f
5:  adds r4, #1
    subs r0, r0, r2
    sbcs r1, r3
    b 4b
    @ the five together, in r6:r4
6:  orrs r1, r0
    pop {r2, r3, r5, r6, r7}
    lsls r2, r2, #12
    lsls r6, r6, #16
    lsls r5, r5, #4
    adds r6, r6, r5
    lsls r5, r3, #24
    lsrs r3, r3, #8
    adds r6, r6, r3
    movs r3, #0
    adds r4, r4, r2
    adds r4, r4, r5
    adcs r6, r3
    cmp r1, #0
    beq 7f
    movs r3, #1
    orrs r4, r3
7:  lsrs r1, r6, #8
    lsls r6, r6, #24
    lsrs r0, r4, #8
    orrs r0, r6
    lsls r6, r4, #24
    mov r4, r7
    bl nox_pack64
    .p2align 2
9:  .word 1022
    .size __aeabi_ddiv, . - __aeabi_ddiv
    .popsection
    @ How r1:r0 and r3:r2 compare, as the flags after `cmp` have it for
    @ numbers without a sign. If one is a NaN, 0 is returned to who called
    @ the procedure that asks, which has pushed r4, r5, r6 and lr.
    @ stack 16: __aeabi_dcmpeq __aeabi_dcmplt __aeabi_dcmple __aeabi_dcmpge __aeabi_dcmpgt
    .pushsection .text.nox_cmp64, "ax", %progbits
    .global nox_cmp64
    .hidden nox_cmp64
    .thumb_func
nox_cmp64:
    movs r6, #1
    lsls r6, r6, #21
    negs r6, r6
    cmp r0, #1
    mov r4, r1
    adcs r4, r4
    cmp r4, r6
    bhi 4f
    cmp r2, #1
    mov r5, r3
    adcs r5, r5
    cmp r5, r6
    bhi 4f
    orrs r4, r5
    beq 3f
    mov r4, r1
    orrs r4, r3
    bmi 1f
    cmp r1, r3
    bne 2f
    cmp r0, r2
2:  bx lr
1:  cmp r3, r1
    bne 2b
    cmp r2, r0
    bx lr
3:  cmp r4, r4
    bx lr
4:  movs r0, #0
    pop {r4, r5, r6, pc}
    .size nox_cmp64, . - nox_cmp64
    .popsection
    .macro compared64 name, no
    .pushsection .text.__aeabi_dcmp\name, "ax", %progbits
    .global __aeabi_dcmp\name
    .thumb_func
__aeabi_dcmp\name:
    push {r4, r5, r6, lr}
    bl nox_cmp64
    b\no 1f
    movs r0, #1
    pop {r4, r5, r6, pc}
1:  movs r0, #0
    pop {r4, r5, r6, pc}
    .size __aeabi_dcmp\name, . - __aeabi_dcmp\name
    .popsection
    .endm
    compared64 eq, ne
    compared64 lt, hs
    compared64 le, hi
    compared64 ge, lo
    compared64 gt, ls
    @ stack 0: __aeabi_dcmpun
    .pushsection .text.__aeabi_dcmpun, "ax", %progbits
    .global __aeabi_dcmpun
    .thumb_func
__aeabi_dcmpun:
    cmp r0, #1
    adcs r1, r1
    cmp r2, #1
    adcs r3, r3
    movs r2, #1
    lsls r2, r2, #21
    negs r2, r2
    cmp r1, r2
    bhi 1f
    cmp r3, r2
    bhi 1f
    movs r0, #0
    bx lr
1:  movs r0, #1
    bx lr
    .size __aeabi_dcmpun, . - __aeabi_dcmpun
    .popsection
    @ From integers and f32, and to f32.
    @ stack 0: __aeabi_i2d __aeabi_ui2d
    .pushsection .text.__aeabi_i2d, "ax", %progbits
    .global __aeabi_ui2d
    .thumb_func
__aeabi_ui2d:
    movs r2, #0
    b 1f
    .global __aeabi_i2d
    .thumb_func
__aeabi_i2d:
    asrs r2, r0, #31
    eors r0, r2
    subs r0, r0, r2
    lsls r2, r2, #31
1:  movs r1, #0
    cmp r0, #0
    beq 4f
    @ (the exponent, up one, where bit 31 is the highest)
    ldr r3, 5f
2:  lsrs r1, r0, #24
    bne 3f
    lsls r0, r0, #8
    subs r3, #8
    b 2b
6:  subs r3, #1
    adds r0, r0, r0
3:  cmp r0, #0
    bpl 6b
    lsls r3, r3, #20
    lsrs r1, r0, #11
    adds r1, r1, r3
    orrs r1, r2
    lsls r0, r0, #21
4:  bx lr
    .p2align 2
5:  .word 1053
    .size __aeabi_i2d, . - __aeabi_i2d
    .popsection
    @ stack 20: __aeabi_l2d __aeabi_ul2d
    .pushsection .text.__aeabi_l2d, "ax", %progbits
    .global __aeabi_ul2d
    .thumb_func
__aeabi_ul2d:
    movs r2, #0
    b 1f
    .global __aeabi_l2d
    .thumb_func
__aeabi_l2d:
    asrs r2, r1, #31
    eors r0, r2
    eors r1, r2
    subs r0, r0, r2
    sbcs r1, r2
1:  mov r12, r2
    mov r2, r0
    orrs r2, r1
    beq 2f
    push {r4, r5, r6, r7, lr}
    ldr r4, 3f
    lsls r6, r0, #21
    lsrs r0, r0, #11
    lsls r5, r1, #21
    orrs r0, r5
    lsrs r1, r1, #11
    bl nox_round64
2:  bx lr
    .p2align 2
3:  .word 1085
    .size __aeabi_l2d, . - __aeabi_l2d
    .popsection
    @ stack 0: __aeabi_f2d
    .pushsection .text.__aeabi_f2d, "ax", %progbits
    .global __aeabi_f2d
    .thumb_func
__aeabi_f2d:
    lsrs r1, r0, #31
    lsls r1, r1, #31
    lsls r2, r0, #1
    lsrs r3, r2, #24
    beq 1f
    adds r3, #1
    lsrs r3, r3, #8
    bne 3f
    movs r3, #7
    lsls r3, r3, #27
    lsrs r2, r2, #4
    adds r1, r1, r3
    adds r1, r1, r2
    lsls r0, r0, #29
    bx lr
    @ 0, or below its normal numbers, which are normal here
1:  lsls r0, r0, #1
    beq 5f
    lsrs r0, r0, #1
    ldr r3, 6f
2:  subs r3, #1
    adds r0, r0, r0
    lsls r2, r0, #8
    bpl 2b
    lsrs r2, r0, #3
    lsls r3, r3, #20
    adds r2, r2, r3
    orrs r1, r2
    lsls r0, r0, #29
5:  bx lr
    @ infinite, or a NaN
3:  ldr r3, 7f
    orrs r1, r3
    lsls r2, r2, #8
    beq 4f
    lsrs r2, r2, #12
    orrs r1, r2
    movs r3, #1
    lsls r3, r3, #19
    orrs r1, r3
4:  lsls r0, r0, #29
    bx lr
    .p2align 2
6:  .word 896
7:  .word 0x7FF00000
    .size __aeabi_f2d, . - __aeabi_f2d
    .popsection
    @ stack 12: __aeabi_d2f
    .pushsection .text.__aeabi_d2f, "ax", %progbits
    .global __aeabi_d2f
    .thumb_func
__aeabi_d2f:
    push {r4, r5, lr}
    mov r12, r1
    lsls r2, r1, #1
    lsrs r2, r2, #21
    adds r3, r2, #1
    lsrs r3, r3, #11
    bne 3f
    ldr r3, 5f
    subs r2, r2, r3
    @ (far below the smallest one is as good as a little below it)
    movs r3, #31
    mvns r3, r3
    cmp r2, r3
    bge 1f
    mov r2, r3
1:  lsls r1, r1, #11
    movs r3, #1
    lsls r3, r3, #31
    orrs r1, r3
    lsrs r3, r0, #21
    orrs r1, r3
    lsls r0, r0, #11
    beq 2f
    movs r0, #1
2:  orrs r0, r1
    bl nox_pack32
3:  lsls r1, r1, #12
    mov r2, r1
    orrs r2, r0
    beq 4f
    lsrs r0, r0, #20
    orrs r1, r0
    lsrs r0, r1, #9
    movs r1, #1
    lsls r1, r1, #22
    orrs r0, r1
    movs r1, #255
    lsls r1, r1, #23
    orrs r0, r1
    bl nox_sign32
4:  bl nox_inf32
    .p2align 2
5:  .word 897
    .size __aeabi_d2f, . - __aeabi_d2f
    .popsection
    @ To integers, cut toward zero; one out of range gives the nearest there
    @ is, a NaN 0. (r3: -1 for a negative number)
    @ stack 8: __aeabi_d2iz
    .pushsection .text.__aeabi_d2iz, "ax", %progbits
    .global __aeabi_d2iz
    .thumb_func
__aeabi_d2iz:
    asrs r3, r1, #31
    lsls r2, r1, #1
    push {r4, lr}
    lsrs r2, r2, #21
    ldr r4, 4f
    subs r2, r4, r2
    ble 2f
    cmp r2, #31
    bhi 1f
    lsls r1, r1, #11
    movs r4, #1
    lsls r4, r4, #31
    orrs r1, r4
    lsrs r0, r0, #21
    orrs r0, r1
    lsrs r0, r2
    eors r0, r3
    subs r0, r0, r3
    pop {r4, pc}
1:  movs r0, #0
    pop {r4, pc}
2:  cmp r0, #1
    adcs r1, r1
    movs r4, #1
    lsls r2, r4, #21
    negs r2, r2
    cmp r1, r2
    bhi 1b
    lsls r4, r4, #31
    mvns r0, r3
    eors r0, r4
    pop {r4, pc}
    .p2align 2
4:  .word 1054
    .size __aeabi_d2iz, . - __aeabi_d2iz
    .popsection
    @ stack 0: __aeabi_d2uiz
    .pushsection .text.__aeabi_d2uiz, "ax", %progbits
    .global __aeabi_d2uiz
    .thumb_func
__aeabi_d2uiz:
    cmp r1, #0
    bmi 1f
    lsrs r2, r1, #20
    ldr r3, 3f
    subs r2, r3, r2
    blt 2f
    cmp r2, #31
    bhi 1f
    lsls r1, r1, #11
    movs r3, #1
    lsls r3, r3, #31
    orrs r1, r3
    lsrs r0, r0, #21
    orrs r0, r1
    lsrs r0, r2
    bx lr
1:  movs r0, #0
    bx lr
2:  cmp r0, #1
    adcs r1, r1
    movs r2, #1
    lsls r2, r2, #21
    negs r2, r2
    cmp r1, r2
    bhi 1b
    movs r0, #0
    mvns r0, r0
    bx lr
    .p2align 2
3:  .word 1054
    .size __aeabi_d2uiz, . - __aeabi_d2uiz
    .popsection
    @ stack 12: __aeabi_d2lz __aeabi_d2ulz
    .pushsection .text.__aeabi_d2lz, "ax", %progbits
    .global __aeabi_d2ulz
    .thumb_func
__aeabi_d2ulz:
    push {r4, r5, lr}
    movs r3, #0
    cmp r1, #0
    bmi 4f
    ldr r4, 6f
    lsrs r2, r1, #20
    subs r2, r4, r2
    bpl 1f
    cmp r0, #1
    adcs r1, r1
    movs r2, #1
    lsls r2, r2, #21
    negs r2, r2
    cmp r1, r2
    bhi 4f
    mvns r0, r3
    mov r1, r0
    pop {r4, r5, pc}
    .global __aeabi_d2lz
    .thumb_func
__aeabi_d2lz:
    push {r4, r5, lr}
    asrs r3, r1, #31
    lsls r2, r1, #1
    lsrs r2, r2, #21
    ldr r4, 6f
    subs r2, r4, r2
    ble 5f
    @ the significand from bit 63 on, down by r2
1:  cmp r2, #63
    bhi 4f
    lsls r1, r1, #11
    movs r4, #1
    lsls r4, r4, #31
    orrs r1, r4
    lsrs r4, r0, #21
    orrs r1, r4
    lsls r0, r0, #11
    subs r2, #32
    blo 2f
    mov r0, r1
    movs r1, #0
    b 3f
2:  adds r2, #32
3:  movs r5, #32
    subs r5, r5, r2
    lsrs r0, r2
    mov r4, r1
    lsls r4, r5
    orrs r0, r4
    lsrs r1, r2
    eors r0, r3
    eors r1, r3
    subs r0, r0, r3
    sbcs r1, r3
    pop {r4, r5, pc}
4:  movs r0, #0
    movs r1, #0
    pop {r4, r5, pc}
5:  cmp r0, #1
    adcs r1, r1
    movs r4, #1
    lsls r2, r4, #21
    negs r2, r2
    cmp r1, r2
    bhi 4b
    lsls r4, r4, #31
    mvns r0, r3
    mov r1, r0
    eors r1, r4
    pop {r4, r5, pc}
    .p2align 2
6:  .word 1086
    .size __aeabi_d2lz, . - __aeabi_d2lz
    .popsection
