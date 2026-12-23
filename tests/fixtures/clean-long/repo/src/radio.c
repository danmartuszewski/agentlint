#include "radio.h"
#include "packets.h"

#define AIRTIME_MS_PER_HOUR 36000u
#define AIRTIME_MS_FOR_ALARMS 6000u
#define AIRTIME_MS_PER_BYTE 2u

static uint32_t used_ms;

bool radio_is_idle(void) {
    return true;
}

void radio_new_hour(void) {
    used_ms = 0;
}

bool radio_send(uint8_t type, size_t payload_bytes) {
    size_t total = payload_bytes + PACKET_HEADER_BYTES;
    if (total > PACKET_MAX_BYTES) return false;
    uint32_t cost = (uint32_t)total * AIRTIME_MS_PER_BYTE;
    uint32_t limit = AIRTIME_MS_PER_HOUR;
    if (type != PACKET_ALARM) limit -= AIRTIME_MS_FOR_ALARMS;
    if (used_ms + cost > limit) return false;
    used_ms += cost;
    return true;
}
