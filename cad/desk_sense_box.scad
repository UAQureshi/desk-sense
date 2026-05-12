$fn = 64;

part = "body"; // "body", "lid", or "all"

// Compact 40mm (4cm) cube box with M2 standoff mounting for ESP32 board
outer_length = 40;
outer_width = 40;
body_height = 40.0; // 4cm depth
wall = 2.0;
floor_thickness = 2.0;

lid_height = 5.0;
lid_top_thickness = 2.0;
lid_rim_depth = 4.0;
lid_rim_thickness = 1.8;
lid_clearance = 0.3;

// ESP32 board dimensions (~50x25mm, but we'll support it with M2 standoffs)
esp_board_length = 50;
esp_board_width = 25;
esp_board_thickness = 1.6;
esp_usb_wall_gap = 1.5; // Gap from USB wall (where USB-C cuts out)
esp_fit_clearance = 0.3;
esp_support_gap = 8.0; // Gap above sensor board

// M2 Standoff mounting holes (typically 2-4mm spacing from board corners)
m2_hole_diameter = 2.2; // M2 clearance hole
m2_standoff_height = 3.0; // Height of M2 standoffs above floor
esp_x = wall + esp_usb_wall_gap; // X position of ESP32 board
esp_y = (outer_width - esp_board_width) / 2; // Centered Y

// Sensor board (HC-SR04 style)
sensor_board_length = 45;
sensor_board_width = 20;
sensor_board_thickness = 1.6;
sensor_center_spacing = 26;
sensor_hole_diameter = 16.8;
sensor_tube_outer_diameter = 20.8;
sensor_tube_height = 3.0;
sensor_standoff_height = 1.5;
sensor_pad_size = 4.0;
sensor_capture_thickness = 1.8;
sensor_capture_height = 2.5;
sensor_x = (outer_length - sensor_board_length) / 2;
sensor_y = (outer_width - sensor_board_width) / 2;

esp_support_z = floor_thickness + sensor_standoff_height + sensor_board_thickness + esp_support_gap;
esp_board_top_z = esp_support_z + esp_board_thickness;

usb_cutout_width = 10;
usb_cutout_height = 6.0;
usb_cutout_z0 = esp_board_top_z - 1.2;

// M2 standoff holes positioned at board corners (adjust offsets for your board)
m2_hole_offset_x = 3; // 3mm from board edge
m2_hole_offset_y = 3; // 3mm from board edge

latch_window_width = 6.0;
latch_window_height = 1.8;
latch_window_top_margin = 3.0;
latch_window_z0 = body_height - latch_window_top_margin - latch_window_height;
latch_tab_width = 6.0;
latch_tab_depth = 1.0;
latch_tab_height = 1.6;
latch_tab_z0 = 1.0;
latch_centers_x = [13, 27];

vent_slot_length = 8;
vent_slot_width = 1.8;
vent_centers_x = [12, 28];
vent_centers_y = [12, 28];

body_inner_length = outer_length - 2 * wall;
body_inner_width = outer_width - 2 * wall;
lid_rim_outer_length = body_inner_length - 2 * lid_clearance;
lid_rim_outer_width = body_inner_width - 2 * lid_clearance;
lid_rim_x = (outer_length - lid_rim_outer_length) / 2;
lid_rim_y = (outer_width - lid_rim_outer_width) / 2;

module sensor_tube(cx, cy) {
    difference() {
        translate([cx, cy, floor_thickness]) cylinder(h = sensor_tube_height, d = sensor_tube_outer_diameter);
        translate([cx, cy, -0.01]) cylinder(h = floor_thickness + sensor_tube_height + 0.02, d = sensor_hole_diameter);
    }
}

module body() {
    difference() {
        union() {
            // Main body hollow
            difference() {
                cube([outer_length, outer_width, body_height]);
                translate([wall, wall, floor_thickness])
                    cube([outer_length - 2 * wall, outer_width - 2 * wall, body_height - floor_thickness + 0.01]);
            }

            // Sensor board pads/standoffs
            for (x0 = [sensor_x + 2, sensor_x + sensor_board_length - sensor_pad_size - 2])
            for (y0 = [sensor_y + 2, sensor_y + sensor_board_width - sensor_pad_size - 2]) {
                translate([x0, y0, floor_thickness]) cube([sensor_pad_size, sensor_pad_size, sensor_standoff_height]);
            }

            // Sensor capture walls
            translate([sensor_x - sensor_capture_thickness, sensor_y - sensor_capture_thickness, floor_thickness])
                cube([sensor_board_length + 2 * sensor_capture_thickness, sensor_capture_thickness, sensor_capture_height]);
            translate([sensor_x - sensor_capture_thickness, sensor_y + sensor_board_width, floor_thickness])
                cube([sensor_board_length + 2 * sensor_capture_thickness, sensor_capture_thickness, sensor_capture_height]);
            translate([sensor_x - sensor_capture_thickness, sensor_y, floor_thickness])
                cube([sensor_capture_thickness, sensor_board_width, sensor_capture_height]);
            translate([sensor_x + sensor_board_length, sensor_y, floor_thickness])
                cube([sensor_capture_thickness, sensor_board_width, sensor_capture_height]);

            // Sensor tubes (ultrasonic transducers)
            sensor_tube(outer_length / 2 - sensor_center_spacing / 2, outer_width / 2);
            sensor_tube(outer_length / 2 + sensor_center_spacing / 2, outer_width / 2);
        }

        // USB-C cutout on side (short edge, at X=0)
        translate([-0.01, outer_width / 2 - usb_cutout_width / 2, usb_cutout_z0])
            cube([wall + 0.02, usb_cutout_width, usb_cutout_height]);

        // M2 standoff mounting holes for ESP32 board
        // Four holes at board corners: front-left, front-right, back-left, back-right
        // Board position: esp_x, esp_y, esp_support_z
        // Holes relative to board corners
        for (dx = [m2_hole_offset_x, esp_board_length - m2_hole_offset_x])
        for (dy = [m2_hole_offset_y, esp_board_width - m2_hole_offset_y]) {
            translate([esp_x + dx, esp_y + dy, body_height - 4])
                cylinder(h = 4.02, d = m2_hole_diameter);
        }

        // Latch windows (two on short edges)
        for (x_center = latch_centers_x) {
            translate([x_center - latch_window_width / 2, -0.01, latch_window_z0])
                cube([latch_window_width, wall + 0.02, latch_window_height]);
            translate([x_center - latch_window_width / 2, outer_width - wall - 0.01, latch_window_z0])
                cube([latch_window_width, wall + 0.02, latch_window_height]);
        }
    }
}

module lid() {
    difference() {
        union() {
            // Top panel
            translate([0, 0, lid_height - lid_top_thickness])
                cube([outer_length, outer_width, lid_top_thickness]);

            // Rim with frame
            difference() {
                cube([outer_length, outer_width, lid_rim_depth]);
                translate([lid_rim_x + lid_rim_thickness, lid_rim_y + lid_rim_thickness, -0.01])
                    cube([lid_rim_outer_length - 2 * lid_rim_thickness, lid_rim_outer_width - 2 * lid_rim_thickness, lid_rim_depth + 0.02]);
                translate([0, 0, -0.01]) cube([lid_rim_x, outer_width, lid_rim_depth + 0.02]);
                translate([outer_length - lid_rim_x, 0, -0.01]) cube([lid_rim_x, outer_width, lid_rim_depth + 0.02]);
                translate([0, 0, -0.01]) cube([outer_length, lid_rim_y, lid_rim_depth + 0.02]);
                translate([0, outer_width - lid_rim_y, -0.01]) cube([outer_length, lid_rim_y, lid_rim_depth + 0.02]);
            }

            // Latch tabs on inner rim (snap fit)
            for (x_center = latch_centers_x) {
                translate([x_center - latch_tab_width / 2, lid_rim_y - latch_tab_depth, latch_tab_z0])
                    cube([latch_tab_width, latch_tab_depth, latch_tab_height]);
                translate([x_center - latch_tab_width / 2, lid_rim_y + lid_rim_outer_width, latch_tab_z0])
                    cube([latch_tab_width, latch_tab_depth, latch_tab_height]);
            }
        }

        // Vent slots in top panel
        for (x_center = vent_centers_x)
        for (y_center = vent_centers_y) {
            translate([x_center - vent_slot_length / 2, y_center - vent_slot_width / 2, lid_height - lid_top_thickness - 0.01])
                cube([vent_slot_length, vent_slot_width, lid_top_thickness + 0.02]);
        }
    }
}

if (part == "body") {
    body();
} else if (part == "lid") {
    lid();
} else {
    body();
    translate([outer_length + 5, 0, 0]) lid();
}
