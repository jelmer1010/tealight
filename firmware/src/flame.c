#include "flame.h"

/* ---- Flicker, taken over from v2.5 ----
 * One new light level every 1/64 s, integer maths only. Added together:
 *   slow  - the flame slowly growing and shrinking (about 0.3 Hz)
 *   mid   - restless movement (about 1-2 Hz), in calm and lively spells
 *   puff  - a damped 9 Hz swing, the "puffing" of a small flame
 *   gust  - now and then a draught pulls the flame down and starts a puff
 * A flame drops deeper than it flares, so upward movement is halved.
 * Returns 24..252; 215 is the steady level. */
#define STEADY 215

static uint16_t rnd = 0xACE1;
static int16_t slow, mid, mid2, pos, vel, gust;
static uint8_t hold, life = 8;

static uint8_t random8(void)
{
	rnd ^= rnd << 7;
	rnd ^= rnd >> 9;
	rnd ^= rnd << 8;
	return (uint8_t)(rnd >> 3);
}

/* moves *v towards goal by 1/2^shift of the distance */
static int16_t follow(int16_t *v, int16_t goal, uint8_t shift)
{
	*v += (goal - *v) >> shift;
	return *v;
}

static uint8_t flicker_next(uint8_t amount)
{
	int16_t sum, noise;
	uint8_t mag;
	bool up = true;

	if (amount == 0) {
		return STEADY;
	}

	/* all states are scaled by 16 */
	sum = follow(&slow, (int8_t)random8() * 48, 6);

	if (random8() < 2) { /* new spell, about every 2 s */
		life = 4 + (random8() & 31);
	}
	noise = (int8_t)random8() * life;
	sum += follow(&mid2, follow(&mid, noise, 2), 2);

	if (hold) { /* draught: flame is pulled down */
		hold--;
		follow(&gust, -2200, 2);
	} else {
		follow(&gust, 0, 4);
		if (random8() == 7 && random8() < 150) {
			hold = 2 + (random8() & 7);
			vel -= 600;
		}
	}
	sum += gust;

	/* damped spring, kicked by noise and draughts */
	vel += ((int8_t)random8() - 3 * pos - (vel >> 1)) >> 2;
	pos += vel;
	sum = (sum + pos) >> 4;

	if (sum < 0) {
		up = false;
		sum = -sum;
	}
	mag = sum > 255 ? 255 : (uint8_t)sum;
	mag = (uint8_t)(((uint16_t)mag * amount) >> 8);
	if (up) {
		mag >>= 1;
		return mag > 252 - STEADY ? 252 : STEADY + mag;
	}
	return mag > STEADY - 24 ? 24 : STEADY - mag;
}

/* ---- Brightness and fades ---- */
static uint16_t level, target; /* 0..65280 */
static uint8_t flick;
static uint16_t flash_left;  /* steps */
static uint16_t flash_first; /* flash_left at the first flash */

/* Even steps for the eye: mostly square law, a little linear so that the low
 * end of the slider still does something. */
static uint8_t eye(uint8_t b)
{
	uint8_t v = (uint8_t)(((uint16_t)b * b) >> 8);

	v += (b >> 3) - (v >> 3);
	return v < 2 ? 2 : v;
}

void flame_seed(uint32_t seed)
{
	rnd = (uint16_t)(seed ^ (seed >> 16));
	if (rnd == 0) {
		rnd = 0xACE1;
	}
}

void flame_set(uint8_t brightness, uint8_t flicker)
{
	target = brightness ? eye(brightness) << 8 : 0;
	flick = flicker;
}

#define FLASH_STEPS (FLAME_HZ / 2) /* 1/4 s on, 1/4 s off */
#define FLASH_PAUSE (FLAME_HZ / 4)

void flame_flash(uint8_t count)
{
	flash_first = FLASH_PAUSE + count * FLASH_STEPS;
	flash_left = flash_first + FLASH_PAUSE;
}

uint16_t flame_step(bool *more, bool *smooth)
{
	*more = true;
	*smooth = false;

	if (flash_left) {
		uint16_t t = --flash_left;

		if (t == 0) {
			level = 0; /* the flame fades in again */
		}
		if (t < FLASH_PAUSE || t >= flash_first) {
			return 0;
		}
		t -= FLASH_PAUSE;
		return (t % FLASH_STEPS) >= FLASH_STEPS / 2 ? 28000 : 0;
	}

	if (level < target) {
		uint16_t step = ((target - level) >> 3) + 64;

		level = target - level > step ? level + step : target;
	} else if (level > target) {
		uint16_t step = ((level - target) >> 3) + 64;

		level = level - target > step ? level - step : target;
	}

	if (level == target && (flick == 0 || target == 0)) {
		*more = false;
	} else {
		*smooth = true;
	}
	return (uint16_t)(((uint32_t)level * flicker_next(flick)) >> 8);
}
