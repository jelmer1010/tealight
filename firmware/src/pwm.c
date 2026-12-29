#include "pwm.h"

uint8_t pwm_value(uint16_t level, uint16_t peak_ua, bool smooth, uint16_t *carry)
{
	uint32_t v;

	if (level == 0) {
		*carry = 0;
		return 0;
	}
	/* on-time in 1/256 counts: level/65536 * full/peak * 128 * 256 */
	v = (uint32_t)level * LED_FULL_UA / (peak_ua ? peak_ua : 1) / 2;
	v += smooth ? *carry : 128;
	*carry = v & 0xFF;
	v >>= 8;
	if (v > PWM_MAX) {
		return PWM_MAX;
	}
	return v ? (uint8_t)v : 1; /* a burning flame never goes fully dark */
}

uint8_t pwm_supply(uint8_t step, uint16_t peak_ua)
{
	/* 0.1 V over at least 22 ohm: one step changes the current by 4.55 mA at most.
	 * Only go down when the current stays sufficient, so it can't swing. */
	if (peak_ua < LED_NEED_UA && step < 3) {
		return step + 1;
	}
	if (peak_ua > LED_NEED_UA + 4550 && step > 0) {
		return step - 1;
	}
	return step;
}
