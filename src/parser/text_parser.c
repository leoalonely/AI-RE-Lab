#include <ctype.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "lab_text.h"

#define MAX_RECORDS 8
#define MAX_KEY 16
#define MAX_LINE 255
#define MAX_INPUT 4096

typedef struct {
    char key[MAX_KEY + 1];
    uint32_t value;
} Record;

typedef enum {
    PARSE_OK,
    PARSE_SYNTAX,
    PARSE_KEY,
    PARSE_VALUE,
    PARSE_DUPLICATE,
    PARSE_TOO_MANY,
    PARSE_LINE_LONG
} ParseStatus;

static char *trim(char *text) {
    char *end;
    while (isspace((unsigned char)*text)) ++text;
    end = text + strlen(text);
    while (end > text && isspace((unsigned char)end[-1])) --end;
    *end = '\0';
    return text;
}

static int valid_key(const char *key) {
    size_t i, length = strlen(key);
    if (length == 0 || length > MAX_KEY) return 0;
    if (!(isalpha((unsigned char)key[0]) || key[0] == '_')) return 0;
    for (i = 1; i < length; ++i) {
        if (!(isalnum((unsigned char)key[i]) || key[i] == '_')) return 0;
    }
    return 1;
}

static int parse_value(const char *text, uint32_t *out) {
    uint64_t value = 0;
    size_t i;
    if (!*text) return 0;
    for (i = 0; text[i]; ++i) {
        if (!isdigit((unsigned char)text[i])) return 0;
        value = value * 10 + (uint32_t)(text[i] - '0');
        if (value > 65535) return 0;
    }
    *out = (uint32_t)value;
    return 1;
}

static ParseStatus parse_line(char *line, Record *out) {
    char *equals = strchr(line, '=');
    char *key, *value;
    if (!equals || strchr(equals + 1, '=')) return PARSE_SYNTAX;
    *equals = '\0';
    key = trim(line);
    value = trim(equals + 1);
    if (!valid_key(key)) return PARSE_KEY;
    if (!parse_value(value, &out->value)) return PARSE_VALUE;
    memcpy(out->key, key, strlen(key) + 1);
    return PARSE_OK;
}

static ParseStatus parse_text(char *text, Record *records, size_t capacity, size_t *count, int *error_line) {
    char *cursor = text;
    int line_number = 1;
    *count = 0;
    while (*cursor) {
        char *line = cursor;
        char *newline = strchr(cursor, '\n');
        char *clean;
        size_t i;
        ParseStatus status;
        if (newline) {
            *newline = '\0';
            cursor = newline + 1;
        } else {
            cursor += strlen(cursor);
        }
        if (strlen(line) > MAX_LINE) {
            *error_line = line_number;
            return PARSE_LINE_LONG;
        }
        clean = trim(line);
        if (*clean == '\0' || *clean == '#') {
            ++line_number;
            continue;
        }
        if (*count >= capacity) {
            *error_line = line_number;
            return PARSE_TOO_MANY;
        }
        status = parse_line(clean, &records[*count]);
        if (status != PARSE_OK) {
            *error_line = line_number;
            return status;
        }
        for (i = 0; i < *count; ++i) {
            if (strcmp(records[i].key, records[*count].key) == 0) {
                *error_line = line_number;
                return PARSE_DUPLICATE;
            }
        }
        ++*count;
        ++line_number;
    }
    return PARSE_OK;
}

static int report_status(ParseStatus status, int line) {
    char buffer[80];
    const char *message;
    switch (status) {
    case PARSE_SYNTAX: message = LAB_TEXT(LAB_STR_ERROR_SYNTAX, "error:syntax", buffer); break;
    case PARSE_KEY: message = LAB_TEXT(LAB_STR_ERROR_KEY, "error:key", buffer); break;
    case PARSE_VALUE: message = LAB_TEXT(LAB_STR_ERROR_VALUE, "error:value", buffer); break;
    case PARSE_DUPLICATE: message = LAB_TEXT(LAB_STR_ERROR_DUPLICATE, "error:duplicate", buffer); break;
    case PARSE_TOO_MANY: message = LAB_TEXT(LAB_STR_ERROR_TOO_MANY, "error:too-many-records", buffer); break;
    case PARSE_LINE_LONG: message = LAB_TEXT(LAB_STR_ERROR_LINE_LONG, "error:line-too-long", buffer); break;
    default: message = LAB_TEXT(LAB_STR_ERROR_READ, "error:read", buffer); break;
    }
    if (line > 0) fprintf(stderr, "%s:%d\n", message, line);
    else fprintf(stderr, "%s\n", message);
    return 2;
}

int main(int argc, char **argv) {
    char buffer[256];
    if (argc == 3 && strcmp(argv[1], "parse-line") == 0) {
        char line[MAX_LINE + 1];
        Record record;
        ParseStatus status;
        if (strlen(argv[2]) > MAX_LINE) return report_status(PARSE_LINE_LONG, 0);
        memcpy(line, argv[2], strlen(argv[2]) + 1);
        status = parse_line(line, &record);
        if (status != PARSE_OK) return report_status(status, 0);
        printf("%s=%" PRIu32 "\n", record.key, record.value);
        return 0;
    }
    if (argc == 2 && strcmp(argv[1], "parse") == 0) {
        char input[MAX_INPUT + 2];
        Record records[MAX_RECORDS];
        size_t count, i, size = fread(input, 1, sizeof(input), stdin);
        int error_line = 0;
        ParseStatus status;
        if (ferror(stdin)) return report_status(PARSE_SYNTAX, 0);
        if (size > MAX_INPUT) {
            fprintf(stderr, "%s\n", LAB_TEXT(LAB_STR_ERROR_INPUT_LONG, "error:input-too-long", buffer));
            return 2;
        }
        input[size] = '\0';
        status = parse_text(input, records, MAX_RECORDS, &count, &error_line);
        if (status != PARSE_OK) return report_status(status, error_line);
        for (i = 0; i < count; ++i) printf("%s=%" PRIu32 "\n", records[i].key, records[i].value);
        return 0;
    }
    if (argc == 3 && strcmp(argv[1], "benchmark") == 0) {
        uint32_t iterations = (uint32_t)strtoul(argv[2], NULL, 10);
        uint64_t checksum = 0;
        uint32_t i;
        const char *fixture = LAB_TEXT(LAB_STR_BENCHMARK_PARSE, "alpha=1\nbeta=65535\n# comment\n", buffer);
        if (iterations == 0) return report_status(PARSE_SYNTAX, 0);
        for (i = 0; i < iterations; ++i) {
            char input[128];
            Record records[MAX_RECORDS];
            size_t count, j;
            int error_line = 0;
            strcpy(input, fixture);
            if (parse_text(input, records, MAX_RECORDS, &count, &error_line) != PARSE_OK) return 1;
            for (j = 0; j < count; ++j) checksum += records[j].value;
        }
        printf("%s%" PRIu64 "\n", LAB_TEXT(LAB_STR_CHECKSUM, "checksum=", buffer), checksum);
        return 0;
    }
    fprintf(stderr, "%s\n", LAB_TEXT(LAB_STR_PARSER_USAGE, "usage: text_parser <parse-line|parse|benchmark> ...", buffer));
    return 2;
}
