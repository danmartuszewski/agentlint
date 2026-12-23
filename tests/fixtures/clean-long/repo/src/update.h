#ifndef UPDATE_H
#define UPDATE_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#define SLOT_BYTES 256

typedef struct {
    uint8_t slot[2][SLOT_BYTES];
    uint8_t active;
} image_store_t;

bool update_install(image_store_t *store, const uint8_t *image, size_t length);

#endif
