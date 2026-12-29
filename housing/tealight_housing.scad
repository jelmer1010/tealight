// LED tealight v3.0 - housing for the 36 mm board and a 902030 battery
// Units: mm. Seen from above, the antenna points to +y and the notch in the board to -y.
// z = 0 is the table. Everything prints without supports.
//
// Parts to print:  shell (white), flame and flame_plug (translucent or natural)
// Optional:        dock_test, a small cup to try the index key and the contact positions
// Set "part" below, press F6 (render) and export each part as STL.
//
// Assembly:
//  1. Push the LED wires through the plug and through the top of the shell, from above.
//  2. Stick the steel washer under the board, in the printed ring. The magnet in the dock pulls on it.
//     Solder the LED wires to the board. Leave them long enough to fold flat above the battery.
//  3. Tape over the parts on the board, put the battery on it, wires in the groove under the top.
//  4. Line up the notch in the board with the key in the shell and press until it clicks.
//  5. Push the flame over the LED and the plug. A tiny drop of glue holds it.

/* [Show or export] */
part = "assembly"; // [assembly, cutaway, print_plate, shell, flame, flame_plug, dock_test]
show_inside = true; // board, battery and LED in the assembly view

/* [Body] */
outer_d = 39;      // same diameter as the IKEA tealight
wall = 1.2;        // three lines with a 0.4 mm nozzle
deck = 1.6;        // thickness of the top
rim = 1.0;         // the rim stands this far below the board contacts

/* [Board] */
pcb_d = 36;
pcb_t = 0.8;
parts_h = 1.9;     // tallest part is 1.45 mm, the rest is for insulation
notch_w = 2.0;     // notch in the board edge
notch_l = 1.5;
board_play = 0.05; // gap above the board
washer = [9, 3.2, 0.8];  // wide M3 steel washer (DIN 9021) under the board: outside, hole, thickness
washer_y = 1.8;
snap_bite = 0.25;  // how far the snaps reach under the board edge

/* [Battery] */
// Measure your own cell, including the protection board and tape!
batt_l = 30;
batt_w = 20;
batt_t = 9;
batt_side = 0.25;  // room on each side
batt_top = 1.0;    // room for swelling and for the LED wires

/* [Index groove, matches a key in the dock] */
idx_w = 3.0;
idx_h = 3.3;
idx_d = 0.7;

/* [Wick and flame] */
wick_d = 1.9;      // LED wires in heat-shrink tube
wick_gap = 1.5;    // visible wick below the flame
flame_h = 12;
flame_base_r = 3.3;
flame_max_r = 4.1;
flame_lean = 0.9;  // the tip leans over
led_room = [3.9, 3.2]; // 2835 LED is 3.5 x 2.8 mm
plug_t = 1.2;

/* [Dock test cup] */
dock_gap = 0.2;    // room around the candle
pogo_d = 1.5;      // hole for the spring contacts

/* [Hidden] */
$fn = 144;
e = 0.01;
R = outer_d / 2;
Ri = R - wall;
Rp = pcb_d / 2;
z_top = rim + pcb_t;               // top of the board
z_batt = z_top + parts_h;          // bottom of the battery
z_deck = z_batt + batt_t + batt_top; // underside of the top
body_h = z_deck + deck;
bx = batt_l / 2 + batt_side;
by = batt_w / 2 + batt_side;
contacts = [[-7.5, -4.6, 6], [7.5, -4.6, 6]]; // 5 V (left) and ground (right), seen from above
prog_pads = [for (i = [0 : 5]) [2.54 * i - 6.35, -13.5, 1.9, 1.1]]; // 5V, GND, DIO, CLK, RST, empty: width 1.9, length 1.9 + 1.1

// ---- checks
diag = norm([batt_l / 2, batt_w / 2]);
assert(diag + 0.1 <= Ri, str("Battery does not fit. Set outer_d to at least ", 2 * (diag + 0.1 + wall)));
assert(washer[2] + 0.1 <= rim, "Washer sticks out below the rim");
assert(Ri >= Rp + 0.15, "Board does not fit: increase outer_d");
echo(body_height = body_h, total_height = body_h + wick_gap + flame_h);
echo(longest_battery_at_this_width = 2 * sqrt(pow(Ri - 0.1, 2) - pow(batt_w / 2, 2)));

// ---- shell
module ring_block(x0, x1, y0, y1, z0) { // block from z0 up to the top, trimmed to the round wall
    intersection() {
        translate([x0, y0, z0]) cube([x1 - x0, y1 - y0, z_deck + 0.2 - z0]);
        cylinder(r = Ri + 0.3, h = body_h);
    }
}

module body_outside() {
    rotate_extrude()
        polygon([[0, 0], [R - 0.3, 0], [R, 0.3], [R, body_h - 2.4], [R - 0.12, body_h - 1.6],
                 [R - 0.5, body_h - 0.85], [R - 1.35, body_h], [0, body_h]]);
}

// Front and back only: the shell can go slightly oval, and the battery corners stay clear.
module snaps() {
    z1 = rim - 0.05;
    out = Ri + 0.2;
    tip = Rp - snap_bite;
    for (a = [75, 105, 240, 300])
        rotate([0, 0, a - 8]) rotate_extrude(angle = 16)
            polygon([[out, z1], [tip, z1], [tip, z1 - 0.2], [out, z1 - 0.2 - (Ri - tip) - 0.05]]);
}

module supports() {
    zs = z_top + board_play;
    // beside the antenna: board stop and battery stop
    for (s = [-1, 1]) {
        ring_block(s * 12 - 1.5, s * 12 + 1.5, by, R, zs);
        ring_block(s * 12.5 - 1.5, s * 12.5 + 1.5, -R, -by, z_batt + 2); // battery only
    }
    ring_block(bx, R, -2, 2, zs);
    ring_block(-R, -bx, -7, -4, zs);
    // front block: board stop, carries the index groove
    ring_block(-2.5, 2.5, -R, -15.2, zs);
    // key that enters the notch of the board
    key_r = notch_w / 2 - 0.2;
    intersection() {
        union() {
            translate([0, -(Rp - notch_l + notch_w / 2), 0]) cylinder(r = key_r, h = zs + 0.2);
            translate([-key_r, -R, 0]) cube([2 * key_r, R - (Rp - notch_l + notch_w / 2), zs + 0.2]);
        }
        cylinder(r = Ri + 0.3, h = body_h);
    }
}

module shell() {
    difference() {
        union() {
            difference() {
                body_outside();
                translate([0, 0, -1]) cylinder(r = Ri, h = z_deck + 1);
            }
            supports();
            snaps();
        }
        // index groove on the outside
        translate([-idx_w / 2, -R - 1, -1]) cube([idx_w, idx_d + 1, idx_h + 1]);
        // pocket for a small screwdriver, to lift the board out
        translate([Ri - 0.5, -3, -1]) cube([1.0, 6, z_top + 1]);
        // wick hole and a groove for the LED wires under the top
        translate([0, 0, z_deck - 1]) cylinder(d = wick_d + 0.2, h = deck + 2);
        translate([-1.2, -12.5, z_deck - e]) cube([2.4, 12.5 + 1.2, 0.8]);
    }
}

// ---- flame
function flame_r(t) = t < 0.3
    ? flame_base_r + (flame_max_r - flame_base_r) * sin(300 * t)
    : max(0.35, flame_max_r * pow(cos(90 * (t - 0.3) / 0.7), 0.85));
function flame_lobe(t, a) = 1 + 0.05 * sin(180 * t) * cos(3 * a + 150 * t);
flame_n = 60; // points around
flame_m = 48; // layers
flame_pts = concat(
    [for (i = [0 : flame_m]) for (k = [0 : flame_n - 1])
        let (t = i / flame_m, a = 360 * k / flame_n, r = flame_r(t) * flame_lobe(t, a))
        [r * cos(a) + flame_lean * t * t, r * sin(a), flame_h * t]],
    [[0, 0, 0], [flame_lean, 0, flame_h]]);
flame_faces = concat(
    [for (i = [0 : flame_m - 1]) for (k = [0 : flame_n - 1])
        [i * flame_n + k, (i + 1) * flame_n + k, (i + 1) * flame_n + (k + 1) % flame_n]],
    [for (i = [0 : flame_m - 1]) for (k = [0 : flame_n - 1])
        [i * flame_n + k, (i + 1) * flame_n + (k + 1) % flame_n, i * flame_n + (k + 1) % flame_n]],
    [for (k = [0 : flame_n - 1]) [(flame_m + 1) * flame_n, k, (k + 1) % flame_n]],
    [for (k = [0 : flame_n - 1]) [(flame_m + 1) * flame_n + 1, flame_m * flame_n + (k + 1) % flame_n, flame_m * flame_n + k]]);

module flame() {
    difference() {
        polyhedron(points = flame_pts, faces = flame_faces, convexity = 4);
        translate([-led_room[0] / 2, -led_room[1] / 2, -1]) cube([led_room[0], led_room[1], 1 + plug_t + 1.8]);
        // sloped roof, so it prints without support
        translate([0, 0, plug_t + 1.8 - e]) linear_extrude(height = 2.6, scale = 0.12)
            square(led_room, center = true);
    }
}

module flame_plug() { // closes the flame under the LED, slides over the wick
    difference() {
        translate([-led_room[0] / 2 + 0.1, -led_room[1] / 2 + 0.1, 0]) cube([led_room[0] - 0.2, led_room[1] - 0.2, plug_t]);
        translate([0, 0, -1]) cylinder(d = wick_d + 0.1, h = plug_t + 2);
    }
}

// ---- dock: subtract dock_pocket() from your own dock, then add dock_key()
module dock_pocket(depth = 5) { cylinder(r = R + dock_gap, h = depth); }
module dock_key() {
    translate([-idx_w / 2 + 0.2, -R - dock_gap - 0.5, 0])
        cube([idx_w - 0.4, dock_gap + 0.5 + idx_d - 0.15, idx_h - 0.3]);
}
module dock_test() {
    floor_t = 2.4;
    difference() {
        cylinder(r = R + dock_gap + 1.6, h = floor_t + 5);
        translate([0, 0, floor_t]) dock_pocket(6);
        for (c = contacts) translate([c[0], c[1], -1]) cylinder(d = pogo_d, h = floor_t + 2);
    }
    translate([0, 0, floor_t]) dock_key();
}

// ---- board, battery and LED, only for viewing and fit checks
board_parts = [ // x, y, length, width, height
    [-10.6,-8.9,2.8,2.9,1.45], [-13.9,-5.4,1.25,2,1.35], [-9.6,-11.75,1.6,0.8,0.9], [6.9,-5.8,2,1.25,1.35],
    [5,-2.1,2,3,0.8], [8.8,-2.1,2,2.5,1.2], [7.1,1.2,2,1.25,1.35], [1.8,-1.2,1.6,0.8,0.9], [1.8,-2.9,1.6,0.8,0.9],
    [-4.8,2.6,4,4,0.9], [-9.5,-0.9,2.5,2,1.2], [-6.2,-1.7,0.8,1.6,0.9], [-12.9,-0.9,0.8,1.6,0.9], [-8.6,1.2,1,0.5,0.55],
    [-4.5,-1.1,0.5,1,0.55], [-3.5,-1.1,0.5,1,0.55], [-2.2,8.4,1.6,0.8,0.9], [-2.9,6.95,1,0.5,0.55], [-2.9,5.7,1,0.5,0.55],
    [-11.2,6.3,1.6,0.8,0.9], [-8.5,6.3,1,0.5,0.55], [-6.15,5.7,1,0.5,0.55], [1,4,3.2,2.5,0.9], [-4.6,6.15,0.5,1,0.55],
    [-5.85,6.95,1,0.5,0.55], [-4.6,7.75,0.5,1,0.55], [-4.6,9.35,0.5,1,0.55], [12.5,-4.6,0.8,1.6,0.9], [12.5,-1.2,0.8,1.6,0.9],
    [5.6,3.8,1,0.5,0.55], [-14.9,-1.3,0.8,1.6,0.9], [-14.9,2,0.8,1.6,0.9], [9.4,-9.9,2.9,2.5,1.12], [12.7,-8.3,1.6,0.8,0.9],
    [6.1,-9.4,1.6,0.8,0.9], [0,-7.3,2.9,2.5,1.12], [-1.7,-10,1.6,0.8,0.9], [1.7,-10,1.6,0.8,0.9]];
module board() {
    translate([0, 0, rim]) difference() {
        cylinder(d = pcb_d, h = pcb_t);
        translate([0, -(Rp - notch_l + notch_w / 2), -1]) cylinder(d = notch_w, h = 3);
        translate([-notch_w / 2, -Rp - 1, -1]) cube([notch_w, notch_l - notch_w / 2 + 1, 3]);
    }
}
module board_components() {
    for (p = board_parts) translate([p[0] - p[2] / 2, p[1] - p[3] / 2, z_top]) cube([p[2], p[3], p[4]]);
    for (x = [-7.8, -5, 5, 7.8]) translate([x - 1, -15.1, z_top]) cube([2, 2.2, 1.5]); // soldered wires
}
module candle_washer() {
    translate([0, washer_y, rim - 0.1 - washer[2]]) difference() {
        cylinder(d = washer[0], h = washer[2]);
        translate([0, 0, -1]) cylinder(d = washer[1], h = washer[2] + 2);
    }
}
module battery() { translate([-batt_l / 2, -batt_w / 2, z_batt]) cube([batt_l, batt_w, batt_t]); }
module led_and_wick() {
    translate([-1.75, -1.4, body_h + wick_gap + plug_t]) cube([3.5, 2.8, 0.8]);
    translate([0, 0, z_deck + 0.2]) cylinder(d = wick_d, h = deck - 0.2 + wick_gap + plug_t);
}

module assembly() {
    color("ivory") shell();
    translate([0, 0, body_h + wick_gap]) { color("orange", 0.8) flame(); color("white") flame_plug(); }
    if (show_inside) {
        color("darkgreen") board();
        color("lightgray") candle_washer();
        color("dimgray") board_components();
        color("silver") battery();
        color("black") led_and_wick();
    }
}

if (part == "assembly") assembly();
if (part == "cutaway") difference() { assembly(); translate([0, -50, -1]) cube([50, 100, 60]); }
if (part == "shell") translate([0, 0, body_h]) rotate([180, 0, 0]) shell(); // printed upside down
if (part == "flame") flame();
if (part == "flame_plug") flame_plug();
if (part == "dock_test") dock_test();
if (part == "print_plate") {
    translate([0, 0, body_h]) rotate([180, 0, 0]) shell();
    translate([R + 12, 6, 0]) flame();
    translate([R + 12, -8, 0]) flame_plug();
}
