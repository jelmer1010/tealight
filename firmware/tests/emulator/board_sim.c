/* Stand-in for the board in the emulator. The test changes the values through
 * lines on the serial port, see line(). */
#include "board.h"
#include "pwm.h"

#include <stdio.h>
#include <stdlib.h>
#include <zephyr/drivers/uart.h>
#include <zephyr/kernel.h>
#include <zephyr/sys/reboot.h>
#include <zephyr/sys/printk.h>

static const struct device *const uart = DEVICE_DT_GET(DT_CHOSEN(zephyr_console));
static void (*dock_fn)(void);
static int dock_level = IS_ENABLED(CONFIG_SIM_START_DOCKED);
static int battery = CONFIG_SIM_BATTERY_MV;
static int led_mv = 2550; /* forward voltage */
static uint8_t supply, value;
static uint32_t writes, unsafe, sum, fed;
static uint8_t earliest, latest = 255; /* counter at the writes */

/* d0/d1 dock, b3700 battery in mV, v2550 LED voltage, r restart, ? report */
static void line(char *s)
{
	int n = atoi(s + 1);

	switch (s[0]) {
	case 'd':
		dock_level = n;
		dock_fn();
		break;
	case 'b':
		battery = n;
		break;
	case 'v':
		led_mv = n;
		break;
	case 'r':
		sys_reboot(SYS_REBOOT_COLD);
		break;
	case '?':
		printk("REPORT pwm=%u mean=%u writes=%u unsafe=%u supply=%u fed=%u from=%u to=%u ms=%u\n", value,
		       writes ? sum / writes : value, writes, unsafe, supply, fed,
		       earliest, latest, k_uptime_get_32());
		writes = sum = earliest = 0;
		latest = 255;
		break;
	}
}

static void rx(const struct device *dev, void *arg)
{
	static char buf[16];
	static uint8_t n;
	uint8_t c;

	uart_irq_update(dev);
	while (uart_irq_rx_ready(dev) && uart_fifo_read(dev, &c, 1) == 1) {
		if (c == '\n') {
			buf[n] = 0;
			n = 0;
			line(buf);
		} else if (n < sizeof(buf) - 1) {
			buf[n++] = c;
		}
	}
}

extern struct k_thread z_main_thread;

int board_init(void (*dock_changed)(void))
{
	size_t left = 0;

	/* the start-up thread is gone before the regular stack report */
	k_thread_stack_space_get(&z_main_thread, &left);
	printk(" main : STACK: unused %u usage %u / %u\n", (unsigned int)left,
	       (unsigned int)(CONFIG_MAIN_STACK_SIZE - left), CONFIG_MAIN_STACK_SIZE);

	dock_fn = dock_changed;
	uart_irq_callback_user_data_set(uart, rx, NULL);
	uart_irq_rx_enable(uart);
	return 0;
}

bool board_docked(void)
{
	return dock_level;
}

int board_battery_mv(void)
{
	return battery;
}

int board_led_peak_ua(void)
{
	int ua = (2600 + 100 * supply - led_mv) * 1000 / 27;

	return ua < 0 ? 0 : ua;
}

void board_supply(uint8_t step)
{
	supply = step;
}

uint8_t board_pwm_counter(void)
{
	return PWM_TOP - k_uptime_ticks() % PWM_PERIOD;
}

void board_pwm_set(uint8_t v)
{
	uint8_t counter = board_pwm_counter();

	unsafe += !pwm_safe(counter, value, v);
	earliest = MAX(earliest, counter);
	latest = MIN(latest, counter);
	value = v;
	writes++;
	sum += v;
}

void board_watchdog_start(void)
{
}

void board_watchdog_feed(void)
{
	fed++;
}

uint8_t board_reset_reason(void)
{
	return 1;
}
