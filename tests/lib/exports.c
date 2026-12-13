// Calls the library tests/lib/exports.nox exports.
#include <stdio.h>
#include <stdint.h>

int lib_add(int x, int y);
uint32_t lib_calls(void);
void lib_greet(uint32_t n);
int (*lib_adder(void))(int, int);

int main(void) {
    lib_greet(1);
    int sum = lib_add(2, 3);
    int (*add)(int, int) = lib_adder();
    printf("%d %d %d\n", sum, add(40, 2), add == lib_add);
    fflush(stdout);
    lib_greet(lib_calls());
    return 0;
}
