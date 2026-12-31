// SHA-256 with AArch64's instructions for it (sha256_chip.nox).
//
// %[state]: the eight words; %[k]: the 64 constants; %[data]: %[left] times
// 64 bytes
	.arch_extension crypto
	ldp q0, q1, [%[state]]
1:
	mov v18.16b, v0.16b
	mov v19.16b, v1.16b
	ldp q3, q4, [%[data]], #32
	ldp q5, q6, [%[data]], #32
	rev32 v3.16b, v3.16b
	rev32 v4.16b, v4.16b
	rev32 v5.16b, v5.16b
	rev32 v6.16b, v6.16b
	mov %[at], #0
2:
	// four rounds with the four words in v3
	ldr q7, [%[k], %[at]]
	add v7.4s, v7.4s, v3.4s
	mov v16.16b, v0.16b
	sha256h q0, q1, v7.4s
	sha256h2 q1, q16, v7.4s
	// the next four words from the last sixteen (v3 to v6)
	sha256su0 v3.4s, v4.4s
	sha256su1 v3.4s, v5.4s, v6.4s
	mov v7.16b, v3.16b
	mov v3.16b, v4.16b
	mov v4.16b, v5.16b
	mov v5.16b, v6.16b
	mov v6.16b, v7.16b
	add %[at], %[at], #16
	cmp %[at], #256
	b.ne 2b
	add v0.4s, v0.4s, v18.4s
	add v1.4s, v1.4s, v19.4s
	subs %[left], %[left], #1
	b.ne 1b
	stp q0, q1, [%[state]]
