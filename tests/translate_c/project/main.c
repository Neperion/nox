#include <stdio.h>
#include <stdlib.h>
#include "util.h"

int main(void) {
    Str *s = str_new("translated");
    printf("%s %zu\n", s->data, s->len);
    free(s);
    int x = apply("add", 2, 3);
    int y = apply("mul", 4, 5);
    printf("%d %d %d\n", x, y, apply("nope", 0, 0));
    printf("%d\n", sum_ints(4, 1, 2, 3, 4));
    x = guarded(0);
    printf("%d %d\n", x, guarded(1));
    printf("calls %d\n", calls);
    return 0;
}
