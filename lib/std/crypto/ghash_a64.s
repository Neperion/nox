// GHASH with AArch64's products of polynomials: up to eight blocks times the
// powers of the key, then one reduction for all of them (aes_chip.nox `Hash`;
// ghash_x64.s says how the numbers are kept).
//
// %[table]: the sum so far; what x^128 is, less its 1
// %[powers], %[data]: %[left] blocks of 16 bytes (1 or more)
	.arch_extension crypto
	ldp q0, q16, [%[table]]
1:
	mov %[at], #8
	cmp %[left], %[at]
	csel %[at], %[left], %[at], lo
	sub %[left], %[left], %[at]
	add %[power], %[powers], %[at], lsl #5
	movi v1.16b, #0
	movi v2.16b, #0
	movi v3.16b, #0
2:
	ldr q4, [%[data]], #16
	ldp q5, q6, [%[power], #-32]!
	rev64 v4.16b, v4.16b
	ext v4.16b, v4.16b, v4.16b, #8
	eor v4.16b, v4.16b, v0.16b
	movi v0.16b, #0
	ext v7.16b, v4.16b, v4.16b, #8
	eor v7.16b, v7.16b, v4.16b
	pmull v17.1q, v4.1d, v5.1d
	pmull v7.1q, v7.1d, v6.1d
	pmull2 v18.1q, v4.2d, v5.2d
	eor v1.16b, v1.16b, v17.16b
	eor v2.16b, v2.16b, v7.16b
	eor v3.16b, v3.16b, v18.16b
	subs %[at], %[at], #1
	b.ne 2b
	// the products of the halves' sums, less the others, belong in the middle
	eor v2.16b, v2.16b, v1.16b
	eor v2.16b, v2.16b, v3.16b
	movi v7.16b, #0
	ext v4.16b, v7.16b, v2.16b, #8
	ext v2.16b, v2.16b, v7.16b, #8
	eor v1.16b, v1.16b, v4.16b
	eor v3.16b, v3.16b, v2.16b
	// the low 128 bits are x^128 and up: 64 of them at a time go into the rest
	pmull v4.1q, v1.1d, v16.1d
	ext v1.16b, v1.16b, v1.16b, #8
	eor v1.16b, v1.16b, v4.16b
	pmull v4.1q, v1.1d, v16.1d
	ext v0.16b, v1.16b, v1.16b, #8
	eor v0.16b, v0.16b, v4.16b
	eor v0.16b, v0.16b, v3.16b
	cbnz %[left], 1b
	str q0, [%[table]]
