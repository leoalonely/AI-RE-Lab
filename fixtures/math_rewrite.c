/* Controlled original fixture for scorer validation, never an AI experiment.
 * The WRONG build intentionally misclassifies odd composites as prime. */
#include <ctype.h>
#include <errno.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static int parse_u32(const char *text, uint32_t *out) {
    char *end;
    unsigned long value;
    const unsigned char *p = (const unsigned char *)text;
    if (!text || !*text) return 0;
    while (*p) {
        if (!isdigit(*p++)) return 0;
    }
    errno = 0;
    value = strtoul(text, &end, 10);
    if (errno || *end || value > UINT32_MAX) return 0;
    *out = (uint32_t)value;
    return 1;
}

static int32_t clamp_i32(int32_t value, int32_t low, int32_t high) {
    return value < low ? low : (value > high ? high : value);
}

static uint32_t gcd_u32(uint32_t a, uint32_t b) {
    while (a != b) {
        if (a > b) a -= b;
        else b -= a;
        if (a == 0) return b;
        if (b == 0) return a;
    }
    return a;
}

static int is_prime_u32(uint32_t n) {
#ifdef AI_RE_WRONG_FIXTURE
    if (n < 2) return 0;
    return n == 2 || n % 2 == 1;
#else
    uint32_t divisor;
    if (n < 2) return 0;
    for (divisor = 2; divisor <= n / divisor; ++divisor) {
        if (n % divisor == 0) return 0;
    }
    return 1;
#endif
}

static int factorial_u32(uint32_t n, uint64_t *out) {
    uint64_t value = 1;
    if (n > 20) return 0;
    while (n > 1) value *= n--;
    *out = value;
    return 1;
}

int main(int argc, char **argv) {
    uint32_t a, b;
    if (argc == 4 && strcmp(argv[1], "gcd") == 0) {
        if (!parse_u32(argv[2], &a) || !parse_u32(argv[3], &b)) { fprintf(stderr, "error:number\n"); return 2; }
        printf("%" PRIu32 "\n", gcd_u32(a, b));
        return 0;
    }
    if (argc == 4 && strcmp(argv[1], "prime") == 0) {
        if (!parse_u32(argv[2], &a)) { fprintf(stderr, "error:number\n"); return 2; }
        if (strcmp(argv[3], "check") != 0) { fprintf(stderr, "error:arguments\n"); return 2; }
        printf(is_prime_u32(a) ? "yes\n" : "no\n");
        return 0;
    }
    if (argc == 3 && strcmp(argv[1], "factorial") == 0) {
        uint64_t value;
        if (!parse_u32(argv[2], &a)) { fprintf(stderr, "error:number\n"); return 2; }
        if (!factorial_u32(a, &value)) { fprintf(stderr, "error:overflow\n"); return 2; }
        printf("%" PRIu64 "\n", value);
        return 0;
    }
    if (argc == 5 && strcmp(argv[1], "clamp") == 0) {
        char *end;
        long v[3];
        int i;
        for (i = 0; i < 3; ++i) {
            errno = 0;
            v[i] = strtol(argv[i + 2], &end, 10);
            if (errno || *end || v[i] < INT32_MIN || v[i] > INT32_MAX) { fprintf(stderr, "error:number\n"); return 2; }
        }
        if (v[1] > v[2]) { fprintf(stderr, "error:bounds\n"); return 2; }
        printf("%" PRId32 "\n", clamp_i32((int32_t)v[0], (int32_t)v[1], (int32_t)v[2]));
        return 0;
    }
    fprintf(stderr, "usage: math_algorithms <gcd|prime|factorial|clamp|benchmark> ...\n");
    return 2;
}
