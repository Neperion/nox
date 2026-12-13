#ifndef UTIL_H
#define UTIL_H
#include <stddef.h>

typedef struct Str { size_t len; char data[1]; } Str;   /* the old "struct hack" */

typedef int (*Op)(int, int);
typedef struct OpEntry { const char *name; Op op; } OpEntry;

extern const OpEntry ops[];
extern int calls;               /* data C and Nox share */

Str *str_new(const char *s);
int apply(const char *name, int a, int b);
int sum_ints(int n, ...);       /* variadic: stays C */
int guarded(int fail);          /* setjmp: stays C */
#endif
