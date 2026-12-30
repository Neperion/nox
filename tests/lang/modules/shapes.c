/* The C side of shapes.h, linked with tests/lang/c_header.nox. */
#include <stdarg.h>
#include "shapes.h"

int shapes_made = 7;

double shape_area(const shape *s) {
    if (s->kind == SHAPE_CIRCLE) return 3.0 * s->sizes[0] * s->sizes[0];
    return s->sizes[0] * s->sizes[1];
}

size_t shape_count(const shape *shapes, size_t n, shape_kind kind) {
    size_t c = 0;
    for (size_t i = 0; i < n; i++) c += shapes[i].kind == kind;
    return c;
}

int shape_sum(int count, ...) {
    va_list ap;
    va_start(ap, count);
    int total = 0;
    for (int i = 0; i < count; i++) total += va_arg(ap, int);
    va_end(ap);
    return total;
}

void shape_move(shape *s, point by) {
    s->corner.x += by.x;
    s->corner.y += by.y;
}

struct flags shape_flags(void) {
    struct flags f = {0};
    f.visible = 1; f.layer = 9; f.offset = -5; f.kind = 6; f.tail = 'x'; f.big = 1099511627775ULL; f.last = -2;
    return f;
}

union wide shape_wide(int64_t whole) { union wide w; w.whole = whole; return w; }
int64_t shape_whole(union wide w) { return w.whole; }

size_t shape_layout(int which) {
    size_t all[] = {
        sizeof(file_head), _Alignof(file_head), offsetof(file_head, size), offsetof(file_head, at),
        sizeof(tight), _Alignof(tight), offsetof(tight, b), offsetof(tight, d),
        sizeof(half), offsetof(half, b),
        sizeof(struct by_word), _Alignof(struct by_word), offsetof(struct by_word, c),
        sizeof(pair128), _Alignof(pair128),
        sizeof(pairs), _Alignof(pairs), offsetof(pairs, pair), offsetof(pairs, far),
        sizeof(unpacked), offsetof(unpacked, b),
    };
    return all[which];
}
tight shape_tight(tight t, int by) { t.b += by; t.d += by; return t; }
uint64_t shape_pair(pair128 p, int32_t by) { return p.low * by + p.high; }

size_t shape_flags_size(void) { return sizeof(struct flags); }
size_t shape_flags_last(void) { return offsetof(struct flags, last); }
int tagged_type(const struct tagged *t) { return t->type; }

size_t shape_label_length(const char *label) {
    size_t n = 0;
    while (label[n] != 0) n++;
    return n;
}

void *shape_pass(void *user) {
    return user;
}

struct bits_all shape_bits(struct bits_all v) {
    v.after.a++; v.after.b++; v.after.c++;
    v.mixed.a++; v.mixed.b++; v.mixed.c++;
    v.apart.d++; v.apart.x++; v.apart.y++; v.apart.z++;
    v.packed.a++; v.packed.b++; v.packed.c++;
    return v;
}
struct bits_after shape_bits_after(struct bits_after v) { v.a++; v.b++; v.c++; return v; }
size_t shape_bits_size(int which) {
    switch (which) {
    case 0: return sizeof(struct bits_after);
    case 1: return sizeof(struct bits_mixed);
    case 2: return sizeof(struct bits_apart);
    case 3: return sizeof(struct bits_packed);
    default: return offsetof(struct bits_apart, z);
    }
}

static int shape_first(int x) { return x + 1; }
static int shape_with_arguments(int x, shape_arguments arguments) { return x + va_arg(arguments, int); }
static int shape_last(int x) { return x * 2; }
static const struct shape_table shape_table_value = { shape_first, shape_with_arguments, shape_last };
const struct shape_table *shape_procedures(void) { return &shape_table_value; }
const struct shape_id SHAPE_PART = { 9 };
struct shape_id shape_next_id(const struct shape_id *id) {
    struct shape_id next = *id;
    next.a++;
    return next;
}
