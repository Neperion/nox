/* Calls two libraries written in Nox (first.nox, second.nox), and has names
   that are also inside of them, which are nobody else's. */
#include <stdio.h>

int first_add(int, int);
int first_says(int);
int second_add(int, int);
int second_says(int);

int nox_rt_panic(void) { return 1; }
int nox_heap_grow(void) { return 2; }

int main(int argc, char **argv) {
    (void)argv;
    printf("%d %d %d\n", first_add(2, 3), second_add(4, 5), nox_rt_panic() + nox_heap_grow());
    fflush(stdout);
    printf("%d\n", first_says(7));
    fflush(stdout);
    printf("%d\n", second_says(8));
    fflush(stdout);
    if (argc > 1) {
        second_says(101);
    }
    return 0;
}
