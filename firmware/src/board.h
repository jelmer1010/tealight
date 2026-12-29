/* Everything that touches the pins of the board. board_v3.c is the real one,
 * tests/emulator/board_sim.c the stand-in for the emulator. */
#ifndef BOARD_H
#define BOARD_H
#include <stdbool.h>
#include <stdint.h>

int board_init(void (*dock_changed)(void));
bool board_docked(void);
/* Battery voltage, or a negative error. */
int board_battery_mv(void);
/* LED current while it is on, in uA, or a negative error. Lights the LED for
 * about 0.1 ms. */
int board_led_peak_ua(void);
/* 0..3 = 2.6, 2.7, 2.8, 2.9 V */
void board_supply(uint8_t step);
uint8_t board_pwm_counter(void);
void board_pwm_set(uint8_t value);
void board_watchdog_start(void);
void board_watchdog_feed(void);
/* 0 unknown, 1 power, 2 reset pin, 3 brown-out, 4 watchdog, 5 software, 6 crash */
uint8_t board_reset_reason(void);

#endif
