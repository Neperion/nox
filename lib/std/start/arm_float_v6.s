    .syntax unified
    .thumb
    @ f32 arithmetic for a Cortex-M that has only ARMv6-M's instructions
    @ (Cortex-M0, M0+ and M1): the bits of each in r0 and r1, those of the
    @ result in r0. Rounded to nearest, ties to even. Each part is in a
    @ section of its own. See arm_float.s, which does the same with the
    @ instructions of the larger ones.
    @
    @ Every operation has pushed r4, r5 and lr when it gets to one of the
    @ ends the operations share (by `bl`: a `b` doesn't reach far).
    @
    @ nox_round32: the significand in r0 (not 0), exponent r2 where bit 31 is
    @ its highest one, up one, because the highest bit is added to it; the
    @ sign in bit 31 of r12. The significand moves up until its highest bit
    @ is bit 31, then the same as nox_pack32 is for one that is there
    @ already (bit 0 also stands for any bits lost below it): rounded and
    @ put together.
    .pushsection .text.nox_pack32, "ax", %progbits
    .global nox_round32
    .hidden nox_round32
    .thumb_func
nox_round32:
    lsrs r3, r0, #24
    bne 2f
    lsls r0, r0, #8
    subs r2, #8
    b nox_round32
1:  subs r2, #1
    adds r0, r0, r0
2:  cmp r0, #0
    bpl 1b
    .global nox_pack32
    .hidden nox_pack32
    .thumb_func
nox_pack32:
    cmp r2, #254
    bhs 6f
3:  uxtb r3, r0
    lsrs r0, r0, #8
    cmp r3, #0x80
    blo 5f
    bne 4f
    @ halfway: to an even one
    lsrs r3, r0, #1
    bcc 5f
4:  adds r0, #1
5:  lsls r2, r2, #23
    adds r0, r0, r2
    b nox_sign32
6:  blt 7f
    .global nox_inf32
    .hidden nox_inf32
    .thumb_func
nox_inf32:
    movs r0, #255
    lsls r0, r0, #23
    @ r0 with the sign that r12 has
    .global nox_sign32
    .hidden nox_sign32
    .thumb_func
nox_sign32:
    mov r1, r12
    lsrs r1, r1, #31
    lsls r1, r1, #31
    orrs r0, r1
    pop {r4, r5, pc}
    @ below the normal numbers: fewer bits, by as many as r2 is below 0
7:  movs r3, #32
    adds r3, r3, r2
    negs r2, r2
    mov r1, r0
    lsrs r0, r2
    movs r2, #0
    lsls r1, r3
    beq 3b
    movs r1, #1
    orrs r0, r1
    b 3b
    .size nox_pack32, . - nox_pack32
    .popsection
    @ The result of an operation on r0 and r1, at least one of them a NaN:
    @ that NaN, quiet; of two, a signaling one first, else the first.
    @ nox_none32: the NaN of an operation that has no result.
    .pushsection .text.nox_nan32, "ax", %progbits
    .global nox_nan32
    .hidden nox_nan32
    .thumb_func
nox_nan32:
    movs r3, #255
    lsls r3, r3, #24
    lsls r2, r0, #1
    cmp r2, r3
    bls 1f
    lsls r2, r0, #9
    bpl 2f
    lsls r2, r1, #1
    cmp r2, r3
    bls 2f
    lsls r2, r1, #9
    bmi 2f
1:  mov r0, r1
2:  movs r1, #1
    lsls r1, r1, #22
    orrs r0, r1
    pop {r4, r5, pc}
    .global nox_none32
    .hidden nox_none32
    .thumb_func
nox_none32:
    movs r0, #255
    lsls r0, r0, #23
    b 2b
    .size nox_nan32, . - nox_nan32
    .popsection
    @ stack 12: __aeabi_fadd __aeabi_fsub __aeabi_frsub
    .pushsection .text.__aeabi_fadd, "ax", %progbits
    .global __aeabi_frsub
    .thumb_func
__aeabi_frsub:
    mov r2, r0
    mov r0, r1
    mov r1, r2
    .global __aeabi_fsub
    .thumb_func
__aeabi_fsub:
    push {r4, r5, lr}
    movs r5, #1
    lsls r5, r5, #31
    eors r1, r5
    b 1f
    .global __aeabi_fadd
    .thumb_func
__aeabi_fadd:
    push {r4, r5, lr}
    movs r5, #0
    @ the larger first (r5: whether they changed places, in bit 0, and what
    @ the sign of the second was changed with)
1:  lsls r2, r0, #1
    lsls r3, r1, #1
    cmp r2, r3
    bhs 2f
    adds r5, #1
    mov r4, r0
    mov r0, r1
    mov r1, r4
    mov r4, r2
    mov r2, r3
    mov r3, r4
2:  lsrs r2, r2, #24
    cmp r2, #255
    beq 8f
    mov r12, r0
    mov r4, r0
    eors r4, r1
    asrs r4, r4, #31
    @ the significands from bit 30 on; the smaller one moves down by what
    @ its exponent is less, and is negative if the signs differ (r4 is -1)
    lsls r0, r0, #9
    lsrs r0, r0, #2
    lsls r1, r1, #9
    lsrs r1, r1, #2
    movs r5, #1
    lsls r5, r5, #30
    orrs r0, r5
    lsrs r3, r3, #24
    beq 6f
    orrs r1, r5
3:  subs r3, r2, r3
    mov r5, r1
    lsrs r1, r3
    negs r3, r3
    adds r3, #32
    lsls r5, r3
    beq 4f
    @ (bits that are lost count as some of the lowest five, which r3 has
    @ then: only that they are there matters)
    orrs r1, r3
4:  eors r1, r4
    subs r1, r1, r4
    adds r0, r0, r1
    beq 5f
    bmi 9f
    subs r2, #1
    adds r0, r0, r0
    bmi 9f
    bl nox_round32
5:  pop {r4, r5, pc}
9:  bl nox_pack32
    @ the smaller one is 0 or below the normal numbers
6:  movs r3, #1
    cmp r2, #0
    bne 3b
    @ both are: the carry is right as it is
    lsrs r1, r1, #7
    eors r1, r4
    subs r1, r1, r4
    mov r0, r12
    adds r0, r0, r1
    lsls r1, r0, #1
    bne 5b
    bics r0, r4
    pop {r4, r5, pc}
    @ the larger one is infinite or a NaN
8:  lsls r2, r0, #9
    bne 10f
    eors r1, r0
    lsls r1, r1, #1
    bne 5b
    bcc 5b
    bl nox_none32
    @ (the two as they were passed)
10: lsrs r5, r5, #1
    bcc 11f
    mov r4, r0
    mov r0, r1
    mov r1, r4
11: lsls r5, r5, #1
    eors r1, r5
    bl nox_nan32
    .size __aeabi_fadd, . - __aeabi_fadd
    .popsection
    @ stack 12: __aeabi_fmul
    .pushsection .text.__aeabi_fmul, "ax", %progbits
    .global __aeabi_fmul
    .thumb_func
__aeabi_fmul:
    push {r4, r5, lr}
    movs r4, #1
    bl nox_apart32
    adds r2, r2, r3
    subs r2, #125
    @ the significands, 24 bits each, from their parts of 16 and 8 bits
    uxth r4, r0
    lsrs r0, r0, #16
    uxth r5, r1
    lsrs r1, r1, #16
    mov r3, r4
    muls r3, r1
    muls r1, r0
    muls r0, r5
    muls r4, r5
    adds r0, r0, r3
    @ (without the lowest 16 bits)
    lsls r1, r1, #16
    adds r0, r0, r1
    lsrs r3, r4, #16
    adds r0, r0, r3
    lsls r4, r4, #16
    beq 1f
    movs r3, #1
    orrs r0, r3
1:  cmp r0, #0
    bmi 2f
    subs r2, #1
    adds r0, r0, r0
2:  bl nox_pack32
    .size __aeabi_fmul, . - __aeabi_fmul
    .popsection
    @ The first steps of a product (r4: 1) and a quotient (r4: -1): the
    @ significands of r0 and r1 in their bits 23 to 0, the exponents, up one,
    @ in r2 and r3, the sign of the result in r12. With a 0, an infinite one
    @ or a NaN the result is known: who called the operation gets it.
    .pushsection .text.nox_apart32, "ax", %progbits
    .global nox_apart32
    .hidden nox_apart32
    .thumb_func
nox_apart32:
    mov r5, r0
    eors r5, r1
    mov r12, r5
    lsls r2, r0, #1
    lsrs r2, r2, #24
    lsls r3, r1, #1
    lsrs r3, r3, #24
    subs r2, #1
    cmp r2, #254
    bhs 2f
    subs r3, #1
    cmp r3, #254
    bhs 2f
1:  movs r5, #1
    lsls r5, r5, #23
    lsls r0, r0, #9
    lsrs r0, r0, #9
    orrs r0, r5
    lsls r1, r1, #9
    lsrs r1, r1, #9
    orrs r1, r5
    bx lr
2:  movs r5, #255
    lsls r5, r5, #24
    lsls r2, r0, #1
    lsls r3, r1, #1
    cmp r2, r5
    bhi 9f
    cmp r3, r5
    bhi 9f
    beq 6f
    cmp r2, r5
    beq 6f
    cmp r2, #0
    beq 6f
    cmp r3, #0
    beq 6f
    @ below the normal numbers: up until the highest bit is where it is in
    @ the others
    lsrs r2, r2, #24
    subs r2, #1
    bpl 4f
    movs r2, #0
3:  subs r2, #1
    adds r0, r0, r0
    lsls r5, r0, #8
    bpl 3b
4:  lsrs r3, r3, #24
    subs r3, #1
    bpl 1b
    movs r3, #0
5:  subs r3, #1
    adds r1, r1, r1
    lsls r5, r1, #8
    bpl 5b
    b 1b
    @ A 0 counts 0, an infinite one 2, any other 1, and what one divides by
    @ the other way around: together 2 has no result, more is infinite and
    @ less is 0.
6:  movs r0, #1
    subs r0, r0, r4
    cmp r3, #0
    beq 7f
    adds r0, r0, r4
    cmp r3, r5
    bne 7f
    adds r0, r0, r4
7:  cmp r2, #0
    beq 8f
    adds r0, #1
    cmp r2, r5
    bne 8f
    adds r0, #1
8:  cmp r0, #2
    beq 10f
    bhi 11f
    movs r0, #0
    bl nox_sign32
9:  bl nox_nan32
10: bl nox_none32
11: bl nox_inf32
    .size nox_apart32, . - nox_apart32
    .popsection
    @ What multiplying with \v and leaving out 31 bits does is dividing by
    @ the 16 bits of \d (the highest is set), up to 6 too little in 65536:
    @ a line close to 2^31 / \d, then twice v * (2 - v * d).
    .macro reciprocal v, d, t
    movs \v, #187
    lsls \v, \v, #9
    subs \v, \v, \d
    .rept 2
    mov \t, \v
    muls \t, \d
    lsrs \t, \t, #16
    muls \t, \v
    lsrs \t, \t, #15
    lsls \v, \v, #1
    subs \v, \v, \t
    .endr
    subs \v, #5
    .endm
    @ stack 12: __aeabi_fdiv
    .pushsection .text.__aeabi_fdiv, "ax", %progbits
    .global __aeabi_fdiv
    .thumb_func
__aeabi_fdiv:
    push {r4, r5, lr}
    movs r4, #0
    mvns r4, r4
    bl nox_apart32
    subs r2, r2, r3
    adds r2, #126
    @ the first one doubled if it is the smaller: the quotient has 26 bits,
    @ found 13 at a time. Each time it is a little too small, which leaves
    @ up to 7 times the divisor.
    cmp r0, r1
    bhs 1f
    adds r0, r0, r0
    subs r2, #1
1:  lsrs r3, r1, #8
    reciprocal r5, r3, r4
    lsrs r3, r0, #11
    muls r3, r5
    lsrs r3, r3, #15
    mov r4, r3
    muls r4, r1
    lsls r0, r0, #13
    subs r0, r0, r4
    lsrs r4, r0, #11
    muls r4, r5
    lsrs r4, r4, #16
    lsls r3, r3, #12
    adds r3, r3, r4
    muls r4, r1
    lsls r0, r0, #12
    subs r0, r0, r4
2:  cmp r0, r1
    blo 3f
    subs r0, r0, r1
    adds r3, #1
    b 2b
3:  lsls r3, r3, #6
    cmp r0, #0
    beq 4f
    adds r3, #1
4:  mov r0, r3
    bl nox_pack32
    .size __aeabi_fdiv, . - __aeabi_fdiv
    .popsection
    @ How r0 and r1 compare, as the flags after `cmp` have it for numbers
    @ without a sign. If one is a NaN, 0 is returned to who called the
    @ procedure that asks, which has pushed r4 and lr.
    @ stack 8: __aeabi_fcmpeq __aeabi_fcmplt __aeabi_fcmple __aeabi_fcmpge __aeabi_fcmpgt
    .pushsection .text.nox_cmp32, "ax", %progbits
    .global nox_cmp32
    .hidden nox_cmp32
    .thumb_func
nox_cmp32:
    movs r4, #255
    lsls r4, r4, #24
    lsls r2, r0, #1
    cmp r2, r4
    bhi 3f
    lsls r3, r1, #1
    cmp r3, r4
    bhi 3f
    orrs r2, r3
    beq 2f
    mov r2, r0
    orrs r2, r1
    bmi 1f
    cmp r0, r1
    bx lr
1:  cmp r1, r0
    bx lr
2:  cmp r2, r2
    bx lr
3:  movs r0, #0
    pop {r4, pc}
    .size nox_cmp32, . - nox_cmp32
    .popsection
    .macro compared32 name, no
    .pushsection .text.__aeabi_fcmp\name, "ax", %progbits
    .global __aeabi_fcmp\name
    .thumb_func
__aeabi_fcmp\name:
    push {r4, lr}
    bl nox_cmp32
    b\no 1f
    movs r0, #1
    pop {r4, pc}
1:  movs r0, #0
    pop {r4, pc}
    .size __aeabi_fcmp\name, . - __aeabi_fcmp\name
    .popsection
    .endm
    compared32 eq, ne
    compared32 lt, hs
    compared32 le, hi
    compared32 ge, lo
    compared32 gt, ls
    @ stack 0: __aeabi_fcmpun
    .pushsection .text.__aeabi_fcmpun, "ax", %progbits
    .global __aeabi_fcmpun
    .thumb_func
__aeabi_fcmpun:
    movs r2, #255
    lsls r2, r2, #24
    lsls r0, r0, #1
    cmp r0, r2
    bhi 1f
    lsls r1, r1, #1
    cmp r1, r2
    bhi 1f
    movs r0, #0
    bx lr
1:  movs r0, #1
    bx lr
    .size __aeabi_fcmpun, . - __aeabi_fcmpun
    .popsection
    @ From integers.
    @ stack 12: __aeabi_i2f __aeabi_ui2f
    .pushsection .text.__aeabi_i2f, "ax", %progbits
    .global __aeabi_ui2f
    .thumb_func
__aeabi_ui2f:
    movs r1, #0
    mov r12, r1
    b 1f
    .global __aeabi_i2f
    .thumb_func
__aeabi_i2f:
    mov r12, r0
    asrs r1, r0, #31
    eors r0, r1
    subs r0, r0, r1
1:  cmp r0, #0
    beq 2f
    push {r4, r5, lr}
    movs r2, #157
    bl nox_round32
2:  bx lr
    .size __aeabi_i2f, . - __aeabi_i2f
    .popsection
    @ stack 12: __aeabi_l2f __aeabi_ul2f
    .pushsection .text.__aeabi_l2f, "ax", %progbits
    .global __aeabi_ul2f
    .thumb_func
__aeabi_ul2f:
    movs r2, #0
    mov r12, r2
    b 1f
    .global __aeabi_l2f
    .thumb_func
__aeabi_l2f:
    mov r12, r1
    asrs r2, r1, #31
    eors r0, r2
    eors r1, r2
    subs r0, r0, r2
    sbcs r1, r2
1:  push {r4, r5, lr}
    movs r2, #157
    cmp r1, #0
    beq 4f
    @ (64 bits: the lower half's below the upper one's)
    adds r2, #32
2:  lsrs r3, r1, #24
    bne 3f
    lsls r1, r1, #8
    lsrs r3, r0, #24
    orrs r1, r3
    lsls r0, r0, #8
    subs r2, #8
    b 2b
3:  cmp r1, #0
    bmi 5f
    subs r2, #1
    adds r0, r0, r0
    adcs r1, r1
    b 3b
4:  cmp r0, #0
    beq 6f
    bl nox_round32
5:  cmp r0, #0
    beq 7f
    movs r0, #1
7:  orrs r0, r1
    bl nox_pack32
6:  pop {r4, r5, pc}
    .size __aeabi_l2f, . - __aeabi_l2f
    .popsection
    @ To integers, cut toward zero; one out of range gives the nearest there
    @ is, a NaN 0.
    @ stack 0: __aeabi_f2iz
    .pushsection .text.__aeabi_f2iz, "ax", %progbits
    .global __aeabi_f2iz
    .thumb_func
__aeabi_f2iz:
    lsls r3, r0, #1
    lsrs r2, r3, #24
    movs r1, #158
    subs r1, r1, r2
    ble 1f
    lsls r3, r0, #8
    movs r2, #1
    lsls r2, r2, #31
    orrs r3, r2
    lsrs r3, r1
    asrs r0, r0, #31
    eors r3, r0
    subs r0, r3, r0
    bx lr
1:  movs r2, #255
    lsls r2, r2, #24
    cmp r3, r2
    bhi 2f
    @ (0x7FFFFFFF, or its complement for a negative one)
    movs r2, #1
    lsls r2, r2, #31
    asrs r0, r0, #31
    mvns r0, r0
    eors r0, r2
    bx lr
2:  movs r0, #0
    bx lr
    .size __aeabi_f2iz, . - __aeabi_f2iz
    .popsection
    @ stack 0: __aeabi_f2uiz
    .pushsection .text.__aeabi_f2uiz, "ax", %progbits
    .global __aeabi_f2uiz
    .thumb_func
__aeabi_f2uiz:
    lsls r3, r0, #1
    bcs 2f
    lsrs r2, r3, #24
    movs r1, #158
    subs r1, r1, r2
    blt 1f
    lsls r0, r0, #8
    movs r2, #1
    lsls r2, r2, #31
    orrs r0, r2
    lsrs r0, r1
    bx lr
1:  movs r2, #255
    lsls r2, r2, #24
    cmp r3, r2
    bhi 2f
    movs r0, #0
    mvns r0, r0
    bx lr
2:  movs r0, #0
    bx lr
    .size __aeabi_f2uiz, . - __aeabi_f2uiz
    .popsection
    @ (both of 64 bits: r3 is -1 for a negative number, r2 the exponent)
    @ stack 0: __aeabi_f2lz __aeabi_f2ulz
    .pushsection .text.__aeabi_f2lz, "ax", %progbits
    .global __aeabi_f2ulz
    .thumb_func
__aeabi_f2ulz:
    lsls r1, r0, #1
    bcs 4f
    lsrs r2, r1, #24
    movs r3, #0
    cmp r2, #191
    blo 1f
    @ (2^64 or more: all ones, a NaN 0)
    movs r2, #255
    lsls r2, r2, #24
    cmp r1, r2
    bhi 4f
    mvns r0, r3
    mov r1, r0
    bx lr
    .global __aeabi_f2lz
    .thumb_func
__aeabi_f2lz:
    asrs r3, r0, #31
    lsls r1, r0, #1
    lsrs r2, r1, #24
    cmp r2, #190
    bhs 3f
    @ the significand from bit 63 on, down by 190 less the exponent
1:  lsls r1, r0, #8
    movs r0, #1
    lsls r0, r0, #31
    orrs r1, r0
    movs r0, #190
    subs r2, r0, r2
    mov r0, r1
    subs r2, #32
    bpl 2f
    negs r2, r2
    lsls r0, r2
    subs r2, #32
    negs r2, r2
    lsrs r1, r2
    b 5f
2:  lsrs r0, r2
    movs r1, #0
5:  eors r0, r3
    eors r1, r3
    subs r0, r0, r3
    sbcs r1, r3
    bx lr
3:  movs r2, #255
    lsls r2, r2, #24
    cmp r1, r2
    bhi 4f
    mvns r0, r3
    movs r1, #1
    lsls r1, r1, #31
    eors r1, r0
    bx lr
4:  movs r0, #0
    movs r1, #0
    bx lr
    .size __aeabi_f2lz, . - __aeabi_f2lz
    .popsection
