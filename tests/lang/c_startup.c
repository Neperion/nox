/* The start of a program with C code: its constructors run in order of
   their priorities, and the unwinder finds every procedure's table. */
static int order[4], count;
#if defined(__APPLE__)
__attribute__((constructor)) static void all(void) { for (; count < 4; count++) order[count] = count + 1; }
#else
__attribute__((constructor)) static void last(void) { order[count++] = 4; }
__attribute__((constructor(300))) static void third(void) { order[count++] = 3; }
__attribute__((constructor(101))) static void first(void) { order[count++] = 1; }
__attribute__((constructor(200))) static void second(void) { order[count++] = 2; }
#endif
int start_order(void) { return order[0] * 1000 + order[1] * 100 + order[2] * 10 + order[3]; }

#if defined(__linux__)
#include <unwind.h>
static _Unwind_Reason_Code step(struct _Unwind_Context *at, void *n) {
    (void)at;
    *(int *)n += 1;
    return _URC_NO_REASON;
}
static __attribute__((noinline)) int walk(void) {
    int n = 0;
    _Unwind_Backtrace(step, &n);
    return n;
}
__attribute__((noinline)) int frames(int deeper) {
    int n = deeper > 0 ? frames(deeper - 1) : walk();
    __asm__ volatile("");                /* (not a tail call) */
    return n;
}
#else
int frames(int deeper) { return deeper; }
#endif
