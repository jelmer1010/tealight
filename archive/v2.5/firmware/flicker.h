/* Flame model: one new light level every 1/64 s, integer maths only.
 * Parts that are added together:
 *   slow  - the flame slowly growing and shrinking (about 0.3 Hz)
 *   mid   - restless movement (about 1-2 Hz), in calm and lively spells
 *   puff  - a damped 9 Hz swing, the "puffing" of a small flame
 *   gust  - now and then a draught pulls the flame down and starts a puff
 * A flame drops deeper than it flares, so upward movement is halved.
 * Returns 24..252; 215 is the steady level. amount: 0 = steady, 255 = strong.
 */
#ifndef FLICKER_H
#define FLICKER_H
#include <stdint.h>

#define FLICK_STEADY 215

static uint16_t fl_rnd = 0xACE1;
static int16_t fl_slow, fl_mid, fl_mid2, fl_pos, fl_vel, fl_gust;
static uint8_t fl_hold, fl_life = 8;

static __attribute__((noinline)) uint8_t fl_random(void)
{
    fl_rnd ^= fl_rnd << 7;
    fl_rnd ^= fl_rnd >> 9;
    fl_rnd ^= fl_rnd << 8;
    return (uint8_t)(fl_rnd >> 3);
}

/* moves *v towards goal by 1/2^shift of the distance */
static __attribute__((noinline)) int16_t fl_follow(int16_t *v, int16_t goal, uint8_t shift)
{
    int16_t d = goal - *v;
    while (shift--)
        d >>= 1;
    return *v += d;
}

static uint8_t flicker_next(uint8_t amount)
{
    int16_t sum;
    uint8_t mag, up;

    if (!amount)
        return FLICK_STEADY;

    /* all states are scaled by 16 */
    sum = fl_follow(&fl_slow, (int8_t)fl_random() * 48, 6);

    if (fl_random() < 2)                            /* new spell, about every 2 s */
        fl_life = 4 + (fl_random() & 31);
    sum += fl_follow(&fl_mid2, fl_follow(&fl_mid, (int8_t)fl_random() * fl_life, 2), 2);

    if (fl_hold) {                                  /* draught: flame is pulled down */
        fl_hold--;
        fl_follow(&fl_gust, -2200, 2);
    } else {
        fl_follow(&fl_gust, 0, 4);
        if (fl_random() == 7 && fl_random() < 150) {
            fl_hold = 2 + (fl_random() & 7);
            fl_vel -= 600;
        }
    }
    sum += fl_gust;

    /* damped spring, kicked by noise and draughts */
    fl_vel += ((int8_t)fl_random() - fl_pos - fl_pos - fl_pos - (fl_vel >> 1)) >> 2;
    fl_pos += fl_vel;
    sum = (sum + fl_pos) >> 4;

    up = 1;
    if (sum < 0) {
        up = 0;
        sum = -sum;
    }
    mag = sum > 255 ? 255 : (uint8_t)sum;
    mag = (uint8_t)(((uint16_t)mag * amount) >> 8);
    if (up) {
        mag >>= 1;
        return mag > 252 - FLICK_STEADY ? 252 : (uint8_t)(FLICK_STEADY + mag);
    }
    return mag > FLICK_STEADY - 24 ? 24 : (uint8_t)(FLICK_STEADY - mag);
}
#endif
