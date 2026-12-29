import csv
from design import P
fx={'USD':.86,'GBP':1.15,'EUR':1.0}
S={'U1':('LCSC','C440390',.0734,'USD','listed 10+'),'U2':('LCSC','C128606',.4968,'USD','listed 10+'),'U3':('Mouser','EFR32BG22C112F352GM32-CR',1.42,'USD','listed 10+'),
'Q1':('LCSC','C20917',.0802,'USD','listed 5+'),'Y1':('LCSC','C5241174 (E3SB38E0X1806E)',.1388,'USD','listed 5+'),'L1':('LCSC','C5832372',.0806,'USD','listed 20+'),
'L3':('LCSC','C7216787 (LQW15AN2N6B80D)',.0957,'USD','listed 5+'),'C19':('LCSC','C1517491 (GCM1555C1H1R3BA16D)',.0223,'USD','listed 20+'),'FB1':('LCSC','C85824',.0074,'USD','listed 100+'),
'C1':('LCSC','C15850',.08,'USD','v2.5 price'),'C4':('LCSC','C19666',.02,'USD','estimate'),'C6':('LCSC','C52923, check number',.01,'USD','estimate'),'C8':('LCSC','C1525, check number',.005,'USD','estimate'),
'C12':('LCSC','C695379 (CGA2B2C0G1H121JT0Y0F)',.01,'USD','estimate'),'C15':('LCSC','C76899 (GJM1555C1H1R2WB01D)',.029,'USD','listed 20+'),'C16':('LCSC','C1549',.008,'USD','listed 100+'),
'R1':('LCSC','C23162',.002,'USD','estimate'),'R2':('LCSC','C22935',.002,'USD','estimate'),'R4':('LCSC','C25803',.002,'USD','estimate'),'R9':('LCSC','C23345',.0032,'USD','listed'),
'D1':('LCSC','C2828464',.0118,'USD','listed 50+'),
'LED1':('Mouser','997-L1281890HA35B1',.196,'GBP','listed 1+'),'BT1':('Your source','',2.0,'EUR','your figure')}
g={}
for r,p in P.items():g.setdefault((p[0],p[1],p[5]),[]).append(r)
tot=0;n=0;rows=[]
for (v,fp,d),rs in g.items():
    s=next((S[r] for r in rs if r in S),None);p=P[rs[0]]
    if d:rows.append([' '.join(rs),len(rs),v,fp,'',p[3],'','','','','','0.000','leave empty']);continue
    assert s,rs
    e=s[2]*fx[s[3]]*len(rs);tot+=e;n+=len(rs);rows.append([' '.join(rs),len(rs),v,{'WIRE2':'on wires'}.get(fp,fp),p[4],p[3],s[0],s[1],s[2],s[3],s[4],'%.3f'%e,'fit'])
tot+=.80;rows.append(['PCB',1,'36 mm, 2 layers, 0.8 mm, ENIG','','','','PCB maker','',.80,'EUR','estimate','0.800',''])
tot+=.02;rows.append(['Washer',1,'M3, 9 x 0.8 mm','DIN 9021','','Steel, on the bottom, for the magnet in the dock','DIY shop','',.02,'EUR','estimate','0.020','']);rows.append(['','','','','','Total without shell, wire, shipping, VAT and minimum quantities. USD 0.86, GBP 1.15 to EUR.','','','','','','%.2f'%tot,''])
with open('../tealight_v3.0_BOM.csv','w',newline='') as f:
    w=csv.writer(f);w.writerow(['References','Qty','Value','Package','Manufacturer part','Description','Supplier','Order number','Unit price','Currency','Price basis','EUR per candle','Fit']);w.writerows(rows)
print('total EUR %.2f'%tot,'parts',n,'lines',len(g))
