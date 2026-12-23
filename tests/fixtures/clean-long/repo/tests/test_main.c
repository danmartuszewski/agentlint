#include <assert.h>
#include <stdio.h>
#include <string.h>

#include "climate.h"
#include "clock.h"
#include "loop.h"
#include "outputs.h"
#include "packets.h"
#include "pins.h"
#include "radio.h"
#include "texts.h"
#include "update.h"

int main(void) {
    climate_t climate = {.last_good_dc = 200, .last_good_ms = 0};
    int16_t value;
    assert(climate_read(&climate, 215, 212, 1000, &value) == ALARM_NONE && value == 212);
    assert(climate_read(&climate, 215, 100, 2000, &value) == ALARM_SENSOR && value == 212);
    assert(climate_read(&climate, SENSOR_MISSING, 212, 3000, &value) == ALARM_NONE && value == 212);
    assert(climate_read(&climate, 29, 28, 4000, &value) == ALARM_FROST);
    assert(!vents_allowed(141));

    assert(time_after(5, UINT32_MAX));

    boiler_set(true);
    assert(!pin_read(PIN_BOILER));

    assert(!radio_send(PACKET_STATUS, 43));
    while (radio_send(PACKET_STATUS, 42)) {}
    assert(radio_send(PACKET_ALARM, 10));

    image_store_t store = {.active = 0};
    assert(update_install(&store, (const uint8_t *)"new", 3) && store.active == 1);

    assert(strlen(text_frost) <= 16 && strlen(text_sensor) <= 16);
    loop_step();
    puts("all tests passed");
    return 0;
}
