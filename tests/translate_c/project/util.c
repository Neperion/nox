#include <setjmp.h>
#include <stdarg.h>
#include <stdlib.h>
#include <string.h>
#include "util.h"

int calls = 0;

static int add(int a, int b) { return a + b; }
static int mul(int a, int b) { return a * b; }

const OpEntry ops[] = { { "add", add }, { "mul", mul }, { NULL, NULL } };

Str *str_new(const char *s) {
    size_t n = strlen(s);
    Str *r = malloc(sizeof(Str) + n);
    r->len = n;
    memcpy(r->data, s, n);
    r->data[n] = '\0';
    return r;
}

int apply(const char *name, int a, int b) {
    const OpEntry *e;
    static int last = 0;
    calls++;
    for (e = ops; e->name; e++)
        if (strcmp(e->name, name) == 0) return last = e->op(a, b);
    return last;
}

int sum_ints(int n, ...) {
    va_list ap;
    int s = 0;
    va_start(ap, n);
    while (n-- > 0) s += va_arg(ap, int);
    va_end(ap);
    calls++;
    return s;
}

static jmp_buf env;

static void fail_if(int fail) { if (fail) longjmp(env, 7); }

int guarded(int fail) {
    int r = setjmp(env);
    if (r) return r;
    fail_if(fail);
    return 0;
}
