/* What the programs of tests/freestanding/ use under QEMU (semihosting:
   the emulator does the I/O): a panic prints its message, and the end of
   `main` stops the emulator, which exits with 0 for 0 and 1 otherwise
   (printing the code first). They replace the prelude's weak defaults.
   Programs with std print through `semihost_write` from their own panic
   handler (std.Options), and a trap (std's default handler) ends in
   `HardFault_Handler`. */
#include <stdint.h>
#include <stddef.h>

static int semihost(int op, void *arg) {
    register int r0 __asm__("r0") = op;
    register void *r1 __asm__("r1") = arg;
    __asm__ volatile ("bkpt 0xAB" : "+r"(r0) : "r"(r1) : "memory");
    return r0;
}

static void write_text(const char *s) {
    semihost(0x04, (void *)s);          /* SYS_WRITE0 */
}

/* `len` bytes of text to the emulator's stderr */
void semihost_write(const uint8_t *text, size_t len) {
    char chunk[65];
    while (len > 0) {
        size_t n = len < 64 ? len : 64;
        for (size_t i = 0; i < n; i++) chunk[i] = (char)text[i];
        chunk[n] = 0;
        write_text(chunk);
        text += n;
        len -= n;
    }
}

/* stops the emulator, which exits with 1 */
void semihost_fail(void) {
    semihost(0x18, (void *)(uintptr_t)0x20023);
    for (;;) { }
}

/* a trap (`builtin.trap()`, std's default panic handler without an OS) */
void HardFault_Handler(void) {
    write_text("hard fault\n");
    semihost_fail();
}

void nox_rt_exit(int code) {
    if (code != 0) {
        char text[16] = "exit ";
        int n = 5, c = code < 0 ? -code : code;
        char digits[8]; int k = 0;
        do { digits[k++] = (char)('0' + c % 10); c /= 10; } while (c);
        if (code < 0) text[n++] = '-';
        while (k) text[n++] = digits[--k];
        text[n++] = '\n'; text[n] = 0;
        write_text(text);
    }
    /* SYS_EXIT: ADP_Stopped_ApplicationExit (QEMU exits 0), else
       ADP_Stopped_RunTimeErrorUnknown (QEMU exits 1) */
    semihost(0x18, (void *)(uintptr_t)(code == 0 ? 0x20026 : 0x20023));
    for (;;) { }
}

void nox_rt_panic(const uint8_t *msg, size_t len, const char *loc) {
    char text[256];
    size_t n = 0;
    for (const char *p = "panic: "; *p; p++) text[n++] = *p;
    for (size_t i = 0; i < len && n < 200; i++) text[n++] = (char)msg[i];
    if (loc) {
        for (const char *p = "\n    at "; *p; p++) text[n++] = *p;
        for (const char *p = loc; *p && n < 250; p++) text[n++] = *p;
    }
    text[n++] = '\n';
    text[n] = 0;
    write_text(text);
    semihost(0x18, (void *)(uintptr_t)0x20023);
    for (;;) { }
}
