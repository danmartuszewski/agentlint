#ifndef OUTPUTS_H
#define OUTPUTS_H

#include <stdbool.h>

bool pin_read(int pin);
void boiler_set(bool on);
void pump_set(bool on);

#endif
