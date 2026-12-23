#include "outputs.h"
#include "pins.h"

static bool levels[16];

static void pin_write(int pin, bool high) {
    levels[pin] = high;
}

bool pin_read(int pin) {
    return levels[pin];
}

void boiler_set(bool on) {
    pin_write(PIN_BOILER, !on); /* the relay is active low */
}

void pump_set(bool on) {
    pin_write(PIN_PUMP, on);
}
