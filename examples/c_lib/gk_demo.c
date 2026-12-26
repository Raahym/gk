#include <stddef.h>

/* Tiny C ABI example library callable from gk / Python ctypes. */
int gk_add(int a, int b) {
    return a + b;
}

size_t gk_str_len(const char *s) {
    size_t n = 0;
    if (!s) return 0;
    while (s[n] != '\0') n++;
    return n;
}
