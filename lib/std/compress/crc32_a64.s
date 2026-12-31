// CRC-32 with AArch64's instructions for it (crc32_chip.nox).
//
// %[crc]: what is summed so far, and then with the bytes; %[data]: %[left]
// bytes, some times 16, 64 at least
	.arch_extension crc
	sub %[left], %[left], #64
1:
	ldp %[a], %[b], [%[data]], #16
	ldp %[c], %[d], [%[data]], #16
	crc32x %[crc], %[crc], %[a]
	crc32x %[crc], %[crc], %[b]
	crc32x %[crc], %[crc], %[c]
	crc32x %[crc], %[crc], %[d]
	ldp %[a], %[b], [%[data]], #16
	ldp %[c], %[d], [%[data]], #16
	crc32x %[crc], %[crc], %[a]
	crc32x %[crc], %[crc], %[b]
	crc32x %[crc], %[crc], %[c]
	crc32x %[crc], %[crc], %[d]
	subs %[left], %[left], #64
	b.hs 1b
	adds %[left], %[left], #64
	b.eq 3f
2:
	ldp %[a], %[b], [%[data]], #16
	crc32x %[crc], %[crc], %[a]
	crc32x %[crc], %[crc], %[b]
	subs %[left], %[left], #16
	b.ne 2b
3:
