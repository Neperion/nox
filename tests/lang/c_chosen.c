/* A procedure chosen when the program starts (`ifunc`, what
   `target_clones` makes too), where the C library has that. */
#include <stdlib.h>
static int one(void) { return 1; }
static int two(void) { return 2; }
#if defined(__linux__) && defined(__GLIBC__)
static int (*choose(void))(void) { return two; }
int chosen(void) __attribute__((ifunc("choose")));
#else
int chosen(void) { return two(); }
#endif
int not_chosen(void) { return one(); }
