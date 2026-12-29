    .syntax unified
    .thumb
    @ f32 arithmetic for a Cortex-M that divides (ARMv7-M and up) but has no
    @ registers for floats: the bits of each in r0 and r1, those of the
    @ result in r0. Rounded to nearest, ties to even. Each part is in a
    @ section of its own.
    @
    @ An exponent counts as it is stored; "up" one is one less, because the
    @ highest bit of the significand, which isn't stored, is added to it.
    @
    @ The significand in r0, its highest bit in bit 31 (bit 0 also stands for
    @ any bits lost below it), exponent r2 (up one), the sign in bit 31 of
    @ r12: rounded and put together.
    .pushsection .text.nox_pack32, "ax", %progbits
    .global nox_pack32
    .hidden nox_pack32
    .thumb_func
nox_pack32:
    and r12, r12, #0x80000000
    cmp r2, #254
    bhs 3f
1:  lsls r3, r0, #25
    lsr r0, r0, #8
    adc r0, r0, r2, lsl #23
    bne 2f
    it cs
    biccs r0, r0, #1
2:  orr r0, r0, r12
    bx lr
3:  blt 4f
    orr r0, r12, #0x7F800000
    bx lr
    @ below the normal numbers: fewer bits, by as many as r2 is below 0
4:  negs r2, r2
    rsb r3, r2, #32
    lsls r3, r0, r3
    lsr r0, r0, r2
    it ne
    orrne r0, r0, #1
    movs r2, #0
    b 1b
    .size nox_pack32, . - nox_pack32
    .popsection
    @ The result of an operation on r0 and r1, at least one of them a NaN:
    @ that NaN, quiet; of two, a signaling one first, else the first.
    .pushsection .text.nox_nan32, "ax", %progbits
    .global nox_nan32
    .hidden nox_nan32
    .thumb_func
nox_nan32:
    lsls r2, r0, #1
    cmp r2, #0xFF000000
    bls 1f
    lsls r2, r0, #9
    bpl 2f
    lsls r2, r1, #1
    cmp r2, #0xFF000000
    bls 2f
    lsls r2, r1, #9
    bmi 2f
1:  mov r0, r1
2:  orr r0, r0, #0x400000
    bx lr
    .size nox_nan32, . - nox_nan32
    .popsection
    @ stack 0: __aeabi_fadd __aeabi_fsub __aeabi_frsub
    .pushsection .text.__aeabi_fadd, "ax", %progbits
    .global __aeabi_frsub
    .thumb_func
__aeabi_frsub:
    mov r3, r0
    mov r0, r1
    mov r1, r3
    .global __aeabi_fsub
    .thumb_func
__aeabi_fsub:
    mov r3, #0x80000000
    b 1f
    .global __aeabi_fadd
    .thumb_func
__aeabi_fadd:
    movs r3, #0
1:  eors r1, r3
    @ the larger first (bit 0 of r3: they changed places)
    lsls r2, r0, #1
    cmp r2, r1, lsl #1
    bhs 2f
    eors r0, r1
    eors r1, r0
    eors r0, r1
    lsls r2, r0, #1
    adds r3, #1
2:  cmp r2, #0xFF000000
    bhs 11f
    ubfx r12, r1, #23, #8
    cmp r12, #0
    beq 8f
    @ the significands from bit 31 on; the smaller one moves down by what
    @ its exponent is less (r2 has the sign above the exponent, which a
    @ shift doesn't see)
    lsrs r2, r0, #23
    sub r12, r2, r12
    teq r0, r1
    lsl r1, r1, #8
    orr r1, r1, #0x80000000
3:  lsl r0, r0, #8
    orr r0, r0, #0x80000000
    lsr r3, r1, r12
    rsb r12, r12, #32
    lsl r12, r1, r12
    sub r2, r2, #1
    bmi 6f
    cmp r12, #0
    it ne
    orrne r3, r3, #1
    adds r0, r0, r3
    bcc 4f
    and r3, r0, #1
    orr r0, r3, r0, lsr #1
    orr r0, r0, #0x80000000
    adds r2, #1
    uxtb r3, r2
    cmp r3, #254
    beq 7f
4:  lsls r3, r0, #25
    lsr r0, r0, #8
    adc r0, r0, r2, lsl #23
    bne 5f
    it cs
    biccs r0, r0, #1
5:  bx lr
    @ different signs
6:  cmp r12, #0
    it ne
    orrne r3, r3, #1
    subs r0, r0, r3
    beq 5b
    clz r3, r0
    uxtb r12, r2
    lsls r0, r3
    subs r2, r2, r3
    cmp r12, r3
    bhs 4b
    @ below the normal numbers, where the difference is exact
    sub r3, r3, r12
    lsrs r0, r3
    lsrs r0, r0, #8
    add r2, r2, r3
    orr r0, r0, r2, lsl #23
    bx lr
    @ too large
7:  lsrs r2, r2, #8
    lsls r0, r2, #31
    orr r0, r0, #0x7F800000
    bx lr
    @ the smaller one is 0 or below the normal numbers
8:  lsls r3, r1, #1
    bne 9f
    cbnz r2, 13f
    ands r0, r1
13: bx lr
9:  lsrs r3, r2, #24
    beq 10f
    lsrs r2, r0, #23
    sub r12, r2, #1
    teq r0, r1
    lsl r1, r1, #8
    b 3b
    @ both are below: the carry is right as it is
10: teq r0, r1
    bic r1, r1, #0x80000000
    itt pl
    addpl r0, r0, r1
    bxpl lr
    subs r0, r0, r1
    lsls r1, r0, #1
    it eq
    moveq r0, #0
    bx lr
    @ the larger one is infinite or a NaN
11: bne 12f
    eors r1, r0
    cmp r1, #0x80000000
    it eq
    movteq r0, #0x7FC0
    bx lr
    @ (the two as they were passed)
12: lsrs r2, r3, #1
    bcc 14f
    eors r0, r1
    eors r1, r0
    eors r0, r1
14: bic r3, r3, #1
    eors r1, r3
    b.w nox_nan32
    .size __aeabi_fadd, . - __aeabi_fadd
    .popsection
    @ stack 0: __aeabi_fmul
    .pushsection .text.__aeabi_fmul, "ax", %progbits
    .global __aeabi_fmul
    .thumb_func
__aeabi_fmul:
    eor r12, r0, r1
    ubfx r2, r0, #23, #8
    ubfx r3, r1, #23, #8
    subs r2, #1
    subs r3, #1
    cmp r2, #253
    it ls
    cmpls r3, #253
    bhi 3f
1:  add r2, r3
    lsls r0, r0, #8
    orr r0, r0, #0x80000000
    lsls r1, r1, #8
    orr r1, r1, #0x80000000
    umull r1, r0, r0, r1
    cmp r0, #0
    bmi 2f
    adds r1, r1, r1
    adcs r0, r0
    subs r2, #1
2:  subs r2, #125
    cmp r1, #0
    it ne
    orrne r0, r0, #1
    b.w nox_pack32
    @ one is 0, below the normal numbers, infinite or a NaN
3:  cmp r2, #254
    it ne
    cmpne r3, #254
    beq 6f
    bic r1, r1, #0x80000000
    bics r0, r0, #0x80000000
    it ne
    cmpne r1, #0
    beq 5f
    cmp r2, #0
    bpl 4f
    clz r2, r0
    subs r2, #8
    lsls r0, r2
    negs r2, r2
4:  cmp r3, #0
    bpl 1b
    clz r3, r1
    subs r3, #8
    lsls r1, r3
    negs r3, r3
    b 1b
5:  and r0, r12, #0x80000000
    bx lr
6:  lsls r2, r0, #1
    lsls r3, r1, #1
    cmp r2, #0xFF000000
    it ls
    cmpls r3, #0xFF000000
    bhi 7f
    cmp r2, #0
    it ne
    cmpne r3, #0
    beq 8f
    and r0, r12, #0x80000000
    orr r0, r0, #0x7F800000
    bx lr
7:  b.w nox_nan32
    @ infinite times 0: the lower half of r0 is 0
8:  movt r0, #0x7FC0
    bx lr
    .size __aeabi_fmul, . - __aeabi_fmul
    .popsection
    @ stack 4: __aeabi_fdiv
    .pushsection .text.__aeabi_fdiv, "ax", %progbits
    .global __aeabi_fdiv
    .thumb_func
__aeabi_fdiv:
    eor r12, r0, r1
    ubfx r2, r0, #23, #8
    ubfx r3, r1, #23, #8
    subs r2, #1
    subs r3, #1
    cmp r2, #253
    it ls
    cmpls r3, #253
    bhi 3f
1:  subs r2, r2, r3
    adds r2, #126
    @ the significands, the first one doubled if it is the smaller: then
    @ the quotient has 32 bits, of which each division makes eight (what
    @ is left then is 0 if what was left before the last was)
    ubfx r0, r0, #0, #23
    orr r0, r0, #0x800000
    ubfx r1, r1, #0, #23
    orr r1, r1, #0x800000
    cmp r0, r1
    itt lo
    lsllo r0, r0, #1
    sublo r2, r2, #1
    push {r4}
    lsls r0, r0, #7
    udiv r3, r0, r1
    mls r0, r3, r1, r0
    .rept 3
    lsls r0, r0, #8
    udiv r4, r0, r1
    mls r0, r4, r1, r0
    orr r3, r4, r3, lsl #8
    .endr
    it ne
    orrne r3, r3, #1
    mov r0, r3
    pop {r4}
    b.w nox_pack32
    @ one is 0, below the normal numbers, infinite or a NaN
3:  cmp r2, #254
    it ne
    cmpne r3, #254
    beq 6f
    bic r1, r1, #0x80000000
    bic r0, r0, #0x80000000
    cbz r1, 7f
    cbz r0, 5f
    cmp r2, #0
    bpl 4f
    clz r2, r0
    subs r2, #8
    lsls r0, r2
    negs r2, r2
4:  cmp r3, #0
    bpl 1b
    clz r3, r1
    subs r3, #8
    lsls r1, r3
    negs r3, r3
    b 1b
5:  and r0, r12, #0x80000000
    bx lr
6:  lsls r2, r0, #1
    lsls r3, r1, #1
    cmp r2, #0xFF000000
    it ls
    cmpls r3, #0xFF000000
    bhi 9f
    cmp r2, r3
    beq 8f
    bhi 10f
    b 5b
7:  cbz r0, 8f
10: and r0, r12, #0x80000000
    orr r0, r0, #0x7F800000
    bx lr
    @ 0 / 0, or infinite / infinite: the lower half of r0 is 0
8:  movt r0, #0x7FC0
    bx lr
9:  b.w nox_nan32
    .size __aeabi_fdiv, . - __aeabi_fdiv
    .popsection
    @ How r0 and r1 compare, as the flags after `cmp` have it for numbers
    @ without a sign. If one is a NaN, 0 is returned to who called the
    @ procedure that asks, which has pushed r3 and lr.
    @ stack 8: __aeabi_fcmpeq __aeabi_fcmplt __aeabi_fcmple __aeabi_fcmpge __aeabi_fcmpgt
    .pushsection .text.nox_cmp32, "ax", %progbits
    .global nox_cmp32
    .hidden nox_cmp32
    .thumb_func
nox_cmp32:
    lsls r2, r0, #1
    cmp r2, #0xFF000000
    bhi 3f
    lsls r3, r1, #1
    cmp r3, #0xFF000000
    bhi 3f
    orrs r2, r3
    beq 2f
    orrs r2, r0, r1
    bmi 1f
    cmp r0, r1
    bx lr
1:  cmp r1, r0
    bx lr
2:  cmp r2, r2
    bx lr
3:  movs r0, #0
    pop {r3, pc}
    .size nox_cmp32, . - nox_cmp32
    .popsection
    .macro compared32 name, yes, no
    .pushsection .text.__aeabi_fcmp\name, "ax", %progbits
    .global __aeabi_fcmp\name
    .thumb_func
__aeabi_fcmp\name:
    push {r3, lr}
    bl nox_cmp32
    ite \yes
    mov\yes r0, #1
    mov\no r0, #0
    pop {r3, pc}
    .size __aeabi_fcmp\name, . - __aeabi_fcmp\name
    .popsection
    .endm
    compared32 eq, eq, ne
    compared32 lt, lo, hs
    compared32 le, ls, hi
    compared32 ge, hs, lo
    compared32 gt, hi, ls
    @ stack 0: __aeabi_fcmpun
    .pushsection .text.__aeabi_fcmpun, "ax", %progbits
    .global __aeabi_fcmpun
    .thumb_func
__aeabi_fcmpun:
    lsls r2, r0, #1
    lsls r3, r1, #1
    movs r0, #0
    cmp r2, #0xFF000000
    it ls
    cmpls r3, #0xFF000000
    it hi
    movhi r0, #1
    bx lr
    .size __aeabi_fcmpun, . - __aeabi_fcmpun
    .popsection
    @ From integers.
    @ stack 0: __aeabi_i2f __aeabi_ui2f
    .pushsection .text.__aeabi_i2f, "ax", %progbits
    .global __aeabi_i2f
    .thumb_func
__aeabi_i2f:
    mov r12, r0
    cmp r0, #0
    it mi
    rsbmi r0, r0, #0
    b 1f
    .global __aeabi_ui2f
    .thumb_func
__aeabi_ui2f:
    mov r12, #0
1:  cbz r0, 2f
    clz r3, r0
    lsls r0, r3
    rsb r2, r3, #157
    b.w nox_pack32
2:  bx lr
    .size __aeabi_i2f, . - __aeabi_i2f
    .popsection
    @ stack 0: __aeabi_l2f __aeabi_ul2f
    .pushsection .text.__aeabi_l2f, "ax", %progbits
    .global __aeabi_l2f
    .thumb_func
__aeabi_l2f:
    ands r12, r1, #0x80000000
    beq 1f
    negs r0, r0
    sbc r1, r1, r1, lsl #1
    b 1f
    .global __aeabi_ul2f
    .thumb_func
__aeabi_ul2f:
    mov r12, #0
1:  movs r2, #157
    cbz r1, 2f
    @ (64 bits: the lower half's below the upper one's)
    clz r3, r1
    lsls r1, r3
    rsb r2, r3, #32
    lsr r2, r0, r2
    orrs r1, r2
    lsls r0, r3
    it ne
    orrne r1, r1, #1
    mov r0, r1
    rsb r2, r3, #189
    b.w nox_pack32
2:  cbz r0, 3f
    clz r3, r0
    lsls r0, r3
    subs r2, r2, r3
    b.w nox_pack32
3:  bx lr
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
    rsbs r2, r2, #158
    ble 2f
    lsls r3, r0, #8
    orr r3, r3, #0x80000000
    lsrs r3, r2
    cmp r0, #0
    ite mi
    rsbmi r0, r3, #0
    movpl r0, r3
    bx lr
1:  movs r0, #0
    bx lr
2:  cmp r3, #0xFF000000
    bhi 1b
    mvn r3, #0x80000000
    eor r0, r3, r0, asr #31
    bx lr
    .size __aeabi_f2iz, . - __aeabi_f2iz
    .popsection
    @ stack 0: __aeabi_f2uiz
    .pushsection .text.__aeabi_f2uiz, "ax", %progbits
    .global __aeabi_f2uiz
    .thumb_func
__aeabi_f2uiz:
    lsls r3, r0, #1
    bcs 1f
    lsrs r2, r3, #24
    rsbs r2, r2, #158
    blt 2f
    lsls r0, r0, #8
    orr r0, r0, #0x80000000
    lsrs r0, r2
    bx lr
1:  movs r0, #0
    bx lr
2:  cmp r3, #0xFF000000
    bhi 1b
    mov r0, #-1
    bx lr
    .size __aeabi_f2uiz, . - __aeabi_f2uiz
    .popsection
    @ stack 0: __aeabi_f2ulz
    .pushsection .text.__aeabi_f2ulz, "ax", %progbits
    .global __aeabi_f2ulz
    .thumb_func
__aeabi_f2ulz:
    lsls r3, r0, #1
    bcs 1f
    lsrs r2, r3, #24
    rsbs r2, r2, #190
    blt 2f
    lsls r0, r0, #8
    orr r3, r0, #0x80000000
    lsr r1, r3, r2
    subs r2, #32
    lsr r0, r3, r2
    negs r2, r2
    lsls r3, r2
    orrs r0, r3
    bx lr
1:  movs r0, #0
    movs r1, #0
    bx lr
2:  cmp r3, #0xFF000000
    bhi 1b
    mov r0, #-1
    mov r1, #-1
    bx lr
    .size __aeabi_f2ulz, . - __aeabi_f2ulz
    .popsection
    @ stack 0: __aeabi_f2lz
    .pushsection .text.__aeabi_f2lz, "ax", %progbits
    .global __aeabi_f2lz
    .thumb_func
__aeabi_f2lz:
    lsls r3, r0, #1
    lsrs r2, r3, #24
    rsbs r2, r2, #190
    ble 2f
    mov r12, r0
    lsls r0, r0, #8
    orr r3, r0, #0x80000000
    lsr r1, r3, r2
    subs r2, #32
    lsr r0, r3, r2
    negs r2, r2
    lsls r3, r2
    orrs r0, r3
    cmp r12, #0
    bpl 1f
    negs r0, r0
    sbc r1, r1, r1, lsl #1
1:  bx lr
2:  cmp r3, #0xFF000000
    ite hi
    movhi r2, #0
    mvnls r2, r0, asr #31
    mov r0, r2
    mov r1, r2
    it ls
    eorls r1, r1, #0x80000000
    bx lr
    .size __aeabi_f2lz, . - __aeabi_f2lz
    .popsection
