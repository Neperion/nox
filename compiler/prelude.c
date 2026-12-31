/*
 * prelude.c -- the C runtime of Nox.
 *
 * the compiler pastes this file at the top of every generated program. It provides
 * the slice type for strings, panics and safety checks, and the formatting
 * engine behind f-strings (printing itself is written in Nox, in lib/std.nox). Everything is `static` so the
 * generated program is a self-contained translation unit; a program written
 * as several C files (NOX_UNITS, below) has this file at the top of each,
 * and defines its state once.
 *
 * A failed check panics through std's `panic` when std is in the program
 * (NOX_STD_PANIC), so the program's handler (std.Options) gets it.
 *
 * NOX_FREESTANDING (an `ARCH-freestanding` target: no OS, no C library):
 * only the C headers every C compiler has; a panic without std calls the
 * program's `nox_rt_panic` (else traps); `main` is called by `nox_start`, which the
 * start-up code calls (the Cortex-M one is below); the C compiler's own
 * calls to memcpy, memmove, memset and memcmp are defined here.
 *
 * NOX_NO_LIBC (a Linux program that doesn't use C, built without the C
 * library): only the C compiler's own headers too; std's start-up code
 * (lib/std/start/linux.nox) calls `main`; the few C library functions
 * this file and the generated C call are defined here, on system calls
 * (memcpy and its kin, strlen, a small printf, `exit` through std's).
 */
#ifndef __USE_MINGW_ANSI_STDIO
#define __USE_MINGW_ANSI_STDIO 1
#endif
#ifndef NOX_PANIC_EXIT
#define NOX_PANIC_EXIT 134   /* overridden by the compiler (grammar/backend.json) */
#endif
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#if defined(NOX_NO_LIBC)
#include <stdarg.h>
#define NOX_THREAD_LOCAL _Thread_local    /* std's start-up code makes each thread's */
void *memcpy(void *, const void *, size_t);
void *memmove(void *, const void *, size_t);
void *memset(void *, int, size_t);
int memcmp(const void *, const void *, size_t);
size_t strlen(const char *);
#elif !defined(NOX_FREESTANDING)
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#define NOX_THREAD_LOCAL _Thread_local
#else
#define NOX_THREAD_LOCAL              /* one thread: `static.thread` is a plain static */
void *memcpy(void *, const void *, size_t);
void *memmove(void *, const void *, size_t);
void *memset(void *, int, size_t);
int memcmp(const void *, const void *, size_t);
#endif

typedef struct { uint8_t *ptr; size_t len; } nox_str;

/* A string literal's bytes have no 0 after them unless it is a `c.str`:
   `nonstring` tells GCC (15 warns otherwise) that this is meant. */
#if defined(__has_attribute)
#if __has_attribute(nonstring)
#define NOX_NONSTRING __attribute__((nonstring))
#endif
#endif
#ifndef NOX_NONSTRING
#define NOX_NONSTRING
#endif

/* A runtime f-string (`Format`): its formatting procedure, which writes
   into a `Buffer` of lib/builtin/format.nox, and the values it formats
   (`env`, on the stack of the code that built it). */
typedef struct { void (*run)(const void *env, void *b); const void *env; } nox_format;
/* a wide vector as the bytes that calls hand over (levels.nox) */
typedef struct { char b[32]; } __attribute__((aligned(16))) nox_mem32;
typedef struct { char b[64]; } __attribute__((aligned(16))) nox_mem64;

/* extern declarations bind to the plain C symbol name, whatever the
   platform's label prefix is (e.g. '_' on some targets). */
#define NOX_XSTR(x) NOX_STR(x)
#define NOX_STR(x) #x
#ifdef __USER_LABEL_PREFIX__
#define NOX_SYM(n) NOX_XSTR(__USER_LABEL_PREFIX__) n
#else
#define NOX_SYM(n) n
#endif

/* `u128` and `i128`: C's `__int128` where the C compiler has it (64-bit
   targets), else C23's `_BitInt(128)` (Clang on 32-bit targets: Cortex-M,
   RISC-V 32), else two 64-bit halves (GCC on 32-bit targets; NOX_SOFT_128
   picks them anywhere, for tests). Aligned to 16 bytes everywhere, as the
   compiler lays them out. The generated C uses only the operations below
   on them: C's operators where C has the type, procedures over the halves
   where it hasn't. Add, subtract, multiply and shift left wrap; division,
   shifts and conversions from floats expect operands the generated code
   has checked (a divisor that isn't 0, an amount below 128, a float in
   range). */
#if !defined(NOX_SOFT_128) && defined(__SIZEOF_INT128__)
typedef unsigned __int128 nox_u128;
typedef __int128 nox_i128;
#define NOX_HAS_128 1
#elif !defined(NOX_SOFT_128) && defined(__BITINT_MAXWIDTH__) && __BITINT_MAXWIDTH__ >= 128
#pragma GCC diagnostic ignored "-Wc23-extensions"
typedef unsigned _BitInt(128) __attribute__((aligned(16))) nox_u128;
typedef _BitInt(128) __attribute__((aligned(16))) nox_i128;
#define NOX_HAS_128 1
#endif

/* f128 in C: __float128 where C has it (x86), else long double where that
   is IEEE quad already (AArch64 and RISC-V Linux, WebAssembly), which is
   what the generated code writes for it there (cgen.nox's float_ctype).
   Elsewhere (NOX_SOFT_F128: macOS on Arm, 32-bit Arm) its 16 bytes, whose
   arithmetic, comparisons and conversions the generated code leaves to
   std/start/compiler_rt_64.nox (Gen.soft_float); the same for f80 off x86
   (NOX_SOFT_F80: the x87's 64-bit significand and 16 bits of sign and
   exponent, laid out as on x86). Little-endian targets only. */
#if defined(NOX_SOFT_F128)
typedef struct { uint64_t lo, hi; } __attribute__((aligned(16))) nox_f128;
#define NOX_F128_LIT(h_, l_) ((nox_f128){ .lo = (l_), .hi = (h_) })
static inline nox_f128 nox_f128_neg(nox_f128 x) { x.hi ^= (uint64_t)1 << 63; return x; }
#elif defined(__SIZEOF_FLOAT128__)
typedef __float128 nox_f128;
#define NOX_HAS_F128 1
#elif defined(__LDBL_MANT_DIG__) && __LDBL_MANT_DIG__ == 113
typedef long double nox_f128;
#define NOX_HAS_F128 1
#endif
#if defined(NOX_SOFT_F80) && UINTPTR_MAX > 0xffffffffu
typedef struct { uint64_t m; uint16_t se; } __attribute__((aligned(16))) nox_f80;
#define NOX_F80_LIT(se_, m_) ((nox_f80){ .m = (m_), .se = (se_) })
#elif defined(NOX_SOFT_F80)
typedef struct { uint32_t m_lo, m_hi; uint16_t se; } __attribute__((aligned(4))) nox_f80;
#define NOX_F80_LIT(se_, m_) ((nox_f80){ .m_lo = (uint32_t)(m_), .m_hi = (uint32_t)((m_) >> 32), .se = (se_) })
#endif
#if defined(NOX_SOFT_F80)
static inline nox_f80 nox_f80_neg(nox_f80 x) { x.se ^= 0x8000; return x; }
#endif

#if defined(NOX_HAS_128)
#define nox_u128_c(h_, l_) ((nox_u128)(((nox_u128)(h_) << 64) | (l_)))
#define nox_i128_c(h_, l_) ((nox_i128)nox_u128_c(h_, l_))
#define nox_u128_from_u64(x) ((nox_u128)(x))
#define nox_u128_from_i64(x) ((nox_u128)(x))
#define nox_i128_from_u64(x) ((nox_i128)(x))
#define nox_i128_from_i64(x) ((nox_i128)(x))
#define nox_u128_from_i128(x) ((nox_u128)(x))
#define nox_i128_from_u128(x) ((nox_i128)(x))
#define nox_u128_lo(x) ((uint64_t)(x))
#define nox_i128_lo(x) ((uint64_t)(x))
#define nox_u128_add(a, b) ((nox_u128)((a) + (b)))
#define nox_u128_sub(a, b) ((nox_u128)((a) - (b)))
#define nox_u128_mul(a, b) ((nox_u128)((a) * (b)))
#define nox_u128_div(a, b) ((nox_u128)((a) / (b)))
#define nox_u128_rem(a, b) ((nox_u128)((a) % (b)))
#define nox_u128_and(a, b) ((nox_u128)((a) & (b)))
#define nox_u128_or(a, b) ((nox_u128)((a) | (b)))
#define nox_u128_xor(a, b) ((nox_u128)((a) ^ (b)))
#define nox_u128_not(a) ((nox_u128)~(a))
#define nox_u128_shl(a, s) ((nox_u128)((a) << (s)))
#define nox_u128_shr(a, s) ((nox_u128)((a) >> (s)))
#define nox_i128_add(a, b) ((nox_i128)((nox_u128)(a) + (nox_u128)(b)))
#define nox_i128_sub(a, b) ((nox_i128)((nox_u128)(a) - (nox_u128)(b)))
#define nox_i128_mul(a, b) ((nox_i128)((nox_u128)(a) * (nox_u128)(b)))
#define nox_i128_div(a, b) ((nox_i128)((a) / (b)))
#define nox_i128_rem(a, b) ((nox_i128)((a) % (b)))
#define nox_i128_and(a, b) ((nox_i128)((a) & (b)))
#define nox_i128_or(a, b) ((nox_i128)((a) | (b)))
#define nox_i128_xor(a, b) ((nox_i128)((a) ^ (b)))
#define nox_i128_not(a) ((nox_i128)~(a))
#define nox_i128_shl(a, s) ((nox_i128)((nox_u128)(a) << (s)))
#define nox_i128_shr(a, s) ((nox_i128)((a) >> (s)))
#define nox_u128_eq(a, b) ((a) == (b))
#define nox_u128_ne(a, b) ((a) != (b))
#define nox_u128_lt(a, b) ((a) < (b))
#define nox_u128_le(a, b) ((a) <= (b))
#define nox_u128_gt(a, b) ((a) > (b))
#define nox_u128_ge(a, b) ((a) >= (b))
#define nox_i128_eq(a, b) ((a) == (b))
#define nox_i128_ne(a, b) ((a) != (b))
#define nox_i128_lt(a, b) ((a) < (b))
#define nox_i128_le(a, b) ((a) <= (b))
#define nox_i128_gt(a, b) ((a) > (b))
#define nox_i128_ge(a, b) ((a) >= (b))
#define nox_u128_add_overflow(a, b, r) __builtin_add_overflow(a, b, r)
#define nox_u128_sub_overflow(a, b, r) __builtin_sub_overflow(a, b, r)
#define nox_u128_mul_overflow(a, b, r) __builtin_mul_overflow(a, b, r)
#define nox_i128_add_overflow(a, b, r) __builtin_add_overflow(a, b, r)
#define nox_i128_sub_overflow(a, b, r) __builtin_sub_overflow(a, b, r)
#define nox_i128_mul_overflow(a, b, r) __builtin_mul_overflow(a, b, r)
#define nox_u128_to_f32(x) ((float)(x))
#define nox_u128_to_f64(x) ((double)(x))
#define nox_u128_to_ld(x) ((long double)(x))
#define nox_i128_to_f32(x) ((float)(x))
#define nox_i128_to_f64(x) ((double)(x))
#define nox_i128_to_ld(x) ((long double)(x))
#define nox_u128_from_f32(x) ((nox_u128)(x))
#define nox_u128_from_f64(x) ((nox_u128)(x))
#define nox_u128_from_ld(x) ((nox_u128)(x))
#define nox_i128_from_f32(x) ((nox_i128)(x))
#define nox_i128_from_f64(x) ((nox_i128)(x))
#define nox_i128_from_ld(x) ((nox_i128)(x))
#if defined(NOX_HAS_F128)
#define nox_u128_to_f128(x) ((nox_f128)(x))
#define nox_i128_to_f128(x) ((nox_f128)(x))
#define nox_u128_from_f128(x) ((nox_u128)(x))
#define nox_i128_from_f128(x) ((nox_i128)(x))
#endif
#else
/* the two halves, in the order the target's own 128-bit integers would
   have them in memory */
#if defined(__BYTE_ORDER__) && __BYTE_ORDER__ == __ORDER_BIG_ENDIAN__
#define NOX_HALVES uint64_t hi, lo
#else
#define NOX_HALVES uint64_t lo, hi
#endif
typedef struct nox_u128 { NOX_HALVES; } __attribute__((aligned(16))) nox_u128;
typedef struct nox_i128 { NOX_HALVES; } __attribute__((aligned(16))) nox_i128;
#undef NOX_HALVES
#define nox_u128_c(h_, l_) ((nox_u128){ .lo = (l_), .hi = (h_) })
#define nox_i128_c(h_, l_) ((nox_i128){ .lo = (l_), .hi = (h_) })
#define nox_u128_lo(x) ((x).lo)
#define nox_i128_lo(x) ((x).lo)
static inline nox_u128 nox_u128_from_u64(uint64_t x) { return nox_u128_c(0, x); }
static inline nox_u128 nox_u128_from_i64(int64_t x) { return nox_u128_c(x < 0 ? ~(uint64_t)0 : 0, (uint64_t)x); }
static inline nox_i128 nox_i128_from_u64(uint64_t x) { return nox_i128_c(0, x); }
static inline nox_i128 nox_i128_from_i64(int64_t x) { return nox_i128_c(x < 0 ? ~(uint64_t)0 : 0, (uint64_t)x); }
static inline nox_u128 nox_u128_from_i128(nox_i128 x) { return nox_u128_c(x.hi, x.lo); }
static inline nox_i128 nox_i128_from_u128(nox_u128 x) { return nox_i128_c(x.hi, x.lo); }

static inline nox_u128 nox_u128_add(nox_u128 a, nox_u128 b) {
    uint64_t lo = a.lo + b.lo;
    return nox_u128_c(a.hi + b.hi + (lo < a.lo), lo);
}
static inline nox_u128 nox_u128_sub(nox_u128 a, nox_u128 b) {
    return nox_u128_c(a.hi - b.hi - (a.lo < b.lo), a.lo - b.lo);
}
/* a * b of 64-bit numbers as 128 bits, from 32-bit halves */
static inline nox_u128 nox_u128_mul64(uint64_t a, uint64_t b) {
    uint64_t al = (uint32_t)a, ah = a >> 32, bl = (uint32_t)b, bh = b >> 32;
    uint64_t ll = al * bl, lh = al * bh, hl = ah * bl, hh = ah * bh;
    uint64_t mid = (ll >> 32) + (uint32_t)lh + (uint32_t)hl;
    return nox_u128_c(hh + (lh >> 32) + (hl >> 32) + (mid >> 32), (mid << 32) | (uint32_t)ll);
}
static inline nox_u128 nox_u128_mul(nox_u128 a, nox_u128 b) {
    nox_u128 r = nox_u128_mul64(a.lo, b.lo);
    r.hi += a.lo * b.hi + a.hi * b.lo;
    return r;
}
static inline nox_u128 nox_u128_and(nox_u128 a, nox_u128 b) { return nox_u128_c(a.hi & b.hi, a.lo & b.lo); }
static inline nox_u128 nox_u128_or(nox_u128 a, nox_u128 b) { return nox_u128_c(a.hi | b.hi, a.lo | b.lo); }
static inline nox_u128 nox_u128_xor(nox_u128 a, nox_u128 b) { return nox_u128_c(a.hi ^ b.hi, a.lo ^ b.lo); }
static inline nox_u128 nox_u128_not(nox_u128 a) { return nox_u128_c(~a.hi, ~a.lo); }
static inline nox_u128 nox_u128_shl(nox_u128 a, unsigned s) {
    if (s == 0) return a;
    if (s >= 128) return nox_u128_c(0, 0);
    if (s >= 64) return nox_u128_c(a.lo << (s - 64), 0);
    return nox_u128_c((a.hi << s) | (a.lo >> (64 - s)), a.lo << s);
}
static inline nox_u128 nox_u128_shr(nox_u128 a, unsigned s) {
    if (s == 0) return a;
    if (s >= 128) return nox_u128_c(0, 0);
    if (s >= 64) return nox_u128_c(0, a.hi >> (s - 64));
    return nox_u128_c(a.hi >> s, (a.lo >> s) | (a.hi << (64 - s)));
}
static inline bool nox_u128_eq(nox_u128 a, nox_u128 b) { return a.hi == b.hi && a.lo == b.lo; }
static inline bool nox_u128_ne(nox_u128 a, nox_u128 b) { return !nox_u128_eq(a, b); }
static inline bool nox_u128_lt(nox_u128 a, nox_u128 b) { return a.hi < b.hi || (a.hi == b.hi && a.lo < b.lo); }
static inline bool nox_u128_le(nox_u128 a, nox_u128 b) { return !nox_u128_lt(b, a); }
static inline bool nox_u128_gt(nox_u128 a, nox_u128 b) { return nox_u128_lt(b, a); }
static inline bool nox_u128_ge(nox_u128 a, nox_u128 b) { return !nox_u128_lt(a, b); }
static inline unsigned nox_u128_clz(nox_u128 a) {
    if (a.hi) return (unsigned)__builtin_clzll(a.hi);
    if (a.lo) return 64 + (unsigned)__builtin_clzll(a.lo);
    return 128;
}
/* a / b and a % b, b not 0: shift and subtract, from the highest bit of
   the quotient there can be */
static inline nox_u128 nox_u128_divrem(nox_u128 a, nox_u128 b, nox_u128 *rem) {
    if (b.hi == 0 && a.hi == 0) {
        *rem = nox_u128_c(0, a.lo % b.lo);
        return nox_u128_c(0, a.lo / b.lo);
    }
    nox_u128 q = nox_u128_c(0, 0);
    if (nox_u128_lt(a, b)) {
        *rem = a;
        return q;
    }
    unsigned shift = nox_u128_clz(b) - nox_u128_clz(a);
    b = nox_u128_shl(b, shift);
    for (unsigned i = 0; i <= shift; i++) {
        q = nox_u128_shl(q, 1);
        if (!nox_u128_lt(a, b)) {
            a = nox_u128_sub(a, b);
            q.lo |= 1;
        }
        b = nox_u128_shr(b, 1);
    }
    *rem = a;
    return q;
}
static inline nox_u128 nox_u128_div(nox_u128 a, nox_u128 b) { nox_u128 r; return nox_u128_divrem(a, b, &r); }
static inline nox_u128 nox_u128_rem(nox_u128 a, nox_u128 b) { nox_u128 r; nox_u128_divrem(a, b, &r); return r; }
static inline bool nox_u128_add_overflow(nox_u128 a, nox_u128 b, nox_u128 *r) {
    *r = nox_u128_add(a, b);
    return nox_u128_lt(*r, a);
}
static inline bool nox_u128_sub_overflow(nox_u128 a, nox_u128 b, nox_u128 *r) {
    *r = nox_u128_sub(a, b);
    return nox_u128_lt(a, b);
}
static inline bool nox_u128_mul_overflow(nox_u128 a, nox_u128 b, nox_u128 *r) {
    *r = nox_u128_mul(a, b);
    if (a.hi != 0 && b.hi != 0) return true;
    nox_u128 low = nox_u128_mul64(a.lo, b.lo);
    nox_u128 cross = nox_u128_mul64(a.hi ? a.hi : b.hi, a.hi ? b.lo : a.lo);
    return cross.hi != 0 || low.hi + cross.lo < low.hi;
}

/* i128: the same bits; the sign is the top bit of `hi` */
static inline bool nox_i128_neg_(nox_i128 a) { return (int64_t)a.hi < 0; }
#define NOX_I128_OP2(name, how) \
    static inline nox_i128 nox_i128_##name(nox_i128 a, nox_i128 b) { \
        return nox_i128_from_u128(how(nox_u128_from_i128(a), nox_u128_from_i128(b))); }
NOX_I128_OP2(add, nox_u128_add)
NOX_I128_OP2(sub, nox_u128_sub)
NOX_I128_OP2(mul, nox_u128_mul)
NOX_I128_OP2(and, nox_u128_and)
NOX_I128_OP2(or, nox_u128_or)
NOX_I128_OP2(xor, nox_u128_xor)
#undef NOX_I128_OP2
static inline nox_i128 nox_i128_not(nox_i128 a) { return nox_i128_c(~a.hi, ~a.lo); }
static inline nox_i128 nox_i128_shl(nox_i128 a, unsigned s) { return nox_i128_from_u128(nox_u128_shl(nox_u128_from_i128(a), s)); }
static inline nox_i128 nox_i128_shr(nox_i128 a, unsigned s) {
    if (!nox_i128_neg_(a)) return nox_i128_from_u128(nox_u128_shr(nox_u128_from_i128(a), s));
    return nox_i128_not(nox_i128_from_u128(nox_u128_shr(nox_u128_from_i128(nox_i128_not(a)), s)));
}
static inline bool nox_i128_eq(nox_i128 a, nox_i128 b) { return a.hi == b.hi && a.lo == b.lo; }
static inline bool nox_i128_ne(nox_i128 a, nox_i128 b) { return !nox_i128_eq(a, b); }
static inline bool nox_i128_lt(nox_i128 a, nox_i128 b) {
    return (int64_t)a.hi < (int64_t)b.hi || (a.hi == b.hi && a.lo < b.lo);
}
static inline bool nox_i128_le(nox_i128 a, nox_i128 b) { return !nox_i128_lt(b, a); }
static inline bool nox_i128_gt(nox_i128 a, nox_i128 b) { return nox_i128_lt(b, a); }
static inline bool nox_i128_ge(nox_i128 a, nox_i128 b) { return !nox_i128_lt(a, b); }
/* the magnitude, as u128 (that of i128's minimum fits) */
static inline nox_u128 nox_i128_abs_(nox_i128 a) {
    nox_u128 u = nox_u128_from_i128(a);
    return nox_i128_neg_(a) ? nox_u128_sub(nox_u128_c(0, 0), u) : u;
}
/* C's division: the quotient rounded toward 0, the remainder with the
   dividend's sign (min / -1 is the caller's to rule out) */
static inline nox_i128 nox_i128_div(nox_i128 a, nox_i128 b) {
    nox_u128 r, q = nox_u128_divrem(nox_i128_abs_(a), nox_i128_abs_(b), &r);
    if (nox_i128_neg_(a) != nox_i128_neg_(b)) q = nox_u128_sub(nox_u128_c(0, 0), q);
    return nox_i128_from_u128(q);
}
static inline nox_i128 nox_i128_rem(nox_i128 a, nox_i128 b) {
    nox_u128 r;
    nox_u128_divrem(nox_i128_abs_(a), nox_i128_abs_(b), &r);
    if (nox_i128_neg_(a)) r = nox_u128_sub(nox_u128_c(0, 0), r);
    return nox_i128_from_u128(r);
}
static inline bool nox_i128_add_overflow(nox_i128 a, nox_i128 b, nox_i128 *r) {
    *r = nox_i128_add(a, b);
    return nox_i128_neg_(a) == nox_i128_neg_(b) && nox_i128_neg_(*r) != nox_i128_neg_(a);
}
static inline bool nox_i128_sub_overflow(nox_i128 a, nox_i128 b, nox_i128 *r) {
    *r = nox_i128_sub(a, b);
    return nox_i128_neg_(a) != nox_i128_neg_(b) && nox_i128_neg_(*r) != nox_i128_neg_(a);
}
static inline bool nox_i128_mul_overflow(nox_i128 a, nox_i128 b, nox_i128 *r) {
    nox_u128 m;
    bool over = nox_u128_mul_overflow(nox_i128_abs_(a), nox_i128_abs_(b), &m);
    bool neg = nox_i128_neg_(a) != nox_i128_neg_(b);
    *r = nox_i128_from_u128(neg ? nox_u128_sub(nox_u128_c(0, 0), m) : m);
    /* the magnitude must stay below 2^127 (2^127 itself when negative) */
    if (m.hi >> 63) over = over || !neg || m.hi != (uint64_t)1 << 63 || m.lo != 0;
    return over;
}

/* to floats, rounded once: float and double from the top 64 bits with a
   bit set below them when any lower bit is (so the rounding sees it);
   wider floats add the two halves, each of which they hold exactly */
static inline uint64_t nox_u128_top_(nox_u128 x, int *scale) {
    if (x.hi == 0) {
        *scale = 0;
        return x.lo;
    }
    unsigned s = 64 - (unsigned)__builtin_clzll(x.hi);
    *scale = (int)s;
    return nox_u128_shr(x, s).lo | ((x.lo << (64 - s)) != 0);
}
static inline double nox_u128_to_f64(nox_u128 x) {
    int scale;
    double d = (double)nox_u128_top_(x, &scale);
    return scale ? d * (double)((uint64_t)1 << (scale - 1)) * 2.0 : d;
}
static inline float nox_u128_to_f32(nox_u128 x) {
    int scale;
    float f = (float)nox_u128_top_(x, &scale);
    return scale ? f * (float)((uint64_t)1 << (scale - 1)) * 2.0f : f;
}
static inline long double nox_u128_to_ld(nox_u128 x) {
#if defined(__LDBL_MANT_DIG__) && __LDBL_MANT_DIG__ >= 64
    return (long double)x.hi * 18446744073709551616.0L + (long double)x.lo;
#else
    return nox_u128_to_f64(x);
#endif
}
static inline double nox_i128_to_f64(nox_i128 x) {
    double d = nox_u128_to_f64(nox_i128_abs_(x));
    return nox_i128_neg_(x) ? -d : d;
}
static inline float nox_i128_to_f32(nox_i128 x) {
    float f = nox_u128_to_f32(nox_i128_abs_(x));
    return nox_i128_neg_(x) ? -f : f;
}
static inline long double nox_i128_to_ld(nox_i128 x) {
    long double d = nox_u128_to_ld(nox_i128_abs_(x));
    return nox_i128_neg_(x) ? -d : d;
}
#if defined(NOX_HAS_F128)
static inline nox_f128 nox_u128_to_f128(nox_u128 x) {
    return (nox_f128)x.hi * (nox_f128)18446744073709551616.0 + (nox_f128)x.lo;
}
static inline nox_f128 nox_i128_to_f128(nox_i128 x) {
    nox_f128 d = nox_u128_to_f128(nox_i128_abs_(x));
    return nox_i128_neg_(x) ? -d : d;
}
#endif
/* from a float in range, toward 0: the high half is exact after dividing
   by 2^64, and what's left below it is exact too */
#define NOX_FROM_FLOAT(name, T) \
    static inline nox_u128 nox_u128_from_##name(T f) { \
        uint64_t h = f >= (T)18446744073709551616.0 ? (uint64_t)(f / (T)18446744073709551616.0) : 0; \
        return nox_u128_c(h, (uint64_t)(f - (T)h * (T)18446744073709551616.0)); \
    } \
    static inline nox_i128 nox_i128_from_##name(T f) { \
        nox_u128 m = nox_u128_from_##name(f < 0 ? -f : f); \
        return nox_i128_from_u128(f < 0 ? nox_u128_sub(nox_u128_c(0, 0), m) : m); \
    }
NOX_FROM_FLOAT(f32, float)
NOX_FROM_FLOAT(f64, double)
NOX_FROM_FLOAT(ld, long double)
#if defined(NOX_HAS_F128)
NOX_FROM_FLOAT(f128, nox_f128)
#endif
#undef NOX_FROM_FLOAT
#endif

/* the widest integers C has here: 128 bits where it has them, else 64 */
#if defined(NOX_HAS_128)
typedef nox_u128 nox_umax;
typedef nox_i128 nox_imax;
#else
typedef unsigned long long nox_umax;
typedef long long nox_imax;
#endif

/* `%` of f128: exact (C's fmodl would round both to long double first),
   the same as compiler_rt_64.nox's fmod_f128 for native code. Of two
   NaNs, the larger payload, the positive one when they are equal (what
   x87's fprem picks for fmodl). */
#if defined(NOX_HAS_F128) && defined(NOX_HAS_128)
static inline nox_f128 nox_fmod_f128(nox_f128 x, nox_f128 y) {
    nox_u128 one = 1, sign = one << 127, inf = (nox_u128)0x7FFF << 112, top = one << 112, a, b, r;
    __builtin_memcpy(&a, &x, 16);
    __builtin_memcpy(&b, &y, 16);
    nox_u128 ma = a & ~sign, mb = b & ~sign;
    if (ma > inf || mb > inf) {
        r = mb > inf && (ma <= inf || mb > ma || (mb == ma && (a & sign) && !(b & sign))) ? b : a;
        r |= one << 111;
    } else if (ma == inf || mb == 0) {
        r = sign | inf | (one << 111);
    } else if (mb == inf || ma < mb) {
        return x;
    } else {
        /* the significands as integers of 113 bits (a subnormal one
           shifted up, its exponent below 1), then the long division's
           remainder, a bit at a time down to y's exponent */
        int ea = (int)(ma >> 112), eb = (int)(mb >> 112);
        nox_u128 m = ma & (top - 1), n = mb & (top - 1);
        if (ea != 0) m |= top; else for (ea = 1; m < top; ea--) m <<= 1;
        if (eb != 0) n |= top; else for (eb = 1; n < top; eb--) n <<= 1;
        for (; ea > eb; ea--) {
            if (m >= n) m -= n;
            m <<= 1;
        }
        if (m >= n) m -= n;
        while (m != 0 && m < top && ea > 1) {
            m <<= 1;
            ea--;
        }
        if (ea < 1) {
            m >>= 1 - ea;    /* subnormal, exactly: the bits shifted out are 0 */
            ea = 1;
        }
        r = (a & sign) | (m >= top ? ((nox_u128)ea << 112) | (m - top) : m);
    }
    __builtin_memcpy(&x, &r, 16);
    return x;
}
#elif defined(NOX_HAS_F128)
#define nox_fmod_f128(x, y) ((nox_f128)fmodl((x), (y)))
#endif

/* `%` of floats up to f64 (f16 and f32 exactly through double): C's fmodl
   where there is a C library; without one (NOX_FREESTANDING: Wasm, a
   microcontroller; NOX_NO_LIBC), done here with integers, NaNs as
   nox_fmod_f128 but both made quiet first, as fmodl's widening does. */
#if !defined(NOX_FREESTANDING) && !defined(NOX_NO_LIBC)
#define nox_fmod(x, y) fmodl((x), (y))
#else
static double nox_fmod(double x, double y) {
    uint64_t sign = (uint64_t)1 << 63, inf = (uint64_t)0x7FF << 52, top = (uint64_t)1 << 52, a, b, r;
    __builtin_memcpy(&a, &x, 8);
    __builtin_memcpy(&b, &y, 8);
    uint64_t ma = a & ~sign, mb = b & ~sign;
    if (ma > inf || mb > inf) {
        uint64_t qa = ma | ((uint64_t)1 << 51), qb = mb | ((uint64_t)1 << 51);
        r = mb > inf && (ma <= inf || qb > qa || (qb == qa && (a & sign) && !(b & sign))) ? b : a;
        r |= (uint64_t)1 << 51;
    } else if (ma == inf || mb == 0) {
        r = sign | inf | ((uint64_t)1 << 51);
    } else if (mb == inf || ma < mb) {
        return x;
    } else {
        int ea = (int)(ma >> 52), eb = (int)(mb >> 52);
        uint64_t m = ma & (top - 1), n = mb & (top - 1);
        if (ea != 0) m |= top; else for (ea = 1; m < top; ea--) m <<= 1;
        if (eb != 0) n |= top; else for (eb = 1; n < top; eb--) n <<= 1;
        for (; ea > eb; ea--) {
            if (m >= n) m -= n;
            m <<= 1;
        }
        if (m >= n) m -= n;
        while (m != 0 && m < top && ea > 1) {
            m <<= 1;
            ea--;
        }
        if (ea < 1) {
            m >>= 1 - ea;
            ea = 1;
        }
        r = (a & sign) | (m >= top ? ((uint64_t)ea << 52) | (m - top) : m);
    }
    __builtin_memcpy(&x, &r, 8);
    return x;
}
#endif

/* `%` of an x87 long double: C's fmodl, or without the C library the
   x87's partial remainder until it is complete (musl's fmodl). */
#if defined(NOX_NO_LIBC) && (defined(__x86_64__) || defined(__i386__))
static long double nox_fmodl(long double x, long double y) {
    unsigned short status;
    do {
        __asm__("fprem; fnstsw %%ax" : "+t"(x), "=a"(status) : "u"(y));
    } while (status & 0x400);
    return x;
}
#else
#define nox_fmodl(x, y) fmodl((x), (y))
#endif

/* A program written as several C files that the C compiler compiles side
   by side (NOX_UNITS, compiler/cgen_prog.nox Gen.units): the program's own
   procedures and data (NOX_LOCAL) are hidden symbols the files share,
   rather than `static` (but for those only their own file names); what
   this file defines once and keeps state in
   (NOX_ONCE, NOX_SHARED) is defined by the first file (NOX_UNIT_MAIN) and
   declared by the others. */
#if defined(NOX_UNITS)
#define NOX_LOCAL NOX_HIDDEN
#else
#define NOX_LOCAL static
#endif
#if defined(NOX_UNITS) && !defined(NOX_UNIT_MAIN)
#define NOX_ONCE 0
#define NOX_SHARED extern NOX_HIDDEN
#elif defined(NOX_UNITS)
#define NOX_ONCE 1
#define NOX_SHARED NOX_HIDDEN
#else
#define NOX_ONCE 1
#define NOX_SHARED static
#endif

/* Thread-local `x`, an array or a struct that another C file may define:
   gcc 16 for Windows writes parts of one into the program's initial copy
   (`.refptr.x`) rather than the thread's when it optimizes. With an
   address it doesn't see through it is right. */
#if defined(NOX_UNITS) && defined(_WIN32) && defined(__GNUC__) && !defined(__clang__)
#define NOX_THREAD_AT(x) (*({ __typeof__(&(x)) at_ = &(x); __asm__("" : "+r"(at_)); at_; }))
#else
#define NOX_THREAD_AT(x) (x)
#endif

/* `--backend native` for Windows: this thread's own `x`, thread-local data of
   the program's image, whose symbol is the image's first copy of it (the
   compiler may keep `_Thread_local` elsewhere: gcc 13 emulates it). */
#if defined(_WIN32) && defined(__x86_64__)
static inline void *nox_own_thread(const void *x) {
    extern const uintptr_t _tls_used[];          /* (the image's TLS directory: first, where that copy starts) */
    extern unsigned int _tls_index;
    char **blocks;
    __asm__("movq %%gs:0x58, %0" : "=r"(blocks));
    return blocks[_tls_index] + ((uintptr_t)x - _tls_used[0]);
}
#endif

/* This thread's own global of `size` bytes aligned to `alignment`, on macOS,
   which aligns what a thread has of its own as `malloc` does, to 16 bytes,
   whatever `_Alignas` says: `room` has where it is (0 until a thread first
   asks) and enough bytes after that for it to start at a multiple of
   `alignment` (NOX_THREAD_ROOM: how many). `first`: the value it starts
   with (null: zeros). */
#define NOX_THREAD_ROOM(size, alignment) (((size) + (alignment) + 7) / 8)
static inline void *nox_thread_at(uint64_t *room, const void *first, size_t size, size_t alignment) {
    if (room[0] == 0) {
        uintptr_t at = ((uintptr_t)(room + 1) + alignment - 1) & ~(uintptr_t)(alignment - 1);
        if (first != NULL) memcpy((void *)at, first, size);
        room[0] = at;
    }
    return (void *)(uintptr_t)room[0];
}

/* std.libc.environment on Windows: the C runtime's `_environ`, which
   <stdlib.h> spells for the runtime the C compiler links with (the
   Universal C Runtime's `__p__environ()`, msvcrt's `_environ` variable:
   each lacks the other's name) */
#if defined(_WIN32) && NOX_ONCE
uint8_t ***nox_windows_environ(void) {
    return (uint8_t ***)&_environ;
}
#elif defined(_WIN32)
uint8_t ***nox_windows_environ(void);
#endif

/* procedures exported with `extern f := proc ...` */
#if defined(_WIN32)
#define NOX_EXPORT __declspec(dllexport)
#elif defined(__GNUC__)
#define NOX_EXPORT __attribute__((visibility("default")))
#else
#define NOX_EXPORT
#endif

/* `--backend native`: what the native code generator's object reaches
   in the C file, the program's own (not exported from a library) */
#if defined(__GNUC__) && !defined(_WIN32)
#define NOX_HIDDEN __attribute__((visibility("hidden")))
#else
#define NOX_HIDDEN
#endif

/* The checks and what else of this file a procedure may call: `static`, so
   each file of a program written as several has its copies. A debug build
   for a microcontroller, whose flash is small, has one of each: the first
   file's (C's `inline` without `static`: another file's isn't compiled). */
#if defined(NOX_UNITS) && defined(NOX_FREESTANDING) && (defined(__arm__) || (defined(__riscv) && __riscv_xlen == 32))
#ifdef NOX_UNIT_MAIN
#define NOX_HELPER extern NOX_HIDDEN inline
#else
#define NOX_HELPER NOX_HIDDEN inline
#endif
#else
#define NOX_HELPER static
#endif

/* builtin.branch_hint: a label marked hot or cold (GCC; Clang has no
   such labels and ignores the hint) */
#if defined(__GNUC__) && !defined(__clang__)
#define NOX_HINT(label, kind) label: __attribute__((kind, unused));
#else
#define NOX_HINT(label, kind)
#endif

#if defined(__GNUC__)
#define NOX_NORETURN __attribute__((noreturn))
#define NOX_UNUSED __attribute__((unused))
#define NOX_COLD __attribute__((cold, noinline))
#else
#define NOX_NORETURN
#define NOX_UNUSED
#define NOX_COLD
#endif


#if defined(__GNUC__) && !defined(_WIN32)
#define NOX_WEAK __attribute__((weak))
#else
#define NOX_WEAK
#endif

/* xmm16 to xmm31 among what inline assembly changes: C compilers know them
   only when they build for AVX-512, and use them for nothing otherwise */
#if defined(__AVX512F__)
#define NOX_AVX512_CHANGES(...) , __VA_ARGS__
#else
#define NOX_AVX512_CHANGES(...)
#endif

/* builtin.sqrt: the processor's instruction where it has one, so no C
   library is needed (and no errno); else the C compiler's sqrt */
#if defined(__GNUC__) && (defined(__x86_64__) || (defined(__i386__) && defined(__SSE2_MATH__)))
static inline NOX_UNUSED double nox_sqrt(double x) { __asm__("sqrtsd %1, %0" : "=x"(x) : "x"(x)); return x; }
static inline NOX_UNUSED float nox_sqrtf(float x) { __asm__("sqrtss %1, %0" : "=x"(x) : "x"(x)); return x; }
#elif defined(__GNUC__) && defined(__aarch64__)
static inline NOX_UNUSED double nox_sqrt(double x) { __asm__("fsqrt %d0, %d1" : "=w"(x) : "w"(x)); return x; }
static inline NOX_UNUSED float nox_sqrtf(float x) { __asm__("fsqrt %s0, %s1" : "=w"(x) : "w"(x)); return x; }
#elif defined(__GNUC__) && defined(__riscv) && defined(__riscv_flen) && __riscv_flen >= 64
static inline NOX_UNUSED double nox_sqrt(double x) { __asm__("fsqrt.d %0, %1" : "=f"(x) : "f"(x)); return x; }
static inline NOX_UNUSED float nox_sqrtf(float x) { __asm__("fsqrt.s %0, %1" : "=f"(x) : "f"(x)); return x; }
#elif defined(__GNUC__) && defined(__arm__) && defined(__ARM_FP) && (__ARM_FP & 8)
static inline NOX_UNUSED double nox_sqrt(double x) { __asm__("vsqrt.f64 %P0, %P1" : "=w"(x) : "w"(x)); return x; }
static inline NOX_UNUSED float nox_sqrtf(float x) { __asm__("vsqrt.f32 %0, %1" : "=t"(x) : "t"(x)); return x; }
#else
#define nox_sqrt(x) __builtin_sqrt(x)
#define nox_sqrtf(x) __builtin_sqrtf(x)
#endif

/* builtin.floor and the like, where the C compiler has an instruction for
   them (builtin.has_rounding): nothing calls them elsewhere */
#if defined(__SSE4_1__) || defined(__aarch64__) || defined(__wasm__)
#define NOX_ROUNDS true
#define nox_floor(x) __builtin_floor(x)
#define nox_floorf(x) __builtin_floorf(x)
#define nox_ceil(x) __builtin_ceil(x)
#define nox_ceilf(x) __builtin_ceilf(x)
#define nox_trunc(x) __builtin_trunc(x)
#define nox_truncf(x) __builtin_truncf(x)
#define nox_rint(x) __builtin_rint(x)
#define nox_rintf(x) __builtin_rintf(x)
#else
#define NOX_ROUNDS false
#define nox_floor(x) (__builtin_trap(), (x))
#define nox_floorf(x) (__builtin_trap(), (x))
#define nox_ceil(x) (__builtin_trap(), (x))
#define nox_ceilf(x) (__builtin_trap(), (x))
#define nox_trunc(x) (__builtin_trap(), (x))
#define nox_truncf(x) (__builtin_trap(), (x))
#define nox_rint(x) (__builtin_trap(), (x))
#define nox_rintf(x) (__builtin_trap(), (x))
#endif

/* builtin.fma, where the C compiler has an instruction for both sizes
   (builtin.has_fma): nothing calls it elsewhere */
#if defined(__FP_FAST_FMA) && defined(__FP_FAST_FMAF)
#define NOX_FMA true
#define nox_fma(x, y, z) __builtin_fma(x, y, z)
#define nox_fmaf(x, y, z) __builtin_fmaf(x, y, z)
#else
#define NOX_FMA false
#define nox_fma(x, y, z) (__builtin_trap(), (x) + (y) + (z))
#define nox_fmaf(x, y, z) (__builtin_trap(), (x) + (y) + (z))
#endif

/* The same for a procedure for AVX2 on Windows, which C compiles as those for
   every processor (compiler/levels.nox): in functions of their own */
#if defined(_WIN64) && defined(__x86_64__)
#define NOX_LEVEL static NOX_UNUSED __attribute__((target("avx2,fma"), noinline))
NOX_LEVEL double nox_level_fma(double x, double y, double z) { return __builtin_fma(x, y, z); }
NOX_LEVEL float nox_level_fmaf(float x, float y, float z) { return __builtin_fmaf(x, y, z); }
NOX_LEVEL double nox_level_floor(double x) { return __builtin_floor(x); }
NOX_LEVEL float nox_level_floorf(float x) { return __builtin_floorf(x); }
NOX_LEVEL double nox_level_ceil(double x) { return __builtin_ceil(x); }
NOX_LEVEL float nox_level_ceilf(float x) { return __builtin_ceilf(x); }
NOX_LEVEL double nox_level_trunc(double x) { return __builtin_trunc(x); }
NOX_LEVEL float nox_level_truncf(float x) { return __builtin_truncf(x); }
NOX_LEVEL double nox_level_rint(double x) { return __builtin_rint(x); }
NOX_LEVEL float nox_level_rintf(float x) { return __builtin_rintf(x); }
#endif

/* The prelude's own Linux system calls, for a program without the C
   library (the unwinder's memory, `abort`, `_Exit`, writing out; a
   program makes its own with std.os.linux.syscall): the number and six
   arguments in the registers the kernel reads (0 for those not given),
   and what the kernel returns (-4095 to -1: an error) */
#if defined(__linux__) && defined(__GNUC__) && (defined(__x86_64__) || defined(__aarch64__) || (defined(__riscv) && __riscv_xlen == 64) || defined(__i386__) || defined(__arm__))
static inline NOX_UNUSED uintptr_t nox_syscall(uintptr_t n, uintptr_t a, uintptr_t b, uintptr_t c, uintptr_t d, uintptr_t e, uintptr_t f) {
#if defined(__x86_64__)
    register uintptr_t r10 __asm__("r10") = d;
    register uintptr_t r8 __asm__("r8") = e;
    register uintptr_t r9 __asm__("r9") = f;
    __asm__ __volatile__("syscall" : "+a"(n) : "D"(a), "S"(b), "d"(c), "r"(r10), "r"(r8), "r"(r9) : "rcx", "r11", "memory");
    return n;
#elif defined(__aarch64__)
    register uintptr_t x8 __asm__("x8") = n;
    register uintptr_t x0 __asm__("x0") = a;
    register uintptr_t x1 __asm__("x1") = b;
    register uintptr_t x2 __asm__("x2") = c;
    register uintptr_t x3 __asm__("x3") = d;
    register uintptr_t x4 __asm__("x4") = e;
    register uintptr_t x5 __asm__("x5") = f;
    __asm__ __volatile__("svc 0" : "+r"(x0) : "r"(x8), "r"(x1), "r"(x2), "r"(x3), "r"(x4), "r"(x5) : "memory");
    return x0;
#elif defined(__riscv) && __riscv_xlen == 64
    register uintptr_t a7 __asm__("a7") = n;
    register uintptr_t a0 __asm__("a0") = a;
    register uintptr_t a1 __asm__("a1") = b;
    register uintptr_t a2 __asm__("a2") = c;
    register uintptr_t a3 __asm__("a3") = d;
    register uintptr_t a4 __asm__("a4") = e;
    register uintptr_t a5 __asm__("a5") = f;
    __asm__ __volatile__("ecall" : "+r"(a0) : "r"(a7), "r"(a1), "r"(a2), "r"(a3), "r"(a4), "r"(a5) : "memory");
    return a0;
#elif defined(__i386__)
    /* ebx and ebp can be the C compiler's (PIC base, frame pointer): they
       are saved around the call, the number and their values read from
       memory through eax */
    uintptr_t first[3] = { n, a, f };
    uintptr_t r = (uintptr_t)first;
    __asm__ __volatile__("pushl %%ebp\n\tpushl %%ebx\n\tmovl 8(%%eax), %%ebp\n\tmovl 4(%%eax), %%ebx\n\tmovl (%%eax), %%eax\n\tint $0x80\n\tpopl %%ebx\n\tpopl %%ebp"
                         : "+a"(r) : "c"(b), "d"(c), "S"(d), "D"(e) : "memory");
    return r;
#elif defined(__arm__)
    register uintptr_t r0 __asm__("r0") = a;
    register uintptr_t r1 __asm__("r1") = b;
    register uintptr_t r2 __asm__("r2") = c;
    register uintptr_t r3 __asm__("r3") = d;
    register uintptr_t r4 __asm__("r4") = e;
    register uintptr_t r5 __asm__("r5") = f;
#if defined(__thumb__)
    /* r7, which holds the number, is Thumb's frame pointer: set for the
       call only */
    uintptr_t keep;
    __asm__ __volatile__("mov %[keep], r7\n\tmov r7, %[n]\n\tsvc 0\n\tmov r7, %[keep]"
                         : "+r"(r0), [keep] "=&r"(keep) : [n] "r"(n), "r"(r1), "r"(r2), "r"(r3), "r"(r4), "r"(r5) : "memory");
#else
    register uintptr_t r7 __asm__("r7") = n;
    __asm__ __volatile__("svc 0" : "+r"(r0) : "r"(r7), "r"(r1), "r"(r2), "r"(r3), "r"(r4), "r"(r5) : "memory");
#endif
    return r0;
#endif
}
#endif

/* `f16`: C's `_Float16` where the C compiler has it, else (Clang 18 on
   wasm32, GCC before 12) its 16 bits. Either way the generated code
   computes in `float` and rounds each result back (`float` holds every
   f16 sum, difference, product and quotient exactly enough that this
   gives the correctly rounded one): nox_f16_to_float (exact), and
   nox_f16_from (a double, so any number but a wider float) or
   nox_f16_from_long (a long double), rounded to nearest, ties to even. */
#if defined(__FLT16_MAX__)
typedef _Float16 nox_f16;
#define nox_f16_to_float(h) ((float)(h))
#define nox_f16_from(x) ((nox_f16)(x))
#define nox_f16_from_long(x) ((nox_f16)(x))
#define NOX_F16_LIT(value, bits) ((nox_f16)(value))
#else
typedef uint16_t nox_f16;
#define NOX_F16_LIT(value, bits) ((nox_f16)(bits))
static inline float nox_f16_to_float(nox_f16 h) {
    uint32_t sign = (uint32_t)(h & 0x8000) << 16, e = (h >> 10) & 0x1f, m = h & 0x3ff, bits;
    if (e == 0x1f) {
        bits = sign | 0x7f800000 | (m << 13) | (m ? 0x400000 : 0);   /* inf, nan (made quiet) */
    } else if (e != 0) {
        bits = sign | ((e + 112) << 23) | (m << 13);           /* bias 15 to 127 */
    } else if (m == 0) {
        bits = sign;
    } else {
        for (e = 113; !(m & 0x400); e--) m <<= 1;              /* subnormal: normalized */
        bits = sign | (e << 23) | ((m & 0x3ff) << 13);
    }
    float f;
    __builtin_memcpy(&f, &bits, sizeof f);
    return f;
}
static inline nox_f16 nox_f16_from(double x) {
    uint64_t u;
    __builtin_memcpy(&u, &x, sizeof u);
    uint16_t sign = (uint16_t)(u >> 48) & 0x8000;
    uint64_t abs = u & 0x7fffffffffffffffULL;
    int e = (int)(abs >> 52) - 1023;
    if (e == 1024 && (abs << 12)) {
        /* a NaN keeps the top of its payload, made quiet, as processors do */
        return (nox_f16)(sign | 0x7e00 | ((abs >> 42) & 0x3ff));
    }
    if (e == 1024) return (nox_f16)(sign | 0x7c00);            /* inf */
    if (e > 15) return (nox_f16)(sign | 0x7c00);               /* too big: inf */
    if (e < -25) return (nox_f16)sign;                         /* under half the smallest: 0 */
    uint64_t m = (abs & 0xfffffffffffffULL) | (1ULL << 52);
    int shift = e >= -14 ? 42 : 28 - e;                        /* 11 bits kept, fewer below 2^-14 */
    uint64_t k = m >> shift, rest = m & ((1ULL << shift) - 1), half = 1ULL << (shift - 1);
    if (rest > half || (rest == half && (k & 1))) k++;         /* a carry goes into the exponent */
    return (nox_f16)(sign | (e >= -14 ? ((uint32_t)(e + 14) << 10) + k : k));
}
static inline nox_f16 nox_f16_from_long(long double x) {
    /* to a double rounded to odd (cut toward zero, its last bit set when
       anything was cut), which rounds to the same f16 as x itself */
    double d = (double)x;
    if (d == d && d - d == 0 && (long double)d != x) {
        uint64_t u;
        __builtin_memcpy(&u, &d, sizeof u);
        if ((d < 0 ? -(long double)d : (long double)d) > (x < 0 ? -x : x)) u--;
        u |= 1;
        __builtin_memcpy(&d, &u, sizeof d);
    }
    return nox_f16_from(d);
}
#endif

#if defined(NOX_NO_LIBC)
/* ---- the C library's functions, without it (Linux, system calls) ---- */
#if defined(__x86_64__)
#define NOX_SYS_WRITE 1
#define NOX_SYS_MMAP 9
#define NOX_SYS_MUNMAP 11
#define NOX_SYS_GETPID 39
#define NOX_SYS_KILL 62
#define NOX_SYS_EXIT_GROUP 231
#elif defined(__aarch64__) || (defined(__riscv) && __riscv_xlen == 64)
#define NOX_SYS_WRITE 64
#define NOX_SYS_MMAP 222
#define NOX_SYS_MUNMAP 215
#define NOX_SYS_GETPID 172
#define NOX_SYS_KILL 129
#define NOX_SYS_EXIT_GROUP 94
#elif defined(__i386__)
#define NOX_SYS_WRITE 4
#define NOX_SYS_MMAP 192                /* mmap2 */
#define NOX_SYS_MUNMAP 91
#define NOX_SYS_GETPID 20
#define NOX_SYS_KILL 37
#define NOX_SYS_EXIT_GROUP 252
#elif defined(__arm__)
#define NOX_SYS_WRITE 4
#define NOX_SYS_MMAP 192                /* mmap2 */
#define NOX_SYS_MUNMAP 91
#define NOX_SYS_GETPID 20
#define NOX_SYS_KILL 37
#define NOX_SYS_EXIT_GROUP 248
#endif
#if defined(__clang__)
#define NOX_NO_LOOP_CALLS __attribute__((no_builtin("memcpy", "memmove", "memset", "bcmp")))
#elif defined(__GNUC__)
#define NOX_NO_LOOP_CALLS __attribute__((optimize("no-tree-loop-distribute-patterns")))
#else
#define NOX_NO_LOOP_CALLS
#endif
/* The C compiler calls these on its own (copies, zeroing, lengths; a loop
   that copies bytes too). Most are of a few bytes: those are two moves
   that may overlap, with no loop and none of the start-up time of
   `rep movsb`, which the long ones use on x86-64. */
#if defined(__x86_64__) || defined(__aarch64__)
typedef uint16_t nox_w2 __attribute__((aligned(1), may_alias));
typedef uint32_t nox_w4 __attribute__((aligned(1), may_alias));
typedef uint64_t nox_w8 __attribute__((aligned(1), may_alias));
typedef uint8_t nox_w16 __attribute__((vector_size(16), aligned(1), may_alias));
#define NOX_LONG_COPY 2048

/* `n` bytes, 64 at most, all read before any is written */
static inline __attribute__((always_inline)) void nox_copy_short(uint8_t *d, const uint8_t *s, size_t n) {
    if (n > 32) {
        nox_w16 a = *(const nox_w16 *)s, b = *(const nox_w16 *)(s + 16), y = *(const nox_w16 *)(s + n - 32), z = *(const nox_w16 *)(s + n - 16);
        *(nox_w16 *)d = a; *(nox_w16 *)(d + 16) = b; *(nox_w16 *)(d + n - 32) = y; *(nox_w16 *)(d + n - 16) = z;
    } else if (n > 16) {
        nox_w16 a = *(const nox_w16 *)s, z = *(const nox_w16 *)(s + n - 16);
        *(nox_w16 *)d = a; *(nox_w16 *)(d + n - 16) = z;
    } else if (n >= 8) {
        uint64_t a = *(const nox_w8 *)s, z = *(const nox_w8 *)(s + n - 8);
        *(nox_w8 *)d = a; *(nox_w8 *)(d + n - 8) = z;
    } else if (n >= 4) {
        uint32_t a = *(const nox_w4 *)s, z = *(const nox_w4 *)(s + n - 4);
        *(nox_w4 *)d = a; *(nox_w4 *)(d + n - 4) = z;
    } else if (n > 0) {
        uint8_t a = s[0], m = s[n / 2], z = s[n - 1];
        d[0] = a; d[n / 2] = m; d[n - 1] = z;
    }
}

/* the bytes from the first to the last: right too where `dst` is below
   `src` and they overlap */
NOX_WEAK NOX_NO_LOOP_CALLS void *memcpy(void *dst, const void *src, size_t n) {
    uint8_t *d = (uint8_t *)dst; const uint8_t *s = (const uint8_t *)src;
    if (n <= 64) { nox_copy_short(d, s, n); return dst; }
#if defined(__x86_64__)
    if (n >= NOX_LONG_COPY) {
        void *to = dst;
        __asm__ __volatile__("rep movsb" : "+D"(to), "+S"(src), "+c"(n) : : "memory");
        return dst;
    }
#endif
    nox_w16 y = *(const nox_w16 *)(s + n - 32), z = *(const nox_w16 *)(s + n - 16);
    uint8_t *end = d + n;
    for (size_t left = n - 32; left > 0 && left <= n; left -= 32, d += 32, s += 32) {
        nox_w16 a = *(const nox_w16 *)s, b = *(const nox_w16 *)(s + 16);
        *(nox_w16 *)d = a; *(nox_w16 *)(d + 16) = b;
    }
    *(nox_w16 *)(end - 32) = y; *(nox_w16 *)(end - 16) = z;
    return dst;
}
NOX_WEAK NOX_NO_LOOP_CALLS void *memmove(void *dst, const void *src, size_t n) {
    uint8_t *d = (uint8_t *)dst; const uint8_t *s = (const uint8_t *)src;
    if (n <= 64) { nox_copy_short(d, s, n); return dst; }
    if ((uintptr_t)d - (uintptr_t)s >= n) return memcpy(dst, src, n);   /* no overlap from below */
    nox_w16 a = *(const nox_w16 *)s, b = *(const nox_w16 *)(s + 16);
    for (; n > 32; n -= 32) {
        nox_w16 y = *(const nox_w16 *)(s + n - 32), z = *(const nox_w16 *)(s + n - 16);
        *(nox_w16 *)(d + n - 32) = y; *(nox_w16 *)(d + n - 16) = z;
    }
    *(nox_w16 *)d = a; *(nox_w16 *)(d + 16) = b;
    return dst;
}
NOX_WEAK NOX_NO_LOOP_CALLS void *memset(void *dst, int c, size_t n) {
    uint8_t *d = (uint8_t *)dst;
    uint64_t w = (uint8_t)c * 0x0101010101010101ull;
    if (n < 16) {
        if (n >= 8) { *(nox_w8 *)d = w; *(nox_w8 *)(d + n - 8) = w; }
        else if (n >= 4) { *(nox_w4 *)d = (uint32_t)w; *(nox_w4 *)(d + n - 4) = (uint32_t)w; }
        else if (n > 0) { d[0] = (uint8_t)w; d[n / 2] = (uint8_t)w; d[n - 1] = (uint8_t)w; }
        return dst;
    }
#if defined(__x86_64__)
    if (n >= NOX_LONG_COPY) {
        void *to = dst;
        __asm__ __volatile__("rep stosb" : "+D"(to), "+c"(n) : "a"(c) : "memory");
        return dst;
    }
#endif
    for (size_t i = 0; i < n - 16; i += 16) { *(nox_w8 *)(d + i) = w; *(nox_w8 *)(d + i + 8) = w; }
    *(nox_w8 *)(d + n - 16) = w; *(nox_w8 *)(d + n - 8) = w;
    return dst;
}
/* 8 bytes at a time (as numbers whose first byte counts most, where they
   differ), the last ones with some again */
NOX_WEAK NOX_NO_LOOP_CALLS int memcmp(const void *a, const void *b, size_t n) {
    const uint8_t *x = (const uint8_t *)a, *y = (const uint8_t *)b;
    if (n < 8) {
        for (; n; n--, x++, y++) if (*x != *y) return *x < *y ? -1 : 1;
        return 0;
    }
    uint64_t p, q;
    for (; n > 8; n -= 8, x += 8, y += 8) {
        p = *(const nox_w8 *)x; q = *(const nox_w8 *)y;
        if (p != q) goto differ;
    }
    p = *(const nox_w8 *)(x + n - 8); q = *(const nox_w8 *)(y + n - 8);
    if (p == q) return 0;
differ:
    return __builtin_bswap64(p) < __builtin_bswap64(q) ? -1 : 1;
}
#else
NOX_WEAK NOX_NO_LOOP_CALLS void *memcpy(void *dst, const void *src, size_t n) {
    uint8_t *d = (uint8_t *)dst; const uint8_t *s = (const uint8_t *)src;
    while (n--) *d++ = *s++;
    return dst;
}
NOX_WEAK NOX_NO_LOOP_CALLS void *memmove(void *dst, const void *src, size_t n) {
    uint8_t *d = (uint8_t *)dst; const uint8_t *s = (const uint8_t *)src;
    if ((uintptr_t)d - (uintptr_t)s >= n) return memcpy(dst, src, n);   /* no overlap from below */
    d += n; s += n;
    while (n--) *--d = *--s;
    return dst;
}
NOX_WEAK NOX_NO_LOOP_CALLS void *memset(void *dst, int c, size_t n) {
    uint8_t *d = (uint8_t *)dst;
    while (n--) *d++ = (uint8_t)c;
    return dst;
}
NOX_WEAK NOX_NO_LOOP_CALLS int memcmp(const void *a, const void *b, size_t n) {
    const uint8_t *x = (const uint8_t *)a, *y = (const uint8_t *)b;
    for (; n; n--, x++, y++) if (*x != *y) return *x < *y ? -1 : 1;
    return 0;
}
#endif
NOX_WEAK NOX_NO_LOOP_CALLS size_t strlen(const char *s) {
    size_t n = 0;
    while (s[n]) n++;
    return n;
}
#if defined(__aarch64__)
/* libgcc's atomic operations ask it whether the processor has its own
   instructions for them, before `main`: no code runs there in a program
   without the C library, so they do without */
NOX_WEAK unsigned long __getauxval(unsigned long type) {
    (void)type;
    return 0;
}
#endif

#if defined(NOX_CALL_STACK)
/* builtin.call_stack walks the stack with the C compiler's unwinder
   (libgcc's _Unwind_Backtrace), which asks the C library where the
   program's unwinding tables are (.eh_frame_hdr: the driver links with
   --eh-frame-hdr) and calls a few of its functions. The program is one
   file, found from its ELF header (`__ehdr_start`, which the linker
   defines). */
#if UINTPTR_MAX > 0xffffffffu
typedef struct { uint32_t type, flags; uint64_t offset, vaddr, paddr, filesz, memsz, align; } nox_elf_phdr;
#define NOX_ELF_PHOFF(h) (*(const uint64_t *)((h) + 32))
#define NOX_ELF_PHNUM(h) (*(const uint16_t *)((h) + 56))
#else
typedef struct { uint32_t type, offset, vaddr, paddr, filesz, memsz, flags, align; } nox_elf_phdr;
#define NOX_ELF_PHOFF(h) (*(const uint32_t *)((h) + 28))
#define NOX_ELF_PHNUM(h) (*(const uint16_t *)((h) + 44))
#endif
extern const char __ehdr_start[] __attribute__((visibility("hidden")));
/* the program headers, how many, and where the program is against where
   it was linked */
static const nox_elf_phdr *nox_elf_headers(size_t *count, uintptr_t *bias) {
    const nox_elf_phdr *ph = (const nox_elf_phdr *)(__ehdr_start + NOX_ELF_PHOFF(__ehdr_start));
    *count = NOX_ELF_PHNUM(__ehdr_start);
    *bias = 0;
    for (size_t i = 0; i < *count; i++) {
        if (ph[i].type == 1 && ph[i].offset == 0) {     /* PT_LOAD with the ELF header */
            *bias = (uintptr_t)__ehdr_start - (uintptr_t)ph[i].vaddr;
            break;
        }
    }
    return ph;
}
/* glibc's (2.35 on; the unwinder of a GCC built against it asks this) */
struct dl_find_object {
    unsigned long long dlfo_flags;
    void *dlfo_map_start, *dlfo_map_end;
    void *dlfo_link_map;
    void *dlfo_eh_frame;
    unsigned long long dlfo_reserved[7];
};
NOX_WEAK int _dl_find_object(void *pc, struct dl_find_object *out) {
    size_t n; uintptr_t bias;
    const nox_elf_phdr *ph = nox_elf_headers(&n, &bias);
    uintptr_t low = UINTPTR_MAX, high = 0, eh = 0;
    for (size_t i = 0; i < n; i++) {
        if (ph[i].type == 1) {                              /* PT_LOAD */
            uintptr_t start = bias + (uintptr_t)ph[i].vaddr;
            if (start < low) low = start;
            if (start + (uintptr_t)ph[i].memsz > high) high = start + (uintptr_t)ph[i].memsz;
        } else if (ph[i].type == 0x6474e550) {              /* PT_GNU_EH_FRAME */
            eh = bias + (uintptr_t)ph[i].vaddr;
        }
    }
    if ((uintptr_t)pc < low || (uintptr_t)pc >= high) return -1;
    __builtin_memset(out, 0, sizeof *out);
    out->dlfo_map_start = (void *)low;
    out->dlfo_map_end = (void *)high;
    out->dlfo_eh_frame = (void *)eh;
    return 0;
}
/* the C library's (what an older GCC's unwinder asks) */
struct dl_phdr_info {
    uintptr_t dlpi_addr;
    const char *dlpi_name;
    const nox_elf_phdr *dlpi_phdr;
    uint16_t dlpi_phnum;
};
NOX_WEAK int dl_iterate_phdr(int (*f)(struct dl_phdr_info *, size_t, void *), void *data) {
    size_t n; uintptr_t bias;
    struct dl_phdr_info info;
    info.dlpi_phdr = nox_elf_headers(&n, &bias);
    info.dlpi_addr = bias;
    info.dlpi_name = "";
    info.dlpi_phnum = (uint16_t)n;
    return f(&info, sizeof info, data);
}
/* (the unwinder's, looking at how a table is written) */
NOX_WEAK NOX_NO_LOOP_CALLS char *strchr(const char *s, int c) {
    for (;; s++) {
        if (*s == (char)c) return (char *)s;
        if (!*s) return NULL;
    }
}
/* the unwinder's memory, if it is ever asked to keep tables (no one
   registers any here): its own pages, the size before them */
NOX_WEAK void *malloc(size_t n) {
    uintptr_t p = nox_syscall(NOX_SYS_MMAP, 0, n + 16, 3, 0x22, (uintptr_t)-1, 0);   /* read, write; private, anonymous */
    if (p > (uintptr_t)-4096) return NULL;
    *(size_t *)p = n + 16;
    return (void *)(p + 16);
}
NOX_WEAK void free(void *q) {
    if (q) nox_syscall(NOX_SYS_MUNMAP, (uintptr_t)q - 16, *(size_t *)((uintptr_t)q - 16), 0, 0, 0, 0);
}
/* what the unwinder calls on tables it can't read: SIGABRT, as the C
   library's */
NOX_WEAK NOX_NORETURN void abort(void) {
    nox_syscall(NOX_SYS_KILL, nox_syscall(NOX_SYS_GETPID, 0, 0, 0, 0, 0, 0), 6, 0, 0, 0, 0);
    for (;;) nox_syscall(NOX_SYS_EXIT_GROUP, 127, 0, 0, 0, 0, 0);
}
/* the unwinder's locks: a GCC built against glibc 2.34 or later (Debian's
   GCC 14) calls these always, older ones only in a program with threads.
   Each lock is the first int of the C library's type: spun on, as nothing
   holds one for long (the unwinder's first-use set-up, its table list) */
static void nox_spin_lock(int *lock) {
    while (__atomic_exchange_n(lock, 1, __ATOMIC_ACQUIRE)) {
        while (__atomic_load_n(lock, __ATOMIC_RELAXED)) {}
    }
}
NOX_WEAK int pthread_mutex_lock(void *mutex) {
    nox_spin_lock((int *)mutex);
    return 0;
}
NOX_WEAK int pthread_mutex_unlock(void *mutex) {
    __atomic_store_n((int *)mutex, 0, __ATOMIC_RELEASE);
    return 0;
}
/* 0 not run, 1 running, 2 done */
NOX_WEAK int pthread_once(int *once, void (*init)(void)) {
    int fresh = 0;
    if (__atomic_compare_exchange_n(once, &fresh, 1, 0, __ATOMIC_ACQUIRE, __ATOMIC_ACQUIRE)) {
        init();
        __atomic_store_n(once, 2, __ATOMIC_RELEASE);
    } else {
        while (__atomic_load_n(once, __ATOMIC_ACQUIRE) != 2) {}
    }
    return 0;
}
/* a wait that wakes at once (callers check their condition again) */
NOX_WEAK int pthread_cond_wait(void *cond, void *mutex) {
    (void)cond;
    pthread_mutex_unlock(mutex);
    pthread_mutex_lock(mutex);
    return 0;
}
NOX_WEAK int pthread_cond_broadcast(void *cond) {
    (void)cond;
    return 0;
}
#endif

/* std's `exit` (lib/std/os/linux_process.nox): runs what std asked to run at
   the end (io's flush), then ends the program */
NOX_NORETURN void nox_linux_exit(int code);
static NOX_NORETURN NOX_UNUSED void nox_c_exit(int code) { nox_linux_exit(code); }
static NOX_NORETURN NOX_UNUSED void nox_c__Exit(int code) {
    for (;;) nox_syscall(NOX_SYS_EXIT_GROUP, (uintptr_t)(code & 255), 0, 0, 0, 0, 0);
}
#define exit nox_c_exit
#define _Exit nox_c__Exit

/* stdout and stderr are their file descriptors, written at once (std
   buffers `print` itself) */
typedef struct nox_c_file FILE;
#define stdout ((FILE *)1)
#define stderr ((FILE *)2)
typedef struct { int fd; char *buf; size_t cap, len; } nox_c_sink;
static void nox_c_put(nox_c_sink *k, const char *p, size_t n) {
    if (k->fd >= 0) {
        while (n) {
            uintptr_t w = nox_syscall(NOX_SYS_WRITE, (uintptr_t)k->fd, (uintptr_t)p, n, 0, 0, 0);
            if (w > (uintptr_t)-4096) break;
            p += w; n -= w; k->len += w;
        }
        return;
    }
    for (size_t i = 0; i < n; i++, k->len++) if (k->len + 1 < k->cap) k->buf[k->len] = p[i];
}
static void nox_c_number(nox_c_sink *k, unsigned long long v, bool negative, unsigned base) {
    char digits[24];
    size_t n = 0;
    do { digits[sizeof digits - 1 - n++] = "0123456789abcdef"[v % base]; v /= base; } while (v);
    if (negative) digits[sizeof digits - 1 - n++] = '-';
    nox_c_put(k, digits + sizeof digits - n, n);
}
/* printf's conversions this file and the generated C use: %s, %.*s, %c,
   %d, %u, %x and %p, with the l, ll and z sizes, and %% */
static int nox_c_format(nox_c_sink *k, const char *f, va_list ap) {
    while (*f) {
        if (*f != '%') {
            const char *run = f;
            while (*f && *f != '%') f++;
            nox_c_put(k, run, (size_t)(f - run));
            continue;
        }
        f++;
        int precision = -1;
        if (f[0] == '.' && f[1] == '*') { precision = va_arg(ap, int); f += 2; }
        int size = 0;                     /* 1: long, 2: long long, 3: size_t */
        while (*f == 'l' || *f == 'z') { size = *f == 'z' ? 3 : size + 1; f++; }
        char conversion = *f ? *f++ : 0;
        if (conversion == 's') {
            const char *str = va_arg(ap, const char *);
            if (!str) str = "(null)";
            size_t n = 0;
            while ((precision < 0 || n < (size_t)precision) && str[n]) n++;
            nox_c_put(k, str, n);
        } else if (conversion == 'c') {
            char ch = (char)va_arg(ap, int);
            nox_c_put(k, &ch, 1);
        } else if (conversion == 'd' || conversion == 'i') {
            long long v = size == 3 ? (long long)va_arg(ap, ptrdiff_t) : size == 2 ? va_arg(ap, long long) : size == 1 ? (long long)va_arg(ap, long) : (long long)va_arg(ap, int);
            nox_c_number(k, v < 0 ? 0ULL - (unsigned long long)v : (unsigned long long)v, v < 0, 10);
        } else if (conversion == 'u' || conversion == 'x' || conversion == 'p') {
            unsigned long long v = conversion == 'p' ? (unsigned long long)(uintptr_t)va_arg(ap, void *) : size == 3 ? (unsigned long long)va_arg(ap, size_t) : size == 2 ? va_arg(ap, unsigned long long) : size == 1 ? (unsigned long long)va_arg(ap, unsigned long) : (unsigned long long)va_arg(ap, unsigned);
            if (conversion == 'p') nox_c_put(k, "0x", 2);
            nox_c_number(k, v, false, conversion == 'u' ? 10 : 16);
        } else if (conversion == '%') {
            nox_c_put(k, "%", 1);
        }
    }
    return (int)k->len;
}
static NOX_UNUSED int nox_c_fprintf(FILE *file, const char *f, ...) {
    nox_c_sink k = { (int)(uintptr_t)file, 0, 0, 0 };
    va_list ap;
    va_start(ap, f);
    int n = nox_c_format(&k, f, ap);
    va_end(ap);
    return n;
}
static NOX_UNUSED int nox_c_printf(const char *f, ...) {
    nox_c_sink k = { 1, 0, 0, 0 };
    va_list ap;
    va_start(ap, f);
    int n = nox_c_format(&k, f, ap);
    va_end(ap);
    return n;
}
static NOX_UNUSED int nox_c_snprintf(char *buf, size_t cap, const char *f, ...) {
    nox_c_sink k = { -1, buf, cap, 0 };
    va_list ap;
    va_start(ap, f);
    int n = nox_c_format(&k, f, ap);
    va_end(ap);
    if (cap) buf[k.len < cap ? k.len : cap - 1] = 0;
    return n;
}
static NOX_UNUSED int nox_c_fputs(const char *s, FILE *file) {
    nox_c_sink k = { (int)(uintptr_t)file, 0, 0, 0 };
    nox_c_put(&k, s, strlen(s));
    return 0;
}
static NOX_UNUSED size_t nox_c_fwrite(const void *p, size_t size, size_t count, FILE *file) {
    nox_c_sink k = { (int)(uintptr_t)file, 0, 0, 0 };
    nox_c_put(&k, (const char *)p, size * count);
    return size ? k.len / size : 0;
}
static NOX_UNUSED int nox_c_fflush(FILE *file) { (void)file; return 0; }
#define fprintf nox_c_fprintf
#define printf nox_c_printf
#define snprintf nox_c_snprintf
#define fputs nox_c_fputs
#define fwrite nox_c_fwrite
#define fflush nox_c_fflush
#endif

#ifdef NOX_STD_PANIC
/* std is in the program (noxc defines NOX_STD_PANIC): a failed check
   panics through std's `panic`, so the program's handler (std.Options)
   gets it */
NOX_EXPORT NOX_NORETURN void nox_std_panic(uint8_t *message, size_t length, uint8_t *location, size_t location_length);
#define NOX_TO_STD_PANIC(msg, loc) \
    nox_std_panic((msg).ptr, (msg).len, (uint8_t *)((loc) ? (loc) : ""), (loc) ? strlen(loc) : 0)
#endif

#ifndef NOX_FREESTANDING
static NOX_NORETURN void nox_panic_str(nox_str msg, const char *loc) {
#ifdef NOX_STD_PANIC
    NOX_TO_STD_PANIC(msg, loc);
#else
    fflush(stdout);
    fprintf(stderr, "panic: %.*s\n", (int)msg.len, (const char *)msg.ptr);
    if (loc) fprintf(stderr, "    at %s\n", loc);
    exit(NOX_PANIC_EXIT);
#endif
}
#else
/* The C library's four, as the C compiler expects them (it calls them on
   its own for copies and zeroing). Byte loops: small, and a program that
   needs speed links its own. (NOX_OWN_MEMORY: the machine code has them,
   lib/std/start/arm_memory.nox.) */
#if !defined(NOX_OWN_MEMORY)
#if defined(__GNUC__) && !defined(__clang__)
#define NOX_NO_LOOP_CALLS __attribute__((optimize("no-tree-loop-distribute-patterns")))
#else
#define NOX_NO_LOOP_CALLS
#endif
NOX_WEAK NOX_NO_LOOP_CALLS void *memcpy(void *dst, const void *src, size_t n) {
    uint8_t *d = (uint8_t *)dst; const uint8_t *s = (const uint8_t *)src;
    while (n--) *d++ = *s++;
    return dst;
}
NOX_WEAK NOX_NO_LOOP_CALLS void *memmove(void *dst, const void *src, size_t n) {
    uint8_t *d = (uint8_t *)dst; const uint8_t *s = (const uint8_t *)src;
    if (d < s) { while (n--) *d++ = *s++; }
    else { d += n; s += n; while (n--) *--d = *--s; }
    return dst;
}
NOX_WEAK NOX_NO_LOOP_CALLS void *memset(void *dst, int c, size_t n) {
    uint8_t *d = (uint8_t *)dst;
    while (n--) *d++ = (uint8_t)c;
    return dst;
}
NOX_WEAK int memcmp(const void *a, const void *b, size_t n) {
    const uint8_t *x = (const uint8_t *)a, *y = (const uint8_t *)b;
    for (; n; n--, x++, y++) if (*x != *y) return *x < *y ? -1 : 1;
    return 0;
}
#endif
#if defined(__ARM_EABI__)
/* ARM's names for the same (what Clang calls for struct copies and
   zeroing on ARM): the arguments of memset are in another order */
#define NOX_AEABI_COPY(name) NOX_WEAK void name(void *dst, const void *src, size_t n) { memmove(dst, src, n); }
#define NOX_AEABI_FILL(name) NOX_WEAK void name(void *dst, size_t n, int c) { memset(dst, c, n); }
#define NOX_AEABI_CLEAR(name) NOX_WEAK void name(void *dst, size_t n) { memset(dst, 0, n); }
NOX_AEABI_COPY(__aeabi_memcpy) NOX_AEABI_COPY(__aeabi_memcpy4) NOX_AEABI_COPY(__aeabi_memcpy8)
NOX_AEABI_COPY(__aeabi_memmove) NOX_AEABI_COPY(__aeabi_memmove4) NOX_AEABI_COPY(__aeabi_memmove8)
NOX_AEABI_FILL(__aeabi_memset) NOX_AEABI_FILL(__aeabi_memset4) NOX_AEABI_FILL(__aeabi_memset8)
NOX_AEABI_CLEAR(__aeabi_memclr) NOX_AEABI_CLEAR(__aeabi_memclr4) NOX_AEABI_CLEAR(__aeabi_memclr8)
#endif
NOX_HELPER size_t nox_strlen(const char *s) {
    size_t n = 0;
    while (s[n]) n++;
    return n;
}
#define strlen nox_strlen

/* A panic in a program without std (with std, its `Options.panic`): a
   C handler linked with the program, or a trap (the debugger stops
   there). */
NOX_WEAK NOX_NORETURN void nox_rt_panic(const uint8_t *msg, size_t len, const char *loc) {
    (void)msg; (void)len; (void)loc;
    __builtin_trap();
}
/* `main` returned (with its exit code): the program's handler, or wait
   forever; on Wasm, back to the host with the code (`nox_wasm_main`) */
#ifdef __wasm__
NOX_SHARED int nox_wasm_exit_code;
NOX_WEAK void nox_rt_exit(int code) {
    nox_wasm_exit_code = code;
}
#else
NOX_WEAK void nox_rt_exit(int code) {
    (void)code;
    for (;;) { }
}
#endif
NOX_HELPER NOX_NORETURN void nox_panic_str(nox_str msg, const char *loc) {
#ifdef NOX_STD_PANIC
    NOX_TO_STD_PANIC(msg, loc);
#else
    nox_rt_panic(msg.ptr, msg.len, loc);
#endif
}
#endif

NOX_HELPER NOX_NORETURN void nox_panic(const char *msg, const char *loc) {
    nox_str s = {(uint8_t *)msg, strlen(msg)};
    nox_panic_str(s, loc);
}

/* Checked `a + b`, `a - b`, `a * b`, `a / b` and `a % b` of a debug
   build as procedures its C calls, one per C type (spaces as `_`:
   nox_add_int64_t, nox_div_unsigned_long), rather than each check written
   out where it is used (Gen.checked_op): less C, which gcc compiles a
   quarter faster at -O0 in arithmetic-heavy code. `s`: whether the type
   is signed (`x / -1` checks for the minimum, `x % -1` is 0). */
#ifdef NOX_TRAP_CHECKS
#define nox_fail_arith(msg, loc) __builtin_trap()
#else
#define nox_fail_arith(msg, loc) nox_panic(msg, loc)
#endif
#define NOX_ARITH(name, T, s) \
    NOX_HELPER inline NOX_UNUSED T nox_add_##name(T a, T b, const char *loc) { \
        T r; if (__builtin_add_overflow(a, b, &r)) nox_fail_arith("integer overflow", loc); return r; } \
    NOX_HELPER inline NOX_UNUSED T nox_sub_##name(T a, T b, const char *loc) { \
        T r; if (__builtin_sub_overflow(a, b, &r)) nox_fail_arith("integer overflow", loc); return r; } \
    NOX_HELPER inline NOX_UNUSED T nox_mul_##name(T a, T b, const char *loc) { \
        T r; if (__builtin_mul_overflow(a, b, &r)) nox_fail_arith("integer overflow", loc); return r; } \
    NOX_HELPER inline NOX_UNUSED T nox_div_##name(T a, T d, const char *loc) { \
        T r; if (!d) nox_fail_arith("division by zero", loc); \
        if (s && d == (T)-1) { if (__builtin_sub_overflow((T)0, a, &r)) nox_fail_arith("integer overflow", loc); return r; } \
        return (T)(a / d); } \
    NOX_HELPER inline NOX_UNUSED T nox_rem_##name(T a, T d, const char *loc) { \
        if (!d) nox_fail_arith("division by zero", loc); \
        return s && d == (T)-1 ? (T)0 : (T)(a % d); }
#ifdef __CHAR_UNSIGNED__
#define NOX_CHAR_SIGNED 0
#else
#define NOX_CHAR_SIGNED 1
#endif
NOX_ARITH(int8_t, int8_t, 1)
NOX_ARITH(int16_t, int16_t, 1)
NOX_ARITH(int32_t, int32_t, 1)
NOX_ARITH(int64_t, int64_t, 1)
NOX_ARITH(uint8_t, uint8_t, 0)
NOX_ARITH(uint16_t, uint16_t, 0)
NOX_ARITH(uint32_t, uint32_t, 0)
NOX_ARITH(uint64_t, uint64_t, 0)
NOX_ARITH(intptr_t, intptr_t, 1)
NOX_ARITH(uintptr_t, uintptr_t, 0)
NOX_ARITH(size_t, size_t, 0)
NOX_ARITH(ptrdiff_t, ptrdiff_t, 1)
NOX_ARITH(char, char, NOX_CHAR_SIGNED)
NOX_ARITH(signed_char, signed char, 1)
NOX_ARITH(unsigned_char, unsigned char, 0)
NOX_ARITH(short, short, 1)
NOX_ARITH(unsigned_short, unsigned short, 0)
NOX_ARITH(int, int, 1)
NOX_ARITH(unsigned_int, unsigned int, 0)
NOX_ARITH(long, long, 1)
NOX_ARITH(unsigned_long, unsigned long, 0)
NOX_ARITH(long_long, long long, 1)
NOX_ARITH(unsigned_long_long, unsigned long long, 0)
#undef NOX_ARITH

/* Crashes in debug and safe builds (noxc defines NOX_CRASH_HANDLER there,
   in programs and tests, not libraries): a stack overflow or a bad memory
   access panics like a failed check, with a message and NOX_PANIC_EXIT,
   after flushing what was printed, instead of a silent kill by the OS.
   Left out under the sanitizers, which have their own handlers. */
#if defined(__has_feature)
#if __has_feature(address_sanitizer) || __has_feature(thread_sanitizer)
#define NOX_NO_CRASH_HANDLER 1
#endif
#endif
#if defined(__SANITIZE_ADDRESS__) || defined(__SANITIZE_THREAD__)
#define NOX_NO_CRASH_HANDLER 1
#endif
#if defined(NOX_NO_LIBC)
#define NOX_NO_CRASH_HANDLER 1          /* std/start/linux.nox has it */
#endif
#if defined(NOX_CRASH_HANDLER) && !defined(NOX_NO_CRASH_HANDLER) && (defined(__unix__) || defined(__APPLE__))
#include <signal.h>
#include <unistd.h>
#include <sys/resource.h>
static _Thread_local uintptr_t nox_stack_top;   /* an address near the top of this thread's stack */
static size_t nox_stack_size;             /* the main thread's, and the default of the others */
static _Thread_local uintptr_t nox_guard_at, nox_guard_size;   /* the running fiber's guard page (std.stream.Evented) */
static void nox_crash_write(const char *s) {
    size_t n = strlen(s);
    while (n) { ssize_t w = write(2, s, n); if (w <= 0) break; s += w; n -= (size_t)w; }
}
static void nox_on_crash(int sig, siginfo_t *info, void *uctx) {
    (void)uctx;
    static volatile sig_atomic_t crashing;
    if (crashing) _Exit(NOX_PANIC_EXIT);  /* crashed again while reporting */
    crashing = 1;
    uintptr_t at = (uintptr_t)info->si_addr;
    /* a fault just below the stack (in its guard page) is an overflow */
    bool overflow = nox_stack_size && at < nox_stack_top && nox_stack_top - at <= nox_stack_size + 65536;
    if (at >= nox_guard_at && at - nox_guard_at < nox_guard_size) overflow = true;   /* a fiber's */
    if (overflow) {
        nox_crash_write("panic: stack overflow\n");
    } else {
        char msg[80];
        bool bus = sig == SIGBUS;
#if defined(__APPLE__)
        bus = false;                       /* macOS: SIGBUS for a page it may not touch (a guard page) */
#endif
        snprintf(msg, sizeof msg, "panic: %s at address 0x%llx\n",
                 bus ? "bus error" : "segmentation fault", (unsigned long long)at);
        nox_crash_write(msg);
    }
    exit(NOX_PANIC_EXIT);                 /* as a panic: runs atexit, which flushes print's buffer */
}
/* the handler runs on a stack of its own, one per thread, so that it
   works after an overflow (std.thread sets it up for the threads it starts,
   through nox_rt_thread_start) */
static NOX_UNUSED void nox_crash_thread_init(void *stack_top) {
    static _Thread_local char alt[65536];
    nox_stack_top = (uintptr_t)stack_top;
    stack_t ss = {0};
    ss.ss_sp = alt;
    ss.ss_size = sizeof alt;
    sigaltstack(&ss, NULL);
}
static void nox_crash_init(void *stack_top) {
    struct rlimit rl;
    if (getrlimit(RLIMIT_STACK, &rl) == 0 && rl.rlim_cur != RLIM_INFINITY) nox_stack_size = (size_t)rl.rlim_cur;
    nox_crash_thread_init(stack_top);
    struct sigaction sa;
    memset(&sa, 0, sizeof sa);
    sa.sa_sigaction = nox_on_crash;
    sa.sa_flags = SA_SIGINFO | SA_ONSTACK | SA_NODEFER;
    sigemptyset(&sa.sa_mask);
    sigaction(SIGSEGV, &sa, NULL);
    sigaction(SIGBUS, &sa, NULL);
}
#elif defined(NOX_CRASH_HANDLER) && !defined(NOX_NO_CRASH_HANDLER) && defined(_WIN32)
/* the few Win32 declarations needed, without <windows.h> and its macros
   (`small`, `near`, `min`...), which would clash with generated names */
typedef struct nox_w32_record {
    uint32_t code, flags;
    struct nox_w32_record *next;
    void *address;
    uint32_t count;
    uintptr_t info[15];
} nox_w32_record;
typedef struct { nox_w32_record *record; void *context; } nox_w32_pointers;
typedef long (__attribute__((stdcall)) *nox_w32_filter)(nox_w32_pointers *);
extern nox_w32_filter __attribute__((stdcall)) nox_w32_set_filter(nox_w32_filter) __asm__(NOX_SYM("SetUnhandledExceptionFilter"));
extern int __attribute__((stdcall)) nox_w32_stack_guarantee(unsigned long *) __asm__(NOX_SYM("SetThreadStackGuarantee"));
#define NOX_W32_STACK_OVERFLOW 0xC00000FDu
#define NOX_W32_ACCESS_VIOLATION 0xC0000005u
static long __attribute__((stdcall)) nox_on_crash(nox_w32_pointers *e) {
    static volatile long crashing;
    uint32_t code = e->record->code;
    if (code != NOX_W32_STACK_OVERFLOW && code != NOX_W32_ACCESS_VIOLATION) return 0;  /* EXCEPTION_CONTINUE_SEARCH */
    if (__atomic_exchange_n(&crashing, 1, __ATOMIC_SEQ_CST)) _Exit(NOX_PANIC_EXIT);
    if (code == NOX_W32_STACK_OVERFLOW) {
        fputs("panic: stack overflow\n", stderr);
    } else {
        fprintf(stderr, "panic: segmentation fault at address 0x%llx\n", (unsigned long long)e->record->info[1]);
    }
    fflush(stderr);
    exit(NOX_PANIC_EXIT);                 /* as a panic: runs atexit, which flushes print's buffer */
}
static NOX_UNUSED void nox_crash_thread_init(void *stack_top) {
    (void)stack_top;
    unsigned long reserve = 65536;        /* room for the handler after an overflow */
    nox_w32_stack_guarantee(&reserve);
}
static void nox_crash_init(void *stack_top) {
    nox_crash_thread_init(stack_top);
    nox_w32_set_filter(nox_on_crash);
}
#else
static NOX_UNUSED void nox_crash_thread_init(void *stack_top) { (void)stack_top; }
static NOX_UNUSED void nox_crash_init(void *stack_top) { (void)stack_top; }
#endif
/* std.stream.Evented, switching fibers: the guard page below the stack
   that runs next (none: 0), for the crash handler */
#if defined(NOX_OWN_START)
/* lib/std/start/with_c.nox's */
#elif NOX_ONCE
#if defined(__GNUC__) && !defined(_WIN32)
__attribute__((weak))
#endif
void nox_rt_fiber_guard(void *at, size_t size) {
#if defined(NOX_CRASH_HANDLER) && !defined(NOX_NO_CRASH_HANDLER) && (defined(__unix__) || defined(__APPLE__))
    nox_guard_at = (uintptr_t)at;
    nox_guard_size = size;
#else
    (void)at; (void)size;
#endif
}
#else
void nox_rt_fiber_guard(void *at, size_t size);
#endif

/* std.panic while it prints a panic (the printing failed): stops at once,
   without flushing or atexit procedures, which may be what failed */
#if defined(NOX_OWN_START)
/* lib/std/start/with_c.nox's */
#elif NOX_ONCE
#if defined(__GNUC__) && !defined(_WIN32)
__attribute__((weak))
#endif
NOX_NORETURN void nox_rt_panic_again(void) {
#ifndef NOX_FREESTANDING
    fputs("panic: another panic while printing one\n", stderr);
    _Exit(NOX_PANIC_EXIT);
#else
    __builtin_trap();
#endif
}
#else
NOX_NORETURN void nox_rt_panic_again(void);
#endif

#if defined(NOX_OWN_START)
/* lib/std/start/with_c.nox's */
#elif NOX_ONCE
/* called first by every thread std.thread starts (an `extern` there), and
   by each fiber's: the crash handler's stack for that thread */
#if defined(__GNUC__) && !defined(_WIN32)
__attribute__((weak))
#endif
void nox_rt_thread_start(void) {
    char here;
    nox_crash_thread_init(&here);
#if defined(_WIN32) && defined(__x86_64__)
    /* Windows starts a thread with the x87's results rounded to a double's
       53 bits; an f80 has 64 (MinGW's start-up code sees to the first) */
    __asm__ __volatile__("fninit");
#endif
}
#else
void nox_rt_thread_start(void);
#endif

/* std.heap.DebugAllocator: memory the program may not touch (freed, held
   back), may write but not read yet (just allocated: undefined), or may
   use again (defined). Told to AddressSanitizer when it watches the
   program, and to Valgrind's memcheck in debug and safe builds when its
   header is installed; nothing otherwise. */
#if defined(__SANITIZE_ADDRESS__)
#define NOX_ASAN 1
#elif defined(__has_feature)
#if __has_feature(address_sanitizer)
#define NOX_ASAN 1
#endif
#endif
#if defined(NOX_ASAN)
void __asan_poison_memory_region(void const volatile *addr, size_t size);
void __asan_unpoison_memory_region(void const volatile *addr, size_t size);
#elif defined(NOX_CHECKED) && !defined(NOX_FREESTANDING) && defined(__has_include)
#if __has_include(<valgrind/memcheck.h>)
#include <valgrind/memcheck.h>
#define NOX_VALGRIND 1
#endif
#endif
#if defined(NOX_OWN_START)
/* lib/std/start/with_c.nox's */
#elif NOX_ONCE
#if defined(__GNUC__) && !defined(_WIN32)
__attribute__((weak))
#endif
void nox_rt_mark_freed(void *p, size_t n) {
#if defined(NOX_ASAN)
    __asan_poison_memory_region(p, n);
#elif defined(NOX_VALGRIND)
    (void)VALGRIND_MAKE_MEM_NOACCESS(p, n);
#else
    (void)p; (void)n;
#endif
}
#else
void nox_rt_mark_freed(void *p, size_t n);
#endif
#if defined(NOX_OWN_START)
/* lib/std/start/with_c.nox's */
#elif NOX_ONCE
#if defined(__GNUC__) && !defined(_WIN32)
__attribute__((weak))
#endif
void nox_rt_mark_undefined(void *p, size_t n) {
#if defined(NOX_ASAN)
    __asan_unpoison_memory_region(p, n);
#elif defined(NOX_VALGRIND)
    (void)VALGRIND_MAKE_MEM_UNDEFINED(p, n);
#else
    (void)p; (void)n;
#endif
}
#else
void nox_rt_mark_undefined(void *p, size_t n);
#endif
#if defined(NOX_OWN_START)
/* lib/std/start/with_c.nox's */
#elif NOX_ONCE
#if defined(__GNUC__) && !defined(_WIN32)
__attribute__((weak))
#endif
void nox_rt_mark_defined(void *p, size_t n) {
#if defined(NOX_ASAN)
    __asan_unpoison_memory_region(p, n);
#elif defined(NOX_VALGRIND)
    (void)VALGRIND_MAKE_MEM_DEFINED(p, n);
#else
    (void)p; (void)n;
#endif
}
#else
void nox_rt_mark_defined(void *p, size_t n);
#endif

/* whether [a, a+an) and [b, b+bn) share a byte (noalias checks) */
NOX_HELPER NOX_UNUSED bool nox_overlaps(const void *a, size_t an, const void *b, size_t bn) {
    uintptr_t x = (uintptr_t)a, y = (uintptr_t)b;
    return an && bn && x < y + bn && y < x + an;
}

/* Check messages, put together without the C library (no snprintf, so
   they read the same without an OS): text, then decimal numbers. The
   failing path is a function of its own, out of the way, so that each
   check in the program is a compare and a call. */
typedef struct { char *at; size_t len, cap; } nox_msg;

NOX_HELPER NOX_UNUSED void nox_msg_text(nox_msg *m, const char *s) {
    while (*s && m->len + 1 < m->cap) m->at[m->len++] = *s++;
    m->at[m->len] = 0;
}

NOX_HELPER NOX_UNUSED void nox_msg_size(nox_msg *m, size_t v) {
    char digits[24];
    int n = 0;
    do { digits[n++] = (char)('0' + v % 10); v /= 10; } while (v);
    while (n > 0 && m->len + 1 < m->cap) m->at[m->len++] = digits[--n];
    m->at[m->len] = 0;
}

/* `u.name` of a union holding another variant (Gen.held_helper): the
   prefix, the name of the tag it holds (among `n` in `tags` and `names`),
   the suffix; `other` for a tag not there */
NOX_HELPER NOX_UNUSED NOX_NORETURN NOX_COLD void nox_fail_held(const char *prefix, const char *suffix, const uint64_t *tags, const char *const *names, size_t n, uint64_t held, const char *other, const char *loc) {
    for (size_t i = 0; i < n; i++) {
        if (tags[i] == held) {
            char text[192];
            nox_msg m = { text, 0, sizeof text };
            nox_msg_text(&m, prefix);
            nox_msg_text(&m, names[i]);
            nox_msg_text(&m, suffix);
            nox_panic(text, loc);
        }
    }
    nox_panic(other, loc);
}

#ifdef NOX_TRAP_CHECKS
/* `options.checks = .trap`: a failed check stops at once, with no text */
#define nox_fail_index(i, len, loc) __builtin_trap()
#define nox_fail_slice(lo, hi, len, loc) __builtin_trap()
#define nox_fail_vec_len(len, want, loc) __builtin_trap()
#else
NOX_HELPER NOX_UNUSED NOX_NORETURN NOX_COLD void nox_fail_index(size_t i, size_t len, const char *loc) {
    char text[96];
    nox_msg m = { text, 0, sizeof text };
    nox_msg_text(&m, "index out of bounds: index ");
    nox_msg_size(&m, i);
    nox_msg_text(&m, ", length ");
    nox_msg_size(&m, len);
    nox_panic(text, loc);
}

#endif

NOX_HELPER NOX_UNUSED size_t nox_check_index(size_t i, size_t len, const char *loc) {
    if (i >= len) nox_fail_index(i, len, loc);
    return i;
}


#ifndef NOX_TRAP_CHECKS
NOX_HELPER NOX_UNUSED NOX_NORETURN NOX_COLD void nox_fail_slice(size_t lo, size_t hi, size_t len, const char *loc) {
    char text[128];
    nox_msg m = { text, 0, sizeof text };
    nox_msg_text(&m, "slice bounds out of range: [");
    nox_msg_size(&m, lo);
    nox_msg_text(&m, "..");
    nox_msg_size(&m, hi);
    nox_msg_text(&m, "] with length ");
    nox_msg_size(&m, len);
    nox_panic(text, loc);
}

#endif

NOX_HELPER NOX_UNUSED void nox_check_slice(size_t lo, size_t hi, size_t len, const char *loc) {
    if (lo > hi || hi > len) nox_fail_slice(lo, hi, len, loc);
}


#ifdef NOX_NATIVE
/* The native code generator's machine code passes an f16 as the x86-64
   ABI passes `_Float16` (in an SSE register), as the C compiler must too
   for calls between it and the C file. Its arithmetic helpers are Nox's
   (lib/std/start/compiler_rt_64.nox). On a Cortex-M it is in the low half
   of a word register, as the 16 bits are that stand for it here where C
   has no `_Float16` (GCC for the M3). */
#if !defined(__FLT16_MAX__) && !defined(__arm__)
#error "the native code generator needs a C compiler with _Float16 (GCC 12, Clang 15 or later)"
#endif
#endif

#ifndef NOX_TRAP_CHECKS
NOX_HELPER NOX_UNUSED NOX_NORETURN NOX_COLD void nox_fail_vec_len(size_t len, size_t want, const char *loc) {
    char text[96];
    nox_msg m = { text, 0, sizeof text };
    nox_msg_text(&m, "slice of length ");
    nox_msg_size(&m, len);
    nox_msg_text(&m, " for a vector of ");
    nox_msg_size(&m, want);
    nox_msg_text(&m, " items");
    nox_panic(text, loc);
}

#endif

NOX_HELPER NOX_UNUSED void nox_check_vec_len(size_t len, size_t want, const char *loc) {
    if (len != want) nox_fail_vec_len(len, want, loc);
}


/* A pointer to a zero-sized type (`*struct { }`, `*()`): no bits, like
   what it points to (Zig's rule). Reading through one reads nothing; the
   compiler uses nox_zst as the address where C needs one. */
typedef struct { } nox_zptr;
static NOX_UNUSED _Alignas(16) char nox_zst[1];

/* What a table of procedures has where nothing in the program reads it
   (compiler/entries.nox): never called. */
NOX_HELPER NOX_UNUSED NOX_COLD void nox_unread(void) { __builtin_trap(); }

/* Error return trace (debug and safe builds): where an error was returned,
   then each `try` that passed it on. An error handled without `try` drops
   what its call recorded. (`--backend native`: lib/std/start/runtime.nox's
   instead, which macros after the globals name, Gen.trace_macros.) */
#define NOX_TRACE_MAX 32
NOX_SHARED NOX_THREAD_LOCAL const char *nox_trace[NOX_TRACE_MAX];   /* each thread's own */
NOX_SHARED NOX_THREAD_LOCAL size_t nox_trace_len;

/* (a call: written out at each `try`, it was a tenth of what gcc compiled) */
NOX_HELPER NOX_UNUSED NOX_COLD void nox_trace_push(const char *loc) {
    if (nox_trace_len < NOX_TRACE_MAX) NOX_THREAD_AT(nox_trace)[nox_trace_len] = loc;
    nox_trace_len++;
}

NOX_HELPER NOX_UNUSED void nox_trace_print(void) {
#ifndef NOX_FREESTANDING
    if (nox_trace_len == 0) return;
    fprintf(stderr, "error return trace:\n");
    size_t n = nox_trace_len < NOX_TRACE_MAX ? nox_trace_len : NOX_TRACE_MAX;
    const char **at = NOX_THREAD_AT(nox_trace);
    for (size_t i = 0; i < n; i++) fprintf(stderr, "    at %s\n", at[i] ? at[i] : "?");
    if (nox_trace_len > n) fprintf(stderr, "    ... and %zu more\n", nox_trace_len - n);
#endif
}

#if defined(NOX_NO_LIBC)
static NOX_UNUSED void *nox_xalloc(size_t n) {
    uintptr_t p = nox_syscall(NOX_SYS_MMAP, 0, n ? n : 1, 3, 0x22, (uintptr_t)-1, 0);   /* read, write; private, anonymous */
    if (p > (uintptr_t)-4096) nox_panic("out of memory", NULL);
    return (void *)p;
}
#elif !defined(NOX_FREESTANDING)
static NOX_UNUSED void *nox_xalloc(size_t n) {
    void *p = malloc(n ? n : 1);
    if (!p) nox_panic("out of memory", NULL);
    return p;
}
#endif

NOX_HELPER NOX_UNUSED bool nox_str_eq(nox_str a, nox_str b) {
    return a.len == b.len && (a.len == 0 || memcmp(a.ptr, b.ptr, a.len) == 0);
}

#if defined(NOX_FREESTANDING) && defined(NOX_PROGRAM) && defined(__wasm__) && NOX_ONCE
/* WebAssembly without WASI (a page, or any other host; lib/js/nox.js loads
   it): the host calls the export `main`, which runs the program and
   returns main's exit code. */
void nox_start(void);
/* (what Ubuntu's helpers for 128-bit arithmetic want of a C library: they
   check their frames) */
NOX_WEAK uintptr_t __stack_chk_guard = 0x2D79A1F3;
NOX_WEAK NOX_NORETURN void __stack_chk_fail(void) {
    __builtin_trap();
}
__attribute__((export_name("main"))) int nox_wasm_main(void) {
    nox_start();
    return nox_wasm_exit_code;
}
#endif
#if defined(__wasm__) && NOX_ONCE
/* More of WebAssembly's memory, in pages of 64 KiB: the number of the
   first new page, or SIZE_MAX (std.heap.wasm_allocator) */
size_t nox_wasm_memory_grow(size_t pages) {
    return __builtin_wasm_memory_grow(0, pages);
}
#endif

#if defined(NOX_FREESTANDING) && defined(NOX_PROGRAM) && defined(__ARM_ARCH_PROFILE) && __ARM_ARCH_PROFILE == 'M' && NOX_ONCE
/* Cortex-M start-up. std builds the table of handlers while compiling
   (lib/std/start/cortex_m.nox: `options.interrupts`, in `.vector_table`)
   and points it here. The linker script places `.vector_table` at the
   start of flash and defines the usual symbols: `_estack` (the top of the
   stack), `_sidata` (where `.data` is stored in flash), `_sdata`/`_edata`
   and `_sbss`/`_ebss` (in RAM). Every handler is weak: C code can define
   its own (`SysTick_Handler`...) to replace the default, which waits
   forever. */
extern uint32_t _estack, _sidata, _sdata, _edata, _sbss, _ebss;
void nox_start(void);
NOX_WEAK void nox_default_handler(void) {
    for (;;) { }
}
#define NOX_HANDLER(name) void name(void) __attribute__((weak, alias("nox_default_handler")));
NOX_HANDLER(NMI_Handler)
NOX_HANDLER(HardFault_Handler)
NOX_HANDLER(MemManage_Handler)
NOX_HANDLER(BusFault_Handler)
NOX_HANDLER(UsageFault_Handler)
NOX_HANDLER(SVC_Handler)
NOX_HANDLER(DebugMon_Handler)
NOX_HANDLER(PendSV_Handler)
NOX_HANDLER(SysTick_Handler)
NOX_WEAK NOX_NORETURN void Reset_Handler(void) {
    uint32_t *from = &_sidata, *to = &_sdata;
    while (to < &_edata) *to++ = *from++;
    for (to = &_sbss; to < &_ebss; ) *to++ = 0;
#if defined(__ARM_FP)
    *(volatile uint32_t *)0xE000ED88u |= 0xFu << 20;   /* CPACR: the FPU on */
    __asm__ volatile ("dsb\n\tisb" ::: "memory");
#endif
    nox_start();
    for (;;) { }
}
#endif

#if defined(NOX_FUZZ) && !defined(NOX_FREESTANDING)
/* `nox test --fuzz`: the C compiler instruments the program
   (-fsanitize-coverage=trace-pc and trace-cmp) and these functions record
   what a run reached, for std.testing.fuzz (lib/std/testing/fuzz.nox):
   pairs of blocks run one after the other (AFL's edges, hashed into a
   map), and the values compared, which the fuzzer tries in its inputs.
   They aren't instrumented themselves (gcc 12+ and Clang). */
#if defined(__clang__)
#define NOX_NO_COVERAGE __attribute__((no_sanitize("coverage"), unused))
#else
#define NOX_NO_COVERAGE __attribute__((no_sanitize_coverage, unused))
#endif
#define NOX_FUZZ_MAP 65536
#define NOX_FUZZ_CMPS 4096             /* of each size: 1, 2, 4 and 8 bytes */
static uint8_t nox_fuzz_map[NOX_FUZZ_MAP];
static _Thread_local uintptr_t nox_fuzz_prev;
static volatile int nox_fuzz_on;
static uint64_t nox_fuzz_cmp[4 * NOX_FUZZ_CMPS][2];
static const uint8_t *nox_fuzz_input;
static size_t nox_fuzz_input_len;
static int nox_fuzz_armed;
static char nox_fuzz_dir[4096];

NOX_NO_COVERAGE void __sanitizer_cov_trace_pc(void) {
    if (!nox_fuzz_on) return;
    uintptr_t pc = (uintptr_t)__builtin_return_address(0);
    uint64_t h = (uint64_t)pc * 0x9E3779B97F4A7C15ull;
    uintptr_t cur = (uintptr_t)(h >> 48);
    uint8_t *cell = &nox_fuzz_map[(cur ^ nox_fuzz_prev) & (NOX_FUZZ_MAP - 1)];
    uint8_t v = (uint8_t)(*cell + 1);
    *cell = v ? v : 255;                 /* (saturates, never back to 0) */
    nox_fuzz_prev = cur >> 1;
}

/* The last two values of each comparison (`at`: where it is). */
static NOX_NO_COVERAGE void nox_fuzz_note(uint64_t at, uint64_t a, uint64_t b, int kind) {
    if (!nox_fuzz_on) return;
    uint64_t *cell = nox_fuzz_cmp[kind * NOX_FUZZ_CMPS + (at * 0x9E3779B97F4A7C15ull >> 52)];
    cell[0] = a;
    cell[1] = b;
}
#define NOX_FUZZ_AT ((uint64_t)(uintptr_t)__builtin_return_address(0))
NOX_NO_COVERAGE void __sanitizer_cov_trace_cmp1(uint8_t a, uint8_t b) { nox_fuzz_note(NOX_FUZZ_AT, a, b, 0); }
NOX_NO_COVERAGE void __sanitizer_cov_trace_cmp2(uint16_t a, uint16_t b) { nox_fuzz_note(NOX_FUZZ_AT, a, b, 1); }
NOX_NO_COVERAGE void __sanitizer_cov_trace_cmp4(uint32_t a, uint32_t b) { nox_fuzz_note(NOX_FUZZ_AT, a, b, 2); }
NOX_NO_COVERAGE void __sanitizer_cov_trace_cmp8(uint64_t a, uint64_t b) { nox_fuzz_note(NOX_FUZZ_AT, a, b, 3); }
NOX_NO_COVERAGE void __sanitizer_cov_trace_const_cmp1(uint8_t a, uint8_t b) { nox_fuzz_note(NOX_FUZZ_AT, a, b, 0); }
NOX_NO_COVERAGE void __sanitizer_cov_trace_const_cmp2(uint16_t a, uint16_t b) { nox_fuzz_note(NOX_FUZZ_AT, a, b, 1); }
NOX_NO_COVERAGE void __sanitizer_cov_trace_const_cmp4(uint32_t a, uint32_t b) { nox_fuzz_note(NOX_FUZZ_AT, a, b, 2); }
NOX_NO_COVERAGE void __sanitizer_cov_trace_const_cmp8(uint64_t a, uint64_t b) { nox_fuzz_note(NOX_FUZZ_AT, a, b, 3); }
NOX_NO_COVERAGE void __sanitizer_cov_trace_cmpf(float a, float b) { (void)a; (void)b; }
NOX_NO_COVERAGE void __sanitizer_cov_trace_cmpd(double a, double b) { (void)a; (void)b; }
NOX_NO_COVERAGE void __sanitizer_cov_trace_switch(uint64_t value, uint64_t *cases) {
    /* cases[0]: how many, cases[1]: the width in bits, then the values */
    int kind = cases[1] <= 8 ? 0 : cases[1] <= 16 ? 1 : cases[1] <= 32 ? 2 : 3;
    for (uint64_t i = 0; i < cases[0] && i < 256; i++) nox_fuzz_note(NOX_FUZZ_AT ^ i << 48, value, cases[2 + i], kind);
}
NOX_NO_COVERAGE void __sanitizer_cov_trace_div4(uint32_t v) { (void)v; }
NOX_NO_COVERAGE void __sanitizer_cov_trace_div8(uint64_t v) { (void)v; }
NOX_NO_COVERAGE void __sanitizer_cov_trace_gep(uintptr_t i) { (void)i; }

/* A run that ends the program (a panic, a crash: both exit through exit(),
   which runs this) leaves its input in the corpus folder, named by its
   hash, where `nox test` finds it from then on. */
static NOX_NO_COVERAGE void nox_fuzz_at_exit(void) {
    if (!nox_fuzz_armed) return;
    nox_fuzz_armed = 0;
    nox_fuzz_on = 0;
    uint64_t h = 0xcbf29ce484222325ull;  /* FNV-1a */
    for (size_t i = 0; i < nox_fuzz_input_len; i++) h = (h ^ nox_fuzz_input[i]) * 0x100000001b3ull;
    char path[4200];
    snprintf(path, sizeof path, "%s/crash-%016llx", nox_fuzz_dir, (unsigned long long)h);
    FILE *f = fopen(path, "wb");
    if (f) {
        fwrite(nox_fuzz_input, 1, nox_fuzz_input_len, f);
        fclose(f);
        fprintf(stderr, "fuzz: the input that failed is %s (%zu bytes); `nox test` runs it from now on\n", path, nox_fuzz_input_len);
    } else {
        fprintf(stderr, "fuzz: couldn't write the input that failed to %s\n", path);
    }
}

/* The folder failing inputs go to (made by the caller). */
NOX_NO_COVERAGE void nox_fuzz_start(const uint8_t *dir, size_t len) {
    static int registered;
    if (len >= sizeof nox_fuzz_dir) len = sizeof nox_fuzz_dir - 1;
    memcpy(nox_fuzz_dir, dir, len);
    nox_fuzz_dir[len] = 0;
    if (!registered) { registered = 1; atexit(nox_fuzz_at_exit); }
}

/* Before a run of `input`: an empty map. */
NOX_NO_COVERAGE void nox_fuzz_begin(const uint8_t *input, size_t len) {
    memset(nox_fuzz_map, 0, sizeof nox_fuzz_map);
    nox_fuzz_prev = 0;
    nox_fuzz_input = input;
    nox_fuzz_input_len = len;
    nox_fuzz_armed = 1;
    nox_fuzz_on = 1;
}

/* After a run that returned (also when it failed by returning an error). */
NOX_NO_COVERAGE void nox_fuzz_end(void) {
    nox_fuzz_on = 0;
    nox_fuzz_armed = 0;
}

/* Merges what the last run reached into `seen` (one bit per hit-count
   class of each map cell, as AFL counts them: 1, 2, 3, 4-7, 8-15, 16-31,
   32-127, 128+); how many bits are new. `seen` has NOX_FUZZ_MAP bytes. */
NOX_NO_COVERAGE size_t nox_fuzz_merge(uint8_t *seen) {
    size_t fresh = 0;
    const uint64_t *words = (const uint64_t *)(const void *)nox_fuzz_map;
    for (size_t w = 0; w < NOX_FUZZ_MAP / 8; w++) {
        if (!words[w]) continue;
        for (size_t i = w * 8; i < w * 8 + 8; i++) {
            uint8_t n = nox_fuzz_map[i];
            if (!n) continue;
            uint8_t bit = n == 1 ? 1 : n == 2 ? 2 : n == 3 ? 4 : n < 8 ? 8 : n < 16 ? 16 : n < 32 ? 32 : n < 128 ? 64 : 128;
            if (!(seen[i] & bit)) { seen[i] |= bit; fresh++; }
        }
    }
    return fresh;
}

/* The texts (or other bytes) that the program compared lately, or the
   starts of them: `x == y` asked of two slices (std/mem.nox). */
#define NOX_FUZZ_TEXT 32
#define NOX_FUZZ_TEXTS 64
static uint8_t nox_fuzz_text[NOX_FUZZ_TEXTS][2][NOX_FUZZ_TEXT];
static size_t nox_fuzz_text_len[NOX_FUZZ_TEXTS][2];
static size_t nox_fuzz_text_n;
NOX_NO_COVERAGE void nox_fuzz_same(const uint8_t *x, size_t x_len, const uint8_t *y, size_t y_len) {
    if (!nox_fuzz_on || !x_len || !y_len) return;
    size_t k = nox_fuzz_text_n++ % NOX_FUZZ_TEXTS;
    nox_fuzz_text_len[k][0] = x_len < NOX_FUZZ_TEXT ? x_len : NOX_FUZZ_TEXT;
    nox_fuzz_text_len[k][1] = y_len < NOX_FUZZ_TEXT ? y_len : NOX_FUZZ_TEXT;
    memcpy(nox_fuzz_text[k][0], x, nox_fuzz_text_len[k][0]);
    memcpy(nox_fuzz_text[k][1], y, nox_fuzz_text_len[k][1]);
}

/* The two texts of comparison `k`, below NOX_FUZZ_TEXTS, and their lengths;
   false if there are none. */
NOX_NO_COVERAGE bool nox_fuzz_texts(size_t k, uint8_t *x, uint8_t *y, size_t *lengths) {
    if (k >= nox_fuzz_text_n) return false;
    memcpy(x, nox_fuzz_text[k][0], NOX_FUZZ_TEXT);
    memcpy(y, nox_fuzz_text[k][1], NOX_FUZZ_TEXT);
    lengths[0] = nox_fuzz_text_len[k][0];
    lengths[1] = nox_fuzz_text_len[k][1];
    return true;
}

/* Forgets what the program compared. */
NOX_NO_COVERAGE void nox_fuzz_forget(void) {
    memset(nox_fuzz_cmp, 0, sizeof nox_fuzz_cmp);
    nox_fuzz_text_n = 0;
}

/* Two values that the program compared since then, in out[0] and out[1]:
   the last ones of comparison `k`, below 4 * NOX_FUZZ_CMPS. Their size in
   bytes, or 0 if there are none. */
NOX_NO_COVERAGE size_t nox_fuzz_pair(size_t k, uint64_t *out) {
    out[0] = nox_fuzz_cmp[k][0];
    out[1] = nox_fuzz_cmp[k][1];
    return out[0] != out[1] ? (size_t)1 << (k / NOX_FUZZ_CMPS) : 0;
}
#endif
