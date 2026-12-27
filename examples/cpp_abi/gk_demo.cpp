#include <cstddef>

#ifdef _WIN32
#define GK_EXPORT __declspec(dllexport)
#else
#define GK_EXPORT
#endif

extern "C" {

GK_EXPORT int gk_add(int a, int b) {
    return a + b;
}

GK_EXPORT std::size_t gk_str_len(const char* s) {
    if (!s) return 0;
    std::size_t n = 0;
    while (s[n] != '\0') ++n;
    return n;
}

}
