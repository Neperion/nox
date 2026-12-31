# CRC-32 with x86-64's products of polynomials (crc32_chip.nox): 64 bytes at a
# time, then 16, then what is left of them. (After V. Gopal and others, "Fast
# CRC Computation for Generic Polynomials Using PCLMULQDQ Instruction".)
#
# %[crc]: what is summed so far, and then with the bytes; %[k]: the
# constants; %[data]: %[left] bytes, some times 16, 64 at least
	movdqu (%[data]), %xmm1
	movdqu 16(%[data]), %xmm2
	movdqu 32(%[data]), %xmm3
	movdqu 48(%[data]), %xmm4
	movd %[crc], %xmm0
	pxor %xmm0, %xmm1
	movdqu (%[k]), %xmm0
	add $64, %[data]
	sub $64, %[left]
	jmp 2f
1:
	# each 16 bytes, 64 bytes further on
	movdqa %xmm1, %xmm5
	movdqa %xmm2, %xmm6
	movdqa %xmm3, %xmm7
	movdqa %xmm4, %xmm8
	pclmulqdq $0x00, %xmm0, %xmm5
	pclmulqdq $0x00, %xmm0, %xmm6
	pclmulqdq $0x00, %xmm0, %xmm7
	pclmulqdq $0x00, %xmm0, %xmm8
	pclmulqdq $0x11, %xmm0, %xmm1
	pclmulqdq $0x11, %xmm0, %xmm2
	pclmulqdq $0x11, %xmm0, %xmm3
	pclmulqdq $0x11, %xmm0, %xmm4
	pxor %xmm5, %xmm1
	pxor %xmm6, %xmm2
	pxor %xmm7, %xmm3
	pxor %xmm8, %xmm4
	movdqu (%[data]), %xmm5
	movdqu 16(%[data]), %xmm6
	movdqu 32(%[data]), %xmm7
	movdqu 48(%[data]), %xmm8
	pxor %xmm5, %xmm1
	pxor %xmm6, %xmm2
	pxor %xmm7, %xmm3
	pxor %xmm8, %xmm4
	add $64, %[data]
	sub $64, %[left]
2:
	cmp $64, %[left]
	jae 1b
	# the four, one after the other, into one: each 16 bytes further on
	movdqu 16(%[k]), %xmm0
	movdqa %xmm1, %xmm5
	pclmulqdq $0x00, %xmm0, %xmm5
	pclmulqdq $0x11, %xmm0, %xmm1
	pxor %xmm5, %xmm1
	pxor %xmm2, %xmm1
	movdqa %xmm1, %xmm5
	pclmulqdq $0x00, %xmm0, %xmm5
	pclmulqdq $0x11, %xmm0, %xmm1
	pxor %xmm5, %xmm1
	pxor %xmm3, %xmm1
	movdqa %xmm1, %xmm5
	pclmulqdq $0x00, %xmm0, %xmm5
	pclmulqdq $0x11, %xmm0, %xmm1
	pxor %xmm5, %xmm1
	pxor %xmm4, %xmm1
	jmp 4f
3:
	movdqa %xmm1, %xmm5
	pclmulqdq $0x00, %xmm0, %xmm5
	pclmulqdq $0x11, %xmm0, %xmm1
	pxor %xmm5, %xmm1
	movdqu (%[data]), %xmm5
	pxor %xmm5, %xmm1
	add $16, %[data]
	sub $16, %[left]
4:
	cmp $16, %[left]
	jae 3b
	# 16 bytes into 8
	movdqa %xmm1, %xmm2
	pclmulqdq $0x10, %xmm0, %xmm2
	pxor %xmm5, %xmm5
	punpckhqdq %xmm5, %xmm1
	pxor %xmm2, %xmm1
	# into 4 and the remainder's 4, with the lowest 4 bytes alone
	movdqu 32(%[k]), %xmm0
	movdqu 48(%[k]), %xmm4
	movdqu 64(%[k]), %xmm3
	pshufd $0x39, %xmm1, %xmm2
	pand %xmm3, %xmm1
	pclmulqdq $0x00, %xmm0, %xmm1
	pxor %xmm2, %xmm1
	# the remainder of those (Barrett): the product with the inverse says
	# how often the polynomial goes into them
	movdqa %xmm1, %xmm2
	pand %xmm3, %xmm2
	pclmulqdq $0x10, %xmm4, %xmm2
	pand %xmm3, %xmm2
	pclmulqdq $0x00, %xmm4, %xmm2
	pxor %xmm2, %xmm1
	pshufd $0x55, %xmm1, %xmm1
	movd %xmm1, %[crc]
