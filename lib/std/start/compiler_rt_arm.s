    .syntax unified
    .thumb
    .pushsection .text.__aeabi_uidivmod, "ax", %progbits
    .global __aeabi_uidivmod
    .thumb_func
__aeabi_uidivmod:
    push {r0, r1, r2, lr}
    mov r2, sp
    bl __udivmodsi4
    ldr r1, [sp]
    add sp, sp, #12
    pop {pc}
    .popsection
    .pushsection .text.__aeabi_idivmod, "ax", %progbits
    .global __aeabi_idivmod
    .thumb_func
__aeabi_idivmod:
    push {r0, r1, r2, lr}
    mov r2, sp
    bl __divmodsi4
    ldr r1, [sp]
    add sp, sp, #12
    pop {pc}
    .popsection
    .pushsection .text.__aeabi_uldivmod, "ax", %progbits
    .global __aeabi_uldivmod
    .thumb_func
__aeabi_uldivmod:
    push {r6, lr}
    sub sp, sp, #16
    add r6, sp, #8
    str r6, [sp]
    bl __udivmoddi4
    ldr r2, [sp, #8]
    ldr r3, [sp, #12]
    add sp, sp, #16
    pop {r6, pc}
    .popsection
    .pushsection .text.__aeabi_ldivmod, "ax", %progbits
    .global __aeabi_ldivmod
    .thumb_func
__aeabi_ldivmod:
    push {r6, lr}
    sub sp, sp, #16
    add r6, sp, #8
    str r6, [sp]
    bl __divmoddi4
    ldr r2, [sp, #8]
    ldr r3, [sp, #12]
    add sp, sp, #16
    pop {r6, pc}
    .popsection
