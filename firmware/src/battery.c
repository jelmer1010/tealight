#include "battery.h"
#include <stddef.h>

/* Usual lithium polymer cell at a few mA. Not measured on the 902030 itself. */
static const struct {
	uint16_t mv;
	uint8_t percent;
} curve[] = {
	{3000, 0},  {3300, 3},  {3500, 7},  {3600, 12}, {3700, 25}, {3750, 38},
	{3800, 50}, {3870, 62}, {3950, 74}, {4050, 86}, {4150, 97}, {4180, 100},
};

uint8_t battery_percent(uint16_t mv)
{
	if (mv <= curve[0].mv) {
		return 0;
	}
	for (size_t i = 1; i < sizeof(curve) / sizeof(curve[0]); i++) {
		if (mv < curve[i].mv) {
			uint32_t dv = curve[i].mv - curve[i - 1].mv;
			uint32_t dp = curve[i].percent - curve[i - 1].percent;

			return curve[i - 1].percent + (mv - curve[i - 1].mv) * dp / dv;
		}
	}
	return 100;
}

bool battery_empty(uint16_t mv, uint8_t *count)
{
	if (mv >= BATTERY_EMPTY_MV) {
		*count = 0;
	} else if (*count < BATTERY_BAD_READINGS) {
		(*count)++;
	}
	return *count >= BATTERY_BAD_READINGS;
}
