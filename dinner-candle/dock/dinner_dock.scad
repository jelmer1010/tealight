// Charging dock for up to 12 dinner candles
// Units: mm. Seen from above, the USB-C socket is at the back (+y). z = 0 is the floor under the candles, the front left candle is at 0,0.
// The sizes of the candle come from its own model, those of the board from board.scad.
//
// Parts to print:  tray and base. Both print as shown, without supports.
// Set "part" below, press F6 (render) and export each part as STL. Assembly: see README.md in the folder above
include <../housing/dinner_candle.scad>
include <board.scad>

/* [Show or export] */
part = "dock"; // [dock, dock_open, tray, base, board]

/* [Dock] */
socket_h = 18;     // how deep a candle stands in the dock
play = 0.2;        // room around the foot
skin_t = 1.6;      // floor under the candles
press = 0.4;       // the spring pins stand this much higher than the contacts of a candle on the floor
cover = 0.7;       // plastic above the solder on the board
edge = 16.5;       // from the outer candles to the outside
wall_t = 1.6;      // wall of the base
corner = 4.5;       // more would touch the corner of the board

/* [LED, 3 mm] */
led_hole = 3.3;
led_flange = 4.6;  // room for the edge at the bottom of the LED
led_out = 1.8;     // the edge stops this far below the top; the LED then sticks out 2.4 mm. Its legs must be 20 mm or longer

/* [Hidden] */
$fn = 96;
z0 = -skin_t;             // underside of the tray, top of the board
z1 = z0 - pcb_h;          // underside of the board
zf = -7.2;                // inside of the bottom
zb = zf - 1.2;            // outside of the bottom
po = Rf + play;           // radius of a socket
led_stop = socket_h - led_out;
usb_w = 13.5;             // room for the plug
corner_screws = [[-9.6, -9.6], [-9.6, pitch * (rows - 1) + 9.6]]; // beside the board
assert(abs((z0 + 3.0) - (rim + press)) < 0.01, "Spring pins: change skin_t"); // the pins are 3.0 mm high

module cells() { for (i = [0 : cols - 1]) for (j = [0 : rows - 1]) translate([pitch * i, pitch * j, 0]) children(); }
module at(list) { for (p = list) translate([p[0], p[1]]) children(); }
module box(w, h) { translate([-w / 2, -h / 2]) square([w, h]); }
module outline() { hull() for (x = [-edge + corner, pitch * (cols - 1) + edge - corner]) for (y = [-edge + corner, pitch * (rows - 1) + edge - corner]) translate([x, y]) circle(corner); }
module slab(a, b) { translate([0, 0, a]) linear_extrude(b - a) children(); }
module plug() { translate([pcb_usb[0] - usb_w / 2, pcb_y[1] + 0.3]) square([usb_w, 20]); }

// ---- tray, built from flat slices from below to above
module leds_below() { at(pcb_leds) { circle(d = led_flange, $fn = 32); box(1.3, 6.4); } } // the legs spread out below the LED
module led_marks() { at(pcb_leds) rotate(135) translate([1, -0.6]) square([norm([10.5, 10.5]) - po, 1.2]); } // from the light to its candle
module pilots() { at(concat(pcb_screws, corner_screws)) circle(d = 2.6, $fn = 24); }
module pins(d) { at(pcb_pins) circle(d = d, $fn = 20); }
module solder_room() {
    pins(3.2); at(pcb_leds) box(2.6, 7.4);
    for (x = [-4.32, 4.32]) for (y = [0.8, -3]) translate([pcb_usb[0] + x, pcb_usb[1] + y]) box(2, 2.8);
}
module tray() {
    slab(z0, -cover) difference() { outline(); solder_room(); plug(); leds_below(); pilots(); }
    slab(-cover, 0) difference() { outline(); pins(1.9); leds_below(); pilots(); }
    slab(0, 4.5) difference() { outline(); cells() circle(po); leds_below(); pilots(); }
    slab(4.5, led_stop) difference() { outline(); cells() circle(po); leds_below(); }
    slab(led_stop, socket_h - 0.8) difference() { outline(); cells() circle(po); at(pcb_leds) circle(d = led_hole, $fn = 32); }
    for (k = [0, 1]) slab(socket_h - 0.8 + 0.4 * k, socket_h - 0.4 + 0.4 * k) difference() { offset(-0.4 - 0.4 * k) outline(); cells() circle(po + 0.3 + 0.3 * k); at(pcb_leds) circle(d = led_hole, $fn = 32); if (k) led_marks(); } // bevelled edges
    cells() translate([-idx_w / 2 + 0.2, -po - 0.5, 0]) cube([idx_w - 0.4, 0.5 + play + idx_d - 0.15, idx_h - 0.3]); // keys: a candle fits in one position only
}

// ---- base
posts = [for (i = [0 : cols - 1]) for (y = [14, 42]) [pitch * i, y]]; // below free places of the board, next to the pins
module base_plan() { difference() { outline(); plug(); } }
module base() {
    head = 3.6 - 8;  // M3 x 8: the screw ends 3.6 mm above the floor under the candles
    difference() {
        union() {
            slab(zb, zb + 0.4) offset(-0.4) base_plan();
            slab(zb + 0.4, zf) base_plan();
            slab(zf, z0) difference() { outline(); offset(-wall_t) outline(); plug(); }
            slab(zf, z1 - 0.1) at(posts) circle(d = 4, $fn = 32);
            slab(zf, z1 - 0.05) at(pcb_screws) circle(d = 8.4, $fn = 48); // the screws clamp the board between base and tray
            slab(zf, z0) at(corner_screws) circle(d = 8.4, $fn = 48);
        }
        for (s = concat(pcb_screws, corner_screws)) translate([s[0], s[1], zb - 1]) {
            cylinder(d = 3.4, h = 20, $fn = 32);
            cylinder(d = 6.4, h = head - zb + 1, $fn = 48);
        }
    }
}

// ---- board and parts, only for viewing and fit checks
module led3() { cylinder(d = 3.8, h = 1, $fn = 32); cylinder(d = 3, h = 3.7, $fn = 32); translate([0, 0, 3.7]) sphere(d = 3, $fn = 32); }
module led3_legs() { translate([-0.25, -2.8, -0.5]) cube([0.5, 5.6, 0.5]); for (y = [-2.54, 0, 2.54]) translate([-0.25, y - 0.25, z1 - 1 - led_stop + 1]) cube([0.5, 0.5, led_stop - 1 - z1 + 0.6]); }
module dock_board() {
    slab(z1, z0) difference() { translate([pcb_x[0], pcb_y[0]]) square([pcb_x[1] - pcb_x[0], pcb_y[1] - pcb_y[0]]); at(pcb_screws) circle(d = 3.4, $fn = 32); }
    for (p = pcb_parts) translate([p[0], p[1]]) slab(z1 - p[4], z1) box(p[2], p[3]);
    at(pcb_pins) translate([0, 0, z0]) { cylinder(d = 2, h = 0.5, $fn = 24); cylinder(d = 1.5, h = 2, $fn = 24); cylinder(d = 0.9, h = 3, $fn = 24); }
    at(pcb_leds) translate([0, 0, led_stop - 1]) { led3(); led3_legs(); }
}
if (part == "dock") { tray(); base(); dock_board(); }
if (part == "dock_open") { base(); dock_board(); }
if (part == "tray") translate([0, 0, skin_t]) tray();
if (part == "base") translate([0, 0, -zb]) base();
if (part == "board") dock_board();
