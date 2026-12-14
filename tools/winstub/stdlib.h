#pragma once
#include <stddef.h>
void *malloc(size_t);
void *realloc(void*, size_t);
void free(void*);
void exit(int) __attribute__((noreturn));
void _Exit(int) __attribute__((noreturn));
void abort(void) __attribute__((noreturn));
float strtof(const char*, char**);
double strtod(const char*, char**);
long double strtold(const char*, char**);
/* as the Universal C Runtime spells it (msvcrt: a dllimport variable) */
char ***__p__environ(void);
#define _environ (*__p__environ())
