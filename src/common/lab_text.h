#ifndef AI_RE_LAB_TEXT_H
#define AI_RE_LAB_TEXT_H

#include <stddef.h>
#include "string_ids.h"

#ifdef __cplusplus
extern "C" {
#endif

/* Simple reversible byte encoding for experiment C. This is NOT
 * cryptographically secure; dynamic analysis can recover every string. */
const char *lab_decode_string(LabStringId id, char *buffer, size_t capacity);

#ifdef AI_RE_HIDE_STRINGS
#define LAB_TEXT_N(id, literal, buffer, capacity) lab_decode_string((id), (buffer), (capacity))
#else
#define LAB_TEXT_N(id, literal, buffer, capacity) ((void)(id), (void)(capacity), (void)sizeof(buffer), (literal))
#endif
#define LAB_TEXT(id, literal, buffer) LAB_TEXT_N((id), literal, buffer, sizeof(buffer))

#ifdef __cplusplus
}
#endif
#endif
