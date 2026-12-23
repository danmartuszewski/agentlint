#ifndef CLOCK_H
#define CLOCK_H

#include <stdbool.h>
#include <stdint.h>

/* True if a is later than b, also after the counter has wrapped around. */
static inline bool time_after(uint32_t a, uint32_t b) {
    return a != b && (uint32_t)(a - b) < UINT32_C(0x80000000);
}

#endif
