"""Charging strip for 3 candles: parts, nets and prices. A dock has four of these boards.
Coordinates in mm: the middle candle is at 0,0, y points down (KiCad) to the front of the dock, seen from above."""
PITCH = 40.5                          # distance between candles; 100 mm is the limit for the cheap board price
X0, X1, Y0, Y1 = -9.2, 18.8, -37.6, 59.2  # edges of the board
# ref: value, footprint, order number, unit price in USD, description, only on the board with the USB socket?
PARTS = {
 **{f'J{i}': ('spring pin', 'POGO', 'C5221287', .1327, 'YTC1P-2010-01, 3 mm, 30 g, 1 A', False) for i in range(1, 7)},
 **{f'R{i}': ('0.5', 'R_1206', 'C25340', .0091, 'Measures the charge current, 1%', False) for i in (1, 2, 3)},
 **{f'R{i}': ('1k', 'R_0603', 'C21190', .0015, d, False) for i, d in ((4, 'LED current 3 mA'), (5, 'LED current 3 mA'), (6, 'LED current 3 mA'), (8, 'Threshold 15 mV'))},
 'R7': ('330k', 'R_0603', 'C23137', .0017, 'Threshold 15 mV', False),
 **{f'D{i}': ('red/green', 'LED_RG_3MM', 'C2895554', .0467, 'XL-B324SURUGW, 3 mm, shared plus side', False) for i in (1, 2, 3)},
 'U1': ('LM339', 'SOIC-14', 'C5236695', .0908, 'Four comparators, UMW LM339DR', False),
 'C1': ('100n', 'C_0603', 'C14663', .0043, 'X7R 50 V', False),
 'F1': ('1A', 'F_1206', 'C70082', .0494, 'Resettable fuse, nSMD100-16V', False),
 'J7': ('5V', 'WIRE', '', 0, 'Wire to the next board', False), 'J8': ('GND', 'WIRE', '', 0, 'Wire to the next board', False),
 'J9': ('5V', 'WIRE', '', 0, 'Wire to the next board', False), 'J10': ('GND', 'WIRE', '', 0, 'Wire to the next board', False),
 'J11': ('USB-C', 'USB_C_6P', 'C456012', .0371, 'SHOU HAN TYPE-C 6P, power only', True),
 'R9': ('5.1k', 'R_0603', 'C23186', .0014, 'Asks the charger for 5 V', True), 'R10': ('5.1k', 'R_0603', 'C23186', .0014, 'Asks the charger for 5 V', True),
 'C2': ('10u', 'C_0805', 'C15850', .0222, 'X5R 25 V', True),
}
# ref: x, y, rotation, side
ROW = {1: -PITCH, 2: 0, 3: PITCH}     # candles 1 (back), 2 and 3 (front)
POS = {
 **{f'J{2*i-1}': (-7.5, y+4.6, 0, 'F') for i, y in ROW.items()}, **{f'J{2*i}': (7.5, y+4.6, 0, 'F') for i, y in ROW.items()},
 # LEDs at 17.5, 15 from each candle: its front right corner. The position is that of the red lead, at the flat side
 **{f'D{i}': (17.5, round(y+17.54, 2), 90, 'F') for i, y in ROW.items()},
 'J7': (-7.5, 26.5, 0, 'B'), 'J8': (-7.5, 21.5, 0, 'B'), 'J9': (17.1, 26.5, 0, 'B'), 'J10': (17.1, 21.5, 0, 'B'),
 'J11': (0, 56, 180, 'B'), 'R9': (2.2, 48, 0, 'B'), 'R10': (-2.2, 48, 180, 'B'), 'C2': (6.9, 50.4, 270, 'B'), 'F1': (-1.5, 21.3, 180, 'B'),
 'U1': (-1, -18, 270, 'B'), 'C1': (-2.3, -24, 90, 'B'), 'R7': (4.6, -20.9, 270, 'B'),
 # the measuring resistors and R8 share one ground point: other currents in the ground copper would upset the 15 mV
 'R8': (4.6, -17.6, 270, 'B'), 'R1': (6.8, -18.3, 270, 'B'), 'R3': (9.3, -18.3, 270, 'B'), 'R2': (11.8, -18.3, 270, 'B'),
 'R4': (13.4, -26, 0, 'B'), 'R5': (11.4, 15, 0, 'B'), 'R6': (12.4, 55.5, 0, 'B'),
}
HOLES = [(0, -1.8, 4.3), (0, 38.7, 4.3)]  # the magnets of candles 2 and 3 stick through the board
BOARDS, SETS = 4, 5                   # boards in a dock, boards in the smallest order
