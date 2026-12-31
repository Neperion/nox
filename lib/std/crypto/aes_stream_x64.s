# AES in counter mode with x86-64's instructions: eight blocks at a time, as
# one round takes the processor several steps and it can begin another each
# step (aes_chip.nox `Chip(K).stream`).
#
# %[keys]: the round keys, 16 bytes each; %[last]: how far the last one is
# %[table]: the counter block, its bytes from the last to the first; the order
#   that puts them back; 1 in its lowest 4 bytes
# %[from], %[to]: %[left] times 128 bytes
	movdqu (%[table]), %xmm9
	movdqu 16(%[table]), %xmm10
	movdqu 32(%[table]), %xmm11
1:
	movdqu (%[keys]), %xmm8
	movdqa %xmm9, %xmm0
	pshufb %xmm10, %xmm0
	paddd %xmm11, %xmm9
	pxor %xmm8, %xmm0
	movdqa %xmm9, %xmm1
	pshufb %xmm10, %xmm1
	paddd %xmm11, %xmm9
	pxor %xmm8, %xmm1
	movdqa %xmm9, %xmm2
	pshufb %xmm10, %xmm2
	paddd %xmm11, %xmm9
	pxor %xmm8, %xmm2
	movdqa %xmm9, %xmm3
	pshufb %xmm10, %xmm3
	paddd %xmm11, %xmm9
	pxor %xmm8, %xmm3
	movdqa %xmm9, %xmm4
	pshufb %xmm10, %xmm4
	paddd %xmm11, %xmm9
	pxor %xmm8, %xmm4
	movdqa %xmm9, %xmm5
	pshufb %xmm10, %xmm5
	paddd %xmm11, %xmm9
	pxor %xmm8, %xmm5
	movdqa %xmm9, %xmm6
	pshufb %xmm10, %xmm6
	paddd %xmm11, %xmm9
	pxor %xmm8, %xmm6
	movdqa %xmm9, %xmm7
	pshufb %xmm10, %xmm7
	paddd %xmm11, %xmm9
	pxor %xmm8, %xmm7
	mov $16, %[at]
2:
	movdqu (%[keys],%[at]), %xmm8
	aesenc %xmm8, %xmm0
	aesenc %xmm8, %xmm1
	aesenc %xmm8, %xmm2
	aesenc %xmm8, %xmm3
	aesenc %xmm8, %xmm4
	aesenc %xmm8, %xmm5
	aesenc %xmm8, %xmm6
	aesenc %xmm8, %xmm7
	add $16, %[at]
	cmp %[last], %[at]
	jne 2b
	movdqu (%[keys],%[at]), %xmm8
	aesenclast %xmm8, %xmm0
	aesenclast %xmm8, %xmm1
	aesenclast %xmm8, %xmm2
	aesenclast %xmm8, %xmm3
	aesenclast %xmm8, %xmm4
	aesenclast %xmm8, %xmm5
	aesenclast %xmm8, %xmm6
	aesenclast %xmm8, %xmm7
	movdqu (%[from]), %xmm8
	pxor %xmm8, %xmm0
	movdqu %xmm0, (%[to])
	movdqu 16(%[from]), %xmm8
	pxor %xmm8, %xmm1
	movdqu %xmm1, 16(%[to])
	movdqu 32(%[from]), %xmm8
	pxor %xmm8, %xmm2
	movdqu %xmm2, 32(%[to])
	movdqu 48(%[from]), %xmm8
	pxor %xmm8, %xmm3
	movdqu %xmm3, 48(%[to])
	movdqu 64(%[from]), %xmm8
	pxor %xmm8, %xmm4
	movdqu %xmm4, 64(%[to])
	movdqu 80(%[from]), %xmm8
	pxor %xmm8, %xmm5
	movdqu %xmm5, 80(%[to])
	movdqu 96(%[from]), %xmm8
	pxor %xmm8, %xmm6
	movdqu %xmm6, 96(%[to])
	movdqu 112(%[from]), %xmm8
	pxor %xmm8, %xmm7
	movdqu %xmm7, 112(%[to])
	add $128, %[from]
	add $128, %[to]
	dec %[left]
	jnz 1b
