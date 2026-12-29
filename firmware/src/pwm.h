/* PWM sums for the LED. Plain C, tested on a PC.
 *
 * The low energy timer counts down from 127 to 0, 256 times per second, and runs
 * on while the chip sleeps. The LED goes on when the counter equals the compare
 * value and off when the counter starts again, so the value is the on-time. */
#ifndef PWM_H
#define PWM_H
#include <stdbool.h>
#include <stdint.h>

#define PWM_TOP 127
#define PWM_PERIOD (PWM_TOP + 1)
#define PWM_MAX 116 /* leaves 0.3 ms to write a new value after a restart */

/* Average LED current at light level 65536. Gives the 3.46 mA at brightness 230
 * that the runtime estimate in docs/decisions.md is based on. */
#define LED_FULL_UA 5050
/* Peak current that is enough to reach full brightness within PWM_MAX. */
#define LED_NEED_UA 5600

/* On-time for a light level, given the LED current while it is on. carry keeps
 * the rounding error; with smooth it is spread over the next steps. */
uint8_t pwm_value(uint16_t level, uint16_t peak_ua, bool smooth, uint16_t *carry);

/* A new value works at once. If the counter is between the old and the new value,
 * one flash of the LED would be lost and the flame would blink. */
static inline bool pwm_safe(uint8_t counter, uint8_t old, uint8_t new)
{
	return new <= old || counter < old || counter > new + 1;
}

/* Supply step (0..3 = 2.6..2.9 V) for the measured LED current. */
uint8_t pwm_supply(uint8_t step, uint16_t peak_ua);

#endif
