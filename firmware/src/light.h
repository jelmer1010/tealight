/* Runs the flame on the LED. */
#ifndef LIGHT_H
#define LIGHT_H
#include <stdbool.h>
#include <stdint.h>

void light_init(void);
/* brightness 0 = out */
void light_set(uint8_t brightness, uint8_t flicker);
void light_flash(uint8_t count);
/* Measures the LED current and adjusts supply voltage and on-time to it. Call it
 * now and then; does nothing while the LED is off. Not from interrupts. */
void light_adjust(void);
/* Last measured LED current while on, in uA. 0 = not measured yet. */
uint16_t light_peak_ua(void);
uint8_t light_supply_step(void);
/* The LED takes far too little current even at 2.9 V. */
bool light_fault(void);

#endif
