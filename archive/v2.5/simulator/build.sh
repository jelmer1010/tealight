#!/bin/sh
# Test build with clang (used here because avr-gcc was not available).
set -e
mkdir -p build
: "${AVR_LIBC:?set AVR_LIBC to a copy of the avr-libc source}"
INC=$AVR_LIBC/include
F="--target=avr -mmcu=attiny412 -D__AVR_XMEGA__ -Oz -std=gnu11 -Wall -Wextra -ffreestanding -ffunction-sections -isystem inc -isystem $INC -Wno-#warnings -I../firmware $CF"
clang $F -c ${SRC:-../firmware/main.c} -o build/main.o
clang --target=avr -mmcu=attiny412 -c crt0.S -o build/crt0.o
ld.lld -T link.ld --gc-sections -e __vectors build/crt0.o build/main.o -o build/candle.elf
llvm-objcopy -O ihex -j .text -j .data build/candle.elf build/candle.hex
llvm-objcopy -O binary -j .text -j .data build/candle.elf build/candle.bin
llvm-size build/candle.elf
