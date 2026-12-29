# LED tealight project | design save point

**Status:** component-selection phase completed provisionally; **schematic, PCB, firmware and measurements not yet completed**.  
**Conversation date:** 28 December 2026.  
**Purpose:** standalone handoff for resuming the project without the original conversation.

## 1. Original brief (all stated goals)

Build a realistic, rechargeable, remotely controlled LED tealight:

- **Runtime:** one month assuming **4 hours illuminated per day** (about 120 hours lit and 600 hours unlit in 30 days).
- **Light:** **1800 K SMD LED, Ra/CRI ≥90**, brightness comparable to a traditional wax tealight or slightly less; realistic, very smooth, convincing flame flicker.
- **Remote:** **433 MHz** handheld remote, also serving as an **ESPHome / Home Assistant gateway/controller when connected to power**.
- **Channels:** initially **8–16** selectable via rotary BCD switch; subsequently changed to **8 positions / 3 bits**. Remote **channel 0 broadcasts to all active candles**.
- **Controls per channel:** on/off, brightness, and flicker intensity, including **flicker = 0** for steady light.
- **Home Assistant updates:** immediately transmitted/pushed to the corresponding channel.
- **Remote user interface:** pushbuttons for selection/control and **TIL305 LED display** for channel readout.
- **RF responsiveness:** approximately **1 second** is acceptable. **20–30 m through multiple rooms** desirable; **10–15 m** acceptable. One-way messages and occasional missed commands are acceptable; acknowledgments are not required.
- **Construction:** all parts **hand solderable**, **no QFN/BGA**. Shell and flame **3D printed**. Flame mounted on **heat-shrunk magnet wire resembling a wick**.
- **Charging:** pogo contacts on a charging base mate with candle pads; remote and base powered/charged via **USB-C**. Candle has an internal **red/green charge-status LED**. Original **1–2 h charging goal** was relaxed after battery charge-rate limits were established.
- **Programming:** separate pogo contacts on candle for MCU firmware programming, including programming while docked.
- **Budget:** **under €8 BOM per candle**, preferably comfortably below €8.
- **Battery:** **500 mAh 902030 LiPo** fits housing, **integrated protection**, manufacturer-recommended **0.5C charge rate**.
- **Original candidate families:** STM32/ATtiny MCU, SYN480R/SYN470R receiver, efficient buck supply, LED powered from regulated rail for consistent brightness.

## 2. Decisions and why

| Subsystem | Current choice | Reason / important detail |
|---|---|---|
| MCU | **Microchip ATtiny412, SOIC-8** | Small, hand solderable, sufficient processing for receiver decoding, LED PWM, ADC switch sensing, low-power sleep and UPDI. Replaced larger ATtiny1616 candidate. |
| Radio | **SYN480R**, 433.92 MHz ASK/OOK receiver, SOP-8 | Cheap, widely available, simple PCB integration. FSK, BLE, Thread, ESP-NOW, Zigbee and nRF24L01 were considered but rejected/deprioritized due to complexity, cost, package, or ecosystem. One-way is acceptable. |
| RF protocol | **Custom one-way 433 MHz OOK**, to design | Remote repeatedly transmits channel and settings to improve reliability. Include framing, checksum/CRC and sensible repeat strategy. No ACK required. |
| Channel selection | **3-bit coded rotary switch via binary-weighted resistor conductance ladder to one ADC pin** | Saves scarce ATtiny412 pins. Eight physical positions. |
| Candle position 0 | **Storage/off mode** | LED off, RF receiver shutdown, MCU power-down; wakes periodically to recheck switch. |
| Candle positions 1–7 | **Seven active groups** | Remote channel 0 is **broadcast** to all active groups, not a candle's active channel. |
| Storage wake | **Approximately every 8 seconds** | Acceptable delay on exiting storage; no extra wake pin needed. Confirm available low-power wake source and clock setup in firmware. |
| LED | **Lumileds L128-1890HA35000B1**, 2835 SMD | 1800 K, CRI ≥90, individually purchasable, good price. OSRAM GW JTLMS3.CM dropped because of very large minimum purchase quantity. Bridgelux BXEN-18G-21L-3FA-00-0-0 remains optional comparison sample. |
| LED driver | **3.0 V regulated rail → series resistor → LED → N-MOSFET to ground, MCU PWM** | Few parts, simple, efficient enough at a few mA; LED brightness more stable while buck is regulated. No separate constant-current IC. |
| Battery | **Protected 902030 500 mAh LiPo** | Fits printed shell; integrated protection. Battery manufacturer specifies 0.5C charging. |
| Charger | **TP4056, ~250 mA setting** | Low cost, hand solderable, red/green status LEDs can be driven by charger status outputs with appropriate circuitry. Charge time can exceed original 1–2 h target. |
| Regulator | **Texas Instruments TPS62120DCNR**, LCSC **C23946**, SOT-23-8, **3.0 V** | Most recently selected candidate. Relevant published efficiency curve extends to 0.1 mA, unlike MT3406 graph; hand solderable, integrated enable, reasonable price. **Provisional until full circuit and low-load tests**. |
| Charging disable | **Dock/charger 5 V present disables buck**, with independent programming override | MCU and RF unpowered during charging; charge-status indicators remain on charger side. No charge-status MCU input required. |
| Programming | **UPDI plus GND, target VCC sense and a separate programming-enable pogo contact** | Programming fixture forces regulator on even if charging dock would otherwise disable it. Do **not** attempt to power unpowered MCU through UPDI. |
| Battery-voltage PWM compensation | **Not required initially** | User favors simplicity and accepts modest brightness drop near discharge end. |

## 3. Regulator choice: why TPS62120DCNR

- **TPS62120/TPS62122 datasheet Figure 12:** efficiency versus output current at **VOUT = 3 V**, using **18 µH** inductor and **4.7 µF** output capacitor. From user-provided graph, at **VIN = 3.5 V** efficiency is approximately **91% at 1 mA, 92% at 2 mA, 93% at 3–5 mA**. These are *visually read approximations*, not guaranteed specifications.
- A buck can reduce battery current versus an LDO when its real efficiency exceeds **3.0 V / VBAT**. Break-even ideal LDO efficiencies: **71.4% at 4.2 V**, **81.1% at 3.7 V**, **90.9% at 3.3 V**. Advantage shrinks near discharge end.
- Illustrative example: 3.0 V × 3 mA output, 3.7 V battery, 92% buck efficiency gives **~2.64 mA input**, versus ~3 mA for an LDO (ignoring its Iq), a saving of ~0.36 mA while lit. **Not a full-discharge-cycle runtime prediction.**
- User-provided LCSC listing for **TPS62120DCNR / C23946**: **13,342 in stock**, **$0.8073 each**, **$0.6577 at 10+**, **$0.4226 at 500+**, **$0.3996 at 1,000+**, **SOT-23-8**. Snapshot only; prices and inventory change.
- **Inductor selection matters:** start from TI's **18 µH** example and check saturation, DCR, package, ripple and stability for exact circuit. Do not substitute 2.2 µH from another regulator's application circuit.
- Earlier alternatives: **MCP1700-3002E/TT** 3.0 V LDO (low Iq but no conversion efficiency benefit); **MT3406** SOT-23-5 (~10 µA Iq, PFM, 100% duty, cheap; user notes it is widely used, but supplied efficiency graph starts at **50 mA**, not our 1–5 mA range); **TPS62A01PDDCR** SOT-23-6 (~23 µA Iq, ~$0.19 single from TI, but supplied low-load graph specifically for TPS62A02x at 5 V); **TPS62842DGRR** HVSSOP-8 (~60 nA Iq, excellent but ~$1.90, rejected as too expensive). **TMI3181A** also considered. No need to reopen these unless TPS62120 underperforms.

## 4. Channel selector: proposed values and decoding

- Pull-up from **3.0 V to ADC node: 10 kΩ, 1%**.
- Binary bit pull-downs (closed switch connects corresponding resistor to ground): **bit 0 = 80.6 kΩ**, **bit 1 = 40.2 kΩ**, **bit 2 = 20.0 kΩ**, all **1%**.
- **10 nF** from ADC node to ground for filtering.
- ADC reference: **VDD (3.0 V rail)**, making reading ratiometric.
- Ideal 10-bit code: `round(1023 / (1 + 10000*(b0/80600 + b1/40200 + b2/20000)))`.
- Approximate expected codes (recalculate and validate before firmware thresholds):

| Channel | Bits b2b1b0 | Approx ADC code |
|---|---|---:|
| 0 (storage) | 000 | 1023 |
| 1 | 001 | 910 |
| 2 | 010 | 819 |
| 3 | 011 | 745 |
| 4 | 100 | 682 |
| 5 | 101 | 632 |
| 6 | 110 | 585 |
| 7 | 111 | 546 |

- Decode with calibrated/fixed midpoint thresholds, sample averaging and debouncing. **Important:** verify actual rotary switch truth table, polarity, common pin arrangement and contact behavior; values are a design proposal, not validated hardware.

## 5. LED and power budget

- **Lumileds L128-1890HA35000B1:** typical **2.71 V forward voltage and ~19 lm at 65 mA** (manufacturer nominal test point, not our operating current).
- Low-current forward voltage and flux at **0.5–5 mA are not established** for this exact part. A related 2835P LED reportedly measures ~2.5 V at 0.65 mA; use only as a clue, **not a guaranteed curve**.
- Starting point: **3–5 mA peak LED current**, perhaps **2–3 mA average** after PWM; investigate **150–200 Ω** series resistor on 3.0 V as initial prototypes, but **measure actual current and optical appearance** first. At 3.0 V the resistor headroom may be small, causing unit-to-unit current variation.
- PWM: initially **2–4 kHz carrier**, flicker brightness update around **100–200 Hz**. Favor low peak current/moderate PWM duty over unnecessarily high peak current/low duty; final algorithm should avoid obviously periodic flicker.
- Initial decorative-flame flux estimate **~0.5–1 lm** is only a linear extrapolation from the 65 mA datasheet point. A **traditional tealight can emit considerably more total flux**, so this is **not proven equivalent**. Compare finished printed flame/diffuser visually with an actual wax tealight and representative LED tealight; raise output if needed.
- Shared rail: **LiPo → TPS62120 buck 3.0 V → ATtiny412 + SYN480R + LED/resistor/MOSFET**. MCU duty-cycles SYN480R and shuts it down during storage. The LED is *not* powered directly from the battery in the current design.
- Runtime arithmetic: **500 mAh nominal / 30 days**. For a conservative **400 mAh usable** budget: `120 h × I_lit + 600 h × I_unlit <= 400 mAh` (battery-equivalent currents). The **RF listening average and regulator/feedback leakage during the 20 h/day unlit** may dominate lifetime. No validated month-long runtime calculation yet.

## 6. Intended MCU pins (verify pin multiplexing and datasheet)

| ATtiny412 signal | Intended use |
|---|---|
| PA0 | UPDI programming |
| PA1 | SYN480R data |
| PA2 | SYN480R shutdown / enable |
| PA3 | Flame LED PWM MOSFET gate |
| PA6 | Channel selector ADC |
| PA7 | Spare |

The **exact physical SOIC-8 pin numbers, peripheral mux, ADC channel and hardware PWM routing must be verified** before schematic capture. UPDI must remain accessible. One GPIO remains nominally spare.

## 7. Power states and programming override

| State | Regulator | MCU | RF | Flame LED |
|---|---|---|---|---|
| Undocked, selector 1–7 | Enabled | Active/sleep duty cycle | Duty-cycled | Per commanded brightness/flicker |
| Undocked, selector 0 | Enabled | Deep sleep, check switch ~8 s | Shutdown | Off |
| Docked, no programmer | Disabled | Unpowered | Off | Off |
| Programmer attached, docked or not | Forced enabled | Powered for UPDI | Off by firmware if running | Off by firmware if running |

Conceptual logic: **EN = NOT(DOCK_DETECTED) OR PROGRAM_ENABLE**. Implement with defined defaults, appropriate 5 V to low-voltage level handling, no backfeed, and a power-on-safe state. The selected buck's actual **EN thresholds, pin behavior and leakage** must be checked. Programming fixture should provide ground, UPDI, target-voltage sense, and a dedicated override signal. Verify whether programming tool powers target or merely senses it. Keep LED and RF off during firmware programming if possible, but do not depend on firmware for electrical safety.

**Charging caveat:** verify the TP4056's charge-current resistor, battery protection, thermals, status LED resistors, and charging while load is disconnected. Charging disable and programming override must not create unsafe charger/load interactions.

## 8. Remote, radio protocol and firmware work remaining

- Remote MCU/platform **not yet selected**; needs ESPHome integration when externally powered, USB-C power/charging as applicable, 433 MHz transmitter, TIL305 display, and pushbuttons.
- Design OOK packet with preamble/sync, channel (0 broadcast, 1–7 groups), on/off, brightness, flicker intensity, checksum/CRC, repeated transmissions, and collision/noise handling.
- Determine whether candle remembers latest settings after power cycling, and whether to persist to EEPROM/NVM without excessive writes.
- Determine RF receiver on/off duty cycle to meet **~1 s** response and minimize unlit power. Validate indoor range with real antenna and enclosure.
- Storage-mode ~8-second wake should **only sample selector**, with RF off; verify RTC/PIT/WDT wake mechanism on ATtiny412 and actual deep-sleep current.
- Establish low-battery cutoff strategy that does not rely exclusively on the battery's protection PCB; choose a safe operating cutoff and consider ADC sensing if necessary for battery protection, even though **brightness compensation is not requested**.

## 9. Pre-schematic validation checklist

1. Verify **TPS62120DCNR** full datasheet: pinout, output setting for 3.0 V, required inductor/caps, input/output limits, light-load mode, EN behavior, dropout/100% operation, layout and start-up with pulsed load.
2. Confirm **SYN480R exact variant**, supply range at 3.0 V, shutdown polarity/current, receive current, RF input network and 433.92 MHz antenna implementation.
3. Verify **ATtiny412 SOIC-8** pinout and timer PWM pin availability; ensure ADC can use VDD reference and sleep/wake every ~8 s.
4. Validate resistor ladder with **real 3-bit coded rotary switch**, 1% tolerances, ADC input leakage, noise and switch transitions.
5. Measure Lumileds LED **Vf, current, brightness and appearance at 0.5, 1, 2, 3, 5 mA**; confirm 3.0 V leaves adequate resistor headroom.
6. Measure full candle input current at **4.2, 3.7, 3.3 and near 3.0 V**, in illuminated, RF-listening, storage and charging states. Check output ripple during PWM and RF bursts.
7. Check **250 mA TP4056** programming resistor and charging thermals, charge termination, charge LEDs and dock pogo polarity.
8. Design **EN override and UPDI pads** so firmware programming works while charging, without backfeeding or violating supply limits.
9. Check whole BOM against **€8**, with real supplier prices, PCB, passives, contacts, LED, battery, magnet wire and housing assumptions clearly separated.
10. Prototype optical diffuser/flame and RF antenna in actual 3D-printed enclosure; verify **30-day target** from measured duty-cycle average current.

## 10. Reference material / identifiers

- [TI TPS62120/TPS62122 datasheet](https://www.ti.com/lit/ds/symlink/tps62120.pdf) (verify live document/revision; user's image labelled **SLVSAD5A, revised August 2015**, Figure 12).
- **TPS62120DCNR**, LCSC **C23946**, SOT-23-8. User provided LCSC screenshot of pricing/stock.
- [TI TPS62A01 datasheet](https://www.ti.com/lit/ds/symlink/tps62a01.pdf) (alternative).
- [Aerosemi MT3406 datasheet](https://file1.huaqiu.com/web3/M00/22/64/wKgZO2hpOdiAD1XWABe6O3Z_RyY694.pdf) (alternative).
- [TI TPS62840 family](https://www.ti.com/product/TPS62840) (premium alternative).
- **Lumileds L128-1890HA35000B1** (selected LED); **Bridgelux BXEN-18G-21L-3FA-00-0-0** (optional comparator).
- **TP4056**, **SYN480R**, **ATtiny412**, **902030 protected 500 mAh LiPo**.

## 11. Next action

**Draw the complete schematic**, starting with battery/TP4056, 3.0 V TPS62120 buck, charging-disable/programming override, ATtiny412 UPDI, SYN480R, ADC channel selector and PWM LED. Annotate unverified component values rather than silently treating them as final. Then do PCB layout and bench measurements before claiming the one-month runtime target is met.
