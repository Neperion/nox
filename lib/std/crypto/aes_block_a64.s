// One block of AES. %[keys]: the round keys, 16 bytes each; %[last]: how far
// the one before the last is; %[block]: 16 bytes, encrypted in place
	.arch_extension crypto
	ldr q0, [%[block]]
	mov %[at], #0
1:
	ldr q1, [%[keys], %[at]]
	aese v0.16b, v1.16b
	aesmc v0.16b, v0.16b
	add %[at], %[at], #16
	cmp %[at], %[last]
	b.ne 1b
	ldr q1, [%[keys], %[at]]
	add %[at], %[at], #16
	aese v0.16b, v1.16b
	ldr q1, [%[keys], %[at]]
	eor v0.16b, v0.16b, v1.16b
	str q0, [%[block]]
