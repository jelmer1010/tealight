/* Bluetooth: advertising, and the service that firmware/README.md describes. */
#ifndef BLE_H
#define BLE_H
#include <stdbool.h>
#include <stdint.h>

struct ble_flame {
	uint8_t on;
	uint8_t brightness; /* 1..255 */
	uint8_t flicker;    /* 0..255 */
} __packed;

struct ble_status {
	uint8_t version;
	uint8_t flags; /* STATUS_... */
	uint16_t battery_mv;
	uint16_t led_ua;
	uint16_t supply_mv;
	uint8_t reset_reason;
	uint8_t adc_errors;
	uint32_t uptime_s;
} __packed;

#define STATUS_DOCKED 0x01
#define STATUS_LOW 0x02
#define STATUS_LED_FAULT 0x04
#define STATUS_STORED 0x08
#define BROADCAST_ON 0x10 /* only in the broadcast: the flame is set to on */

#define COMMAND_FLASH 1   /* show which candle this is */
#define COMMAND_STORE 2   /* sleep until it is put on the dock */

/* Called from the Bluetooth thread. */
struct ble_events {
	void (*flame)(const struct ble_flame *flame);
	void (*command)(uint8_t command);
};

int ble_start(const struct ble_events *events);
/* Easy to find for 30 s, after that twice per second. */
void ble_advertise(void);
/* Radio silent, also breaks the connection. */
void ble_stop(void);
void ble_update_flame(const struct ble_flame *flame);
void ble_update_status(const struct ble_status *status, uint8_t battery_percent);

#endif
