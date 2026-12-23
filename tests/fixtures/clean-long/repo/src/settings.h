#ifndef SETTINGS_H
#define SETTINGS_H

#include <stdint.h>

#define SETTINGS_VERSION 4

/* Stored as raw bytes. New fields go at the end. */
typedef struct {
    uint16_t version;
    int16_t day_target_dc;
    int16_t night_target_dc;
    uint16_t humidity_target_dp;
    uint32_t water_per_cycle_ml;
    uint16_t light_target_umol; /* since version 4 */
} settings_t;

#endif
