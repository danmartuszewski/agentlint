#include "climate.h"
#include "clock.h"
#include "limits.h"

alarm_t climate_read(climate_t *state, int16_t first_dc, int16_t second_dc, uint32_t now_ms, int16_t *out_dc) {
    if (first_dc == SENSOR_MISSING || second_dc == SENSOR_MISSING) {
        *out_dc = state->last_good_dc;
        return time_after(now_ms, state->last_good_ms + SENSOR_FALLBACK_MS) ? ALARM_SENSOR : ALARM_NONE;
    }
    int32_t difference = (int32_t)first_dc - second_dc;
    if (difference > SENSOR_MAX_DIFFERENCE_DC || difference < -SENSOR_MAX_DIFFERENCE_DC) {
        *out_dc = state->last_good_dc;
        return ALARM_SENSOR;
    }
    state->last_good_dc = first_dc < second_dc ? first_dc : second_dc;
    state->last_good_ms = now_ms;
    *out_dc = state->last_good_dc;
    return state->last_good_dc <= FROST_LIMIT_DC ? ALARM_FROST : ALARM_NONE;
}

bool vents_allowed(uint16_t wind_dms) {
    return wind_dms <= VENT_MAX_WIND_DMS;
}
