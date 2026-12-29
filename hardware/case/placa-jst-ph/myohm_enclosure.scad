// Myohm v2 mainboard enclosure — two printable parts, two M2 screws.
//
// Frame: x = KiCad x - 127.4, y = -(KiCad y - 45.1). The board spans
// x 0..39, y -33.4..0; its north edge (USB-C, button, battery connector)
// is y = 0. z = 0 is the outside of the base. The PCB bottom rests at z = floor_t.
//
// Render one part:  openscad -D 'part="base"' -o base.stl myohm_enclosure.scad
// Parts: "base", "lid", "assembly" (preview), "print" (both, laid out to print).

part = "assembly";

/* [Board] */
pcb_w = 39.0;
pcb_h = 33.4;
pcb_r = 2.0;
pcb_t = 1.6;

/* [Fit] */
clr      = 0.30;  // board edge to inner wall
wall     = 1.6;
lid_t    = 1.2;
inner_up = 6.0;   // free height above the PCB (JST CN2 is 5.5)

/* [Magnetic connector CN1] */
pogo_c      = [27.6, -13.95];
pogo_flange = [21.0, 7.0];    // stadium at the mating face
pogo_face   = 4.1;            // mating face below the PCB bottom
base_floor  = 1.2;            // base thickness under the PCB
pogo_clr    = 0.25;
pogo_chamf  = 0.3;            // small edge break on the cutout

/* [Edge parts] */
usb_x        = 15.68;   // J1 centre
usb_z        = 1.68;    // receptacle centre above PCB top
usb_plug     = [12.6, 6.8];  // cable overmould that must reach the receptacle
btn_x        = 26.1;    // SW1 actuator centre
btn_z        = 0.96;    // above PCB top
btn_protrude = 0.24;    // actuator beyond the board edge
btn_gap      = 0.10;    // nub to actuator at rest
btn_w        = 5.0;
btn_slot     = 0.6;
btn_t        = 1.1;     // flexing tab thickness

/* [LED D1] */
led_xy   = [7.35, -31.55];
led_mode = "side";      // "side" (window in the south wall), "hole" (1.6 mm in the lid), "skin" (0.4 mm lid skin)
led_win  = [3.0, 1.8];  // side window width x height above the PCB top
led_top  = 1.1;         // LED top above PCB top

/* [Battery] */
bat_pocket = [22.0, 20.4];   // inner size; e.g. 4×20×20 mm LiPo
bat_c      = [20.8, -20.9];
bat_wall_h = 2.0;            // locating walls hanging from the lid

/* [Screws] */
holes      = [[4.0, -3.9], [35.0, -29.4]];
screw_clr  = 2.4;
head_d     = 4.2;   // M2 countersunk (DIN 965) head, flush with the base
boss_d     = 4.8;
pilot_d    = 1.8;   // M2 self-tapping; use 3.2 for an M2 heat-set insert

/* [Programming] */
tc2030_access = false;   // not needed by end users
tc2030_c      = [5.15, -18.25];
tc2030_hole   = [5.2, 9.2];

/* [Edges] */
lid_chamf  = 0.8;
base_chamf = 0.5;

/* [Logo] */
logo         = true;
logo_w       = 26;
logo_depth   = 0.45;
logo_c       = [19.5, -15.0];

$fn = 64;
eps = 0.01;

floor_t  = base_floor;
pogo_proud = pogo_face - base_floor;   // how far the magnetic connector stands out
split_z  = floor_t + pcb_t;              // PCB top = parting plane
top_z    = split_z + inner_up + lid_t;
out_r    = pcb_r + clr + wall;

// ---------- helpers ----------
module rrect(size, r, c=[0,0]) {
    translate(c) offset(r) offset(-r) square(size, center=true);
}
module board_outline(grow=0) {
    translate([pcb_w/2, -pcb_h/2]) rrect([pcb_w + 2*grow, pcb_h + 2*grow], pcb_r + grow);
}
module stadium(size) {
    hull() for (s = [-1, 1]) translate([s*(size[0]-size[1])/2, 0]) circle(d=size[1]);
}

// ---------- logo (built from the master SVG geometry, 1440×520 units) ----------
module logo_stroke_bar(x, y0, y1, w=38) translate([x - w/2, y0]) square([w, y1 - y0]);
module logo_arc(c, r, a0, a1, w=38) {
    translate(c) intersection() {
        difference() { circle(r + w/2, $fn=96); circle(r - w/2, $fn=96); }
        polygon([[0,0], for (a=[a0:5:a1]) 3*r*[cos(a), sin(a)], 3*r*[cos(a1), sin(a1)]]);
    }
}
module logo_m() {   // SVG coordinates (y down)
    logo_stroke_bar(60, 230, 360); logo_stroke_bar(200, 230, 360); logo_stroke_bar(340, 230, 360);
    logo_arc([130, 230], 70, 180, 360); logo_arc([270, 230], 70, 180, 360);
}
module logo_y() {
    logo_stroke_bar(415, 160, 285); logo_stroke_bar(565, 160, 470);
    logo_arc([490, 285], 75, 0, 180);
}
module logo_2d() {
    s = logo_w / (1379 - 41);
    translate(logo_c) scale(s) translate([-710, 0]) mirror([0,1]) translate([0, -315]) {
        logo_m();
        logo_y();
        difference() { translate([710, 260]) circle(119, $fn=128); translate([710, 260]) circle(81, $fn=128); }
        translate([710, 260]) rotate(180) translate([-710, -260]) logo_y();
        translate([1020, 0]) logo_m();
    }
}

// outer body slab with a chamfer at the bottom (cb) and/or top (ct)
module body(z0, z1, cb=0, ct=0) {
    g = clr + wall;
    hull() {
        translate([0, 0, z0]) linear_extrude(eps) board_outline(g - cb);
        translate([0, 0, z0 + cb]) linear_extrude(z1 - z0 - cb - ct) board_outline(g);
        translate([0, 0, z1 - eps]) linear_extrude(eps) board_outline(g - ct);
    }
}

// ---------- cut volumes shared by both shells ----------
module usb_cut() {
    // full opening for the plug overmould, through the north wall
    translate([usb_x, clr + wall/2 - 0.3, split_z + usb_z])
        rotate([90, 0, 0]) linear_extrude(wall + 2, center=true)
            rrect(usb_plug, 1.6);
}

// ---------- base ----------
module base() {
    difference() {
        body(0, split_z, cb=base_chamf);
        // board pocket
        translate([0, 0, floor_t]) linear_extrude(pcb_t + 1) board_outline(clr);
        // magnetic connector: straight-through stadium with lead-in chamfer
        translate([pogo_c[0], pogo_c[1], -1]) linear_extrude(floor_t + 2)
            stadium(pogo_flange + [2, 2]*pogo_clr);
        translate([pogo_c[0], pogo_c[1], -eps])
            linear_extrude(pogo_chamf, scale=[
                (pogo_flange[0] + 2*pogo_clr) / (pogo_flange[0] + 2*pogo_clr + 2*pogo_chamf),
                (pogo_flange[1] + 2*pogo_clr) / (pogo_flange[1] + 2*pogo_clr + 2*pogo_chamf)])
                stadium(pogo_flange + [2, 2]*(pogo_clr + pogo_chamf));
        // relief for through-hole pegs of J1/SW1 along the north edge
        translate([9, -4.5, floor_t - 0.5]) cube([21, 4.5 + clr, 1]);
        // screws: clearance + counterbore from below
        for (h = holes) translate([h[0], h[1], 0]) {
            translate([0, 0, -1]) cylinder(d=screw_clr, h=split_z + 2);
            translate([0, 0, -eps]) cylinder(d1=head_d, d2=screw_clr*0.9, h=(head_d - screw_clr*0.9)/2);
        }
        if (tc2030_access)
            translate([tc2030_c[0], tc2030_c[1], -1]) linear_extrude(floor_t + 2)
                rrect(tc2030_hole, 1.2);
        usb_cut();
    }
}

// ---------- lid ----------
module lid() {
    led_tube_od = 3.0;
    // button nub on the inside of the flexing tab, stopping btn_gap short of the actuator
    nub_y0 = btn_protrude + btn_gap;
    nub_y1 = clr + wall - btn_t + 0.01;
    translate([btn_x - 1.3, nub_y0, split_z + btn_z - 0.55]) cube([2.6, nub_y1 - nub_y0, 1.1]);
    difference() {
        union() {
            difference() {
                body(split_z, top_z, ct=lid_chamf);
                translate([0, 0, split_z - 1]) linear_extrude(inner_up + 1) board_outline(clr);
            }
            // screw bosses down to the PCB
            for (h = holes) translate([h[0], h[1], split_z]) cylinder(d=boss_d, h=inner_up + eps);
            // LED light tube
            if (led_mode != "side") translate([led_xy[0], led_xy[1], split_z + led_top + 0.3])
                cylinder(d=led_tube_od, h=top_z - lid_t - (split_z + led_top + 0.3) + eps);
            // battery locating walls
            difference() {
                translate([0, 0, top_z - lid_t - bat_wall_h]) linear_extrude(bat_wall_h + eps)
                    difference() { rrect(bat_pocket + [1.6, 1.6], 1.5, bat_c); rrect(bat_pocket, 0.8, bat_c); }
                // keep clear of the JST battery connector
                translate([28.8, -10.6, split_z]) cube([12, 12, 10]);
            }
        }
        // pilot holes
        for (h = holes) translate([h[0], h[1], split_z - 1]) cylinder(d=pilot_d, h=inner_up + 1 - 0.4);
        // flexure: U-slot around the button tab, open at the parting line
        translate([0, clr, 0]) {
            for (s = [-1, 1])
                translate([btn_x + s*(btn_w + btn_slot)/2 - btn_slot/2, -1, split_z - 1])
                    cube([btn_slot, wall + 2, inner_up + 1]);
            // free end clears the base by 0.4
            translate([btn_x - btn_w/2 - btn_slot, -1, split_z - 1]) cube([btn_w + 2*btn_slot, wall + 2, 1 + 0.4]);
            // thin the tab from inside so it flexes
            translate([btn_x - btn_w/2, -eps, split_z - 1]) cube([btn_w, wall - btn_t, inner_up + 1]);
        }
        // LED window
        if (led_mode == "side")
            translate([led_xy[0] - led_win[0]/2, -pcb_h - clr - wall - 1, split_z - 1])
                cube([led_win[0], wall + 1 + 0.5, led_win[1] + 1]);
        else translate([led_xy[0], led_xy[1], split_z]) {
            cylinder(d=1.6, h=(led_mode == "hole") ? 20 : (top_z - split_z - 0.4));
        }
        if (logo)
            translate([0, 0, top_z - logo_depth]) linear_extrude(logo_depth + 1) logo_2d();
        usb_cut();
    }
}

// ---------- output ----------
if (part == "base") base();
else if (part == "lid") lid();
else if (part == "print") {
    base();
    translate([pcb_w + 2*out_r + 6, 0, top_z]) mirror([0, 0, 1]) lid();
} else {
    color("SlateGray") base();
    color("WhiteSmoke", 0.55) lid();
}
