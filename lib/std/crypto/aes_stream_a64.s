// AES in counter mode with AArch64's instructions: eight blocks at a time, as
// one round takes the processor several steps and it can begin others in each
// (aes_chip.nox `Chip(K).stream`).
//
// %[keys]: the round keys, 16 bytes each; %[last]: how far the one before the
//   last is
// %[table]: the counter block, each 4 bytes of it from the last to the first;
//   1 in its last 4 bytes
// %[from], %[to]: %[left] times 128 bytes
	.arch_extension crypto
	ldp q16, q17, [%[table]]
1:
	rev32 v0.16b, v16.16b
	add v16.4s, v16.4s, v17.4s
	rev32 v1.16b, v16.16b
	add v16.4s, v16.4s, v17.4s
	rev32 v2.16b, v16.16b
	add v16.4s, v16.4s, v17.4s
	rev32 v3.16b, v16.16b
	add v16.4s, v16.4s, v17.4s
	rev32 v4.16b, v16.16b
	add v16.4s, v16.4s, v17.4s
	rev32 v5.16b, v16.16b
	add v16.4s, v16.4s, v17.4s
	rev32 v6.16b, v16.16b
	add v16.4s, v16.4s, v17.4s
	rev32 v7.16b, v16.16b
	add v16.4s, v16.4s, v17.4s
	mov %[at], #0
2:
	ldr q18, [%[keys], %[at]]
	add %[at], %[at], #16
	cmp %[at], %[last]
	aese v0.16b, v18.16b
	aesmc v0.16b, v0.16b
	aese v1.16b, v18.16b
	aesmc v1.16b, v1.16b
	aese v2.16b, v18.16b
	aesmc v2.16b, v2.16b
	aese v3.16b, v18.16b
	aesmc v3.16b, v3.16b
	aese v4.16b, v18.16b
	aesmc v4.16b, v4.16b
	aese v5.16b, v18.16b
	aesmc v5.16b, v5.16b
	aese v6.16b, v18.16b
	aesmc v6.16b, v6.16b
	aese v7.16b, v18.16b
	aesmc v7.16b, v7.16b
	b.ne 2b
	ldr q18, [%[keys], %[at]]
	add %[at], %[at], #16
	ldr q19, [%[keys], %[at]]
	aese v0.16b, v18.16b
	eor v0.16b, v0.16b, v19.16b
	aese v1.16b, v18.16b
	eor v1.16b, v1.16b, v19.16b
	aese v2.16b, v18.16b
	eor v2.16b, v2.16b, v19.16b
	aese v3.16b, v18.16b
	eor v3.16b, v3.16b, v19.16b
	aese v4.16b, v18.16b
	eor v4.16b, v4.16b, v19.16b
	aese v5.16b, v18.16b
	eor v5.16b, v5.16b, v19.16b
	aese v6.16b, v18.16b
	eor v6.16b, v6.16b, v19.16b
	aese v7.16b, v18.16b
	eor v7.16b, v7.16b, v19.16b
	ldp q18, q20, [%[from]], #32
	eor v0.16b, v0.16b, v18.16b
	eor v1.16b, v1.16b, v20.16b
	stp q0, q1, [%[to]], #32
	ldp q18, q20, [%[from]], #32
	eor v2.16b, v2.16b, v18.16b
	eor v3.16b, v3.16b, v20.16b
	stp q2, q3, [%[to]], #32
	ldp q18, q20, [%[from]], #32
	eor v4.16b, v4.16b, v18.16b
	eor v5.16b, v5.16b, v20.16b
	stp q4, q5, [%[to]], #32
	ldp q18, q20, [%[from]], #32
	eor v6.16b, v6.16b, v18.16b
	eor v7.16b, v7.16b, v20.16b
	stp q6, q7, [%[to]], #32
	subs %[left], %[left], #1
	b.ne 1b
