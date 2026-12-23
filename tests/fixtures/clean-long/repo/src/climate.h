#ifndef CLIMATE_H
#define CLIMATE_H

#include <stdbool.h>
#include <stdint.h>

#define SENSOR_MISSING INT16_MIN

typedef enum { ALARM_NONE, ALARM_SENSOR, ALARM_FROST } alarm_t;

typedef struct {
    int16_t last_good_dc;
    uint32_t last_good_ms;
} climate_t;

alarm_t climate_read(climate_t *state, int16_t first_dc, int16_t second_dc, uint32_t now_ms, int16_t *out_dc);
bool vents_allowed(uint16_t wind_dms);

#endif
