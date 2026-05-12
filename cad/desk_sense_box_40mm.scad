$fn = 64;

part = "body"; // "body", "lid", or "all"

outer_length = 70;
outer_width = 60;
body_height = 40.0; // Increased to 4cm (40mm) depth
wall = 2.4;
floor_thickness = 2.8;

lid_height = 5.0;
lid_top_thickness = 2.4;
lid_rim_depth = 4.0;
lid_rim_thickness = 2.0;
lid_clearance = 0.3;

esp_board_length = 52;
esp_board_width = 28;
esp_board_thickness = 1.6;
esp_usb_wall_gap = 1.6;
esp_fit_clearance = 0.35;
esp_support_gap = 6.5;
esp_support_shelf_length = 4.0;
esp_support_shelf_width = 3.0;
esp_support_shelf_height = 1.2;
esp_capture_wall = 1.6;
esp_capture_side_segment_length = 7.0;
esp_capture_end_segment_length = 5.0;
esp_capture_lip_length = 3.0;
esp_capture_lip_width = 2.0;
esp_capture_lip_gap = 0.25;
esp_capture_lip_height = 1.0;
esp_x = wall + esp_usb_wall_gap;
esp_y = (outer_width - esp_board_width) / 2;

sensor_board_length = 45;
sensor_board_width = 20;
sensor_board_thickness = 1.6;
sensor_center_spacing = 26;
sensor_hole_diameter = 16.8;
sensor_tube_outer_diameter = 20.8;
sensor_tube_height = 4.0;
sensor_standoff_height = 1.5;
sensor_pad_size = 4.0;
sensor_capture_thickness = 2.0;
sensor_capture_height = 3.0;
sensor_x = (outer_length - sensor_board_length) / 2;
sensor_y = (outer_width - sensor_board_width) / 2;

esp_support_z = floor_thickness + sensor_standoff_height + sensor_board_thickness + esp_support_gap;
esp_board_top_z = esp_support_z + esp_board_thickness;
esp_capture_x0 = esp_x - esp_fit_clearance;
esp_capture_x1 = esp_x + esp_board_length + esp_fit_clearance;
esp_capture_y0 = esp_y - esp_fit_clearance;
esp_capture_y1 = esp_y + esp_board_width + esp_fit_clearance;
esp_lip_z0 = esp_board_top_z + esp_capture_lip_gap;
esp_capture_top_z = esp_lip_z0 + esp_capture_lip_height;

usb_cutout_width = 12;
usb_cutout_height = 7.5;
usb_cutout_z0 = esp_board_top_z - 1.5;

mount_hole_diameter = 4.3;
mount_hole_offset_x = 14;
mount_hole_offset_y = 12;

mount_ear_projection = 12.0;
mount_ear_width = 12.0;
mount_ear_z0 = body_height - 5.0; // Mount ears near top of extended body
mount_ear_top_above_body = 0.5;
mount_ear_z1 = body_height + mount_ear_top_above_body;
mount_ear_hole_inset = 6.0;
mount_ear_gusset_depth = 3.0;
mount_ear_gusset_z0 = body_height - 8.0;

latch_window_width = 8.0;
latch_window_height = 2.2;
latch_window_top_margin = 3.9;
latch_window_z0 = body_height - latch_window_top_margin - latch_window_height;
latch_tab_width = 8.0;
latch_tab_depth = 1.2;
latch_tab_height = 2.0;
latch_tab_z0 = 1.2;
latch_centers_x = [20, 50];

vent_slot_length = 10;
vent_slot_width = 2.2;
vent_centers_x = [18, 29, 41, 52];
vent_centers_y = [18, 42];

body_inner_length = outer_length - 2 * wall;
body_inner_width = outer_width - 2 * wall;
lid_rim_outer_length = body_inner_length - 2 * lid_clearance;
lid_rim_outer_width = body_inner_width - 2 * lid_clearance;
lid_rim_x = (outer_length - lid_rim_outer_length) / 2;
lid_rim_y = (outer_width - lid_rim_outer_width) / 2;

module sensor_tube(cx, cy) {
    difference() {
        translate([cx, cy, 0]) cylinder(h = sensor_tube_height, d = sensor_tube_outer_diameter);
        translate([cx, cy, -0.01]) cylinder(h = sensor_tube_height + 0.02, d = sensor_hole_diameter);
    }
}

module esp_corner_clip(corner_x, corner_y, x_dir, y_dir) {
    side_x0 = x_dir > 0 ? corner_x : corner_x - esp_capture_side_segment_length;
    side_y0 = y_dir > 0 ? corner_y - esp_capture_wall : corner_y;
    end_x0 = x_dir > 0 ? corner_x - esp_capture_wall : corner_x;
    end_y0 = y_dir > 0 ? corner_y - esp_capture_wall : corner_y + esp_capture_wall - esp_capture_end_segment_length;
    shelf_x0 = x_dir > 0 ? corner_x : corner_x - esp_support_shelf_length;
    shelf_y0 = y_dir > 0 ? corner_y : corner_y - esp_support_shelf_width;
    lip_x0 = x_dir > 0 ? corner_x : corner_x - esp_capture_lip_length;
    lip_y0 = y_dir > 0 ? corner_y : corner_y - esp_capture_lip_width;

    translate([side_x0, side_y0, floor_thickness])
        cube([esp_capture_side_segment_length, esp_capture_wall, esp_capture_top_z - floor_thickness]);

    translate([end_x0, end_y0, floor_thickness])
        cube([esp_capture_wall, esp_capture_end_segment_length, esp_capture_top_z - floor_thickness]);

    translate([shelf_x0, shelf_y0, esp_support_z - esp_support_shelf_height])
        cube([esp_support_shelf_length, esp_support_shelf_width, esp_support_shelf_height]);

    translate([lip_x0, lip_y0, esp_lip_z0])
        cube([esp_capture_lip_length, esp_capture_lip_width, esp_capture_lip_height]);
}

module mount_ear(ear_x0, ear_y0, gusset_y0) {
    // Main ear flange: top flush with lid top so it bears against the desk.
    translate([ear_x0, ear_y0, mount_ear_z0])
        cube([mount_ear_width, mount_ear_projection, mount_ear_z1 - mount_ear_z0]);
    // Wall-side gusset reinforces the joint against screw torque.
    translate([ear_x0, gusset_y0, mount_ear_gusset_z0])
        cube([mount_ear_width, mount_ear_gusset_depth, mount_ear_z0 - mount_ear_gusset_z0]);
}

module body() {
    difference() {
        union() {
            difference() {
                cube([outer_length, outer_width, body_height]);
                translate([wall, wall, floor_thickness])
                    cube([outer_length - 2 * wall, outer_width - 2 * wall, body_height - floor_thickness + 0.01]);
            }

            for (corner = [
                [esp_capture_x0, esp_capture_y0, 1, 1],
                [esp_capture_x0, esp_capture_y1, 1, -1],
                [esp_capture_x1, esp_capture_y0, -1, 1],
                [esp_capture_x1, esp_capture_y1, -1, -1]
            ]) {
                esp_corner_clip(corner[0], corner[1], corner[2], corner[3]);
            }

            for (x0 = [sensor_x + 2, sensor_x + sensor_board_length - sensor_pad_size - 2])
            for (y0 = [sensor_y + 2, sensor_y + sensor_board_width - sensor_pad_size - 2]) {
                translate([x0, y0, floor_thickness]) cube([sensor_pad_size, sensor_pad_size, sensor_standoff_height]);
            }

            translate([sensor_x - sensor_capture_thickness, sensor_y - sensor_capture_thickness, floor_thickness])
                cube([sensor_board_length + 2 * sensor_capture_thickness, sensor_capture_thickness, sensor_capture_height]);
            translate([sensor_x - sensor_capture_thickness, sensor_y + sensor_board_width, floor_thickness])
                cube([sensor_board_length + 2 * sensor_capture_thickness, sensor_capture_thickness, sensor_capture_height]);
            translate([sensor_x - sensor_capture_thickness, sensor_y, floor_thickness])
                cube([sensor_capture_thickness, sensor_board_width, sensor_capture_height]);
            translate([sensor_x + sensor_board_length, sensor_y, floor_thickness])
                cube([sensor_capture_thickness, sensor_board_width, sensor_capture_height]);

            // Sensor tubes removed from body - will be in lid instead

            for (ear = [
                [0,                            -mount_ear_projection, -mount_ear_gusset_depth],
                [outer_length - mount_ear_width, -mount_ear_projection, -mount_ear_gusset_depth],
                [0,                            outer_width,           outer_width],
                [outer_length - mount_ear_width, outer_width,           outer_width]
            ]) {
                mount_ear(ear[0], ear[1], ear[2]);
            }
        }

        translate([0, outer_width / 2 - usb_cutout_width / 2, usb_cutout_z0])
            cube([wall + 0.01, usb_cutout_width, usb_cutout_height]);

        for (x_pos = [mount_hole_offset_x, outer_length - mount_hole_offset_x])
        for (y_pos = [mount_hole_offset_y, outer_width - mount_hole_offset_y]) {
            translate([x_pos, y_pos, body_height - 3.01]) cylinder(h = 3.02, d = mount_hole_diameter);
        }

        for (ear_hole = [
            [mount_ear_width / 2,                    -mount_ear_projection / 2],
            [outer_length - mount_ear_width / 2,     -mount_ear_projection / 2],
            [mount_ear_width / 2,                    outer_width + mount_ear_projection / 2],
            [outer_length - mount_ear_width / 2,     outer_width + mount_ear_projection / 2]
        ]) {
            translate([ear_hole[0], ear_hole[1], mount_ear_z0 - 0.01])
                cylinder(h = mount_ear_z1 - mount_ear_z0 + 0.02, d = mount_hole_diameter);
        }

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
            translate([0, 0, lid_height - lid_top_thickness])
                cube([outer_length, outer_width, lid_top_thickness]);

            difference() {
                cube([outer_length, outer_width, lid_rim_depth]);
                translate([lid_rim_x + lid_rim_thickness, lid_rim_y + lid_rim_thickness, -0.01])
                    cube([lid_rim_outer_length - 2 * lid_rim_thickness, lid_rim_outer_width - 2 * lid_rim_thickness, lid_rim_depth + 0.02]);
                translate([0, 0, -0.01]) cube([lid_rim_x, outer_width, lid_rim_depth + 0.02]);
                translate([outer_length - lid_rim_x, 0, -0.01]) cube([lid_rim_x, outer_width, lid_rim_depth + 0.02]);
                translate([0, 0, -0.01]) cube([outer_length, lid_rim_y, lid_rim_depth + 0.02]);
                translate([0, outer_width - lid_rim_y, -0.01]) cube([outer_length, lid_rim_y, lid_rim_depth + 0.02]);
            }

            for (x_center = latch_centers_x) {
                translate([x_center - latch_tab_width / 2, lid_rim_y - latch_tab_depth, latch_tab_z0])
                    cube([latch_tab_width, latch_tab_depth, latch_tab_height]);
                translate([x_center - latch_tab_width / 2, lid_rim_y + lid_rim_outer_width, latch_tab_z0])
                    cube([latch_tab_width, latch_tab_depth, latch_tab_height]);
            }

            // Sensor tubes now in lid - guide holes for ultrasonic transducers
            sensor_tube(outer_length / 2 - sensor_center_spacing / 2, outer_width / 2);
            sensor_tube(outer_length / 2 + sensor_center_spacing / 2, outer_width / 2);
        }

        for (x_pos = [mount_hole_offset_x, outer_length - mount_hole_offset_x])
        for (y_pos = [mount_hole_offset_y, outer_width - mount_hole_offset_y]) {
            translate([x_pos, y_pos, -0.01]) cylinder(h = lid_height + 0.02, d = mount_hole_diameter);
        }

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
    translate([outer_length + 10, 0, 0]) lid();
}
