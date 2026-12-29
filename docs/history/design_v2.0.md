# LED tealight project | design save point (v2.2)
**Status:** schematic, datasheet pinouts/values, BOM, and 36 mm PCB layout rules completed; **ready for KiCad/EasyEDA schematic capture, PCB routing, firmware, and bench validation**.  
**Conversation date:** 28 December 2026.  
**Purpose:** standalone handoff for resuming the project without prior conversation history.

---

## 1. Original brief & updated design goals
Build a realistic, rechargeable, remotely controlled LED tealight:

* **Runtime:** one month assuming **4 hours illuminated per day** (~120 hours lit and ~600 hours unlit in 30 days).
* **Light:** **1800 K SMD LED, Ra/CRI ≥90**, brightness comparable to a traditional wax tealight or slightly less; smooth, convincing flame flicker.
* **Remote:** **433.92 MHz** handheld remote, also serving as an **ESPHome / Home Assistant gateway/controller when connected to USB-C power**.
* **Channels & pairing:** **7 active groups (channels 1–7)** assigned over-the-air via remote pairing and stored in ATtiny412 EEPROM. **Channel 0 broadcasts to all active candles.**
* **Controls per channel:** on/off, brightness, flicker intensity (including **flicker = 0** for steady light), **PAIR** (assign channel 1–7), and **STORE** (deep sleep until next dock/undock cycle).
* **Home Assistant updates:** immediately transmitted/pushed to the corresponding channel.
* **Remote user interface:** pushbuttons for selection/control and **TIL305 LED display** for channel readout.
* **RF responsiveness:** ~**1 second** acceptable; **20–30 m through multiple rooms** desirable (**10–15 m** acceptable). One-way messages without ACK acceptable.
* **Construction & PCB form factor:** all parts **hand solderable** (**no QFN/BGA**). **36 mm round PCB** serves as the bottom cap of the candle; all components sit on the top/inside beneath the battery, while the bottom is bare ENIG PCB with **4 concentric pogo-pin rings** and a **tuned perimeter 433 MHz PCB trace antenna**. Shell and flame **3D printed**; flame mounted on **heat-shrunk magnet wire resembling a wick**.
* **Charging & programming:** pogo contacts on charging base and programming fixture mate with concentric bottom rings (rotation-independent). Remote and base powered/charged via **USB-C**. Candle has internal **red/green charge-status LED** driven by charger side. Programming works while docked.
* **Budget:** **under €8 BOM per candle**, preferably comfortably below €8 (currently ~€4.75–€6.45 all-in).
* **Battery:** **500 mAh 902030 LiPo** (30 mm × 20 mm × 9 mm) with **integrated protection**, **0.5C (~250 mA) charge rate**.

---

## 2. Decisions and why

| **Subsystem** | **Current choice** | **Reason / important detail** |
|---|---|---|
| MCU | **Microchip ATtiny412-SSN, SOIC-8** | Hand solderable, 128 B EEPROM, hardware PWM on PA3 (`TCA0 WO3`/`WO0`), UPDI, deep sleep. |
| Radio | **SYN480R (SOP-8, 433.92 MHz)** | Low cost, simple PCB integration. Active-HIGH `SHUT` pin (internal pull-up) starts in shutdown until MCU pulls `PA2` LOW. |
| Antenna | **Tuned meandered/loaded perimeter PCB trace + pi-matching network** | Zero BOM cost, sits in outer radial border of 36 mm PCB (`r = 13.0–17.2 mm`) with full bottom-layer copper keepout. Includes test pad for NanoVNA tuning. |
| RF protocol | **Custom one-way 433 MHz OOK** | Repeated packets with preamble/sync, channel (0–7), command (`SET`, `PAIR`, `STORE`), payload, and CRC. |
| Channel assignment | **Remote OTA pairing stored in EEPROM** | Eliminates physical BCD rotary switch and resistor ladder, lowering BOM and saving PCB space. Candle enters a **~15 s pairing window** upon undocking (power-on). |
| Storage mode | **RF `STORE` command, state held in RAM only** | Turns off LED, drives SYN480R `SHUT` HIGH, puts ATtiny412 into `POWER_DOWN`. Docking disables buck (hard reset); undocking boots MCU cleanly into normal operation without re-entering storage. |
| LED | **Lumileds L128-1890HA35000B1**, 2835 SMD | 1800 K, CRI ≥90, single-unit availability. (Bridgelux BXEN-18G-21L-3FA-00-0-0 remains optional comparator). |
| LED driver | **3.0 V rail → series resistor → LED → N-MOSFET to GND, MCU PWM** | Simple, low part count, consistent brightness across regulated rail. |
| Battery | **Protected 902030 500 mAh LiPo** | Mounted above top-side PCB components via 3D-printed shelf/foam tape; 0.5C max charge rate. |
| Charger | **TP4056 (SOP-8-EP), ~255 mA (`RPROG` = 4.7 kΩ 1%)** | Hand solderable, low cost, drives red/green status LEDs from `CHRG`/`STDBY`. |
| Regulator | **TI TPS62120DCNR**, SOT-23-8, **3.0 V** | High light-load efficiency (~91–93% at 1–5 mA from datasheet Fig. 12), integrated `EN` pin, hand solderable. **Provisional until bench-tested.** |
| Dock / Prog logic | **`EN = NOT(DOCK_DETECTED) OR PROGRAM_ENABLE`** | Docking (5 V on `VCHG`) disables buck so MCU/RF are unpowered during charge; `PROG_EN` overrides disable for UPDI flashing while docked. |
| Bottom contacts | **4 concentric ENIG rings** | Rotation-independent mating: Center = `GND`, Ring 1 = `VCHG`, Ring 2 = `UPDI`, Ring 3 = `PROG_EN / VCC_SENSE`. |

---

## 3. Verified IC Pinouts (Datasheet Checked)

| **IC & Package** | **Pin 1** | **Pin 2** | **Pin 3** | **Pin 4** | **Pin 5** | **Pin 6** | **Pin 7** | **Pin 8** |
|---|---|---|---|---|---|---|---|---|
| **TPS62120DCNR** (SOT-23-8) | `VIN` | `GND` | `EN` | `SGND` | `FB` | `PG` | `SW` | `VOUT` |
| **SYN480R** (SOP-8) | `VSSRF` | `ANT` | `VDDRF` | `CTH` | `DO` | `SHUT` | `CAGC` | `REFOSC` |
| **ATtiny412-SSN** (SOIC-8) | `VDD` | `PA6` | `PA7` | `PA1` | `PA2` | `PA0` | `PA3` | `GND` |
| **TP4056** (SOP-8-EP) | `TEMP` | `PROG` | `GND` | `VCC` | `BAT` | `STDBY#` | `CHRG#` | `CE` |

---

## 4. Complete Verified Candle Schematic (Text-Based Netlist)
Items marked **[TBD]** are optical/RF values to finalize during bench bring-up.

### Block A: Bottom Pogo Interface & Battery Charger (TP4056)

    [Bottom Pogo Contacts]
      PAD_CENTER --------------------------------------------------------> GND
      RING_1 (VCHG) --+--> [D1: Schottky, e.g. SS14] --------------------> VCHG_5V
                      +--> (To Buck Disable Gate Q1 - see Block B)
      RING_2 (UPDI) -----> [R1: 470R] -----------------------------------> MCU_UPDI (PA0)
      RING_3 (PROG_EN) --> (To Buck Override & VCC Sense - see Block B)

    [TP4056 LiPo Charger] (U1, SOP-8-EP; solder exposed pad EP to GND pour)
      Pin 1 (TEMP)  <-- GND (disables NTC sensing; do not leave floating)
      Pin 2 (PROG)  <-- [R2: 4.7k 1%] to GND  (sets IBAT = 1200 / 4.7k = ~255 mA, 0.5C)
      Pin 3 (GND)   <-- GND
      Pin 4 (VCC)   <-- VCHG_5V + [C1: 10uF MLCC to GND]
      Pin 5 (BAT)   --+--> [C2: 10uF MLCC to GND]
                      +--> VBAT (+ terminal of Protected 902030 500 mAh LiPo)
      Pin 6 (STDBY#)--> [R4: 1k] --> [LED_GRN cathode] (anode to VCHG_5V)
      Pin 7 (CHRG#) --> [R3: 1k] --> [LED_RED cathode] (anode to VCHG_5V)
      Pin 8 (CE)    <-- VCHG_5V
      LiPo (-)      -----> GND

### Block B: 3.0 V Buck Regulator (TPS62120DCNR) & Dock/Prog Enable Logic

    [Enable Logic: EN = NOT(VCHG) OR PROG_EN]
      VCHG (raw 5V before D1) --> [R5: 10k] --> Gate of Q1 (2N7002 N-MOSFET)
      Gate of Q1 --------------> [R6: 100k] --> GND (ensures Q1 OFF when undocked)
      Source of Q1 ------------> GND
      Drain of Q1 -------------> BUCK_EN_NODE

      VBAT --------------------> [R7: 100k] --> BUCK_EN_NODE (default pull-up when undocked)

      RING_3 (PROG_EN) --------> [D2: 1N4148 / BAT54] --> [R8: 1k] --> BUCK_EN_NODE
                                 (Programmer drives RING_3 to 3.0-3.3V -> forces BUCK_EN_NODE
                                  > 1.1V VIH even when docked; limits Q1 current to ~2.5 mA)

    [TI TPS62120DCNR] (U2, SOT-23-8)
      Pin 1 (VIN)  <-- VBAT + [C3: 10uF X5R/X7R MLCC to GND, close to pin]
      Pin 2 (GND)  <-- GND
      Pin 3 (EN)   <-- BUCK_EN_NODE (VIH >= 1.1V, VIL <= 0.4V, VMAX = VIN)
      Pin 4 (SGND) <-- Leave unconnected (or tie to VOUT_3V0 for active discharge when disabled)
      Pin 5 (FB)   <-- Midpoint of [R9: 1.1M 1%] (to VOUT_3V0) and [R10: 402k 1%] (to GND)
                       + optional [C_FF: 15pF] in parallel with R9 (VOUT = 0.8V * (1 + 1.1M/402k) = 2.989V)
      Pin 6 (PG)   <-- Leave unconnected (open-drain power good)
      Pin 7 (SW)   --> [L1: 18uH shielded power inductor, low DCR, Isat >= 300mA] --> VOUT_3V0
      Pin 8 (VOUT) <-- VOUT_3V0 (direct output voltage sense connection)
      VOUT_3V0     --> [C4: 4.7uF (or 10uF) X5R/X7R MLCC to GND]

### Block C: Microcontroller (ATtiny412-SSN)

    [Microchip ATtiny412-SSN] (U3, SOIC-8)
      Pin 1 (VDD)  <-- VOUT_3V0 + [C5: 100nF MLCC] + [C6: 4.7uF MLCC] to GND
      Pin 2 (PA6)  <-- Spare (AIN6; available for optional switched VBAT divider)
      Pin 3 (PA7)  <-- Spare (AIN7)
      Pin 4 (PA1)  <-- RF_DATA (from SYN480R Pin 5 DO)
      Pin 5 (PA2)  --> RF_EN (to SYN480R Pin 6 SHUT; drive LOW to receive, HIGH to sleep)
      Pin 6 (PA0)  <-- MCU_UPDI (from R1)
      Pin 7 (PA3)  --> LED_PWM (TCA0 WO3 hardware PWM to Q2 gate)
      Pin 8 (GND)  <-- GND

### Block D: 433.92 MHz Receiver (SYN480R) & Perimeter Antenna

    [SYN480R] (U4, SOP-8)
      Pin 1 (VSSRF)  <-- GND
      Pin 2 (ANT)    <-- Antenna matching network output
      Pin 3 (VDDRF)  <-- VOUT_3V0 + [C7: 100nF MLCC] + [C8: 1uF MLCC] to GND
      Pin 4 (CTH)    <-- [C9: 100nF MLCC] to GND (data slicer threshold)
      Pin 5 (DO)     --> RF_DATA (to ATtiny412 Pin 4 PA1)
      Pin 6 (SHUT)   <-- RF_EN (from ATtiny412 Pin 5 PA2; active-HIGH shutdown with internal pull-up)
      Pin 7 (CAGC)   <-- [C10: 4.7uF low-leakage MLCC] to GND (AGC cap for duty-cycled RX)
      Pin 8 (REFOSC) <-- [Y1: 6.7458 MHz fundamental crystal] to GND
                         + unpopulated 0603 pad [C11: DNP] to GND for optional CL trimming

    [Antenna Pi-Matching Network]
      SYN480R Pin 2 (ANT) ---> [L2: 0R / inductor TBD] ---> [ANT_FEED] ---> Perimeter PCB Trace
      Shunt 1 (at ANT):        [C12: DNP / TBD] to GND
      Shunt 2 (at ANT_FEED):   [C13: DNP / TBD] to GND
      Test Point:              Exposed GND pad adjacent to ANT_FEED for NanoVNA coax pigtail.

### Block E: Flame LED Driver

    [Flame LED Circuit]
      VOUT_3V0 ------> [R11: 150R - 200R TBD] ---> [LED1 Anode: Lumileds L128-1890HA35000B1]
      LED1 Cathode --> Drain of Q2 (AO3400A or IRLML6344 N-MOSFET, SOT-23)
      LED_PWM (PA3)--> [R12: 100R] ---> Gate of Q2
      Gate of Q2 ----> [R13: 100k] ---> GND (prevents floating gate during reset/sleep)
      Source of Q2 --> GND
