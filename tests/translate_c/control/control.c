/* nox translate-c: control flow C has and Nox writes another way */
#include <stdio.h>

static int classify(int c) {
    int kind = 0;
    switch (c) {
        case 'a': case 'e': case 'i': case 'o': case 'u':
            kind = 1;
            break;
        case ' ':
            kind = 2;
            /* fall through */
        case '\t':
            kind += 10;
            break;
        default:
            if (c >= '0' && c <= '9') goto digit;
            kind = 3;
            break;
        digit:
            kind = 4;
    }
    return kind;
}

static int find(const int *a, int n, int x) {
    int i;
    for (i = 0; i < n; i++)
        if (a[i] == x) goto found;
    return -1;
found:
    return i;
}

static unsigned collatz(unsigned n) {
    unsigned steps = 0;
again:
    if (n == 1) return steps;
    n = (n % 2) ? 3 * n + 1 : n / 2;
    steps++;
    goto again;
}

static int next_id(int *counter) { return (*counter)++; }

/* bitfields, placed as gcc places them */
struct Flags { unsigned char kind; unsigned ready : 1; unsigned count : 5; int delta : 4; unsigned short wide : 12; char tail; };

static int bits(void) {
    struct Flags f = { 7, 1, 30, -3, 4000, 'x' };
    f.count++;
    f.count += 3;              /* wraps in 5 bits: 34 -> 2 */
    f.delta = f.delta - 6;     /* -9 wraps in 4 bits to 7 */
    f.wide = f.wide * 2;       /* 8000 -> 8000 & 4095 = 3904 */
    return (int)sizeof(struct Flags) * 100000 + f.ready * 10000 + f.count * 1000 + f.delta * 100 + (f.wide == 3904) * 10 + (f.tail == 'x');
}

/* a local's `p++` and `x = v` inside expressions, also in `else if` */
static int walk(const unsigned char *p, int n) {
    int total = 0, k, j = 0;
    while (n-- > 0) {
        int op = *p++;
        if (op == 0) total += 100;
        else if ((k = op * 2) > 10) total += k;
        else if (j++ < 1) total += 1000;
        total += (k = op) + ++j;
    }
    return total;
}

int main(int argc, char **argv) {
    const char *text = "hi u 7\tz";
    int sum = 0, counter = 0, i, x;
    int a[5] = { 4, 8, 15, 16, 23 };
    unsigned char b = 250;
    for (i = 0; text[i]; i++) sum += classify(text[i]);
    printf("classify %d\n", sum);
    printf("find %d %d\n", find(a, 5, 15), find(a, 5, 42));
    printf("collatz %u\n", collatz(27));
    x = (next_id(&counter), next_id(&counter), next_id(&counter));
    printf("comma %d %d\n", x, counter);
    while ((x = next_id(&counter), x < 6)) sum += x;
    printf("while comma %d\n", sum);
    do { b += 3; } while (b > 100);
    printf("wrap %d\n", b);
    i = 0;
    do {
        if (++i == 2) continue;
        if (i > 3) break;
    } while (1);
    {
        unsigned char code[4] = { 0, 9, 2, 3 };
        printf("walk %d\n", walk(code, 4));
        printf("bits %d\n", bits());
    }
    printf("do %d args %d\n", i, argc > 0 && argv[0] != 0);
    return 0;
}
