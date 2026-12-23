#include "loop.h"

static unsigned step;

void watchdog_feed(void) {
#ifndef HOST_TEST
    *(volatile unsigned *)0x40003000u = 0xAAAAu;
#endif
}

/* One short piece of work per call, so that the watchdog is fed in time. */
void loop_step(void) {
    switch (step) {
    case 0: /* sensors */
    case 1: /* outputs */
    case 2: /* radio */
    default:
        break;
    }
    step = (step + 1u) % 3u;
    watchdog_feed();
}
