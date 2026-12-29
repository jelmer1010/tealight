/* Board v3.0: EFR32BG22C112 with the pins of hardware/kicad/tealight.kicad_sch.
 *
 *   PC00, PC01  VSEL1, VSEL2   supply voltage, 1 Mohm to ground = 2.6 V at start
 *   PC03        VBAT_S         half the battery voltage
 *   PD00        ISENSE         LED current through R9
 *   PA04        DOCK           2.5 V on the dock
 *   PA05        PWM            LED transistor
 */
#include "board.h"
#include "pwm.h"

#include <em_device.h>
#include <sl_hal_letimer.h>
#include <zephyr/drivers/adc.h>
#include <zephyr/drivers/gpio.h>
#include <zephyr/drivers/hwinfo.h>
#include <zephyr/drivers/pwm.h>
#include <zephyr/drivers/watchdog.h>
#include <zephyr/kernel.h>
#include <zephyr/pm/policy.h>

#define USER DT_PATH(zephyr_user)
#define R9_OHM 22
#define LED_PORT DEVICE_DT_GET(DT_NODELABEL(gpioa))
#define LED_PIN 5

static const struct gpio_dt_spec dock = GPIO_DT_SPEC_GET(USER, dock_gpios);
static const struct gpio_dt_spec vsel1 = GPIO_DT_SPEC_GET_BY_IDX(USER, vsel_gpios, 0);
static const struct gpio_dt_spec vsel2 = GPIO_DT_SPEC_GET_BY_IDX(USER, vsel_gpios, 1);
static const struct pwm_dt_spec led = PWM_DT_SPEC_GET(USER);
static const struct adc_dt_spec isense = ADC_DT_SPEC_GET_BY_NAME(USER, led);
static const struct adc_dt_spec vbat = ADC_DT_SPEC_GET_BY_NAME(USER, battery);
static const struct device *const wdt = DEVICE_DT_GET(DT_ALIAS(watchdog0));

static struct gpio_callback dock_cb;
static bool led_on; /* the timer drives the LED pin */
static void (*dock_fn)(void);

static void dock_isr(const struct device *port, struct gpio_callback *cb, uint32_t pins)
{
	dock_fn();
}

int board_init(void (*dock_changed)(void))
{
	int err;

	dock_fn = dock_changed;
	if (!gpio_is_ready_dt(&dock) || !gpio_is_ready_dt(&vsel1) || !pwm_is_ready_dt(&led) ||
	    !adc_is_ready_dt(&isense) || !adc_is_ready_dt(&vbat)) {
		return -ENODEV;
	}
	err = gpio_pin_configure_dt(&vsel1, GPIO_OUTPUT_INACTIVE);
	err = err ? err : gpio_pin_configure_dt(&vsel2, GPIO_OUTPUT_INACTIVE);
	err = err ? err : adc_channel_setup_dt(&isense);
	err = err ? err : adc_channel_setup_dt(&vbat);
	/* Starts the timer with the LED off. The driver writes the period straight into
	 * the top register, so 127 gives the 128 counts that pwm.h uses. */
	err = err ? err : pwm_set_cycles(led.dev, led.channel, PWM_TOP, 0, 0);
	led_on = true;
	board_pwm_set(0);
	err = err ? err : gpio_pin_configure_dt(&dock, GPIO_INPUT);
	if (err) {
		return err;
	}
	gpio_init_callback(&dock_cb, dock_isr, BIT(dock.pin));
	err = gpio_add_callback(dock.port, &dock_cb);
	return err ? err : gpio_pin_interrupt_configure_dt(&dock, GPIO_INT_EDGE_BOTH);
}

bool board_docked(void)
{
	return gpio_pin_get_dt(&dock) > 0;
}

static int measure_mv(const struct adc_dt_spec *spec)
{
	uint16_t raw = 0;
	int32_t mv;
	struct adc_sequence seq = {.buffer = &raw, .buffer_size = sizeof(raw)};
	int err = adc_sequence_init_dt(spec, &seq);

	if (err) {
		return err;
	}
	seq.oversampling = 4; /* 16 samples */
	/* The converter stops in deep sleep and the driver doesn't prevent that. */
	pm_policy_state_lock_get(PM_STATE_SUSPEND_TO_IDLE, PM_ALL_SUBSTATES);
	err = adc_read_dt(spec, &seq);
	pm_policy_state_lock_put(PM_STATE_SUSPEND_TO_IDLE, PM_ALL_SUBSTATES);
	if (err) {
		return err;
	}
	mv = raw * 100; /* hundredths keep the small LED signal accurate */
	err = adc_raw_to_millivolts_dt(spec, &mv);
	return err ? err : (int)mv;
}

int board_battery_mv(void)
{
	int v = measure_mv(&vbat);

	return v < 0 ? v : v / 50; /* halved on the board */
}

int board_led_peak_ua(void)
{
	int v;

	/* Take the pin from the timer and switch the LED fully on for a moment. */
	gpio_pin_set_raw(LED_PORT, LED_PIN, 1);
	GPIO->LETIMERROUTE_CLR[0].ROUTEEN = GPIO_LETIMER_ROUTEEN_OUT0PEN;
	k_busy_wait(20);
	v = measure_mv(&isense);
	if (led_on) {
		GPIO->LETIMERROUTE_SET[0].ROUTEEN = GPIO_LETIMER_ROUTEEN_OUT0PEN;
	}
	gpio_pin_set_raw(LED_PORT, LED_PIN, 0);

	return v < 0 ? v : v * 10 / R9_OHM;
}

void board_supply(uint8_t step)
{
	/* both pins at once, so the voltage never makes a detour */
	gpio_port_set_masked(vsel1.port, BIT(vsel1.pin) | BIT(vsel2.pin),
			     ((step & 1) ? BIT(vsel1.pin) : 0) | ((step & 2) ? BIT(vsel2.pin) : 0));
}

uint8_t board_pwm_counter(void)
{
	return (uint8_t)sl_hal_letimer_get_counter(LETIMER0);
}

void board_pwm_set(uint8_t value)
{
	sl_hal_letimer_set_compare(LETIMER0, 0, value);
	if (led_on == (value != 0)) {
		return;
	}
	/* The manual doesn't promise that the timer gives no pulse at all at 0. So when
	 * the flame is out, the pin is an ordinary output, and that is low. */
	led_on = value != 0;
	if (led_on) {
		GPIO->LETIMERROUTE_SET[0].ROUTEEN = GPIO_LETIMER_ROUTEEN_OUT0PEN;
	} else {
		GPIO->LETIMERROUTE_CLR[0].ROUTEEN = GPIO_LETIMER_ROUTEEN_OUT0PEN;
	}
}

void board_watchdog_start(void)
{
	const struct wdt_timeout_cfg cfg = {.window.max = 60000, .flags = WDT_FLAG_RESET_SOC};

	if (device_is_ready(wdt) && wdt_install_timeout(wdt, &cfg) >= 0) {
		wdt_setup(wdt, WDT_OPT_PAUSE_HALTED_BY_DBG);
	}
}

void board_watchdog_feed(void)
{
	wdt_feed(wdt, 0);
}

uint8_t board_reset_reason(void)
{
	uint32_t why = 0;

	if (hwinfo_get_reset_cause(&why)) {
		return 0;
	}
	hwinfo_clear_reset_cause();
	return why & RESET_POR             ? 1
	       : why & RESET_BROWNOUT      ? 3
	       : why & RESET_WATCHDOG      ? 4
	       : why & RESET_CPU_LOCKUP    ? 6
	       : why & RESET_SOFTWARE      ? 5
	       : why & RESET_PIN           ? 2
					   : 0;
}
