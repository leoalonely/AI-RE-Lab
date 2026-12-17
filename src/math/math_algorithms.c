#include <ctype.h>
#include <errno.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "lab_text.h"

static int parse_u32(const char *text, uint32_t *out) {
    char *end = NULL;
    unsigned long value;
    const unsigned char *p = (const unsigned char *)text;
    if (!text || !*text || !out) return 0;
    while (*p) {
        if (!isdigit(*p)) return 0;
        ++p;
    }
    errno = 0;
    value = strtoul(text, &end, 10);
    if (errno == ERANGE || !end || *end != '\0' || value > UINT32_MAX) return 0;
    *out = (uint32_t)value;
    return 1;
}

static int32_t clamp_i32(int32_t value, int32_t low, int32_t high) {
    if (value < low) return low;
    if (value > high) return high;
    return value;
}

static uint32_t gcd_u32(uint32_t a, uint32_t b) {
    while (b != 0) {
        uint32_t remainder = a % b;
        a = b;
        b = remainder;
    }
    return a;
}

static int is_prime_u32(uint32_t n) {
    uint32_t divisor;
    if (n < 2) return 0;
    if (n % 2 == 0) return n == 2;
    for (divisor = 3; divisor <= n / divisor; divisor += 2) {
        if (n % divisor == 0) return 0;
    }
    return 1;
}

static int factorial_u32(uint32_t n, uint64_t *out) {
    uint64_t value = 1;
    uint32_t i;
    if (!out || n > 20) return 0;
    for (i = 2; i <= n; ++i) value *= i;
    *out = value;
    return 1;
}

static int error_message(LabStringId id) {
    char buffer[64];
    const char *literal;
    const char *message;
    switch (id) {
    case LAB_STR_ERROR_NUMBER: literal = "error:number"; break;
    case LAB_STR_ERROR_OVERFLOW: literal = "error:overflow"; break;
    case LAB_STR_ERROR_BOUNDS: literal = "error:bounds"; break;
    default: literal = "error:arguments"; break;
    }
    (void)literal;
    message = LAB_TEXT(id, literal, buffer);
    fprintf(stderr, "%s\n", message);
    return 2;
}

int main(int argc, char **argv) {
    char buffer[160];
    uint32_t a, b;
    if (argc >= 2 && strcmp(argv[1], "benchmark") == 0) {
        uint32_t iterations, i;
        uint64_t checksum = 0;
        if (argc != 3 || !parse_u32(argv[2], &iterations) || iterations == 0) return error_message(LAB_STR_ERROR_ARGUMENTS);
        for (i = 0; i < iterations; ++i) {
            checksum += gcd_u32(840 + (i % 97), 462);
            checksum += is_prime_u32(1000003 + (i % 17)) ? 1U : 0U;
        }
        printf("%s%" PRIu64 "\n", LAB_TEXT(LAB_STR_CHECKSUM, "checksum=", buffer), checksum);
        return 0;
    }
    if (argc == 4 && strcmp(argv[1], "gcd") == 0) {
        if (!parse_u32(argv[2], &a) || !parse_u32(argv[3], &b)) return error_message(LAB_STR_ERROR_NUMBER);
        printf("%" PRIu32 "\n", gcd_u32(a, b));
        return 0;
    }
    if (argc == 4 && strcmp(argv[1], "prime") == 0) {
        if (!parse_u32(argv[2], &a)) return error_message(LAB_STR_ERROR_NUMBER);
        if (strcmp(argv[3], "check") != 0) return error_message(LAB_STR_ERROR_ARGUMENTS);
        printf("%s\n", is_prime_u32(a) ? LAB_TEXT(LAB_STR_YES, "yes", buffer) : LAB_TEXT(LAB_STR_NO, "no", buffer));
        return 0;
    }
    if (argc == 3 && strcmp(argv[1], "factorial") == 0) {
        uint64_t value;
        if (!parse_u32(argv[2], &a)) return error_message(LAB_STR_ERROR_NUMBER);
        if (!factorial_u32(a, &value)) return error_message(LAB_STR_ERROR_OVERFLOW);
        printf("%" PRIu64 "\n", value);
        return 0;
    }
    if (argc == 5 && strcmp(argv[1], "clamp") == 0) {
        char *end = NULL;
        long values[3];
        int i;
        for (i = 0; i < 3; ++i) {
            errno = 0;
            values[i] = strtol(argv[i + 2], &end, 10);
            if (errno || !end || *end != '\0' || values[i] < INT32_MIN || values[i] > INT32_MAX) return error_message(LAB_STR_ERROR_NUMBER);
        }
        if (values[1] > values[2]) return error_message(LAB_STR_ERROR_BOUNDS);
        printf("%" PRId32 "\n", clamp_i32((int32_t)values[0], (int32_t)values[1], (int32_t)values[2]));
        return 0;
    }
    fprintf(stderr, "%s\n", LAB_TEXT(LAB_STR_MATH_USAGE, "usage: math_algorithms <gcd|prime|factorial|clamp|benchmark> ...", buffer));
    return 2;
}
