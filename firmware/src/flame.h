/* The look of the flame: flicker, fades and signals. Plain C without hardware,
 * so the tests can run it on a PC. */
#ifndef FLAME_H
#define FLAME_H
#include <stdbool.h>
#include <stdint.h>

#define FLAME_HZ 64 /* flame_step() is made to be called this often */

/* brightness 0 = out, 1..255. flicker 0 = steady, 255 = strong. */
void flame_set(uint8_t brightness, uint8_t flicker);
void flame_seed(uint32_t seed);
/* Shows a number of flashes, then goes back to the flame. */
void flame_flash(uint8_t count);
/* Next light level, 0..65535. *more is false when the light no longer changes
 * and no more steps are needed. *smooth tells that rounding may be spread. */
uint16_t flame_step(bool *more, bool *smooth);

#endif
