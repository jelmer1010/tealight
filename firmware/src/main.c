/* LED tealight candle, board v3.0.
 *
 * On the dock the flame is out and the battery charges. Taken off the dock it
 * burns. Home Assistant sets on/off, brightness and flicker over Bluetooth; without
 * a connection the candle keeps its last setting. With an empty battery, or after
 * the store command, it sleeps until it is put on the dock.
 *
 * All decisions are made in one thread, the system work queue. */
#include "battery.h"
#include "ble.h"
#include "board.h"
#include "light.h"

#include <string.h>
#include <zephyr/kernel.h>
#include <zephyr/settings/settings.h>

#define VERSION 1
#define DEFAULT_BRIGHTNESS 230
#define DEFAULT_FLICKER 128
#define DOCK_SETTLE_MS 100
#define BATTERY_SETTLE_MS 400

static struct {
	struct ble_flame flame;
	uint8_t stored; /* asleep until docked */
} __packed state = {{1, DEFAULT_BRIGHTNESS, DEFAULT_FLICKER}, 0}, saved;

static bool docked;
static bool started; /* the dock has been looked at once */
static uint8_t empty_count;
static struct ble_status status = {.version = VERSION};

/* ---- Saved settings ---- */
static int load(const char *key, size_t len, settings_read_cb read, void *arg)
{
	if (len == sizeof(saved) && read(arg, &saved, sizeof(saved)) == sizeof(saved) &&
	    saved.flame.brightness) {
		state = saved;
	}
	return 0;
}
SETTINGS_STATIC_HANDLER_DEFINE(candle, "candle", NULL, load, NULL, NULL);

static void save(struct k_work *work)
{
	if (memcmp(&saved, &state, sizeof(state)) &&
	    !settings_save_one("candle/state", &state, sizeof(state))) {
		saved = state;
	}
}
static K_WORK_DELAYABLE_DEFINE(save_work, save);

/* ---- Decisions ---- */
static void show_flame(void)
{
	bool burns = state.flame.on && !docked && !state.stored;

	light_set(burns ? state.flame.brightness : 0, state.flame.flicker);
}

static void report(void)
{
	status.flags = (docked ? STATUS_DOCKED : 0) |
		       (status.battery_mv < BATTERY_LOW_MV ? STATUS_LOW : 0) |
		       (light_fault() ? STATUS_LED_FAULT : 0) | (state.stored ? STATUS_STORED : 0);
	status.led_ua = light_peak_ua();
	status.supply_mv = 2600 + 100 * light_supply_step();
	ble_update_status(&status, battery_percent(status.battery_mv));
}

/* Broadcasts "stored" twice before it goes silent, so that Home Assistant knows. */
#define GOODBYE_SECONDS 2

static void go_silent(struct k_work *work)
{
	if (state.stored) { /* not put on the dock in the meantime */
		ble_stop();
	}
}
static K_WORK_DELAYABLE_DEFINE(silent_work, go_silent);

static void store(void)
{
	state.stored = 1;
	state.flame.on = 1; /* burns again after the next charge */
	show_flame();
	report();
	k_work_reschedule(&silent_work, K_SECONDS(GOODBYE_SECONDS));
	k_work_reschedule(&save_work, K_NO_WAIT);
}

static void dock_check(struct k_work *work)
{
	bool now = board_docked();

	if (now == docked && started) {
		return;
	}
	docked = now;
	if (docked && state.stored) {
		state.stored = 0;
		ble_advertise();
	}
	if (!state.stored) {
		if (!docked && started) { /* lifting it off is the only switch it has */
			state.flame.on = 1;
			empty_count = 0;
			ble_advertise();
		}
		ble_update_flame(&state.flame);
	}
	started = true;
	show_flame();
	report();
	k_work_reschedule(&save_work, K_SECONDS(CONFIG_CANDLE_SAVE_SECONDS));
}
static K_WORK_DELAYABLE_DEFINE(dock_work, dock_check);

static void dock_changed(void) /* interrupt */
{
	k_work_reschedule(&dock_work, K_MSEC(DOCK_SETTLE_MS));
}

static bool battery_check(void)
{
	int mv = board_battery_mv();

	if (mv < 0) { /* a broken measurement must not put the light out */
		status.adc_errors += status.adc_errors < 255;
		return false;
	}
	status.battery_mv = (uint16_t)mv;
	return battery_empty(status.battery_mv, &empty_count) && !docked;
}

/* Every 15 s (Kconfig), also in storage: feeds the watchdog and repairs a missed dock edge. */
static void check(struct k_work *work)
{
	k_work_schedule(k_work_delayable_from_work(work), K_SECONDS(CONFIG_CANDLE_CHECK_SECONDS));
	board_watchdog_feed();
	dock_check(NULL);
	if (battery_check() && !state.stored) {
		store();
	}
	light_adjust();
	if (!state.stored) {
		report();
	}
}
static K_WORK_DELAYABLE_DEFINE(check_work, check);

/* ---- Bluetooth asks ---- */
static struct ble_flame asked;
static struct k_spinlock asked_lock;
static atomic_t command;

static void do_flame(struct k_work *work)
{
	k_spinlock_key_t key = k_spin_lock(&asked_lock);

	state.flame = asked;
	k_spin_unlock(&asked_lock, key);
	show_flame();
	ble_update_flame(&state.flame);
	report(); /* lighting up measured the LED */
	k_work_reschedule(&save_work, K_SECONDS(CONFIG_CANDLE_SAVE_SECONDS));
}
static K_WORK_DEFINE(flame_work, do_flame);

static void on_flame(const struct ble_flame *f)
{
	k_spinlock_key_t key = k_spin_lock(&asked_lock);

	asked = *f;
	k_spin_unlock(&asked_lock, key);
	k_work_submit(&flame_work);
}

static void do_command(struct k_work *work)
{
	switch (atomic_clear(&command)) {
	case COMMAND_FLASH:
		light_flash(3);
		break;
	case COMMAND_STORE:
		if (!docked) {
			store();
		}
		break;
	}
}
static K_WORK_DEFINE(command_work, do_command);

static void on_command(uint8_t c)
{
	atomic_set(&command, c);
	k_work_submit(&command_work);
}

static const struct ble_events events = {.flame = on_flame, .command = on_command};

/* ---- Start ---- */
static void begin(struct k_work *work)
{
	int board_err, ble_err;

	board_err = board_init(dock_changed);
	board_watchdog_start();
	light_init();
	status.reset_reason = board_reset_reason();
	settings_subsys_init();
	settings_load_subtree("candle");

	/* The battery is measured through 2 x 1 Mohm and 100 nF. After power-up that
	 * needs 0.4 s, before that a good battery looks empty. */
	k_sleep(K_MSEC(BATTERY_SETTLE_MS));
	docked = board_docked();
	for (int i = 0; i < BATTERY_BAD_READINGS; i++) {
		if (battery_check()) { /* don't start the radio on an empty battery */
			state.stored = 1;
		}
	}
	ble_err = ble_start(&events);
	dock_check(NULL);
	if (!state.stored) {
		ble_advertise();
	}
	if (board_err || ble_err) { /* 5 flashes: board, 7: radio. Then it burns anyway. */
		light_flash(board_err ? 5 : 7);
	}
	k_work_schedule(&check_work, K_SECONDS(CONFIG_CANDLE_CHECK_SECONDS));
}
static K_WORK_DEFINE(begin_work, begin);

int main(void)
{
	k_work_submit(&begin_work); /* there is only memory for one large stack */
	return 0;
}
