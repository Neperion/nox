/* The C side of tests/lang/c_abi.nox: each kind of argument and result
   of the C calling convention, both ways. */
#include <stdint.h>

typedef struct { float x; } F1;
typedef struct { int a, b, c; } S12;
typedef struct { char c[3]; } S3;
typedef struct { double a, b; } D2;
typedef struct { float a, b, c; } F3;
typedef struct { double a, b, c, d; } D4;
typedef struct { int64_t a, b, c; } Big;
typedef struct { __int128 v; } W;
typedef struct { char c; double d; } Mix;

__int128 c_i128(__int128 a, int k, __int128 b) { return a * k + b; }
F1 c_f1(F1 v) { F1 r = { v.x * 2 }; return r; }
S12 c_s12(S12 v, int k) { S12 r = { v.a + k, v.b + k, v.c + k }; return r; }
S3 c_s3(S3 v) { S3 r = { { v.c[2], v.c[1], v.c[0] } }; return r; }
D2 c_d2(double a, D2 v, float f, int i, double g, int64_t h) { D2 r = { v.a + a + f + g, v.b + i + h }; return r; }
double c_many(int a, double b, int c, double d, int e, double f, int g, double h) { return a + b + c + d + e + f + g + h; }
F3 c_f3(F3 v, float k) { F3 r = { v.a * k, v.b * k, v.c * k }; return r; }
D4 c_d4(D4 v, D4 w) { D4 r = { v.a + w.a, v.b + w.b, v.c + w.c, v.d + w.d }; return r; }
Big c_big(Big v, int k) { Big r = { v.a * k, v.b * k, v.c * k }; return r; }
W c_w(int k, W v) { W r = { v.v * k }; return r; }
Mix c_mix(Mix v) { Mix r = { (char)(v.c + 1), v.d * 3 }; return r; }
int64_t c_odd(int64_t a, __int128 q, int64_t b) { return (int64_t)(q >> 64) * 1000 + (int64_t)q * 100 + a * 10 + b; }
int8_t c_ret_i8(int x) { return (int8_t)(x * 3); }
uint16_t c_ret_u16(int x) { return (uint16_t)(x * 3); }
int64_t c_stack(int64_t a, int64_t b, int64_t c, int64_t d, int64_t e, int64_t f, int64_t g, int64_t h, int64_t i, int32_t j, double x0, double x1, double x2, double x3, double x4, double x5, double x6, double x7, double x8, float x9, Big big, __int128 w, D4 d4) {
    return a + b + c + d + e + f + g + h + i * 10 + j * 100 + (int64_t)(x0 + x1 + x2 + x3 + x4 + x5 + x6 + x7) + (int64_t)(x8 * 1000) + (int64_t)(x9 * 10000) + big.a + big.b * 2 + big.c * 3 + (int64_t)(w >> 64) + (int64_t)(d4.a + d4.b + d4.c + d4.d);
}
/* small integers past the registers (Apple's AArch64 packs them) */
int64_t c_narrow(int64_t a0, int64_t a1, int64_t a2, int64_t a3, int64_t a4, int64_t a5, int64_t a6, int64_t a7, int8_t s0, int16_t s1, int32_t s2, uint8_t s3, int64_t s4, float f, S3 t, W q) {
    return a0 + a1 + a2 + a3 + a4 + a5 + a6 + a7 + s0 * 10 + s1 * 100 + s2 * 1000 + s3 * 10000 + s4 * 100000 + (int64_t)(f * 1000000) + (t.c[0] + t.c[1] + t.c[2]) * 10000000 + (int64_t)q.v * 100000000;
}
/* float aggregates past the vector registers */
double c_hfa_stack(double d0, double d1, double d2, double d3, double d4, double d5, double d6, int8_t c, F3 h, D2 dd) {
    return d0 + d1 + d2 + d3 + d4 + d5 + d6 + c * 10 + h.a * 100 + h.b * 1000 + h.c * 10000 + dd.a * 100000 + dd.b * 1000000;
}

/* calls into Nox */
typedef __int128 (*I128F)(__int128, __int128);
typedef S12 (*S12F)(S12, int);
typedef D2 (*D2F)(double, D2, float, int, double, int64_t);
typedef D4 (*D4F)(D4, double);
typedef Big (*BigF)(Big, int);
typedef int8_t (*I8F)(int);
typedef int64_t (*StackF)(int64_t, int64_t, int64_t, int64_t, int64_t, int64_t, int64_t, int64_t, int64_t, int32_t, double, double, double, double, double, double, double, double, double, float, Big, __int128, D4);
typedef int64_t (*NarrowF)(int64_t, int64_t, int64_t, int64_t, int64_t, int64_t, int64_t, int64_t, int8_t, int16_t, int32_t, uint8_t, int64_t, float, S3, W);
typedef double (*HfaStackF)(double, double, double, double, double, double, double, int8_t, F3, D2);
int64_t call_i128(I128F f) { return (int64_t)(f(((__int128)1 << 70) + 5, 7) >> 64); }
int call_s12(S12F f) { S12 v = { 1, 2, 3 }; S12 r = f(v, 10); return r.a * 100 + r.b * 10 + r.c; }
double call_d2(D2F f) { D2 v = { 1.5, 2.5 }; D2 r = f(0.25, v, 0.5f, 3, 4.0, 5); return r.a * 1000 + r.b; }
double call_d4(D4F f) { D4 v = { 1, 2, 3, 4 }; D4 r = f(v, 0.5); return r.a + r.b * 10 + r.c * 100 + r.d * 1000; }
int64_t call_big(BigF f) { Big v = { 1, 2, 3 }; Big r = f(v, 7); return r.a + r.b * 100 + r.c * 10000; }
int call_i8(I8F f) { return f(100) + 1000; }
int64_t call_stack(StackF f) { Big b = { 1, 2, 3 }; D4 d = { 1, 2, 3, 4 }; return f(1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 0.5, 1.5, 2.5, 3.5, 4.5, 5.5, 6.5, 7.5, 8.5, 9.5f, b, (__int128)77 << 64, d); }
int64_t call_narrow(NarrowF f) { S3 t = { { 1, 2, 3 } }; W q = { 4 }; return f(1, 2, 3, 4, 5, 6, 7, 8, -2, -3, 4, 200, 6, 0.5f, t, q); }
double call_hfa_stack(HfaStackF f) { F3 h = { 1, 2, 3 }; D2 dd = { 4, 5 }; return f(0, 1, 2, 3, 4, 5, 6, -1, h, dd); }
