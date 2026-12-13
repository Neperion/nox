/* nox translate-c: bitfields placed as C places them, compiler builtins,
   static functions and data that the code left in C uses */
#include <stdarg.h>
#include <stdio.h>
#include <string.h>

typedef unsigned char u8;
typedef unsigned short u16;

/* bitfields sharing a unit with the plain fields before and after them */
struct Item { void *p; struct { u8 flags; unsigned kind : 2, done : 1, used : 1, a : 1, b : 1, c : 1, d : 1, e : 1; } fg; union { struct { u16 x, y; } pair; int reg; } u; };
struct Init { unsigned root; u8 db; u8 busy; unsigned orphan : 1, imposter : 1, reopen : 1; const char **names; };
struct C { char c; int x : 3; };                 /* (named like the translation's `C` import) */
struct Zero { char a; int : 0; char b; };
struct Wide { u8 a; unsigned b : 20; u8 c; u16 d : 9; long long e : 40; char f; long long g; };
struct Bools { _Bool f; unsigned x : 5; _Bool g; unsigned y : 3; };

static int layout(void) {
    struct Item it = { 0 };
    struct Init in = { 5, 1, 2, 1, 0, 1, 0 };
    struct Wide w = { 1, 0xfffff, 3, 300, -5, 9, 7 };
    struct Bools bo = { 1, 17, 1, 5 };
    struct C c = { 'c', -2 };
    struct Item items[3];
    memset(items, 0, sizeof items);
    it.fg.flags = 7;
    it.fg.done = 1;
    it.fg.e = 1;
    it.u.pair.x = 9;
    items[2].fg.kind = 3;
    printf("sizes %d %d %d %d %d %d\n", (int)sizeof(struct Item), (int)sizeof(struct Init), (int)sizeof(struct C), (int)sizeof(struct Zero), (int)sizeof(struct Wide), (int)sizeof(struct Bools));
    printf("item %d %d %d %d %d\n", it.fg.flags, it.fg.done, it.fg.e, it.u.pair.x, items[2].fg.kind);
    printf("init %u %d %d %d\n", in.root, in.busy, in.orphan, in.reopen);
    printf("wide %d %u %d %d %lld %d %lld\n", w.a, w.b, w.c, w.d, (long long)w.e, w.f, w.g);
    printf("bools %d %d %d %d c %d %d\n", bo.f, bo.x, bo.g, bo.y, c.c, c.x);
    return 0;
}

/* compiler builtins */
static void builtins(void) {
    unsigned x = 0x12345678u;
    unsigned long long big = 0x0102030405060708ull;
    int r = 0;
    int carry = __builtin_add_overflow(2147483647, 1, &r);
    int ok = !__builtin_mul_overflow(1000, 1000, &r);
    int level = 0;
    __atomic_store_n(&level, 5, __ATOMIC_RELEASE);
    __sync_synchronize();
    printf("swap %x %llx %x\n", __builtin_bswap32(x), __builtin_bswap64(big), __builtin_bswap16((u16)0xabcd));
    printf("bits %d %d %d %d\n", __builtin_clz(1u), __builtin_ctz(8u), __builtin_popcount(0xffu), __builtin_ctzll(1ull << 40));
    printf("overflow %d %d %d atomic %d\n", carry, ok, r, __atomic_load_n(&level, __ATOMIC_ACQUIRE));
}

/* a variadic definition stays C; it calls a static function and reads a
   static variable that are Nox */
static int scale = 3;
static int times(int v) { return v * scale; }

static int sum(int n, ...) {
    va_list ap;
    int total = 0;
    va_start(ap, n);
    while (n-- > 0) total += times(va_arg(ap, int));
    va_end(ap);
    return total;
}

int main(void) {
    layout();
    builtins();
    scale = 2;
    printf("sum %d\n", sum(3, 1, 2, 3));
    return 0;
}
