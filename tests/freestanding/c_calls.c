/* The C side of c_calls.nox: what 32-bit Arm's calling convention tells
   apart, both ways. */
#include <stdarg.h>
#include <stdint.h>

typedef struct { uint8_t a, b, c; } Three;
typedef struct { uint16_t a; uint8_t b; } Small;
typedef struct { uint32_t a, b, c; } Twelve;
typedef struct { uint8_t a; uint64_t b; } Even;
typedef struct { uint32_t n[6]; } Large;
typedef struct { float x, y; } Point;
typedef struct { double d; } One;

#ifdef __FLT16_MAX__
typedef _Float16 Half;
#define HALF(value, bits) ((Half)(value))
#else
typedef uint16_t Half;
#define HALF(value, bits) ((Half)(bits))
#endif

/* an even register for 8 bytes, the fourth word on the stack */
uint32_t c_even(uint8_t a, uint64_t b, int8_t c, uint64_t d) { return a + (uint32_t)(b >> 32) * 10 + (uint32_t)b * 100 + c * 1000 + (uint32_t)(d >> 32) * 10000 + (uint32_t)d * 100000; }
/* a struct half in registers, half on the stack */
uint32_t c_torn(uint32_t a, uint16_t b, Twelve v, int16_t c) { return a + b * 10 + v.a * 100 + v.b * 1000 + v.c * 10000 + c * 100000; }
uint32_t c_structs(Three t, Small s, Even e, Large l) { return t.a + t.b * 2 + t.c * 3 + s.a * 10 + s.b * 100 + e.a * 1000 + (uint32_t)(e.b >> 32) * 10000 + l.n[0] * 100000 + l.n[5] * 1000000; }
int32_t c_floats(float a, double b, Point p, float c, One d) { return (int32_t)(a * 2 + b * 4 + p.x * 8 + p.y * 16 + c * 32 + d.d * 64); }
int8_t c_ret_i8(int32_t n) { return (int8_t)n; }
uint16_t c_ret_u16(int32_t n) { return (uint16_t)n; }
Three c_ret_three(uint8_t n) { return (Three){ n, (uint8_t)(n + 1), (uint8_t)(n + 2) }; }
Small c_ret_small(uint16_t n) { return (Small){ n, 7 }; }
Twelve c_ret_twelve(uint32_t n) { return (Twelve){ n, n * 2, n * 3 }; }
Point c_ret_point(float x) { return (Point){ x, x * 2 }; }
int64_t c_ret_i64(int32_t n) { return (int64_t)n << 33; }
double c_ret_f64(float x) { return x * 1.5; }
Half c_half(int32_t n, Half x, Half y) { return n > 0 ? x : y; }
uint32_t c_more(const char *kinds, ...) {
    va_list list;
    uint32_t n = 0;
    va_start(list, kinds);
    for (; *kinds; kinds++) {
        switch (*kinds) {
            case 'i': n = n * 7 + (uint32_t)va_arg(list, int); break;
            case 'l': { uint64_t v = va_arg(list, uint64_t); n = n * 7 + (uint32_t)(v >> 32) + (uint32_t)v; break; }
            default: n = n * 7 + (uint32_t)(int32_t)(va_arg(list, double) * 4); break;
        }
    }
    va_end(list);
    return n;
}

/* and what Nox declares the same */
uint32_t n_even(uint8_t a, uint64_t b, int8_t c, uint64_t d);
uint32_t n_torn(uint32_t a, uint16_t b, Twelve v, int16_t c);
uint32_t n_structs(Three t, Small s, Even e, Large l);
int32_t n_floats(float a, double b, Point p, float c, One d);
int8_t n_ret_i8(int32_t n);
uint16_t n_ret_u16(int32_t n);
Three n_ret_three(uint8_t n);
Small n_ret_small(uint16_t n);
Twelve n_ret_twelve(uint32_t n);
Point n_ret_point(float x);
int64_t n_ret_i64(int32_t n);
double n_ret_f64(float x);
Half n_half(int32_t n, Half x, Half y);

/* which call into Nox went wrong, from 1 on */
int32_t calls_nox(void) {
    Large large = { { 7, 0, 0, 0, 0, 8 } };
    if (n_even(1, 0x200000003, -4, 0x500000006) != c_even(1, 0x200000003, -4, 0x500000006)) return 1;
    if (n_torn(1, 2, (Twelve){ 3, 4, 5 }, -6) != c_torn(1, 2, (Twelve){ 3, 4, 5 }, -6)) return 2;
    if (n_structs((Three){ 1, 2, 3 }, (Small){ 4, 5 }, (Even){ 6, 0x700000001 }, large) != c_structs((Three){ 1, 2, 3 }, (Small){ 4, 5 }, (Even){ 6, 0x700000001 }, large)) return 3;
    if (n_floats(1.5f, -2.25, (Point){ 3, 4 }, 5.5f, (One){ 6 }) != c_floats(1.5f, -2.25, (Point){ 3, 4 }, 5.5f, (One){ 6 })) return 4;
    if (n_ret_i8(200) != -56) return 5;
    if (n_ret_u16(-2) != 65534) return 6;
    Three t = n_ret_three(9);
    if (t.a != 9 || t.b != 10 || t.c != 11) return 7;
    Small s = n_ret_small(300);
    if (s.a != 300 || s.b != 7) return 8;
    Twelve w = n_ret_twelve(5);
    if (w.a != 5 || w.b != 10 || w.c != 15) return 9;
    Point p = n_ret_point(1.25f);
    if (p.x != 1.25f || p.y != 2.5f) return 10;
    if (n_ret_i64(-3) != -3 * ((int64_t)1 << 33)) return 11;
    if (n_ret_f64(3.0f) != 4.5) return 12;
    if (n_half(1, HALF(1.5, 0x3e00), HALF(-0.25, 0xb400)) != HALF(1.5, 0x3e00)) return 14;
    if (n_half(-1, HALF(1.5, 0x3e00), HALF(-0.25, 0xb400)) != HALF(-0.25, 0xb400)) return 15;
    return 0;
}
