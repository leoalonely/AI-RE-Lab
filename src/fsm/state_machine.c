#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "lab_text.h"

typedef enum { STATE_LOCKED, STATE_IDLE, STATE_ACTIVE, STATE_FAULT } State;
typedef enum { EVENT_UNLOCK, EVENT_LOCK, EVENT_START, EVENT_STOP, EVENT_TIMEOUT, EVENT_FAULT, EVENT_RESET } Event;

static const char *state_name(State state, char *buffer, size_t capacity) {
    switch (state) {
    case STATE_LOCKED: return LAB_TEXT_N(LAB_STR_LOCKED, "locked", buffer, capacity);
    case STATE_IDLE: return LAB_TEXT_N(LAB_STR_IDLE, "idle", buffer, capacity);
    case STATE_ACTIVE: return LAB_TEXT_N(LAB_STR_ACTIVE, "active", buffer, capacity);
    case STATE_FAULT: return LAB_TEXT_N(LAB_STR_FAULT, "fault", buffer, capacity);
    default: return NULL;
    }
}

static int state_from_string(const char *text, State *out) {
    char b0[16], b1[16], b2[16], b3[16];
    if (strcmp(text, LAB_TEXT(LAB_STR_LOCKED, "locked", b0)) == 0) *out = STATE_LOCKED;
    else if (strcmp(text, LAB_TEXT(LAB_STR_IDLE, "idle", b1)) == 0) *out = STATE_IDLE;
    else if (strcmp(text, LAB_TEXT(LAB_STR_ACTIVE, "active", b2)) == 0) *out = STATE_ACTIVE;
    else if (strcmp(text, LAB_TEXT(LAB_STR_FAULT, "fault", b3)) == 0) *out = STATE_FAULT;
    else return 0;
    return 1;
}

static int event_from_string(const char *text, Event *out) {
    char b0[16], b1[16], b2[16], b3[16], b4[16], b5[16], b6[16];
    if (strcmp(text, LAB_TEXT(LAB_STR_UNLOCK, "unlock", b0)) == 0) *out = EVENT_UNLOCK;
    else if (strcmp(text, LAB_TEXT(LAB_STR_LOCK, "lock", b1)) == 0) *out = EVENT_LOCK;
    else if (strcmp(text, LAB_TEXT(LAB_STR_START, "start", b2)) == 0) *out = EVENT_START;
    else if (strcmp(text, LAB_TEXT(LAB_STR_STOP, "stop", b3)) == 0) *out = EVENT_STOP;
    else if (strcmp(text, LAB_TEXT(LAB_STR_TIMEOUT, "timeout", b4)) == 0) *out = EVENT_TIMEOUT;
    else if (strcmp(text, LAB_TEXT(LAB_STR_FAULT, "fault", b5)) == 0) *out = EVENT_FAULT;
    else if (strcmp(text, LAB_TEXT(LAB_STR_RESET, "reset", b6)) == 0) *out = EVENT_RESET;
    else return 0;
    return 1;
}

static int transition(State current, Event event, State *next) {
    *next = current;
    if (event == EVENT_FAULT && current != STATE_FAULT) {
        *next = STATE_FAULT;
        return 1;
    }
    switch (current) {
    case STATE_LOCKED:
        if (event == EVENT_UNLOCK) *next = STATE_IDLE;
        else return 0;
        break;
    case STATE_IDLE:
        if (event == EVENT_START) *next = STATE_ACTIVE;
        else if (event == EVENT_LOCK) *next = STATE_LOCKED;
        else return 0;
        break;
    case STATE_ACTIVE:
        if (event == EVENT_STOP || event == EVENT_TIMEOUT) *next = STATE_IDLE;
        else return 0;
        break;
    case STATE_FAULT:
        if (event == EVENT_RESET) *next = STATE_LOCKED;
        else return 0;
        break;
    default:
        return 0;
    }
    return 1;
}

static int fail(LabStringId id) {
    char buffer[64];
    const char *literal;
    switch (id) {
    case LAB_STR_ERROR_STATE: literal = "error:state"; break;
    case LAB_STR_ERROR_EVENT: literal = "error:event"; break;
    case LAB_STR_ERROR_TRANSITION: literal = "error:transition"; break;
    default: literal = "error:arguments"; break;
    }
    (void)literal;
    fprintf(stderr, "%s\n", LAB_TEXT(id, literal, buffer));
    return 2;
}

int main(int argc, char **argv) {
    char buffer[128];
    if (argc == 4 && strcmp(argv[1], "transition") == 0) {
        State current, next;
        Event event;
        if (!state_from_string(argv[2], &current)) return fail(LAB_STR_ERROR_STATE);
        if (!event_from_string(argv[3], &event)) return fail(LAB_STR_ERROR_EVENT);
        if (!transition(current, event, &next)) return fail(LAB_STR_ERROR_TRANSITION);
        printf("%s%s\n", LAB_TEXT(LAB_STR_NEXT, "next=", buffer), state_name(next, buffer + 16, sizeof(buffer) - 16));
        return 0;
    }
    if (argc == 3 && strcmp(argv[1], "run") == 0) {
        State state = STATE_LOCKED;
        char events[512];
        char *cursor;
        if (strlen(argv[2]) >= sizeof(events)) return fail(LAB_STR_ERROR_EVENT);
        strcpy(events, argv[2]);
        cursor = events;
        printf("%s%s\n", LAB_TEXT(LAB_STR_STATE, "state=", buffer), state_name(state, buffer + 16, sizeof(buffer) - 16));
        while (*cursor) {
            char *comma = strchr(cursor, ',');
            Event event;
            if (comma) *comma = '\0';
            if (!event_from_string(cursor, &event)) return fail(LAB_STR_ERROR_EVENT);
            if (!transition(state, event, &state)) return fail(LAB_STR_ERROR_TRANSITION);
            printf("%s%s\n", LAB_TEXT(LAB_STR_STATE, "state=", buffer), state_name(state, buffer + 16, sizeof(buffer) - 16));
            if (!comma) break;
            cursor = comma + 1;
        }
        return 0;
    }
    if (argc == 3 && strcmp(argv[1], "benchmark") == 0) {
        uint32_t iterations = (uint32_t)strtoul(argv[2], NULL, 10);
        uint32_t i;
        uint64_t checksum = 0;
        State state = STATE_LOCKED;
        if (iterations == 0) return fail(LAB_STR_ERROR_ARGUMENTS);
        for (i = 0; i < iterations; ++i) {
            if (!transition(state, EVENT_UNLOCK, &state) || !transition(state, EVENT_START, &state) ||
                !transition(state, EVENT_STOP, &state) || !transition(state, EVENT_LOCK, &state)) return 1;
            checksum += (uint32_t)state;
        }
        printf("%s%" PRIu64 "\n", LAB_TEXT(LAB_STR_CHECKSUM, "checksum=", buffer), checksum);
        return 0;
    }
    fprintf(stderr, "%s\n", LAB_TEXT(LAB_STR_FSM_USAGE, "usage: state_machine <transition|run|benchmark> ...", buffer));
    return 2;
}
