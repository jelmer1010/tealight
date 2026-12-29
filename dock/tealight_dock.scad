// Charging dock for 12 LED tealights v3.0: 4 wide, 3 deep
// Units: mm. Seen from above, the USB-C socket is at the front (-y). z = 0 is the floor under the candles.
// The front left candle is at 0,0. The sizes of the candle come from its own model, those of the board from board.scad.
//
// Parts to print:  tray and base. Both print as shown, without supports.
// Set "part" below, press F6 (render, one to two minutes) and export each part as STL.
// Assembly: see README.md in this folder.
include <../housing/tealight_housing.scad>
include <board.scad>

/* [Show or export] */
part = "dock"; // [dock, dock_exploded, dock_open, tray, base, strip, candle_inside]

/* [Dock] */
cols = 4;          // boards
rows = 3;          // candles on one board, don't change
usb_col = 1;       // the board with the USB socket: 0 is the left one
pitch = 40.5;      // between candles, fixed by the board
pocket_h = 5;      // depth of the pockets
skin = 1.4;        // floor under the candles
side = 1.6;        // wall around the outer pockets
corner = 4.5;      // radius of the corners; more would touch the corner of the last board

/* [LED, 3 mm] */
led_hole = 3.3;
led_flange = 4.6;  // room for the edge at the bottom of the LED
led_stop = 3.2;    // height where that edge stops; the LED then sticks out 2.4 mm

/* [Magnet] */
mag = [8, 2];      // diameter, thickness
mag_skin = 0.7;    // plastic above the magnet, also above the solder

/* [Screws, M3 x 8 for plastic] */
screw_l = 8;
screw_hole = 2.6;  // 2.5 to 2.7: the screw cuts its own thread

/* [Hidden] */
$fn = 96;
z0 = -skin;               // underside of the tray, top of the board
z1 = z0 - pcb_h;          // underside of the board
zf = -7.2;                // inside of the bottom
zb = zf - 1.2;            // outside of the bottom
po = R + dock_gap;        // radius of a pocket
ro = po + side;           // from the outer candles to the edge
usb_w = 13.5;             // room for the plug
gap = (pcb_x[1] + pitch + pcb_x[0]) / 2; // middle between two boards
c0 = 16.4;                // screws in the corners
screws = [[-c0, -c0], [pitch + gap, -c0], [2 * pitch + gap, -c0], [gap, 1.5 * pitch], [2 * pitch + gap, 1.5 * pitch], [-c0, 2 * pitch + c0], [3 * pitch + c0, 2 * pitch + c0]];
assert(abs((z0 + 3.0) - (rim + 0.6)) < 0.11, "Spring pins: change skin"); // pin 3.0 mm above the board, pressed in 0.6 mm

module strips() { for (i = [0 : cols - 1]) translate([pitch * i, 0]) children(); }
module cells() { strips() for (j = [0 : rows - 1]) translate([0, pitch * j]) children(); }
module at(list) { for (p = list) translate([p[0], p[1]]) children(); }
module box(w, h) { translate([-w / 2, -h / 2]) square([w, h]); }
module outline() {
    hull() for (x = [-ro + corner, pitch * (cols - 1) + ro - corner]) for (y = [-ro + corner, pitch * (rows - 1) + ro - corner]) translate([x, y]) circle(corner);
}
module slab(a, b) { translate([0, 0, a]) linear_extrude(b - a) children(); }
module plug() { translate([pitch * usb_col - usb_w / 2, -ro - 1]) square([usb_w, 1 + ro + pcb_y[0] - 0.3]); }

// ---- tray, built from flat slices from below to above
module led_room_below() { strips() at(pcb_leds) { circle(d = led_flange, $fn = 32); box(1.3, 6.4); } } // the leads spread out below the LED
module led_top() { strips() at(pcb_leds) circle(d = led_hole, $fn = 32); }
module led_marks() { cells() rotate(atan2(pcb_leds[2][1], pcb_leds[2][0])) translate([po, -0.6]) square([norm(pcb_leds[2]) - po, 1.2]); } // groove from the candle to its LED
module pilots() { at(screws) circle(d = screw_hole, $fn = 24); }
module pins(d) { strips() at(pcb_pins) circle(d = d, $fn = 20); }
module solder_room() {
    pins(3.2);
    strips() {
        at(pcb_leds) box(2.6, 7.4);
        at(pcb_wires) box(3.6, 3);
        for (x = [-4.32, 4.32]) for (y = [0.2, 4]) translate([pcb_usb[0] + x, pcb_usb[1] + y - 1]) box(2, 2.8);
    }
}
module tray() {
    slab(z0, -mag_skin) difference() { outline(); solder_room(); plug(); cells() translate([0, washer_y]) circle(d = mag[0] + 0.3, $fn = 48); led_room_below(); pilots(); }
    slab(-mag_skin, 0) difference() { outline(); pins(pogo_d + 0.4); led_room_below(); pilots(); }
    slab(0, led_stop) difference() { outline(); cells() circle(po); led_room_below(); pilots(); }
    slab(led_stop, pocket_h - 0.5) difference() { outline(); cells() circle(po); led_top(); pilots(); }
    slab(pocket_h - 0.5, pocket_h) difference() { offset(-0.4) outline(); cells() circle(po + 0.3); led_top(); led_marks(); }
    cells() dock_key();
}

// ---- base
module base_plan() { difference() { outline(); plug(); } }
module fins() strips() { // around the board, also against the push and pull of the plug
    translate([11, pcb_y[1] + 1.4]) box(5, 2.4);
    for (x = [-8.1, 9]) translate([x, (pcb_y[0] - 0.2 - po) / 2]) box(2.4, po + pcb_y[0] - 0.2 + 0.2);
    for (y = [28, 70]) { translate([pcb_x[0] - 1.4, y]) box(2.4, 5); translate([pcb_x[1] + 0.6, y]) box(0.8, 5); }
}
board_posts = [[0, 72.5], [3, 50.5], [3, 29.5], [3, 10], [13.5, -8.5]]; // below free places of the board
module base() {
    head = 3.6 - screw_l;  // the screw ends 3.6 mm above the floor under the candles
    difference() {
        union() {
            slab(zb, zb + 0.4) offset(-0.4) base_plan();
            slab(zb + 0.4, zf) base_plan();
            slab(zf, z0) difference() { outline(); offset(-side) outline(); plug(); }
            slab(zf, z1 - 0.1) strips() at(board_posts) circle(d = 4, $fn = 32);
            slab(zf, z0 - 0.2) intersection() { outline(); fins(); }
            slab(zf, -mag_skin - mag[1] - 0.05) cells() translate([0, washer_y]) circle(d = 7, $fn = 48);
            slab(zf, z0) intersection() { outline(); at(screws) circle(d = 8.4, $fn = 48); }
        }
        for (s = screws) translate([s[0], s[1], zb - 1]) {
            cylinder(d = 3.4, h = 20, $fn = 32);
            cylinder(d = 6.4, h = head - zb + 1, $fn = 48);
        }
    }
}

// ---- boards and parts, only for viewing and fit checks
module led3() { // red/green, three leads
    cylinder(d = 3.8, h = 1, $fn = 32); cylinder(d = 3, h = 3.7, $fn = 32); translate([0, 0, 3.7]) sphere(d = 3, $fn = 32);
}
module led3_leads() { translate([-0.25, -2.8, -0.5]) cube([0.5, 5.6, 0.5]); for (y = [-2.54, 0, 2.54]) translate([-0.25, y - 0.25, -6.5]) cube([0.5, 0.5, 6.4]); }
module strip_board() color("darkgreen") slab(z1, z0) difference() { translate([pcb_x[0], pcb_y[0]]) square([pcb_x[1] - pcb_x[0], pcb_y[1] - pcb_y[0]]); for (h = pcb_holes) translate([h[0], h[1]]) circle(h[2]); }
module strip_parts(usb) color("dimgray") for (p = concat(pcb_parts, usb ? pcb_usb_parts : [])) translate([p[0], p[1]]) slab(z1 - p[4], z1) box(p[2], p[3]);
module strip_pins(press) color("gold") at(pcb_pins) translate([0, 0, z0]) { cylinder(d = 2, h = 0.5, $fn = 24); cylinder(d = 1.5, h = 2, $fn = 24); cylinder(d = 0.9, h = 3 - press, $fn = 24); }
module magnets() color("silver") cells() translate([0, washer_y, -mag_skin - mag[1]]) cylinder(d = mag[0], h = mag[1], $fn = 48);
module links() for (i = [0 : cols - 2]) for (k = [0, 1]) color(k ? "black" : "red") translate([pitch * i + pcb_wires[2][0], pcb_wires[k][1], z1 - 1]) rotate([0, 90, 0]) cylinder(d = 1.8, h = pitch + pcb_wires[0][0] - pcb_wires[2][0], $fn = 16);
module electronics(press = 0) {
    strips() { strip_board(); strip_pins(press); at(pcb_leds) translate([0, 0, led_stop - 1]) { color("red") led3(); color("silver") led3_leads(); } }
    for (i = [0 : cols - 1]) translate([pitch * i, 0]) strip_parts(i == usb_col);
    magnets(); links();
}

if (part == "dock") { tray(); base(); electronics(); }
if (part == "dock_open") { base(); electronics(); }
if (part == "dock_exploded") { translate([0, 0, 25]) tray(); electronics(); translate([0, 0, -25]) base(); }
if (part == "strip") { // one board with everything on it, for tools/check.py
    strip_board(); strip_parts(true); strip_pins(0.6);
    at(pcb_leds) translate([0, 0, led_stop - 1]) { led3(); led3_leads(); }
}
if (part == "candle_inside") { board(); candle_washer(); battery(); }
if (part == "tray") translate([0, 0, skin]) tray();
if (part == "base") translate([0, 0, -zb]) base();
