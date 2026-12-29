# Tealight

The size of a normal tealight: 39 mm wide and 43 mm high with its flame. It runs for about five weeks at 4 hours a day (estimate) and charges on a dock for 12, 6 or 3 candles. You control it over Bluetooth Low Energy (BLE).

![Assembled tealight](housing/pictures/candle.png)

> **Designed and checked on the computer only.** Nothing has been built yet, see [what has not been checked](hardware/README.md#not-checked).

A 36 mm board with a BLE chip lies at the bottom, with a 500 mAh battery on top of it. The LED sits inside the printed flame. The contacts for the dock and the programmer are on the bottom of the board.

![Tealight cut open](housing/pictures/cutaway.png)

| Board, top | Board, bottom |
|---|---|
| ![Top of the board with all parts](hardware/pictures/board_top.png) | ![Bottom of the board with the contacts](hardware/pictures/board_bottom.png) |

## The dock

It comes in three sizes, for 12, 6 or 3 tealights, and charges them in about 2.5 hours from one USB-C charger. A light next to each candle is red while it charges and green when it is full.

![Charging docks for 12, 6 and 3 tealights](dock/pictures/sizes.png)

![Tealight in the dock, cut open](dock/pictures/section.png)

## Building it

1. Order the board and solder it: [`hardware/README.md`](hardware/README.md).
2. Program it: [`firmware/README.md`](../firmware/README.md).
3. Print `shell`, `flame` and `flame_plug`, and assemble the candle. The steps are at the top of [`housing/tealight_housing.scad`](housing/tealight_housing.scad).
4. Build the dock: [`dock/README.md`](dock/README.md).

The files to order and print are in the [latest release](https://github.com/jelmer1010/tealight/releases). Parts cost €5.53 per candle, without housing, shipping and VAT.

| Folder | Contents |
|---|---|
| [`hardware/`](hardware/README.md) | Board: KiCad project, parts list, pictures and the scripts that make the board |
| [`housing/`](housing/) | Housing: OpenSCAD model, pictures and the scripts that check the fit |
| [`dock/`](dock/README.md) | Charging dock: board, housing, parts list and calculations |
