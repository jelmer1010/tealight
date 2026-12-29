"""Writes ../dinner_candle_v1.0_BOM.csv: the tealight's parts list with another cell and another board. Run after bom.py of the tealight"""
import csv
R = list(csv.reader(open('../../../tealight/hardware/tealight_v3.0_BOM.csv'))); head, rows, total = R[0], R[1:-1], R[-1]
NEW = {'BT1': ['BT1', 1, 'Li-ion 14500, protected', 'on wires', 'Keeppower P1450C2 1000 mAh, or another one', '14.2 to 14.6 mm thick, up to 53.5 mm long. Sold without solder tabs: have them welded on. 1=+ 2=-', 'NKON', '', 2.85, 'EUR', 'listed 1+, 3.45 with VAT', '2.850', 'fit'],
       'PCB': ['PCB', 1, '14 x 44 mm with the contact board for the foot, 18.6 x 63.9 mm in all, 2 layers, 0.8 mm, ENIG', '', '', '', 'JLCPCB', '', .99, 'USD', '$29.76 for 30, as two designs', '%.3f' % (.99*.86), '']}
rows = [NEW.pop(r[0], r) for r in rows]; assert not NEW, NEW
s = sum(float(r[11] or 0) for r in rows); total[5] = 'Total without shell, dock wires, screws, shipping, VAT and minimum quantities. USD 0.86, GBP 1.15 to EUR.'; total[11] = '%.2f' % s
csv.writer(open('../dinner_candle_v1.0_BOM.csv', 'w', newline='')).writerows([head]+rows+[total]); print('parts per candle EUR %.2f' % s)
