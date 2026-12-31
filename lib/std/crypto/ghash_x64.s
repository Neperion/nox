# GHASH with x86-64's products of polynomials: up to eight blocks times the
# powers of the key, then one reduction for all of them (aes_chip.nox `Hash`).
#
# A block's bytes from the last to the first are a number whose highest bit is
# the polynomial's lowest; a power of the key is kept times x^-1, so that a
# product of two is where a number of 256 bits has it. The powers: 32 bytes
# each, the first is the key's, with the sum of its halves after it.
#
# %[table]: the sum so far; the order of bytes; what x^128 is, less its 1
# %[powers], %[data]: %[left] blocks of 16 bytes (1 or more)
	movdqu (%[table]), %xmm0
	movdqu 16(%[table]), %xmm8
	movdqu 32(%[table]), %xmm9
1:
	mov $8, %[at]
	cmp %[at], %[left]
	cmovb %[left], %[at]
	sub %[at], %[left]
	shl $5, %[at]
	pxor %xmm1, %xmm1
	pxor %xmm2, %xmm2
	pxor %xmm3, %xmm3
2:
	movdqu (%[data]), %xmm4
	pshufb %xmm8, %xmm4
	pxor %xmm0, %xmm4
	pxor %xmm0, %xmm0
	movdqu -32(%[powers],%[at]), %xmm5
	movdqu -16(%[powers],%[at]), %xmm6
	movdqa %xmm4, %xmm7
	pclmulqdq $0x00, %xmm5, %xmm7
	pxor %xmm7, %xmm1
	pshufd $0x4e, %xmm4, %xmm7
	pxor %xmm4, %xmm7
	pclmulqdq $0x00, %xmm6, %xmm7
	pxor %xmm7, %xmm2
	pclmulqdq $0x11, %xmm5, %xmm4
	pxor %xmm4, %xmm3
	add $16, %[data]
	sub $32, %[at]
	jnz 2b
	# the products of the halves' sums, less the others, belong in the middle
	pxor %xmm1, %xmm2
	pxor %xmm3, %xmm2
	pxor %xmm4, %xmm4
	pxor %xmm5, %xmm5
	punpcklqdq %xmm2, %xmm4
	punpckhqdq %xmm5, %xmm2
	pxor %xmm4, %xmm1
	pxor %xmm2, %xmm3
	# the low 128 bits are x^128 and up: 64 of them at a time go into the rest
	movdqa %xmm1, %xmm4
	pclmulqdq $0x00, %xmm9, %xmm4
	pshufd $0x4e, %xmm1, %xmm1
	pxor %xmm4, %xmm1
	movdqa %xmm1, %xmm4
	pclmulqdq $0x00, %xmm9, %xmm4
	pshufd $0x4e, %xmm1, %xmm0
	pxor %xmm4, %xmm0
	pxor %xmm3, %xmm0
	test %[left], %[left]
	jnz 1b
	movdqu %xmm0, (%[table])
