/* LED tealight candle, firmware 1.0
 * ATtiny412 on board v2.5 (CMT2210LB receiver, XC6206 3.3 V regulator)
 *
 * How it saves power
 *   The CPU normally runs from the 32.768 kHz oscillator (a few uA) and sleeps
 *   between timer ticks. Once per second it switches to 10 MHz for 11 ms: the
 *   receiver starts up and listens while the CPU calculates the next second of
 *   flicker.
 *
 * Pins
 *   PA0 UPDI   PA1 receiver data in   PA2 receiver supply   PA3 flame LED (WO0)
 *   PA6 DOCK (high while on the charger)   PA7 not connected
 *
 * Fuses: BODCFG 0x08, OSCCFG 0x02, SYSCFG0 0xC5. See the programming guide.
 */
#include <avr/io.h>
#include <avr/interrupt.h>
#include <stdint.h>
#include "flicker.h"

/* ---- settings you may want to change ---------------------------------- */
#define DEFAULT_BRIGHTNESS  230     /* 1..255, used until the first command   */
#define DEFAULT_FLICKER     128     /* 0..255                                 */
#define PAIR_SECONDS        15      /* pairing window after undocking         */
#define LOW_BATTERY_MV      3000UL  /* sleep until docked below this supply   */

/* ---- radio protocol, must match tealight_protocol.h ------------------- */
#define CMD_SET     1
#define CMD_PAIR    2
#define CMD_STORE   3
#define UNIT        2000            /* 400 us in steps of 0.2 us              */

/* ---- pins ------------------------------------------------------------- */
#define RF_DATA     PIN1_bm
#define RF_POWER    PIN2_bm
#define LED         PIN3_bm
#define DOCK        PIN6_bm

/* ---- events, set by interrupts (GPIOR0 gives one-instruction access) -- */
#define EV          GPIOR0
#define EV_TICK     0x01            /* 128 times per second, = RTC_OVF_bm     */
#define EV_TIMER    0x02            /* short delay finished, = RTC_CMP_bm     */
#define EV_SECOND   0x04
#define EV_DOCK     0x08            /* DOCK pin changed                       */

#define TCA_SLOW    (TCA_SINGLE_CLKSEL_DIV1_gc  | TCA_SINGLE_ENABLE_bm)  /* 256 Hz */
#define TCA_FAST    (TCA_SINGLE_CLKSEL_DIV64_gc | TCA_SINGLE_ENABLE_bm)  /* 1.2 kHz */

#define FX_NONE     0
#define FX_BLINK    1               /* shows the channel number               */
#define FX_BREATHE  2               /* not paired yet                         */

/* Survives a watchdog reset. */
struct state { uint8_t on, bri, flick, stored, check; };
static struct state st __attribute__((section(".noinit")));

static uint8_t house, channel;      /* channel 0 = not paired                 */
static uint8_t docked, pair_left, dock_wait, low_count, seconds;
static uint8_t led_on, duty, level, target, fx;
static uint16_t fx_time, dither;

static uint8_t shape[64], sh_read, sh_count, sh_prev, sh_half;

static volatile uint8_t rx_run, rx_busy, rx_done;
static uint8_t rx_state, rx_bits, rx_half, rx_first;
static uint8_t rx_data[5];
static uint16_t rx_last;

/* ====================================================================== */
/* Interrupts                                                             */

ISR(RTC_CNT_vect)
{
    uint8_t f = RTC.INTFLAGS & RTC.INTCTRL;     /* event bits = flag bits */
    RTC.INTFLAGS = f;
    EV |= f;
}

ISR(RTC_PIT_vect)
{
    RTC.PITINTFLAGS = RTC_PI_bm;
    EV |= EV_SECOND;
}

/* One radio bit is two units: 1 = on,off  0 = off,on. */
static inline uint8_t rx_unit(uint8_t on)
{
    if (!rx_half) {
        rx_first = on;
        rx_half = 1;
        return 1;
    }
    rx_half = 0;
    if (rx_first == on)
        return 0;                               /* not a valid bit */
    if (rx_bits == 0) {                         /* start bit must be 1 */
        rx_bits = 1;
        return rx_first;
    }
    uint8_t i = (uint8_t)(rx_bits - 1) >> 3;
    rx_data[i] = (uint8_t)(rx_data[i] << 1) | rx_first;
    if (++rx_bits == 41) {
        rx_done = 1;
        return 0;
    }
    return 1;
}

ISR(PORTA_PORT_vect)
{
    uint8_t f = PORTA.INTFLAGS;
    uint16_t now, width;
    uint8_t on, units;

    PORTA.INTFLAGS = f;
    if (f & DOCK)
        EV |= EV_DOCK;
    if (!(f & RF_DATA))
        return;

    now = TCB0.CNT;
    width = now - rx_last;
    rx_last = now;
    if (rx_done)
        return;
    on = !(VPORTA.IN & RF_DATA);                /* level of the pulse that just ended */

    if (width < UNIT / 2)               units = 0;
    else if (width < UNIT * 3 / 2)      units = 1;
    else if (width < UNIT * 5 / 2)      units = 2;
    else if (width < UNIT * 7 / 2)      units = 3;
    else                                units = 0;

    if (!units)
        rx_run = 0;
    else if (rx_run < 255 && ++rx_run >= 6)
        rx_busy = 1;                            /* looks like our signal */

    if (units == 3) {                           /* sync: 3 on, 3 off */
        if (on)
            rx_state = 1;
        else if (rx_state == 1) {
            rx_state = 2;
            rx_bits = 0;
            rx_half = 0;
        } else
            rx_state = 0;
    } else if (rx_state == 2 && units) {
        if (!rx_unit(on) || (units == 2 && !rx_unit(on)))
            rx_state = 0;
    } else
        rx_state = 0;
}

/* ====================================================================== */
/* Clock, sleep, watchdog                                                 */

/* Protected registers accept a write only right after a key goes to CCP. */
#define protected_write(key, reg, value)                                    \
    __asm__ __volatile__("out %0, %1" "\n\t" "sts %2, %3" "\n\t"            \
        :: "I" (_SFR_IO_ADDR(CCP)), "d" ((uint8_t)(key)),                   \
           "n" (&(reg)), "r" ((uint8_t)(value)))

/* The LED must not show the clock changes. It is dark for about 0.6 ms during
   each of them, so they are placed where that does no harm: at the point in the
   dark part of a PWM cycle where the light so far equals the average (CUT), and
   back into a new cycle at the matching point (START). Counts of 1/128 cycle.
   CUT stays well below 128, or the polling loops could miss the moment. */
#define PWM_ON      (TCA_SINGLE_WGMODE_SINGLESLOPE_gc | TCA_SINGLE_CMP0EN_bm)
#define CUT(d)      ((d) < 86 ? 43 + ((d) >> 1) : (d) < 112 ? (d) : 112)
#define START(d)    ((d) < 72 ? (d) >> 3 : 0)

static void clock_fast(void)
{
    cli();                                      /* a tick may wait up to 5 ms */
    if (led_on) {
        uint8_t cut = CUT(duty);
        while (TCA0.SINGLE.CNTL >= cut)
            ;
        while (TCA0.SINGLE.CNTL < cut)
            ;
    }
    TCA0.SINGLE.CTRLB = 0;                      /* pin follows PORTA: low */
    /* Both writes back to back: between them the CPU runs at 16 kHz. */
    __asm__ __volatile__(
        "out %0, %1"    "\n\t"
        "sts %2, %3"    "\n\t"
        "out %0, %1"    "\n\t"
        "sts %4, %5"    "\n\t"
        :: "I" (_SFR_IO_ADDR(CCP)), "d" ((uint8_t)CCP_IOREG_gc),
           "n" (&CLKCTRL.MCLKCTRLB), "r" ((uint8_t)(CLKCTRL_PDIV_2X_gc | CLKCTRL_PEN_bm)),
           "n" (&CLKCTRL.MCLKCTRLA), "r" ((uint8_t)CLKCTRL_CLKSEL_OSC20M_gc));
    while (CLKCTRL.MCLKSTATUS & CLKCTRL_SOSC_bm)
        ;
    if (led_on) {
        TCA0.SINGLE.CTRLA = TCA_FAST;
        TCA0.SINGLE.CTRLB = PWM_ON;
    }
    sei();
}

static void clock_slow(void)
{
    uint8_t pwm = led_on ? PWM_ON : 0;
    uint8_t start = START(duty);

    cli();
    TCA0.SINGLE.CTRLB = 0;
    protected_write(CCP_IOREG_gc, CLKCTRL.MCLKCTRLA, CLKCTRL_CLKSEL_OSCULP32K_gc);
    if (pwm)
        TCA0.SINGLE.CTRLA = TCA_SLOW;
    /* The divider may only go after the switch, or the CPU would see 20 MHz.
       From there on every instruction counts, so it is written in assembly. */
    __asm__ __volatile__(
        "1: lds r0, %2"     "\n\t"
        "sbrc r0, 0"        "\n\t"
        "rjmp 1b"           "\n\t"
        "out %0, %1"        "\n\t"
        "sts %3, r1"        "\n\t"
        "sts %4, %5"        "\n\t"
        "sts %4+1, r1"      "\n\t"
        "sts %6, %7"        "\n\t"
        "sei"               "\n\t"
        :: "I" (_SFR_IO_ADDR(CCP)), "d" ((uint8_t)CCP_IOREG_gc),
           "n" (&CLKCTRL.MCLKSTATUS), "n" (&CLKCTRL.MCLKCTRLB),
           "n" (&TCA0.SINGLE.CNT), "r" (start),
           "n" (&TCA0.SINGLE.CTRLB), "r" (pwm)
        : "r0", "memory");
}

static void sleep_now(uint8_t mode)
{
    SLPCTRL.CTRLA = mode | SLPCTRL_SEN_bm;
    cli();
    if (EV) {
        sei();
        return;
    }
    __asm__ __volatile__("sei" "\n\t" "sleep" ::: "memory");
}

static void watchdog(uint8_t period)
{
    while (WDT.STATUS & WDT_SYNCBUSY_bm)
        ;
    protected_write(CCP_IOREG_gc, WDT.CTRLA, period);
}

static inline void watchdog_reset(void)
{
    __asm__ __volatile__("wdr");
}

/* ====================================================================== */
/* RTC: 128 Hz tick, short delays, 1 s interval                           */

static void ticks(uint8_t enable)
{
    if (enable) {
        if (!(RTC.INTCTRL & RTC_OVF_bm)) {
            RTC.INTFLAGS = RTC_OVF_bm;
            RTC.INTCTRL |= RTC_OVF_bm;
        }
    } else
        RTC.INTCTRL &= ~RTC_OVF_bm;
}

static void timers_start(void)
{
    while (RTC.STATUS)
        ;
    RTC.CLKSEL = RTC_CLKSEL_INT32K_gc;
    RTC.PER = 255;
    RTC.CTRLA = RTC_PRESCALER_DIV1_gc | RTC_RUNSTDBY_bm | RTC_RTCEN_bm;
    while (RTC.PITSTATUS)
        ;
    RTC.PITINTFLAGS = RTC_PI_bm;
    RTC.PITINTCTRL = RTC_PI_bm;
    RTC.PITCTRLA = RTC_PERIOD_CYC32768_gc | RTC_PITEN_bm;
}

static void timers_stop(void)
{
    RTC.INTCTRL = 0;
    RTC.PITINTCTRL = 0;
    while (RTC.PITSTATUS)
        ;
    RTC.PITCTRLA = 0;
    while (RTC.STATUS)
        ;
    RTC.CTRLA = 0;
    while (RTC.STATUS | RTC.PITSTATUS)
        ;
}

/* Sets EV_TIMER after n/32768 s, n = 8..250. */
static void timer_in(uint8_t n)
{
    while (RTC.STATUS & RTC_CMPBUSY_bm)
        ;
    RTC.CMP = (uint8_t)(RTC.CNTL + n);
    while (RTC.STATUS & RTC_CMPBUSY_bm)
        ;
    RTC.INTFLAGS = RTC_CMP_bm;
    EV &= ~EV_TIMER;
    RTC.INTCTRL |= RTC_CMP_bm;
}

static void timer_off(void)
{
    RTC.INTCTRL &= ~RTC_CMP_bm;
    EV &= ~EV_TIMER;
}

/* ====================================================================== */
/* Flame LED                                                              */

/* Even steps for the eye: mostly square law, a little linear so that the low
   end of the slider still does something. Never fully dark. */
static uint8_t eye(uint8_t b)
{
    uint8_t v = (uint8_t)(((uint16_t)b * b) >> 8);
    v += (b >> 3) - (v >> 3);
    return v < 2 ? 2 : v;
}

static void led_start(void)
{
    if (!led_on) {
        led_on = 1;
        sh_count = 0;
        sh_prev = FLICK_STEADY;
        duty = 0;
        TCA0.SINGLE.PER = 127;
        TCA0.SINGLE.CMP0 = 0;
        TCA0.SINGLE.CTRLB = PWM_ON;
        TCA0.SINGLE.CTRLA = TCA_SLOW;
    }
    ticks(1);
}

static void led_stop(void)
{
    led_on = 0;
    level = 0;
    TCA0.SINGLE.CTRLA = 0;
    TCA0.SINGLE.CTRLB = 0;                      /* pin goes back to PORTA: low */
    TCA0.SINGLE.CTRLESET = TCA_SINGLE_CMD_RESET_gc;
}

/* Call after anything changed that decides whether the flame burns. */
static void led_update(void)
{
    target = (st.on && !docked && !st.stored) ? eye(st.bri) : 0;
    if (target)
        led_start();
}

static uint8_t fx_level(void)
{
    uint8_t t = (uint8_t)fx_time;

    if (fx == FX_BREATHE) {                     /* 2 s up and down */
        fx_time++;
        t = (t & 0x80) ? (uint8_t)~t : t;       /* 0..127..0 */
        return (uint8_t)(((uint16_t)t * t) >> 7) + 4;
    }
    /* 1/2 s dark, then 1/4 s on and 1/4 s off per flash, then 1/2 s dark */
    if (!fx_time) {
        fx = FX_NONE;
        level = 0;
        return 0;
    }
    fx_time--;
    if (fx_time < 64 || fx_time >= 64 + ((uint16_t)channel << 6))
        return 0;
    return (t & 0x20) ? 110 : 0;
}

/* 128 times per second while the LED is on. */
static void tick(void)
{
    uint16_t p;
    uint8_t s;

    if (dock_wait)
        dock_wait--;
    if (!led_on) {
        if (!dock_wait)
            ticks(0);
        return;
    }

    if (fx) {
        s = FLICK_STEADY;
        p = (uint16_t)fx_level() * s;
    } else {
        if (level < target)
            level += ((uint8_t)(target - level) >> 4) + 1;
        else if (level > target)
            level -= ((uint8_t)(level - target) >> 4) + 1;
        if (!(level | target)) {
            led_stop();
            return;
        }
        /* one flicker step every two ticks, with a half step in between */
        sh_half ^= 1;
        s = sh_prev;
        if (sh_count) {
            uint8_t next = shape[sh_read];
            if (sh_half)
                s = (uint8_t)(((uint16_t)s + next) >> 1);
            else {
                s = sh_prev = next;
                sh_read = (sh_read + 1) & 63;
                sh_count--;
            }
        }
        p = (uint16_t)level * s;
    }

    /* 7 bit PWM. Rounding errors carry over to the next tick, so slow fades
       look smooth. A steady light must not shimmer, so there it only rounds. */
    if (st.flick && !fx)
        p += dither & 0x01FF;
    else
        p += 0x0100;
    dither = p;
    duty = (uint8_t)((uint8_t)(p >> 8) >> 1);
    TCA0.SINGLE.CMP0BUF = duty;
}

/* Calculates one flicker step if there is room. Returns 0 when full. */
static uint8_t flicker_fill(void)
{
    if (!led_on || fx || sh_count == 64)
        return 0;
    shape[(uint8_t)(sh_read + sh_count) & 63] = flicker_next(st.flick);
    sh_count++;
    return 1;
}

static void blink_channel(void)
{
    fx = FX_BLINK;
    fx_time = 128 + ((uint16_t)channel << 6);
    led_start();
}

/* ====================================================================== */
/* EEPROM: house, channel, check                                          */

#define EE ((volatile uint8_t *)MAPPED_EEPROM_START)

static void pairing_load(void)
{
    uint8_t h = EE[0], c = EE[1];
    if (EE[2] == (uint8_t)(h ^ c ^ 0xA5) && c >= 1 && c <= 7) {
        house = h;
        channel = c;
    }
}

static void pairing_save(uint8_t h, uint8_t c)
{
    if (h == house && c == channel)
        return;                                 /* saves EEPROM wear */
    house = h;
    channel = c;
    while (NVMCTRL.STATUS & NVMCTRL_EEBUSY_bm)
        ;
    EE[0] = h;
    EE[1] = c;
    EE[2] = h ^ c ^ 0xA5;
    protected_write(CCP_SPM_gc, NVMCTRL.CTRLA, NVMCTRL_CMD_PAGEERASEWRITE_gc);
    while (NVMCTRL.STATUS & NVMCTRL_EEBUSY_bm)
        ;
}

/* ====================================================================== */
/* State                                                                  */

static uint8_t state_check(void)
{
    return st.on ^ st.bri ^ st.flick ^ st.stored ^ 0x5A;
}

static void state_seal(void)
{
    st.check = state_check();
}

/* Supply voltage: measure the 1.1 V reference against VDD. */
static uint8_t supply_low(void)
{
    uint16_t v;
    VREF.CTRLA = VREF_ADC0REFSEL_1V1_gc;
    ADC0.CTRLC = ADC_SAMPCAP_bm | ADC_REFSEL_VDDREF_gc | ADC_PRESC_DIV8_gc;   /* 1.25 MHz */
    ADC0.CTRLD = ADC_INITDLY_DLY64_gc;
    ADC0.SAMPCTRL = 10;
    ADC0.MUXPOS = ADC_MUXPOS_INTREF_gc;
    ADC0.CTRLA = ADC_RESSEL_10BIT_gc | ADC_ENABLE_bm;
    ADC0.INTFLAGS = ADC_RESRDY_bm;
    ADC0.COMMAND = ADC_STCONV_bm;
    while (!(ADC0.INTFLAGS & ADC_RESRDY_bm))
        ;
    v = ADC0.RES;
    ADC0.CTRLA = 0;
    return v > (uint16_t)(1100UL * 1023UL / LOW_BATTERY_MV);
}

static void dock_check(void)
{
    uint8_t now = (VPORTA.IN & DOCK) != 0;

    if (now == docked)
        return;
    docked = now;
    fx = FX_NONE;
    pair_left = 0;
    if (!docked) {
        pair_left = PAIR_SECONDS;
        if (channel)
            blink_channel();
        else {
            fx = FX_BREATHE;
            fx_time = 0;
            led_start();
        }
    }
    led_update();
}

/* Storage and empty battery: everything off, about 0.1 uA. Only the charger
   wakes the candle. */
static void sleep_until_docked(void)
{
    uint16_t n;

    st.stored = 1;
    state_seal();
    fx = FX_NONE;
    led_stop();
    timers_stop();
    watchdog(0);
    do {
        EV = 0;
        if (!(VPORTA.IN & DOCK))
            sleep_now(SLPCTRL_SMODE_PDOWN_gc);
        for (n = 0; n < 700; n++)               /* about 0.1 s, contacts settle */
            __asm__ __volatile__("nop");
    } while (!(VPORTA.IN & DOCK));

    st.stored = 0;
    state_seal();
    EV = 0;
    low_count = 0;
    watchdog(WDT_PERIOD_4KCLK_gc);
    timers_start();
    dock_check();
}

/* ====================================================================== */
/* Radio                                                                  */

static uint8_t crc_ok(void)
{
    uint8_t crc = 0xFF, i, b;
    for (i = 0; i < 4; i++) {
        crc ^= rx_data[i];
        for (b = 0; b < 8; b++)
            crc = (crc & 0x80) ? (uint8_t)(crc << 1) ^ 0x07 : (uint8_t)(crc << 1);
    }
    return crc == rx_data[4];
}

static void command(void)
{
    uint8_t h = rx_data[0], c = rx_data[1] & 0x0F, cmd = rx_data[1] >> 4;

    if (cmd == CMD_PAIR) {
        if (pair_left && c >= 1 && c <= 7) {
            pairing_save(h, c);
            pair_left = 0;
            st.on = 1;
            blink_channel();
            led_update();
        }
    } else if (channel && h == house && (c == 0 || c == channel)) {
        if (cmd == CMD_SET) {
            st.on = rx_data[2] != 0;
            if (st.on)
                st.bri = rx_data[2];
            st.flick = rx_data[3];
            led_update();
        } else if (cmd == CMD_STORE && !docked) {
            st.stored = 1;                      /* main loop goes to sleep */
            st.on = 1;                          /* lit again after the next charge */
        }
    }
    state_seal();
}

/* Runs at 10 MHz. The receiver needs 3 ms to start, then 8 ms is enough to
   recognise our signal. As long as good pulses keep coming it stays on, for at
   most 0.22 s: six messages, so a few damaged ones do no harm. */
#define SLOT        120             /* 3.7 ms                                 */
#define SLOTS_QUIET 3
#define SLOTS_MAX   60

static void listen(void)
{
    uint8_t quiet = SLOTS_QUIET, slots = SLOTS_MAX, got = 0;

    rx_run = rx_busy = rx_done = rx_state = 0;
    TCB0.CCMP = 0xFFFF;
    TCB0.CTRLB = TCB_CNTMODE_INT_gc;
    TCB0.CTRLA = TCB_CLKSEL_CLKDIV2_gc | TCB_ENABLE_bm;     /* 0.2 us steps */
    PORTA.OUTSET = RF_POWER;
    PORTA.INTFLAGS = RF_DATA;
    PORTA.PIN1CTRL = PORT_ISC_BOTHEDGES_gc;
    timer_in(SLOT);

    if (!(seconds & 15) && !docked) {
        if (!supply_low())
            low_count = 0;
        else if (++low_count >= 3)
            st.stored = 1;
    }

    for (;;) {
        if (EV & EV_TICK) {
            EV &= ~EV_TICK;
            tick();
        }
        if (rx_done) {
            if (crc_ok()) {
                got = 1;
                break;
            }
            rx_state = 0;
            rx_done = 0;
        }
        if (EV & EV_TIMER) {
            if (rx_busy) {
                rx_busy = 0;
                quiet = SLOTS_QUIET;
            } else
                quiet--;
            if (!quiet || !--slots)
                break;
            timer_in(SLOT);
        }
        if (!flicker_fill())
            sleep_now(SLPCTRL_SMODE_IDLE_gc);
    }

    PORTA.PIN1CTRL = PORT_ISC_INPUT_DISABLE_gc;
    PORTA.OUTCLR = RF_POWER;
    PORTA.INTFLAGS = RF_DATA;
    TCB0.CTRLA = 0;
    timer_off();
    fl_rnd ^= rx_last;                          /* radio noise as extra randomness */
    if (!fl_rnd)
        fl_rnd = 1;
    while (flicker_fill())
        ;
    if (got)
        command();
}

/* ====================================================================== */

static void setup(void)
{
    uint8_t why = RSTCTRL.RSTFR;

    RSTCTRL.RSTFR = why;
    watchdog(WDT_PERIOD_4KCLK_gc);
    PORTA.DIRSET = RF_POWER | LED;
    PORTA.PIN1CTRL = PORT_ISC_INPUT_DISABLE_gc;
    PORTA.PIN2CTRL = PORT_ISC_INPUT_DISABLE_gc;
    PORTA.PIN3CTRL = PORT_ISC_INPUT_DISABLE_gc;
    PORTA.PIN7CTRL = PORT_ISC_INPUT_DISABLE_gc;
    PORTA.PIN6CTRL = PORT_ISC_BOTHEDGES_gc;

    fl_rnd ^= SIGROW.SERNUM0 | (uint16_t)SIGROW.SERNUM5 << 8;   /* candles differ */
    if (!fl_rnd)
        fl_rnd = 1;
    pairing_load();

    /* Reset divider is 6: about 3.3 MHz here, fine for the ADC check. */
    if (!(why & RSTCTRL_WDRF_bm) || st.check != state_check()) {
        st.on = 1;
        st.bri = DEFAULT_BRIGHTNESS;
        st.flick = DEFAULT_FLICKER;
        st.stored = supply_low();
        state_seal();
        docked = 1;                             /* so an undocked start counts as undocking */
    } else
        docked = (VPORTA.IN & DOCK) != 0;

    clock_slow();                               /* also switches interrupts on */
    timers_start();
    if (st.stored)
        docked = 0;                             /* main loop goes back to sleep */
    else {
        dock_check();
        led_update();
    }
}

int main(void)
{
    setup();
    for (;;) {
        if (st.stored)
            sleep_until_docked();
        if (EV & EV_DOCK) {                     /* wait until the contacts settle */
            EV &= ~EV_DOCK;
            dock_wait = 13;
            ticks(1);
        }
        if (EV & EV_TICK) {
            EV &= ~EV_TICK;
            tick();
            if (!dock_wait && ((VPORTA.IN & DOCK) != 0) != docked)
                dock_check();
        }
        if (EV & EV_SECOND) {
            EV &= ~EV_SECOND;
            watchdog_reset();
            seconds++;
            if (pair_left && !--pair_left && fx == FX_BREATHE) {
                fx = FX_NONE;
                led_update();
            }
            clock_fast();
            listen();
            clock_slow();
            continue;                           /* look at st.stored first */
        }
        sleep_now(led_on ? SLPCTRL_SMODE_IDLE_gc : SLPCTRL_SMODE_STDBY_gc);
    }
}
