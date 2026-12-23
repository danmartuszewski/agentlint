#include "update.h"

#include <string.h>

bool update_install(image_store_t *store, const uint8_t *image, size_t length) {
    if (length > SLOT_BYTES) return false;
    uint8_t target = store->active ? 0 : 1;
    memcpy(store->slot[target], image, length);
    if (memcmp(store->slot[target], image, length) != 0) return false;
    store->active = target; /* last, so that a power cut leaves the old image running */
    return true;
}
