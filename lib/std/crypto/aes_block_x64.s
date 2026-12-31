# One block of AES. %[keys]: the round keys, 16 bytes each; %[last]: how far
# the last one is; %[block]: 16 bytes, encrypted in place
	movdqu (%[block]), %xmm0
	movdqu (%[keys]), %xmm1
	pxor %xmm1, %xmm0
	mov $16, %[at]
1:
	movdqu (%[keys],%[at]), %xmm1
	aesenc %xmm1, %xmm0
	add $16, %[at]
	cmp %[last], %[at]
	jne 1b
	movdqu (%[keys],%[at]), %xmm1
	aesenclast %xmm1, %xmm0
	movdqu %xmm0, (%[block])
