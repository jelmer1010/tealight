// Dinner candle for the 14 x 44 mm board and a protected 14500 cell
// Units: mm. z = 0 is the bottom of the foot. The front is -y: groove in the foot, parts of the board. Everything prints without supports.
//
// Three looks: straight, taper and twist. The inside is the same for all of them.
// Parts to print:  shell, foot and wick_ring in a filament that looks like wax, seat and cradle in any filament,
//                  flame and flame_plug of the tealight (translucent). Print "sample" first, to compare filaments.
// Set "part" and "look" below, press F6 (render) and export each part as STL. Assembly: see README.md in the folder above
use <../../tealight/housing/tealight_housing.scad>
include <board.scad>

/* [Show or export] */
part = "assembly"; // [assembly, cutaway, shell, foot, seat, cradle, wick_ring, flame, flame_plug, sample, contact_board, electronics]
look = "twist";    // [straight, taper, twist]

/* [Candle] */
// Without the flame. The shell is 2 mm shorter: check the height of your printer. 180 or more; straight can be 180, the others look best at 208
candle_h = look == "straight" ? 190 : 208;
foot_d = 21.6;     // a candlestick has a hole of about 22 mm
foot_h = 19;       // the part that goes into the candlestick
bore = 15.2;       // inside of the tube; the cell is up to 14.6 mm

/* [Cell] */
cell_d = 14.6;     // protected 14500: 14.2 to 14.6 mm
cell_l = 53.5;     // 52 to 53.5 mm
foam = 2;          // room above the longest cell, for a 4 mm piece of soft foam

/* [Wires] */
groove_w = 2.2;    // for two wires of 0.8 mm next to each other
groove_d = 0.8;

/* [Hidden] */
$fn = 128;
e = 0.01;
Rb = bore / 2; Rs = 9.3; Rf = foot_d / 2; // inside, part of the shell in the foot, foot
rim = 1.0;                         // the contacts lie this far above the floor, like in the tealight
cb_t = 0.8; cb_r = 9.3;            // contact board in the foot
pin = 7.5;                         // contacts: 5 V at y = 7.5 (back), ground at y = -7.5 (front)
z_seat = rim + cb_t;               // top of the contact board
z_cell = z_seat + 7;               // bottom of the cell
z_shell = z_seat + 0.15;           // lower end of the shell
z_deck = 176.6;                    // end of the funnel. The board sits below it, at the same height in every candle
z_pool = candle_h - 1.8;           // floor of the recess for the wick ring
funnel = 4;                        // leads the LED to the hole
z_cone = z_deck - funnel;
cr_top = z_cone - 0.2;             // cradle
cr_bot = z_cell + cell_l + foam;
z_board = cr_top - 2.4;            // upper edge of the board
cr_r = Rb - 0.25; cr_flat = 5.2; cr_in = 6.1;
hole = 5.4;                        // the LED (3.5 x 2.8) and the plug of the flame (3.7 x 3.0) pass through
pool_d = 6.8;                      // recess around the wick
wick_d = 1.9; wick_gap = 3; plug_t = 1.2;
screw_z = 5.3;                     // below the cell, so a screw can never touch it
idx_w = 3.0; idx_h = 3.3; idx_d = 0.7; // groove in the foot, the same as the tealight's
assert(cr_bot + 5 < z_board - bd_l, "No room between cell and board"); assert(candle_h >= 180, "Candle too short");
assert(norm([bd_w / 2, bd_t / 2]) + 0.3 < Rb, "Board does not fit");

// ---- the looks, after the candles in the shops: straight, tapered (narrower at the top) and twisted (four strands)
strands = 4; twist_pitch = 58;     // one turn in 58 mm
z_in = z_cone - 0.6;               // up to here the board needs the room, above it the candle may become narrow
function smooth(t) = let (u = min(1, max(0, t))) u * u * (3 - 2 * u);
function edge_r(z, r, w) = let (d = max(0, z - candle_h + w)) r - w + sqrt(max(0, w * w - d * d)); // rounded edge at the top
function taper_r(z) = 11.4 - 4.4 * pow((z - foot_h) / (208 - foot_h), 3.6);
function twist_r(z, a) = let (up = smooth((z - z_in) / 24), neck = smooth((z - z_in - 22) / 4)) (9.4 - 3.2 * up + (1.9 - 0.7 * up) * abs(cos(strands / 2 * a))) * (1 - neck) + 5.4 * neck;
function look_r(z, a) = let (b = smooth((z - foot_h) / 5)) look == "taper" ? edge_r(z, Rf + (taper_r(z) - Rf) * b, 2.8) : look == "twist" ? edge_r(z, Rf + (twist_r(z, a) - Rf) * b, 1.4) : edge_r(z, Rf, 2.5);
function look_a(z) = look == "twist" ? -360 * (z - foot_h) / twist_pitch : 0;
module outside() { // solid candle above the foot
    n = 96; top = look == "taper" ? 2.8 : look == "twist" ? 1.4 : 2.5; h = candle_h - foot_h - top; k = look == "straight" ? 1 : 110;
    zs = concat([for (i = [0 : k]) h * i / k], [for (a = [15 : 15 : 90]) h + top * sin(a)]); m = len(zs);
    pts = concat([for (z = zs) for (k = [0 : n - 1]) let (a = 360 * k / n, r = look_r(z + foot_h, a), w = a + look_a(z + foot_h)) [r * cos(w), r * sin(w), z + foot_h]], [[0, 0, foot_h], [0, 0, candle_h]]);
    faces = concat([for (i = [0 : m - 2]) for (k = [0 : n - 1]) for (h = [0, 1]) let (q = (k + 1) % n) h ? [i * n + k, (i + 1) * n + k, (i + 1) * n + q] : [i * n + k, (i + 1) * n + q, i * n + q]],
        [for (k = [0 : n - 1]) [m * n, k, (k + 1) % n]], [for (k = [0 : n - 1]) [m * n + 1, (m - 1) * n + (k + 1) % n, (m - 1) * n + k]]);
    polyhedron(points = pts, faces = faces, convexity = 6);
}

module front(w, d, z0, z1, r) { translate([-w / 2, -r - 1, z0]) cube([w, d + 1, z1 - z0]); } // block at the front, from r + 1 to r - d

// ---- shell: the part in the foot, a cone that centres it on the foot, and the candle
rj = Rf - 0.02;                    // a hair inside the candle above it: two circles of the same size leave slivers in the STL file
module spigot() rotate_extrude() polygon([[0, z_shell], [Rs - 0.3, z_shell], [Rs, z_shell + 0.3], [Rs, foot_h - (rj - Rs) - 0.02], [rj, foot_h - 0.02], [rj, foot_h + e], [0, foot_h + e]]);
module shell() difference() {
    union() { spigot(); outside(); }
    translate([0, 0, z_shell - 1]) cylinder(r = Rb, h = z_cone - z_shell + 1);
    translate([0, 0, z_cone - e]) cylinder(r1 = Rb, r2 = Rb - funnel, h = funnel + e);
    translate([0, 0, z_deck - e]) cylinder(d1 = 2 * (Rb - funnel), d2 = hole, h = 1);
    translate([0, 0, z_deck]) cylinder(d = hole, h = 100);
    translate([0, 0, z_pool]) cylinder(d = pool_d, h = 10);
    translate([-groove_w / 2, -Rb - groove_d, z_shell - 1]) cube([groove_w, Rb, z_cone - z_shell + 1]);
    for (s = [-1, 1]) translate([0, 0, screw_z]) rotate([0, 90 * s, 0]) cylinder(d = 2.3, h = 20, $fn = 24);
}

// ---- foot, holds the contact board
module foot() {
    difference() {
        rotate_extrude() polygon([[8.9, 0], [Rf - 0.3, 0], [Rf, 0.3], [Rf, foot_h - 0.2], [Rf - 0.2, foot_h - 0.25], [Rs + 0.1, foot_h - 0.2 - (Rf - Rs - 0.1)], [Rs + 0.1, rim], [8.6, rim], [8.6, 0.6]]);
        front(idx_w, idx_d, -1, idx_h, Rf);
        for (s = [-1, 1]) translate([0, 0, screw_z]) rotate([0, 90 * s, 0]) {
            cylinder(d = 2.3, h = 20, $fn = 24);
            translate([0, 0, Rf - 1.1]) cylinder(d1 = 2.2, d2 = 4.2, h = 1.1, $fn = 32);
            translate([0, 0, Rf - e]) cylinder(d = 4.2, h = 2, $fn = 32);
        }
    }
    translate([Rs - 1, -1, rim - e]) cube([1.2, 2, 0.7]); // fits the notch in the contact board
}
module seat() difference() { // carries the cell and takes the two screws
    translate([0, 0, z_seat]) cylinder(r = Rb - 0.15, h = z_cell - z_seat);
    translate([0, 0, z_seat - 1]) cylinder(r = 5, h = 20);
    translate([-1.4, -Rb, z_seat - 1]) cube([2.8, Rb, 20]);
    for (s = [-1, 1]) translate([0, 0, screw_z]) rotate([0, 90 * s, 0]) cylinder(d = 1.6, h = 20, $fn = 24);
}

// ---- cradle: the board lies on its edges, tape holds it. It also keeps the board at the top
module cr_slab(a, b) { translate([0, 0, a]) linear_extrude(b - a) children(); }
module cr_out(top) { intersection() { circle(cr_r); translate([-10, top]) square([20, cr_flat - top]); } }
module cradle() {
    b = bd_t / 2 + 0.05; zb = z_board - bd_l - 0.2; // back of the board, lower edge
    difference() {
        union() {
            cr_slab(cr_bot, cr_top) difference() { cr_out(b); translate([-cr_in, -1]) square([2 * cr_in, 1 + cr_flat - 1.2]); }
            cr_slab(zb - 1.6, zb) cr_out(-bd_t / 2);                           // stop under the board
            for (z = [cr_bot, (cr_bot + zb) / 2, cr_top - 1.4]) cr_slab(z, z + 1.4) cr_out(b); // ribs
            for (s = [-1, 1]) intersection() {                                 // lips over the upper corners of the board
                cr_slab(z_board - 0.7, cr_top) cr_out(-bd_t / 2 - 1.3);
                translate([s > 0 ? 5.3 : -7.5, -5, z_board - 1]) cube([2.2, 10, 10]);
            }
        }
        for (s = [-1, 1]) translate([s > 0 ? 5 : -8, -bd_t / 2 - 0.15, z_board - 5]) cube([3, bd_t + 0.2, 5.1]); // the board slides in under the lips
        translate([-4.6, -10, z_board - bd_ant - 0.5]) cube([9.2, 30, bd_ant + 0.6]); // no plastic behind the antenna
        for (z = [cr_bot - e, (cr_bot + zb) / 2 - e, zb - 1.7]) translate([-3.2, -5, z]) cube([6.4, 5 + 2.6, 1.8]); // wires
    }
}
module wick_ring() difference() { // closes the hole around the wick; the slot lets it slide on from the side
    union() { cylinder(d1 = hole - 0.4, d2 = hole - 0.1, h = 1.7); translate([0, 0, 1.6]) cylinder(d1 = pool_d - 0.3, d2 = pool_d - 1.5, h = 1.4); }
    translate([0, 0, -1]) cylinder(d = wick_d + 0.1, h = 10, $fn = 32);
    translate([0, -0.8, -1]) cube([10, 1.6, 10]);
}

// ---- everything else, for viewing and checks
module contact_board() translate([0, 0, rim]) difference() { cylinder(r = cb_r, h = cb_t); translate([cb_r - 1.1, -1.2, -1]) cube([3, 2.4, 3]); translate([-cb_r - 5, -5, -1]) cube([5 + cb_r - 8.4, 10, 3]); } // flat where it was snapped off
module board_plate() translate([-bd_w / 2, -bd_t / 2, z_board - bd_l]) cube([bd_w, bd_t, bd_l]);
module board_things() for (p = bd_parts) translate([p[0] - p[2] / 2, -bd_t / 2 - p[4], z_board - p[1] - p[3] / 2]) cube([p[2], p[4], p[3]]);
module cell() translate([0, 0, z_cell]) cylinder(d = cell_d, h = cell_l);
module foam_pad() translate([0, 0, z_cell + cell_l]) cylinder(d = 13, h = foam);
module wire(l, d = 0.8) for (i = [0 : len(l) - 2]) hull() for (k = [0, 1]) translate(l[i + k]) sphere(d = d, $fn = 12);
yg = -Rb - groove_d + 0.45; // wires in the groove
module dock_wires(i) { // 0: 5 V, 1: ground
    s = i ? 0.45 : -0.45; p = bd_dock[i];
    wire([[i ? 2.8 : -2.8, 0, z_seat + 1], [s, -4.5, z_seat + 1.5], [s, yg, z_seat + 3], [s, yg, cr_bot + 3], [p[0], -2.2, z_board - bd_l - 8], [p[0], -bd_t / 2 - 0.8, z_board - bd_l - 1], [p[0], -bd_t / 2 - 0.8, z_board - p[1]]]);
}
module cell_wire() { p = bd_bat[0]; wire([[0, 0, z_cell + cell_l + 0.9], [1.6, -1.5, cr_bot + 3], [p[0], -2.2, z_board - bd_l - 8], [p[0], -bd_t / 2 - 0.8, z_board - bd_l - 1], [p[0], -bd_t / 2 - 0.8, z_board - p[1]]]); }
module led_wires(i) { s = i ? 0.45 : -0.45; p = bd_led[i]; wire([[p[0], -bd_t / 2 - 0.8, z_board - p[1]], [s, yg, z_board - p[1] + 0.5], [s, yg, z_board - 0.5], [s, -4.5, z_cone + 1.2], [s, 0, z_deck], [s, 0, candle_h + wick_gap]], 0.7); }
module led() translate([-1.75, -1.4, candle_h + wick_gap + plug_t]) cube([3.5, 2.8, 0.8]);
module wick() translate([0, 0, z_deck - 1]) cylinder(d = wick_d, h = candle_h - z_deck + 1 + wick_gap + plug_t);
module electronics() { board_plate(); board_things(); cell(); for (i = [0, 1]) { dock_wires(i); led_wires(i); } cell_wire(); led(); wick(); }

module assembly() {
    color("ivory") { foot(); shell(); }
    color("gray") { seat(); cradle(); } color("ivory") translate([0, 0, z_pool - 1.6]) wick_ring();
    color("darkgreen") { board_plate(); contact_board(); } color("dimgray") board_things(); color("steelblue") cell(); color("pink") foam_pad();
    color("red") { dock_wires(0); cell_wire(); led_wires(0); } color("black") { dock_wires(1); led_wires(1); wick(); } color("white") led();
    translate([0, 0, candle_h + wick_gap]) { color("orange", 0.8) flame(); color("white") flame_plug(); }
}
if (part == "assembly") assembly();
if (part == "cutaway") difference() { assembly(); translate([0, -50, -1]) cube([50, 50, 400]); }
if (part == "shell") translate([0, 0, -z_shell]) shell();                          // stands on the end that goes into the foot, with a brim
if (part == "foot") foot();
if (part == "seat") translate([0, 0, -z_seat]) seat();
if (part == "cradle") translate([0, 0, cr_flat]) rotate([-90, 0, 0]) translate([0, 0, -cr_bot]) cradle(); // lies on its flat back
if (part == "wick_ring") translate([0, 0, 3]) rotate([180, 0, 0]) wick_ring();
if (part == "flame") flame();
if (part == "flame_plug") flame_plug();
if (part == "sample") translate([0, 0, -60]) intersection() { shell(); translate([0, 0, 60]) cylinder(r = 30, h = 35); } // a slice of the candle, to compare filaments
if (part == "contact_board") contact_board();
if (part == "electronics") electronics();
if (part == "fit_board") { board_plate(); board_things(); } // these three are only for tools/check.py
if (part == "fit_wires") { for (i = [0, 1]) { dock_wires(i); led_wires(i); } cell_wire(); wick(); }
if (part == "fit_led") led();
echo(sizes = [["z_shell", z_shell], ["z_seat", z_seat], ["z_cell", z_cell], ["cell_l", cell_l], ["cell_d", cell_d], ["cr_bot", cr_bot], ["cr_flat", cr_flat], ["z_pool", z_pool], ["candle_h", candle_h], ["Rf", Rf], ["pin", pin], ["hole", hole], ["wick_gap", wick_gap]]);
