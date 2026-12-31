# SHA-256 with x86-64's instructions for it (sha256_chip.nox).
#
# %[state]: the eight words; %[k]: the 64 constants; %[order]: a mask that
# turns the bytes of each word around; %[data]: %[left] times 64 bytes
	movdqu (%[state]), %xmm7
	movdqu 16(%[state]), %xmm2
	movdqu (%[order]), %xmm8
	# the instructions keep the words as a b e f and c d g h
	pshufd $0xb1, %xmm7, %xmm7
	pshufd $0x1b, %xmm2, %xmm2
	movdqa %xmm7, %xmm1
	palignr $8, %xmm2, %xmm1
	pblendw $0xf0, %xmm7, %xmm2
1:
	movdqa %xmm1, %xmm9
	movdqa %xmm2, %xmm10
	movdqu (%[data]), %xmm3
	movdqu 16(%[data]), %xmm4
	movdqu 32(%[data]), %xmm5
	movdqu 48(%[data]), %xmm6
	pshufb %xmm8, %xmm3
	pshufb %xmm8, %xmm4
	pshufb %xmm8, %xmm5
	pshufb %xmm8, %xmm6
	# four rounds with each four words of the message
	movdqu (%[k]), %xmm0
	paddd %xmm3, %xmm0
	sha256rnds2 %xmm0, %xmm1, %xmm2
	pshufd $0x0e, %xmm0, %xmm0
	sha256rnds2 %xmm0, %xmm2, %xmm1
	movdqu 16(%[k]), %xmm0
	paddd %xmm4, %xmm0
	sha256rnds2 %xmm0, %xmm1, %xmm2
	pshufd $0x0e, %xmm0, %xmm0
	sha256rnds2 %xmm0, %xmm2, %xmm1
	movdqu 32(%[k]), %xmm0
	paddd %xmm5, %xmm0
	sha256rnds2 %xmm0, %xmm1, %xmm2
	pshufd $0x0e, %xmm0, %xmm0
	sha256rnds2 %xmm0, %xmm2, %xmm1
	movdqu 48(%[k]), %xmm0
	paddd %xmm6, %xmm0
	sha256rnds2 %xmm0, %xmm1, %xmm2
	pshufd $0x0e, %xmm0, %xmm0
	sha256rnds2 %xmm0, %xmm2, %xmm1
	mov $64, %[at]
2:
	# the next four words from the last sixteen (xmm3 to xmm6)
	movdqa %xmm6, %xmm7
	palignr $4, %xmm5, %xmm7
	sha256msg1 %xmm4, %xmm3
	paddd %xmm7, %xmm3
	sha256msg2 %xmm6, %xmm3
	movdqu (%[k],%[at]), %xmm0
	paddd %xmm3, %xmm0
	sha256rnds2 %xmm0, %xmm1, %xmm2
	pshufd $0x0e, %xmm0, %xmm0
	sha256rnds2 %xmm0, %xmm2, %xmm1
	movdqa %xmm3, %xmm7
	movdqa %xmm4, %xmm3
	movdqa %xmm5, %xmm4
	movdqa %xmm6, %xmm5
	movdqa %xmm7, %xmm6
	add $16, %[at]
	cmp $256, %[at]
	jne 2b
	paddd %xmm9, %xmm1
	paddd %xmm10, %xmm2
	add $64, %[data]
	dec %[left]
	jnz 1b
	pshufd $0x1b, %xmm1, %xmm7
	pshufd $0xb1, %xmm2, %xmm2
	movdqa %xmm7, %xmm1
	pblendw $0xf0, %xmm2, %xmm1
	palignr $8, %xmm7, %xmm2
	movdqu %xmm1, (%[state])
	movdqu %xmm2, 16(%[state])
