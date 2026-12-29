# LED tealight: XC6206 regulator at 3.3 V

28 December 2026. Copy of the Claude Doc. This applies to v2.5; v3.0 uses the TPS62740 step-down converter.

Replace the TPS62120 buck converter (U2) with a **Torex XC6206P332MR-G at 3.3 V**. It costs two to three days of runtime per charge. In return it saves about €0.75 per candle and removes the hardest chip to solder.

## Effect on the candle

| At 4 hours a day | TPS62120 (board v2.4) | XC6206 at 3.3 V |
|---|---|---|
| Runtime at 3 mA LED current | 27–31 days | 25–28 days |
| Runtime at 4.2 mA (about SKATGÅS brightness) | 21–24 days | 19–21 days |
| Fitted parts | 33 | 27 |
| Cost per candle | about €5.80 | about €5.00 |

Runtimes are estimates for 400–450 mAh usable from the 500 mAh cell. The switch also removes the buck converter's switching noise near the radio receiver.

**The finished v2.5 firmware does better than this table.** In simulation the processor and receiver use much less than assumed here. That gives 30–34 days at 3 mA and 22–25 days at 4.2 mA.

## Buy the Torex original

| Maker and LCSC number | Quiescent current | Price per piece |
|---|---|---|
| [Torex, C5446](https://www.lcsc.com/mobile/product-detail/Low-Dropout-Regulators-LDO_Torex-Semicon-XC6206P332MR_C5446.html) | 1 µA typical, 3 µA maximum ([datasheet](https://product.torexsemi.com/system/files/series/xc6206.pdf)) | $0.11 for 5 or more |
| [HXY, C5148692](https://www.lcsc.com/product-detail/Linear-Voltage-Regulators-LDO_HXY-MOSFET-XC6206P332MR_C5148692.html) | 3 µA | from $0.009 in volume |
| [UMW, C347376](https://www.lcsc.com/product-detail/C347376.html) | 7 µA | from $0.009 in volume |

Even 7 µA costs only about 1% of the runtime. The original adds about €0.10 per candle, so it is still the better choice.

## Why 3.3 V

A higher output voltage does not save energy: a linear regulator draws the same current as its load. Going from 3.0 to 3.3 V costs just under 1% of the runtime. It does bring two benefits:

- **More consistent brightness.** If an LED's forward voltage differs by 0.1 V, its current shifts by about 15% instead of 24%.
- **Easier programming.** Common 3.3 V UPDI adapters match the board directly.

**The receiver sets the limit.** For the CMT2210LB, 3.6 V is both the highest operating voltage and the absolute maximum ([datasheet](https://www.hoperf.com/uploads/CMT2210LB_2217LB_2217B_Datasheet_EN_V1.0_202410_1730440713.pdf)).

**The downside is at the end of the charge.** Regulation stops at a battery voltage of roughly 3.35 V. The flame then slowly dims, and the firmware switches the candle off at about 3.0 V.

## Changes for board v2.5

- U2 becomes the Torex XC6206P332MR-G (LCSC C5446) in SOT-23.
- L1, R9, R10, C3, C6 and C14 are removed.
- R11 goes from 75 Ω to 100 Ω, to be tuned on the first prototype.
