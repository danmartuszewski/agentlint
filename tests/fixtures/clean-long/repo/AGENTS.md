# greenhouse-controller

Most of the rules below come from faults at growers' sites. The code alone doesn't show the reasons.

## Build and test

- Run `make test`. It compiles the logic for your own machine with sanitizers on, so no board is needed.
- Build the firmware with `make firmware BOARD=rev-c`. `rev-b` boards are still in use; build for both when you change `src/pins.h`.
- Use C11 without compiler extensions. The certified compiler that makes the release build rejects GNU extensions, and your local compiler doesn't warn about them.
- Keep the firmware under 120 KiB. The chip has 128 KiB, but the bootloader takes 8 KiB at the start. `make size` prints the current size.

## Memory and timing

- Don't call `malloc`. A unit runs for years without a restart, and fragmentation stopped the first version after about four months.
- Don't put more than 256 bytes on the stack in one function. The stack is 2 KiB and an overflow silently overwrites the settings.
- The watchdog resets the board after 2 seconds. Split long work into steps that `loop_step()` in `src/loop.c` calls one at a time.
- Don't call `watchdog_feed()` outside `src/loop.c`. A second call once hid a stuck valve task for a whole night.
- Interrupt handlers only set a flag or store one value. The radio loses packets when an interrupt takes longer than 40 microseconds.
- Compare times with `time_after()` from `src/clock.h`, never with `<`. The millisecond counter wraps around every 49.7 days.

## Units

- Temperatures are tenths of a degree Celsius in an `int16_t`: 215 means 21.5 °C. The chip has no floating-point unit, and a single `float` adds 6 KiB of library code.
- Humidity is relative humidity in tenths of a percent, from 0 to 1000.
- Water volumes are millilitres in a `uint32_t`. A 16-bit value overflows after 65 litres, which one large bed uses in a morning.
- Light is measured in µmol/m²/s, not in lux. Growers' recipes use that unit, and the conversion depends on the lamp type.

## Sensors

- Throw away the first humidity reading after power-up. The sensor reports 0 for up to 300 ms, and 0 opens every misting valve.
- `SENSOR_MISSING` means that a cable is loose, not that the value is low. Every caller must handle it; `src/climate.c` falls back to the last good value for ten minutes.
- The soil probe and the radio share a power line. Read the probe only while `radio_is_idle()` is true, or the reading is about 8% too high.
- Outdoor temperature comes from a neighbouring unit by radio and can be up to 15 minutes old. Don't use it for frost protection.
- Two sensors that disagree by more than 3 °C are both suspect. Raise `ALARM_SENSOR` instead of using the average.

## Vents and heating

- Heating and vents may be on together. It looks like a mistake, but it dries the air on cold, damp mornings and prevents mould.
- Wait at least 90 seconds between two movements of the same vent. The motor has no temperature sensor and burns out.
- Vents close by themselves above 14 m/s of wind. Manual control must not override that; the limit is part of the insurance terms.
- Frost protection starts at 3.0 °C and not at 0 °C. The sensor hangs higher than the plants, where the air is warmer.
- The boiler relay is active low. `boiler_set(true)` in `src/outputs.c` hides that, so don't write to the pin yourself.

## Irrigation

- Only one valve may be open at a time. The pump can't keep up the pressure for two, and the last bed then gets no water.
- Open the valve first and start the pump 500 ms later. When stopping, do it the other way round. Otherwise the pressure bursts the hose joints.
- Stop irrigation when the flow meter shows nothing for 5 seconds. The pump is cooled by the water that runs through it.
- Don't add a "water now" command without a limit. `IRRIGATION_MAX_ML` in `src/limits.h` exists because a stuck button once flooded a customer's seedlings.
- Fertiliser is only added in the middle third of a cycle. The clean water at the end rinses the drippers, which clog otherwise.

## Lamps

- Switch lamp groups at least 2 seconds apart. Switching them all at once trips the main fuse on older sites.
- Lamps need six hours of darkness in every 24, even if the light target hasn't been reached. Tomatoes get leaf damage without it.
- Don't dim below 10%. The drivers flicker there, and people with epilepsy work in these greenhouses.

## Settings and updates

- The settings in `src/settings.h` are stored as raw bytes. Add new fields at the end and raise `SETTINGS_VERSION`. A changed order gives old units random limits after an update.
- Write settings at most once a minute. The flash page lasts for about 10,000 writes.
- A unit may lose power during an update. Write the new image to the second slot and change the boot flag last, as `src/update.c` does.
- Units skip versions. An update has to work from every version since 3.0, not only from the one before.

## Radio

- A packet is at most 48 bytes, including 6 bytes of header. `radio_send()` returns `false` for a longer one and sends nothing.
- Send at most 36 seconds per hour. That is the legal limit for this band in the EU, and `radio_send()` also returns `false` when it is used up.
- Alarms may use the last 6 seconds of that time. Normal messages must leave them free.
- Packet types in `src/packets.h` are never reused, not even for a type that was removed. Old units are still sending them.

## Texts for growers

- The display has 2 lines of 16 characters and can't show letters with accents. Use the spellings in `src/texts.c`, which growers have approved.
- Call the parts of a greenhouse "bays" in all texts. In the code they are zones, because the first customer used that word.
