#pragma once
#include <stddef.h>
#include <stdarg.h>
typedef struct _iobuf FILE;
extern FILE *__acrt_iob_func(unsigned);
#define stdin (__acrt_iob_func(0))
#define stdout (__acrt_iob_func(1))
#define stderr (__acrt_iob_func(2))
int fprintf(FILE*, const char*, ...);
int printf(const char*, ...);
int snprintf(char*, size_t, const char*, ...);
int fflush(FILE*);
size_t fwrite(const void*, size_t, size_t, FILE*);
int fputs(const char*, FILE*);
int fputc(int, FILE*);
int putchar(int);
