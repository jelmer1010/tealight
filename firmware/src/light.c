#include "light.h"

#include "board.h"
#include "flame.h"
#include "pwm.h"

#include <zephyr/kernel.h>
#include <zephyr/random/random.h>

#define PERIODS_PER_STEP (256 / FLAME_HZ)
#define AFTER_RESTART 3 /* aim this many counts after the timer starts again */
#define FAULT_UA 1000

static struct k_timer timer;
static bool running;        /* steps are being made */
static bool waiting;        /* next is calculated but could not be written yet */
static bool more;
static uint8_t now, next;   /* on-time, counts */
static uint16_t carry;
static uint8_t supply = 1;
static uint16_t peak_ua;                  /* measured */
static uint16_t gain_ua = LED_NEED_UA;    /* used in the sums */
static bool lit;            /* asked to burn or flash */

/* The timer that calls this and the PWM timer run on the same 32 kHz clock, so
 * each step can be placed just after the PWM timer has started again. */
static void step(struct k_timer *t)
{
	uint8_t counter;

	if (!waiting) {
		bool smooth;
		uint16_t level = flame_step(&more, &smooth);

		next = pwm_value(level, gain_ua, smooth, &carry);
		waiting = true;
	}
	counter = board_pwm_counter();
	if (!pwm_safe(counter, now, next)) {
		k_timer_start(t, K_TICKS(counter + 1 + AFTER_RESTART), K_NO_WAIT);
		return;
	}
	board_pwm_set(next);
	now = next;
	waiting = false;

	if (more) {
		k_timer_start(t, K_TICKS((PERIODS_PER_STEP - 1) * PWM_PERIOD + counter + 1 +
					 AFTER_RESTART), K_NO_WAIT);
	} else {
		running = false;
	}
}

static void wake(void)
{
	if (!running) {
		running = true;
		k_timer_start(&timer, K_NO_WAIT, K_NO_WAIT);
	}
}

void light_init(void)
{
	flame_seed(sys_rand32_get());
	k_timer_init(&timer, step, NULL);
	board_supply(0);
}

/* Measures, and moves the supply at most one step. */
static void adjust(void)
{
	int ua = board_led_peak_ua();
	uint8_t wanted;

	if (ua < 0) {
		return; /* keep the last known current */
	}
	peak_ua = (uint16_t)ua;
	wanted = pwm_supply(supply, peak_ua);
	if (wanted != supply) {
		supply = wanted;
		board_supply(supply);
		k_sleep(K_MSEC(3));
		ua = board_led_peak_ua();
		if (ua >= 0) {
			peak_ua = (uint16_t)ua;
		}
	}
	gain_ua = MAX(peak_ua, FAULT_UA); /* written in one go: the interrupt reads it */
}

/* Lighting up: raise the supply from its low resting voltage first, and look what
 * current it gives, so the flame starts at the right brightness. */
static void light_up(void)
{
	if (!lit) {
		lit = true;
		board_supply(supply);
		k_sleep(K_MSEC(3));
		for (int i = 0; i < 4; i++) {
			uint8_t old = supply;

			adjust();
			if (supply == old) {
				break;
			}
		}
	}
}

void light_set(uint8_t brightness, uint8_t flicker)
{
	unsigned int key;

	if (brightness) {
		light_up();
	}
	key = irq_lock();
	flame_set(brightness, flicker);
	wake();
	irq_unlock(key);
}

void light_flash(uint8_t count)
{
	unsigned int key;

	light_up();
	key = irq_lock();
	flame_flash(count);
	wake();
	irq_unlock(key);
}

void light_adjust(void)
{
	unsigned int key;
	bool out;

	if (!lit) {
		return;
	}
	key = irq_lock();
	out = !running && now == 0;
	irq_unlock(key);
	if (out) {
		lit = false;
		board_supply(0); /* the chip alone needs less */
		return;
	}
	adjust();
	key = irq_lock();
	wake(); /* a steady flame needs one step to follow */
	irq_unlock(key);
}

uint16_t light_peak_ua(void)
{
	return peak_ua;
}

uint8_t light_supply_step(void)
{
	return lit ? supply : 0;
}

bool light_fault(void)
{
	return peak_ua && peak_ua < FAULT_UA && supply == 3;
}
