"""How a candle rests on its two spring pins without magnets.
The pins stand a little higher than the contacts of a candle that lies on the floor, so the candle rests on the two pins and on the back of its rim."""
import math
PRESS, YPIN, YRIM = .4, -4.6, 19.2         # mm: extra height of the pins, their place, back of the rim
WEIGHT = dict(cell=10., shell=5.6, flame=1.3, board=2.2, wires=.4)  # grams. Cell: 9.6 g (Ufine 902030) to 10 g (EEMB LP902030)
total = sum(WEIGHT.values()); pins = total*YRIM/(YRIM-YPIN)
tilt = math.degrees(math.atan(PRESS/(YRIM-YPIN)))
print(f'candle {total:.1f} g, of which {pins:.1f} g on the pins: {pins/2:.1f} g on each')
print(f'a pin needs 30 g (15 to 45 g) to go down 0.7 mm, so the candle rests on the tips')
print(f'it leans {tilt:.1f} degrees to the back, that is {43.3*math.tan(math.radians(tilt)):.1f} mm at the tip of the flame')
b = 7.5*YRIM/(YRIM-YPIN); print(f'it stands firm: the middle of the weight may be up to {b:.1f} mm off to the side and {-YPIN} mm to the front')
# height of the pins (0.1), printed floor (0.1), printed rim (0.1), solder under the pin (0 to 0.1), each at its worst
print(f'extra height with all tolerances against us: {PRESS-.3:.1f} mm, still touching')
