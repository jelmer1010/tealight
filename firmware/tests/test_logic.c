/* Tests of the parts without hardware. Run with tests/run.sh */
#include "../src/battery.h"
#include "../src/flame.h"
#include "../src/pwm.h"
#include <math.h>
#include <stdio.h>
#include <stdlib.h>

static int failed;
#define CHECK(ok, ...) do { if (!(ok)) { failed++; printf("FAIL line %d: ", __LINE__); \
	printf(__VA_ARGS__); printf("\n"); } } while (0)

static uint16_t run(int steps, bool *more)
{
	uint16_t v = 0;
	bool smooth;

	*more = true;
	while (steps-- && *more) {
		v = flame_step(more, &smooth);
	}
	return v;
}

static void test_fade(void)
{
	bool more;
	uint16_t v, last = 0;
	bool smooth;

	flame_set(230, 0);
	for (int i = 0; i < 3 * FLAME_HZ; i++) {
		v = flame_step(&more, &smooth);
		CHECK(v >= last, "fade in goes down at step %d", i);
		CHECK(v - last < 8000, "fade in jumps by %d", v - last);
		last = v;
		if (!more) {
			break;
		}
	}
	CHECK(!more, "a steady flame must stop asking for steps");
	/* 209 * 215: the level behind the 3.46 mA of the runtime estimate */
	CHECK(last == 209 * 215, "steady level %u", last);

	flame_set(0, 0);
	v = run(3 * FLAME_HZ, &more);
	CHECK(v == 0 && !more, "goes out: %u", v);
	flame_set(1, 0);
	CHECK(run(200, &more) > 0, "brightness 1 gives light");
	last = 0;
	for (int b = 1; b < 256; b++) {
		flame_set(b, 0);
		v = run(500, &more);
		CHECK(v >= last, "brightness %d is darker than %d", b, b - 1);
		last = v;
	}
}

static void test_flicker(void)
{
	bool more, smooth;
	double sum = 0, sq = 0;
	int n = 600 * FLAME_HZ, low = 65535, high = 0, big = 0, prev = -1;

	flame_seed(12345);
	flame_set(230, 128);
	for (int i = 0; i < 5 * FLAME_HZ; i++) {
		flame_step(&more, &smooth);
	}
	for (int i = 0; i < n; i++) {
		int v = flame_step(&more, &smooth);

		CHECK(more, "flicker stopped");
		sum += v;
		sq += (double)v * v;
		low = v < low ? v : low;
		high = v > high ? v : high;
		big += prev >= 0 && abs(v - prev) > 0.3 * prev;
		prev = v;
	}
	sum /= n;
	printf("  flicker 128: average %.0f%%, spread %.1f%%, lowest %d%%, highest %d%% of steady\n",
	       100 * sum / (209 * 215), 100 * sqrt(sq / n - sum * sum) / sum,
	       100 * low / (209 * 215), 100 * high / (209 * 215));
	CHECK(low > 209 * 24 - 1 && high <= 209 * 252, "range %d..%d", low, high);
	CHECK(sum > 0.8 * 209 * 215 && sum < 1.05 * 209 * 215, "average %f", sum);
	CHECK(big < n / 100, "%d harsh jumps", big);
}

static void test_flash(void)
{
	bool more = true, smooth;
	int flashes = 0, first = -1, steps = 0;
	uint16_t v, last = 0;

	flame_set(0, 0);
	run(500, &more);
	flame_flash(3);
	do {
		v = flame_step(&more, &smooth);
		if (v && !last) {
			flashes++;
			first = first < 0 ? steps : first;
		}
		last = v;
		steps++;
	} while (more && steps < 1000);
	CHECK(flashes == 3, "%d flashes", flashes);
	CHECK(first >= FLAME_HZ / 4, "first flash after %d steps", first);
	CHECK(v == 0 && !more, "dark after the flashes");
}

/* A model of the timer: counts 127..0, on when it equals the value, off at a restart.
 * Writes at any moment, first with the check in pwm_safe(), then without. */
static int lost_flashes(bool careful)
{
	int counter = 127, on = 0, width = 0, lost = 0;
	uint8_t least = 0, value = 0, want = 0; /* least: lowest value in this round */

	srand(1);
	for (long t = 0; t < 4000000; t++) {
		if (rand() % 97 == 0 && want == value) {
			want = rand() % (PWM_MAX + 1);
		}
		if (want != value && (!careful || pwm_safe(counter, value, want))) {
			value = want;
			least = value < least ? value : least;
		}
		/* the counter moves on, possibly just after the write */
		if (counter == value && value) {
			on = 1;
		}
		width += on;
		if (counter-- == 0) {
			lost += width < least - 1;
			counter = 127;
			on = width = 0;
			least = value;
		}
	}
	return lost;
}

static void test_pwm(void)
{
	uint16_t carry = 0;
	uint32_t sum = 0;
	int with = lost_flashes(true), without = lost_flashes(false);

	printf("  lost LED flashes: %d with the check, %d without\n", with, without);
	CHECK(with == 0, "%d lost flashes", with);
	CHECK(without > 0, "the model doesn't show the problem");

	CHECK(pwm_value(0, 5600, true, &carry) == 0, "off is off");
	CHECK(pwm_value(1, 5600, false, &carry) == 1, "never fully dark");
	for (uint32_t ua = 1000; ua < 60000; ua += 500) {
		CHECK(pwm_value(65535, ua, false, &carry) <= PWM_MAX, "too long at %u", ua);
	}
	/* average current at the default brightness, for several LEDs */
	for (uint32_t ua = LED_NEED_UA; ua < 25000; ua += 1000) {
		carry = 0;
		sum = 0;
		for (int i = 0; i < 1000; i++) {
			sum += pwm_value(209 * 215, ua, true, &carry);
		}
		double ma = sum / 1000.0 / PWM_PERIOD * ua / 1000;

		CHECK(fabs(ma - 3.46) < 0.05, "%.2f mA at %u uA peak", ma, ua);
	}
}

static void test_supply(void)
{
	/* LEDs from 2.35 to 2.95 V, 22 ohm plus 0..15 ohm inside the LED */
	for (int vf = 2350; vf <= 2950; vf += 10) {
		for (int r = 22; r <= 37; r += 5) {
			for (int start = 0; start < 4; start++) {
				uint8_t s = start, before;
				int ua = 0, moves = 0;

				for (int i = 0; i < 10; i++) {
					ua = (2600 + 100 * s - vf) * 1000 / r;
					ua = ua < 0 ? 0 : ua;
					before = s;
					s = pwm_supply(s, ua);
					moves += i > 4 && s != before;
				}
				CHECK(!moves, "supply swings at %d mV, %d ohm", vf, r);
				CHECK(ua >= LED_NEED_UA || s == 3, "%d uA at step %d", ua, s);
			}
		}
	}
}

static void test_battery(void)
{
	uint8_t count = 0, last = 0;

	for (int mv = 2500; mv < 4400; mv++) {
		uint8_t p = battery_percent(mv);

		CHECK(p >= last && p <= 100, "%d%% at %d mV", p, mv);
		last = p;
	}
	CHECK(battery_percent(2900) == 0 && battery_percent(4200) == 100, "ends of the curve");
	CHECK(!battery_empty(2900, &count) && !battery_empty(2900, &count), "too early");
	CHECK(!battery_empty(3300, &count) && count == 0, "a good reading must reset");
	battery_empty(2900, &count);
	battery_empty(2900, &count);
	CHECK(battery_empty(2900, &count), "three bad readings");
}

int main(void)
{
	test_fade();
	test_flicker();
	test_flash();
	test_pwm();
	test_supply();
	test_battery();
	printf(failed ? "%d checks FAILED\n" : "logic: all checks passed\n", failed);
	return failed != 0;
}
