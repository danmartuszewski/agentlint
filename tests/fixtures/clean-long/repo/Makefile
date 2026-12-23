BOARD ?= rev-c
CC ?= cc
SRC := src/climate.c src/loop.c src/outputs.c src/radio.c src/texts.c src/update.c
ARM := arm-none-eabi-

.PHONY: test firmware size

test:
	@mkdir -p build
	$(CC) -std=c11 -Wall -Wextra -fsanitize=address,undefined -DHOST_TEST -Isrc \
		tests/test_main.c $(SRC) -o build/tests
	./build/tests

firmware:
	@mkdir -p build
	$(ARM)gcc -std=c11 -Wall -Wextra -Os -mcpu=cortex-m0plus -mthumb --specs=nosys.specs \
		-DBOARD_$(subst -,_,$(BOARD)) -Isrc src/main.c $(SRC) -o build/firmware-$(BOARD).elf

size: firmware
	$(ARM)size build/firmware-$(BOARD).elf
