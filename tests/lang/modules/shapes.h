/* A C header for tests/lang/c_header.nox, implemented in shapes.c. */
#ifndef SHAPES_H
#define SHAPES_H

#include <stddef.h>
#include <stdint.h>

#define SHAPES_VERSION 3
#define SHAPES_MAX (4 * 16)
#define SHAPES_SCALE 2.5
#define SHAPES_NAME "shapes"
#define SHAPES_AREA(w, h) ((w) * (h))   /* function-like: a generic procedure */
#define SHAPES_CLAMP(x, lo, hi) ((x) < (lo) ? (lo) : (x) > (hi) ? (hi) : (x))
#define SHAPES_IS_BIG(n) ((n) > SHAPES_MAX && !SHAPES_NONE(n))
#define SHAPES_NONE(n) ((n) == 0)
#define SHAPES_AS_LONG(x) ((long)(x))    /* a cast: not translated */
/* constants are computed with C's rules, at the target's sizes */
#define SHAPES_REMAINDER (-7 % 3)          /* -1: rounds toward zero */
#define SHAPES_ALL_BITS (~0u)              /* an unsigned int */
#define SHAPES_BYTE ((unsigned char)300)   /* 44 */
#define SHAPES_BELOW (-1 < 0u)             /* 0: -1 converts to unsigned */
#define SHAPES_SIZE_SUM (sizeof(int) + sizeof(long))

typedef enum { SHAPE_SQUARE, SHAPE_RECT = 4, SHAPE_CIRCLE } shape_kind;

struct point { int32_t x, y; };
typedef struct point point;

typedef struct {
    shape_kind kind;
    point corner;
    double sizes[2];
    const char *label;
    union { uint8_t bytes[4]; uint32_t word; } tag;
} shape;

typedef double (*area_fn)(const shape *);

double shape_area(const shape *s);
size_t shape_count(const shape *shapes, size_t n, shape_kind kind);
int shape_sum(int count, ...);
void shape_move(shape *s, point by);
extern int shapes_made;
size_t shape_label_length(const char *label);
void *shape_pass(void *user);



/* unnamed structs and unions inside a union: C reaches their members by name */
union wide {
    struct { uint32_t low; int32_t high; };
    struct { uint32_t low; int32_t high; } parts;
    union { double real; uint8_t bytes[8]; };
    int64_t whole;
};
union wide shape_wide(int64_t whole);
int64_t shape_whole(union wide w);

/* layouts C headers ask for: `#pragma pack` and attributes */
#pragma pack(push, 2)
typedef struct { uint16_t kind; uint32_t size; uint32_t at[2]; } file_head;     /* 14 bytes */
#pragma pack(push, tight, 1)
typedef struct { uint8_t a; double b; union { struct { uint8_t c; uint32_t d; }; uint8_t e[7]; }; } tight;
#pragma pack(pop, tight)
typedef struct { char a; long long b; } half;
#pragma pack(pop)
struct __attribute__((__packed__)) by_word { char a; uint32_t b __attribute__((aligned(4))); double c; };
typedef struct { uint64_t low, high; } __attribute__((aligned(16))) pair128;
typedef struct { char tag; pair128 pair; _Alignas(32) char far; } pairs;
typedef struct { char a; long long b; } unpacked;
size_t shape_layout(int which);
tight shape_tight(tight t, int by);
uint64_t shape_pair(pair128 p, int32_t by);

/* bitfields: packed into units as C does */
struct flags {
    unsigned visible : 1;
    unsigned layer : 4;
    int offset : 6;
    unsigned : 0;
    unsigned char kind : 3;
    char tail;
    unsigned long long big : 40;
    short last;
};
struct flags shape_flags(void);
size_t shape_flags_size(void);        /* the C compiler's layout, compared with the import's */
size_t shape_flags_last(void);        /* offsetof(struct flags, last) */

/* bitfields after a smaller field, of mixed types, across a unit, packed */
struct bits_after { char a; unsigned b : 3; char c; };
struct bits_mixed { int a : 20; long long b : 40; unsigned char : 0; short c : 9; };
struct bits_apart { double d; unsigned char x : 2; unsigned short y : 10; int : 0; char z; };
#pragma pack(push, 1)
struct bits_packed { unsigned a : 7; unsigned long long b : 50; char c; };
#pragma pack(pop)
struct bits_all { struct bits_after after; struct bits_mixed mixed; struct bits_apart apart; struct bits_packed packed; };
struct bits_all shape_bits(struct bits_all v);     /* each field plus one */
struct bits_after shape_bits_after(struct bits_after v);
size_t shape_bits_size(int which);

/* a field named `type`: `t.@"type"` in Nox */
struct tagged { int type; int value; };
int tagged_type(const struct tagged *t);

/* pasted tokens, as stdint.h's UINT64_C (SDL3's window flags) */
#define SHAPES_U64(c) c ## ULL
#define SHAPES_FLAG SHAPES_U64(0x20)
#define SHAPES_GLUE(a, b) a ## b
#define SHAPES_GLUED SHAPES_GLUE(SHAPES_, MAX)
/* the paste one macro further down (SDL_UINT64_C(c) = UINT64_C(c)) */
#define SHAPES_VIA_U64(c) SHAPES_U64(c)
#define SHAPES_NESTED_FLAG SHAPES_VIA_U64(0x40)
#define SHAPES_THIRTY_TWO 0x20
#define SHAPES_NAMED_FLAG SHAPES_VIA_U64(SHAPES_THIRTY_TWO)
/* arguments go in as written, without added parentheses */
#define SHAPES_TWICE(x) x * 2
#define SHAPES_UNGROUPED SHAPES_TWICE(1 + 1)

/* a macro's parameter with the name of a Nox type (Python.h's `str`) */
#define SHAPES_ADD_ONE(str) ((str) + 1)

/* a table of procedures, one of them with a va_list Nox can't pass
   (jni.h's JNINativeInterface_): the others can still be called */
#include <stdarg.h>
typedef va_list shape_arguments;
struct shape_table {
    int (*first)(int x);
    int (*with_arguments)(int x, shape_arguments arguments);
    int (*last)(int x);
};
const struct shape_table *shape_procedures(void);

/* structs and arrays of numbers with their value (Windows' DEFINE_GUID) */
struct shape_id { unsigned a; unsigned short b[2]; unsigned char c[4]; };
const struct shape_id SHAPE_ID = { 0x1cb9ad4c, { 0xdbfa, 0x4c32 }, { 1, 2, 1 + 2, 0xff } };
static const struct { struct shape_id id; double scale; int below; } shape_nested = { { 1, { 2, 3 }, { 4, 5, 6, 7 } }, 0.5, -8 };
static const float shape_scales[3] = { 0.5f, 1, -2.0f };
/* (only a part is given: declared, without its value) */
extern const struct shape_id SHAPE_PART;
struct shape_id shape_next_id(const struct shape_id *id);
#endif
