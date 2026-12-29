/* Battery sums. Plain C, tested on a PC. */
#ifndef BATTERY_H
#define BATTERY_H
#include <stdbool.h>
#include <stdint.h>

#define BATTERY_EMPTY_MV 3000 /* sleep until docked below this */
#define BATTERY_LOW_MV   3400 /* warning, a few per cent left */
#define BATTERY_BAD_READINGS 3

uint8_t battery_percent(uint16_t mv);
/* True once three readings in a row were too low. */
bool battery_empty(uint16_t mv, uint8_t *count);

#endif
