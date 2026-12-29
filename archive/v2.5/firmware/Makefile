# Builds the candle firmware with avr-gcc and programs it over UPDI.
# Needs avr-gcc with ATtiny412 support and avrdude 7 or newer.
#   make            build candle.hex
#   make flash PORT=COM5        (Linux: PORT=/dev/ttyUSB0)
#   make fuses PORT=COM5        once per chip
MCU  = attiny412
PORT ?= /dev/ttyUSB0
BAUD ?= 57600
DUDE = avrdude -c serialupdi -p t412 -P $(PORT) -b $(BAUD)
CFLAGS = -mmcu=$(MCU) -Os -std=gnu11 -Wall -Wextra -flto -ffunction-sections -Wl,--gc-sections -mrelax

candle.hex: candle.elf
	avr-objcopy -O ihex -R .eeprom $< $@
	avr-size $<
candle.elf: main.c flicker.h
	avr-gcc $(CFLAGS) -o $@ main.c
flash: candle.hex
	$(DUDE) -U flash:w:candle.hex:i
fuses:
	$(DUDE) -U fuse1:w:0x08:m -U fuse2:w:0x02:m -U fuse5:w:0xC5:m
test:
	$(DUDE) -v
clean:
	rm -f candle.elf candle.hex
.PHONY: flash fuses test clean
