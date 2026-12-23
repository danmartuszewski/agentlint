#ifndef RADIO_H
#define RADIO_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

bool radio_is_idle(void);
void radio_new_hour(void);
bool radio_send(uint8_t type, size_t payload_bytes);

#endif
