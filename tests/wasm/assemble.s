    .section .text.asm_floor,"",@
    .globl asm_floor
    .type asm_floor,@function
asm_floor:
    .functype asm_floor (f64) -> (f64)
    local.get 0
    f64.floor
    end_function

    .section .text.asm_ceil,"",@
    .globl asm_ceil
    .type asm_ceil,@function
asm_ceil:
    .functype asm_ceil (f64) -> (f64)
    local.get 0
    f64.ceil
    end_function
