    .syntax unified
    .thumb
    @ f64 arithmetic for a Cortex-M that divides (ARMv7-M and up) but has no
    @ registers for f64: the bits of each in r1:r0 and r3:r2, those of the
    @ result in r1:r0. Rounded to nearest, ties to even. See arm_float.s.
    @
    @ The significand in r1:r0, its highest bit in bit 20 of r1, the 32 bits
    @ below it in r6 (bit 0 also stands for any bits lost below those),
    @ exponent r4 (up one), the sign in bit 31 of r12: rounded and put
    @ together, for a procedure that pushed r4 to r7 and lr.
    .pushsection .text.nox_pack64, "ax", %progbits
    .global nox_pack64
    .hidden nox_pack64
    .thumb_func
nox_pack64:
    and r12, r12, #0x80000000
    movw r5, #2046
    cmp r4, r5
    bhs 3f
1:  lsls r6, r6, #1
    beq 2f
    adcs r0, r0, #0
    adc r1, r1, r4, lsl #20
    orr r1, r1, r12
    pop {r4, r5, r6, r7, pc}
    @ exact, or halfway: to an even one
2:  it cs
    andcs r6, r0, #1
    adds r0, r0, r6
    adc r1, r1, r4, lsl #20
    orr r1, r1, r12
    pop {r4, r5, r6, r7, pc}
3:  blt 4f
    orr r1, r12, #0x7F000000
    orr r1, r1, #0xF00000
    movs r0, #0
    pop {r4, r5, r6, r7, pc}
    @ below the normal numbers: fewer bits, by as many as r4 is below 0
4:  negs r4, r4
    cmp r4, #64
    it hi
    movhi r4, #64
    cmp r4, #32
    blo 5f
    subs r4, #32
    cmp r6, #0
    mov r6, r0
    it ne
    orrne r6, r6, #1
    mov r0, r1
    movs r1, #0
5:  rsb r5, r4, #32
    lsl r7, r6, r5
    lsr r6, r6, r4
    lsl r3, r0, r5
    orrs r6, r3
    lsrs r0, r4
    lsl r3, r1, r5
    orrs r0, r3
    lsrs r1, r4
    cmp r7, #0
    it ne
    orrne r6, r6, #1
    movs r4, #0
    b 1b
    .size nox_pack64, . - nox_pack64
    .popsection
    @ The result of an operation on r1:r0 and r3:r2, at least one of them a
    @ NaN: that NaN, quiet; of two, a signaling one first, else the first.
    .pushsection .text.nox_nan64, "ax", %progbits
    .global nox_nan64
    .hidden nox_nan64
    .thumb_func
nox_nan64:
    @ (the carry of `hi*2 + (lo != 0) + 0x200000`, unless that is 0, says
    @ that one is a NaN)
    cmp r0, #1
    adcs r12, r1, r1
    cmn r12, #0x200000
    bls 1f
    lsls r12, r1, #12
    bmi 3f
    b 2f
3:  cmp r2, #1
    adcs r12, r3, r3
    cmn r12, #0x200000
    bls 2f
    lsls r12, r3, #12
    bmi 2f
1:  mov r0, r2
    mov r1, r3
2:  orr r1, r1, #0x80000
    bx lr
    .size nox_nan64, . - nox_nan64
    .popsection
    @ stack 20: __aeabi_dadd __aeabi_dsub __aeabi_drsub
    .pushsection .text.__aeabi_dadd, "ax", %progbits
    .global __aeabi_drsub
    .thumb_func
__aeabi_drsub:
    mov r12, r0
    mov r0, r2
    mov r2, r12
    mov r12, r1
    mov r1, r3
    mov r3, r12
    .global __aeabi_dsub
    .thumb_func
__aeabi_dsub:
    mov r12, #0x80000000
    eor r3, r3, r12
    b 1f
    .global __aeabi_dadd
    .thumb_func
__aeabi_dadd:
    mov r12, #0
1:  push {r4, r5, r6, r7, lr}
    @ the larger first (bit 0 of r12: they changed places)
    lsls r4, r1, #1
    cmp r4, r3, lsl #1
    it eq
    cmpeq r0, r2
    bhs 2f
    mov r5, r0
    mov r0, r2
    mov r2, r5
    mov r5, r1
    mov r1, r3
    mov r3, r5
    orr r12, r12, #1
    lsls r4, r1, #1
2:  mvns r5, r4, asr #21
    beq 20f
    ubfx r5, r3, #20, #11
    cmp r5, #0
    beq 10f
    @ the significands from bit 20 of the upper half on; the smaller one
    @ moves down by what its exponent is less, into r6 (r12: the sign, and
    @ in bit 0 whether the other's is another)
    lsrs r4, r4, #21
    subs r5, r4, r5
    eors r7, r1, r3
    and r12, r1, #0x80000000
    orr r12, r12, r7, lsr #31
    ubfx r3, r3, #0, #20
    orr r3, r3, #0x100000
3:  ubfx r1, r1, #0, #20
    orr r1, r1, #0x100000
    subs r4, #1
    cmp r5, #32
    bhs 8f
    rsb r7, r5, #32
    lsl r6, r2, r7
    lsrs r2, r5
    lsl r7, r3, r7
    orrs r2, r7
    lsrs r3, r5
4:  lsls r7, r12, #31
    bmi 6f
    adds r0, r0, r2
    adcs r1, r3
    lsls r7, r1, #10
    bpl 5f
    lsrs r1, r1, #1
    rrxs r0, r0
    rrx r6, r6
    adds r4, #1
    movw r7, #2046
    cmp r4, r7
    beq.w nox_pack64
5:  lsls r6, r6, #1
    beq 7f
    adcs r0, r0, #0
    adc r1, r1, r4, lsl #20
    orr r1, r1, r12
    pop {r4, r5, r6, r7, pc}
    @ exact, or halfway: to an even one
7:  it cs
    andcs r6, r0, #1
    adds r0, r0, r6
    adc r1, r1, r4, lsl #20
    orr r1, r1, r12
    pop {r4, r5, r6, r7, pc}
    @ different signs
6:  bic r12, r12, #1
    negs r6, r6
    sbcs r0, r2
    sbcs r1, r3
    lsls r7, r1, #11
    bmi 5b
    @ up until the highest bit is where it has to be
    cbnz r1, 9f
    orrs r7, r0, r6
    beq 11f
14: lsrs r1, r0, #11
    lsls r0, r0, #21
    orr r0, r0, r6, lsr #11
    lsls r6, r6, #21
    subs r4, #21
    cmp r1, #0
    beq 14b
9:  clz r5, r1
    subs r5, #11
    rsb r7, r5, #32
    lsls r1, r5
    lsr r2, r0, r7
    orrs r1, r2
    lsls r0, r5
    lsr r2, r6, r7
    orrs r0, r2
    lsls r6, r5
    subs r4, r4, r5
    bpl 5b
    @ below the normal numbers, where the difference is exact
    b.w nox_pack64
11: pop {r4, r5, r6, r7, pc}
    @ 32 places or more
8:  subs r5, #32
    cmp r5, #32
    bhs 12f
    rsb r7, r5, #32
    lsr r6, r2, r5
    lsls r2, r7
    lsl r7, r3, r7
    orrs r6, r7
    orr r2, r2, r6, lsl #31
    cbz r2, 13f
    orr r6, r6, #2
13: lsr r2, r3, r5
    movs r3, #0
    b 4b
12: movs r2, #0
    movs r3, #0
    movs r6, #0
    b 4b
    @ the smaller one is 0 or below the normal numbers
10: lsrs r4, r4, #21
    eor r7, r1, r3
    bic r3, r3, #0x80000000
    beq 16f
    and r12, r1, #0x80000000
    orr r12, r12, r7, lsr #31
    subs r5, r4, #1
    b 3b
    @ both are below: the carry is right as it is (and 0 and -0 make 0)
16: cmp r7, #0
    bmi 17f
    adds r0, r0, r2
    adcs r1, r3
    pop {r4, r5, r6, r7, pc}
17: subs r0, r0, r2
    sbcs r1, r3
    orrs r5, r0, r1, lsl #1
    it eq
    moveq r1, #0
    pop {r4, r5, r6, r7, pc}
    @ the larger one is infinite or a NaN
20: orrs r5, r0, r1, lsl #12
    bne 21f
    eors r5, r1, r3
    cmp r5, #0x80000000
    it eq
    movteq r1, #0x7FF8
    pop {r4, r5, r6, r7, pc}
    @ (the two as they were passed)
21: lsls r5, r12, #31
    bpl 23f
    mov r5, r0
    mov r0, r2
    mov r2, r5
    mov r5, r1
    mov r1, r3
    mov r3, r5
23: and r12, r12, #0x80000000
    eor r3, r3, r12
    pop {r4, r5, r6, r7, lr}
    b.w nox_nan64
    .size __aeabi_dadd, . - __aeabi_dadd
    .popsection
    @ stack 20: __aeabi_dmul
    .pushsection .text.__aeabi_dmul, "ax", %progbits
    .global __aeabi_dmul
    .thumb_func
__aeabi_dmul:
    push {r4, r5, r6, r7, lr}
    eor r12, r1, r3
    ubfx r4, r1, #20, #11
    ubfx r5, r3, #20, #11
    subs r4, #1
    subs r5, #1
    movw r6, #2045
    cmp r4, r6
    it ls
    cmpls r5, r6
    bhi 3f
1:  add r4, r5
    @ r1:r0 up to bit 63, r3:r2 from bit 52 on: the upper 64 bits of the
    @ product are the result's significand, or half of it
    lsls r1, r1, #11
    orr r1, r1, r0, lsr #21
    orr r1, r1, #0x80000000
    lsls r0, r0, #11
    ubfx r3, r3, #0, #20
    orr r3, r3, #0x100000
    umull r7, r6, r0, r2
    movs r5, #0
    umlal r6, r5, r1, r2
    mov lr, #0
    umlal r6, lr, r0, r3
    cmp r7, #0
    it ne
    orrne r6, r6, #1
    adds r0, r5, lr
    mov r7, #0
    adc r7, r7, #0
    umlal r0, r7, r1, r3
    mov r1, r7
    lsls r7, r1, #11
    bmi 2f
    adds r6, r6, r6
    adcs r0, r0
    adcs r1, r1
    subs r4, #1
2:  subw r4, r4, #1021
    b.w nox_pack64
    @ one is 0, below the normal numbers, infinite or a NaN
3:  movw r6, #2046
    cmp r4, r6
    it ne
    cmpne r5, r6
    beq 6f
    orrs r6, r0, r1, lsl #1
    it ne
    orrsne r6, r2, r3, lsl #1
    beq 5f
    bl nox_up64
    b 1b
5:  and r1, r12, #0x80000000
    movs r0, #0
    pop {r4, r5, r6, r7, pc}
6:  bl nox_known64
    cmp r6, #0
    it ne
    cmpne r7, #0
    beq 8f
    and r1, r12, #0x80000000
    orr r1, r1, #0x7F000000
    orr r1, r1, #0xF00000
    movs r0, #0
    pop {r4, r5, r6, r7, pc}
    @ infinite times 0: r0 and the lower half of r1 are 0 in both
8:  movt r1, #0x7FF8
    pop {r4, r5, r6, r7, pc}
    .size __aeabi_dmul, . - __aeabi_dmul
    .popsection
    @ For a product or a quotient, which has pushed r4 to r7 and lr: the
    @ significands below the normal numbers (r4 or r5, the exponent up one,
    @ is -1) up until their highest bit is where it is in the others (what
    @ is above that counts for nothing there).
    .pushsection .text.nox_up64, "ax", %progbits
    .global nox_up64
    .hidden nox_up64
    .thumb_func
nox_up64:
    cmp r4, #0
    bpl 2f
    movs r4, #0
1:  subs r4, #1
    adds r0, r0, r0
    adcs r1, r1
    lsls r6, r1, #11
    bpl 1b
2:  cmp r5, #0
    bpl 4f
    movs r5, #0
3:  subs r5, #1
    adds r2, r2, r2
    adcs r3, r3
    lsls r6, r3, #11
    bpl 3b
4:  bx lr
    .size nox_up64, . - nox_up64
    .popsection
    @ For the same: the magnitudes in r6 and r7 (the upper half twice, and
    @ whether there is a lower one). If one is a NaN, that is the result.
    .pushsection .text.nox_known64, "ax", %progbits
    .global nox_known64
    .hidden nox_known64
    .thumb_func
nox_known64:
    cmp r0, #1
    adcs r6, r1, r1
    cmn r6, #0x200000
    bhi 1f
    cmp r2, #1
    adcs r7, r3, r3
    cmn r7, #0x200000
    bhi 1f
    bx lr
1:  pop {r4, r5, r6, r7, lr}
    b.w nox_nan64
    .size nox_known64, . - nox_known64
    .popsection
    @ stack 20: __aeabi_ddiv
    .pushsection .text.__aeabi_ddiv, "ax", %progbits
    .global __aeabi_ddiv
    .thumb_func
__aeabi_ddiv:
    push {r4, r5, r6, r7, lr}
    eor r12, r1, r3
    ubfx r4, r1, #20, #11
    ubfx r5, r3, #20, #11
    subs r4, #1
    subs r5, #1
    movw r6, #2045
    cmp r4, r6
    it ls
    cmpls r5, r6
    bhi 5f
    @ the significands n and d, n doubled if it is the smaller; the
    @ exponent in r4, with the sign below it
1:  subs r4, r4, r5
    addw r4, r4, #1022
    ubfx r1, r1, #0, #20
    orr r1, r1, #0x100000
    ubfx r3, r3, #0, #20
    orr r3, r3, #0x100000
    cmp r1, r3
    it eq
    cmpeq r0, r2
    bhs 2f
    adds r0, r0, r0
    adcs r1, r1
    subs r4, #1
2:  lsls r4, r4, #1
    orr r4, r4, r12, lsr #31
    @ x = 2^84 / d or a little less: y from the upper 16 bits of d, then
    @ y * (2 - y * d), which has twice as many bits right
    lsls r5, r3, #11
    orr r5, r5, r2, lsr #21
    lsrs r6, r5, #16
    adds r6, #1
    mov r7, #-1
    udiv r6, r7, r6
    umull r7, lr, r6, r5
    negs r7, r7
    sbc lr, lr, lr, lsl #1
    lsrs r7, r7, #16
    orr r7, r7, lr, lsl #16
    umull r7, lr, r6, r7
    add r6, r6, lr
    lsls r6, r6, #15
    add r6, r6, r7, lsr #17
    subs r6, #2
    @ q = n * x, about 2^30 n / d, and what is left: 2^30 n - q * d
    lsls r5, r1, #10
    orr r5, r5, r0, lsr #22
    umull r7, r5, r5, r6
    umull r7, lr, r5, r2
    mla lr, r5, r3, lr
    lsls r1, r1, #30
    orr r1, r1, r0, lsr #2
    lsls r0, r0, #30
    subs r0, r0, r7
    sbc r1, r1, lr
    @ of that, 27 bits more the same way
    lsrs r7, r0, #25
    orr r7, r7, r1, lsl #7
    umull r12, r7, r7, r6
    umull r12, lr, r7, r2
    mla lr, r7, r3, lr
    lsls r1, r1, #27
    orr r1, r1, r0, lsr #5
    lsls r0, r0, #27
    subs r0, r0, r12
    sbc r1, r1, lr
    @ each was a little too small
3:  cmp r1, r3
    it eq
    cmpeq r0, r2
    blo 4f
    subs r0, r0, r2
    sbcs r1, r3
    adds r7, #1
    b 3b
    @ 58 bits of quotient: five too many
4:  orrs r0, r1
    adds r7, r7, r5, lsl #27
    lsr r5, r5, #5
    adc r5, r5, #0
    lsls r6, r7, #27
    cmp r0, #0
    it ne
    orrne r6, r6, #1
    lsrs r0, r7, #5
    orr r0, r0, r5, lsl #27
    lsrs r1, r5, #5
    lsl r12, r4, #31
    asrs r4, r4, #1
    b.w nox_pack64
    @ one is 0, below the normal numbers, infinite or a NaN
5:  movw r6, #2046
    cmp r4, r6
    it ne
    cmpne r5, r6
    beq 6f
    orrs r6, r0, r1, lsl #1
    orrs r7, r2, r3, lsl #1
    beq 7f
    cbz r6, 10f
    bl nox_up64
    b 1b
6:  bl nox_known64
    cmp r6, r7
    beq 9f
    bhi 8f
10: and r1, r12, #0x80000000
    movs r0, #0
    pop {r4, r5, r6, r7, pc}
    @ by 0
7:  cbz r6, 9f
8:  and r1, r12, #0x80000000
    orr r1, r1, #0x7F000000
    orr r1, r1, #0xF00000
    movs r0, #0
    pop {r4, r5, r6, r7, pc}
    @ 0 / 0, or infinite / infinite: r0 and the lower half of r1 are 0
9:  movt r1, #0x7FF8
    pop {r4, r5, r6, r7, pc}
    .size __aeabi_ddiv, . - __aeabi_ddiv
    .popsection
    @ How r1:r0 and r3:r2 compare, as the flags after `cmp` have it for
    @ numbers without a sign. If one is a NaN, 0 is returned to who called
    @ the procedure that asks, which has pushed r4 and lr.
    @ stack 8: __aeabi_dcmpeq __aeabi_dcmplt __aeabi_dcmple __aeabi_dcmpge __aeabi_dcmpgt
    .pushsection .text.nox_cmp64, "ax", %progbits
    .global nox_cmp64
    .hidden nox_cmp64
    .thumb_func
nox_cmp64:
    cmp r0, #1
    adcs r4, r1, r1
    cmn r4, #0x200000
    bhi 3f
    cmp r2, #1
    adcs r12, r3, r3
    cmn r12, #0x200000
    bhi 3f
    orrs r4, r4, r12
    beq 2f
    orrs r4, r1, r3
    bmi 1f
    cmp r1, r3
    it eq
    cmpeq r0, r2
    bx lr
1:  cmp r3, r1
    it eq
    cmpeq r2, r0
    bx lr
2:  cmp r4, r4
    bx lr
3:  movs r0, #0
    pop {r4, pc}
    .size nox_cmp64, . - nox_cmp64
    .popsection
    .macro compared64 name, yes, no
    .pushsection .text.__aeabi_dcmp\name, "ax", %progbits
    .global __aeabi_dcmp\name
    .thumb_func
__aeabi_dcmp\name:
    push {r4, lr}
    bl nox_cmp64
    ite \yes
    mov\yes r0, #1
    mov\no r0, #0
    pop {r4, pc}
    .size __aeabi_dcmp\name, . - __aeabi_dcmp\name
    .popsection
    .endm
    compared64 eq, eq, ne
    compared64 lt, lo, hs
    compared64 le, ls, hi
    compared64 ge, hs, lo
    compared64 gt, hi, ls
    @ stack 0: __aeabi_dcmpun
    .pushsection .text.__aeabi_dcmpun, "ax", %progbits
    .global __aeabi_dcmpun
    .thumb_func
__aeabi_dcmpun:
    cmp r0, #1
    adcs r12, r1, r1
    cmn r12, #0x200000
    bhi 1f
    cmp r2, #1
    adcs r12, r3, r3
    cmn r12, #0x200000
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
    .global __aeabi_i2d
    .thumb_func
__aeabi_i2d:
    ands r1, r0, #0x80000000
    it ne
    rsbne r0, r0, #0
    b 1f
    .global __aeabi_ui2d
    .thumb_func
__aeabi_ui2d:
    movs r1, #0
1:  cbz r0, 2f
    clz r2, r0
    lsls r0, r2
    movw r3, #1053
    subs r3, r3, r2
    orr r1, r1, r3, lsl #20
    add r1, r1, r0, lsr #11
    lsls r0, r0, #21
2:  bx lr
    .size __aeabi_i2d, . - __aeabi_i2d
    .popsection
    @ stack 20: __aeabi_l2d __aeabi_ul2d
    .pushsection .text.__aeabi_l2d, "ax", %progbits
    .global __aeabi_l2d
    .thumb_func
__aeabi_l2d:
    ands r12, r1, #0x80000000
    beq 1f
    negs r0, r0
    sbc r1, r1, r1, lsl #1
    b 1f
    .global __aeabi_ul2d
    .thumb_func
__aeabi_ul2d:
    mov r12, #0
1:  orrs r2, r0, r1
    it eq
    bxeq lr
    push {r4, r5, r6, r7, lr}
    movw r4, #1085
    cbnz r1, 2f
    mov r1, r0
    movs r0, #0
    subs r4, #32
2:  clz r2, r1
    subs r4, r4, r2
    rsb r3, r2, #32
    lsls r1, r2
    lsr r3, r0, r3
    orrs r1, r3
    lsls r0, r2
    lsls r6, r0, #21
    lsrs r0, r0, #11
    orr r0, r0, r1, lsl #21
    lsrs r1, r1, #11
    b.w nox_pack64
    .size __aeabi_l2d, . - __aeabi_l2d
    .popsection
    @ stack 0: __aeabi_f2d
    .pushsection .text.__aeabi_f2d, "ax", %progbits
    .global __aeabi_f2d
    .thumb_func
__aeabi_f2d:
    lsls r2, r0, #1
    and r3, r0, #0x80000000
    lsrs r1, r2, #4
    cmp r2, #0x1000000
    blo 2f
    add r1, r1, #0x38000000
    cmp r2, #0xFF000000
    bhs 1f
    orrs r1, r3
    lsls r0, r0, #29
    bx lr
1:  it hi
    orrhi r1, r1, #0x80000
    add r1, r1, #0x38000000
    orrs r1, r3
    lsls r0, r0, #29
    bx lr
2:  mov r1, r3
    cbz r2, 3f
    clz r3, r2
    lsls r2, r3
    rsb r3, r3, #0x380
    adds r3, #7
    orr r1, r1, r3, lsl #20
    add r1, r1, r2, lsr #11
3:  lsls r0, r2, #21
    bx lr
    .size __aeabi_f2d, . - __aeabi_f2d
    .popsection
    @ stack 0: __aeabi_d2f
    .pushsection .text.__aeabi_d2f, "ax", %progbits
    .global __aeabi_d2f
    .thumb_func
__aeabi_d2f:
    mov r12, r1
    ubfx r2, r1, #20, #11
    movw r3, #2047
    cmp r2, r3
    beq 1f
    subw r2, r2, #897
    cmn r2, #32
    it lt
    mvnlt r2, #31
    lsls r1, r1, #11
    orr r1, r1, #0x80000000
    orr r1, r1, r0, lsr #21
    lsls r0, r0, #11
    it ne
    orrne r1, r1, #1
    mov r0, r1
    b.w nox_pack32
1:  lsls r2, r1, #11
    orr r2, r2, r0, lsr #21
    lsrs r2, r2, #8
    orrs r0, r0, r1, lsl #12
    it ne
    orrne r2, r2, #0x400000
    and r0, r12, #0x80000000
    orr r0, r0, #0x7F800000
    orrs r0, r2
    bx lr
    .size __aeabi_d2f, . - __aeabi_d2f
    .popsection
    @ To integers, cut toward zero; one out of range gives the nearest there
    @ is, a NaN 0.
    @ stack 0: __aeabi_d2iz
    .pushsection .text.__aeabi_d2iz, "ax", %progbits
    .global __aeabi_d2iz
    .thumb_func
__aeabi_d2iz:
    ubfx r2, r1, #20, #11
    movw r3, #1054
    subs r2, r3, r2
    ble 2f
    cmp r2, #31
    bhi 1f
    lsls r3, r1, #11
    orr r3, r3, #0x80000000
    orr r3, r3, r0, lsr #21
    lsr r0, r3, r2
    cmp r1, #0
    it mi
    rsbmi r0, r0, #0
    bx lr
1:  movs r0, #0
    bx lr
2:  cmp r0, #1
    adcs r3, r1, r1
    cmn r3, #0x200000
    bhi 1b
    mvn r3, #0x80000000
    eor r0, r3, r1, asr #31
    bx lr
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
    movw r3, #1054
    subs r2, r3, r2
    blt 2f
    cmp r2, #31
    bhi 1f
    lsls r3, r1, #11
    orr r3, r3, #0x80000000
    orr r3, r3, r0, lsr #21
    lsr r0, r3, r2
    bx lr
1:  movs r0, #0
    bx lr
2:  cmp r0, #1
    adcs r3, r1, r1
    cmn r3, #0x200000
    bhi 1b
    mov r0, #-1
    bx lr
    .size __aeabi_d2uiz, . - __aeabi_d2uiz
    .popsection
    @ (r1:r0 without its sign, below 2^64)
    .pushsection .text.nox_whole64, "ax", %progbits
    .global nox_whole64
    .hidden nox_whole64
    .thumb_func
nox_whole64:
    movw r3, #1086
    subs r2, r3, r2
    cmp r2, #63
    bhi 1f
    lsls r1, r1, #11
    orr r1, r1, #0x80000000
    orr r1, r1, r0, lsr #21
    lsls r0, r0, #11
    lsrs r0, r2
    rsb r3, r2, #32
    lsl r3, r1, r3
    orrs r0, r3
    sub r3, r2, #32
    lsr r3, r1, r3
    orrs r0, r3
    lsrs r1, r2
    bx lr
1:  movs r0, #0
    movs r1, #0
    bx lr
    .size nox_whole64, . - nox_whole64
    .popsection
    @ stack 0: __aeabi_d2ulz
    .pushsection .text.__aeabi_d2ulz, "ax", %progbits
    .global __aeabi_d2ulz
    .thumb_func
__aeabi_d2ulz:
    cmp r1, #0
    bmi 1f
    lsrs r2, r1, #20
    cmp.w r2, #1088
    bhs 3f
    movw r3, #1086
    cmp r2, r3
    bls.w nox_whole64
2:  mov r0, #-1
    mov r1, #-1
    bx lr
3:  cmp r0, #1
    adcs r3, r1, r1
    cmn r3, #0x200000
    bls 2b
1:  movs r0, #0
    movs r1, #0
    bx lr
    .size __aeabi_d2ulz, . - __aeabi_d2ulz
    .popsection
    @ stack 8: __aeabi_d2lz
    .pushsection .text.__aeabi_d2lz, "ax", %progbits
    .global __aeabi_d2lz
    .thumb_func
__aeabi_d2lz:
    ubfx r2, r1, #20, #11
    movw r3, #1086
    cmp r2, r3
    bhs 2f
    cmp r1, #0
    bpl.w nox_whole64
    push {r3, lr}
    bl nox_whole64
    negs r0, r0
    sbc r1, r1, r1, lsl #1
    pop {r3, pc}
2:  cmp r0, #1
    adcs r3, r1, r1
    cmn r3, #0x200000
    bhi 3f
    mvn r0, r1, asr #31
    eor r1, r0, #0x80000000
    bx lr
3:  movs r0, #0
    movs r1, #0
    bx lr
    .size __aeabi_d2lz, . - __aeabi_d2lz
    .popsection
