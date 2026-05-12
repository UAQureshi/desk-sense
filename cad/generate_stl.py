#!/usr/bin/env python3
from __future__ import annotations

import argparse
import math
import struct
from collections import Counter
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Params:
    outer_length: float = 70.0
    outer_width: float = 60.0
    body_height: float = 45.0  # Increased from 40mm to 45mm
    wall: float = 2.4
    floor_thickness: float = 2.8

    lid_height: float = 4.5
    lid_top_thickness: float = 2.4
    lid_rim_depth: float = 4.0
    lid_rim_thickness: float = 2.0
    lid_clearance: float = 0.3

    esp_board_length: float = 52.0
    esp_board_width: float = 28.0
    esp_board_thickness: float = 1.6
    esp_usb_wall_gap: float = 1.6
    esp_fit_clearance: float = 0.35
    esp_support_gap: float = 16.5  # Increased by 10mm for pins and wires (5mm + 5mm more)
    esp_support_shelf_length: float = 4.0
    esp_support_shelf_width: float = 3.0
    esp_support_shelf_height: float = 1.2
    esp_capture_wall: float = 1.6
    esp_capture_side_segment_length: float = 7.0
    esp_capture_end_segment_length: float = 5.0
    esp_capture_lip_length: float = 3.0
    esp_capture_lip_width: float = 2.0
    esp_capture_lip_gap: float = 0.25
    esp_capture_lip_height: float = 1.0

    sensor_board_length: float = 45.0
    sensor_board_width: float = 20.0
    sensor_board_thickness: float = 1.6
    sensor_center_spacing: float = 26.0
    sensor_hole_diameter: float = 16.8
    sensor_tube_outer_diameter: float = 20.8
    sensor_tube_height: float = 4.0
    sensor_standoff_height: float = 1.5
    sensor_pad_size: float = 4.0
    sensor_capture_thickness: float = 2.0
    sensor_capture_height: float = 3.0

    wiring_gap_target: float = 6.0

    usb_cutout_width: float = 12.0
    usb_cutout_height: float = 7.5
    usb_cutout_drop_below_board_top: float = 1.5

    mount_hole_diameter: float = 4.3
    mount_hole_offset_x: float = 14.0
    mount_hole_offset_y: float = 12.0

    mount_ear_projection: float = 12.0
    mount_ear_width: float = 12.0
    mount_ear_z0: float = 0.0  # Start at floor
    mount_ear_height: float = 3.0  # Just 3mm tall for floor mounting
    mount_ear_hole_inset: float = 6.0
    mount_ear_gusset_depth: float = 3.0
    mount_ear_gusset_height: float = 1.0  # Gusset height

    latch_window_width: float = 8.0
    latch_window_height: float = 2.2
    latch_window_top_margin: float = 3.9
    latch_tab_width: float = 8.0
    latch_tab_depth: float = 1.2
    latch_tab_height: float = 2.0
    latch_tab_z0: float = 1.2
    latch_centers_x: tuple[float, float] = (20.0, 50.0)

    vent_slot_length: float = 10.0
    vent_slot_width: float = 2.2
    vent_centers_x: tuple[float, ...] = (18.0, 29.0, 41.0, 52.0)
    vent_centers_y: tuple[float, ...] = (18.0, 42.0)

    @property
    def esp_x(self) -> float:
        return self.wall + self.esp_usb_wall_gap

    @property
    def esp_y(self) -> float:
        return (self.outer_width - self.esp_board_width) / 2.0

    @property
    def sensor_x(self) -> float:
        return (self.outer_length - self.sensor_board_length) / 2.0

    @property
    def sensor_y(self) -> float:
        return (self.outer_width - self.sensor_board_width) / 2.0

    @property
    def body_inner_length(self) -> float:
        return self.outer_length - 2.0 * self.wall

    @property
    def body_inner_width(self) -> float:
        return self.outer_width - 2.0 * self.wall

    @property
    def lid_rim_outer_length(self) -> float:
        return self.body_inner_length - 2.0 * self.lid_clearance

    @property
    def lid_rim_outer_width(self) -> float:
        return self.body_inner_width - 2.0 * self.lid_clearance

    @property
    def lid_rim_x(self) -> float:
        return (self.outer_length - self.lid_rim_outer_length) / 2.0

    @property
    def lid_rim_y(self) -> float:
        return (self.outer_width - self.lid_rim_outer_width) / 2.0

    @property
    def esp_support_z(self) -> float:
        return self.sensor_support_z + self.sensor_board_thickness + self.esp_support_gap

    @property
    def esp_board_top_z(self) -> float:
        return self.esp_support_z + self.esp_board_thickness

    @property
    def sensor_support_z(self) -> float:
        return self.floor_thickness + self.sensor_standoff_height

    @property
    def actual_wiring_gap(self) -> float:
        return self.esp_support_z - (self.sensor_support_z + self.sensor_board_thickness)

    @property
    def esp_capture_x0(self) -> float:
        return self.esp_x - self.esp_fit_clearance

    @property
    def esp_capture_x1(self) -> float:
        return self.esp_x + self.esp_board_length + self.esp_fit_clearance

    @property
    def esp_capture_y0(self) -> float:
        return self.esp_y - self.esp_fit_clearance

    @property
    def esp_capture_y1(self) -> float:
        return self.esp_y + self.esp_board_width + self.esp_fit_clearance

    @property
    def esp_lip_z0(self) -> float:
        return self.esp_board_top_z + self.esp_capture_lip_gap

    @property
    def esp_capture_top_z(self) -> float:
        return self.esp_lip_z0 + self.esp_capture_lip_height

    @property
    def usb_cutout_z0(self) -> float:
        return self.esp_board_top_z - self.usb_cutout_drop_below_board_top

    @property
    def latch_window_z0(self) -> float:
        return self.body_height - self.latch_window_top_margin - self.latch_window_height

    @property
    def mount_ear_z1(self) -> float:
        return self.mount_ear_z0 + self.mount_ear_height


class VoxelSolid:
    def __init__(self, size_x: float, size_y: float, size_z: float, resolution: float) -> None:
        self.resolution = resolution
        self.nx = math.ceil(size_x / resolution)
        self.ny = math.ceil(size_y / resolution)
        self.nz = math.ceil(size_z / resolution)
        self.data = bytearray(self.nx * self.ny * self.nz)

    def _index(self, i: int, j: int, k: int) -> int:
        return (k * self.ny + j) * self.nx + i

    def _range(self, start: float, stop: float, limit: int) -> tuple[int, int]:
        eps = 1e-9
        return max(0, math.floor(start / self.resolution + eps)), min(limit, math.ceil(stop / self.resolution - eps))

    def fill_box(self, x0: float, y0: float, z0: float, x1: float, y1: float, z1: float) -> None:
        ix0, ix1 = self._range(x0, x1, self.nx)
        iy0, iy1 = self._range(y0, y1, self.ny)
        iz0, iz1 = self._range(z0, z1, self.nz)
        for k in range(iz0, iz1):
            for j in range(iy0, iy1):
                base = self._index(ix0, j, k)
                self.data[base: base + (ix1 - ix0)] = b"\x01" * (ix1 - ix0)

    def clear_box(self, x0: float, y0: float, z0: float, x1: float, y1: float, z1: float) -> None:
        ix0, ix1 = self._range(x0, x1, self.nx)
        iy0, iy1 = self._range(y0, y1, self.ny)
        iz0, iz1 = self._range(z0, z1, self.nz)
        for k in range(iz0, iz1):
            for j in range(iy0, iy1):
                base = self._index(ix0, j, k)
                self.data[base: base + (ix1 - ix0)] = b"\x00" * (ix1 - ix0)

    def fill_cylinder_z(self, cx: float, cy: float, radius: float, z0: float, z1: float) -> None:
        ix0, ix1 = self._range(cx - radius, cx + radius, self.nx)
        iy0, iy1 = self._range(cy - radius, cy + radius, self.ny)
        iz0, iz1 = self._range(z0, z1, self.nz)
        r2 = radius * radius
        for k in range(iz0, iz1):
            for j in range(iy0, iy1):
                y = (j + 0.5) * self.resolution
                for i in range(ix0, ix1):
                    x = (i + 0.5) * self.resolution
                    if (x - cx) ** 2 + (y - cy) ** 2 <= r2:
                        self.data[self._index(i, j, k)] = 1

    def clear_cylinder_z(self, cx: float, cy: float, radius: float, z0: float, z1: float) -> None:
        ix0, ix1 = self._range(cx - radius, cx + radius, self.nx)
        iy0, iy1 = self._range(cy - radius, cy + radius, self.ny)
        iz0, iz1 = self._range(z0, z1, self.nz)
        r2 = radius * radius
        for k in range(iz0, iz1):
            for j in range(iy0, iy1):
                y = (j + 0.5) * self.resolution
                for i in range(ix0, ix1):
                    x = (i + 0.5) * self.resolution
                    if (x - cx) ** 2 + (y - cy) ** 2 <= r2:
                        self.data[self._index(i, j, k)] = 0

    def filled(self, i: int, j: int, k: int) -> bool:
        if not (0 <= i < self.nx and 0 <= j < self.ny and 0 <= k < self.nz):
            return False
        return bool(self.data[self._index(i, j, k)])

    def triangles(self) -> list[tuple[tuple[int, int, int], tuple[int, int, int], tuple[int, int, int]]]:
        tris: list[tuple[tuple[int, int, int], tuple[int, int, int], tuple[int, int, int]]] = []
        for k in range(self.nz):
            z0 = k
            z1 = k + 1
            for j in range(self.ny):
                y0 = j
                y1 = j + 1
                for i in range(self.nx):
                    if not self.filled(i, j, k):
                        continue
                    x0 = i
                    x1 = i + 1
                    if not self.filled(i - 1, j, k):
                        self._add_quad(tris, (x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0))
                    if not self.filled(i + 1, j, k):
                        self._add_quad(tris, (x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1))
                    if not self.filled(i, j - 1, k):
                        self._add_quad(tris, (x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1))
                    if not self.filled(i, j + 1, k):
                        self._add_quad(tris, (x0, y1, z0), (x0, y1, z1), (x1, y1, z1), (x1, y1, z0))
                    if not self.filled(i, j, k - 1):
                        self._add_quad(tris, (x0, y0, z0), (x0, y1, z0), (x1, y1, z0), (x1, y0, z0))
                    if not self.filled(i, j, k + 1):
                        self._add_quad(tris, (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1))
        return tris

    @staticmethod
    def _add_quad(triangles, a, b, c, d) -> None:
        triangles.append((a, b, c))
        triangles.append((a, c, d))


class OffsetSolid:
    """Translates all coordinates by (dx, dy, dz) before delegating to a backing VoxelSolid.

    Lets us keep box-local coordinates (which can be negative for mount ears) while the
    real voxel grid is enlarged and shifted into the non-negative octant.
    """

    def __init__(self, solid: VoxelSolid, dx: float = 0.0, dy: float = 0.0, dz: float = 0.0) -> None:
        self.solid = solid
        self.dx = dx
        self.dy = dy
        self.dz = dz

    def fill_box(self, x0, y0, z0, x1, y1, z1):
        self.solid.fill_box(x0 + self.dx, y0 + self.dy, z0 + self.dz, x1 + self.dx, y1 + self.dy, z1 + self.dz)

    def clear_box(self, x0, y0, z0, x1, y1, z1):
        self.solid.clear_box(x0 + self.dx, y0 + self.dy, z0 + self.dz, x1 + self.dx, y1 + self.dy, z1 + self.dz)

    def fill_cylinder_z(self, cx, cy, radius, z0, z1):
        self.solid.fill_cylinder_z(cx + self.dx, cy + self.dy, radius, z0 + self.dz, z1 + self.dz)

    def clear_cylinder_z(self, cx, cy, radius, z0, z1):
        self.solid.clear_cylinder_z(cx + self.dx, cy + self.dy, radius, z0 + self.dz, z1 + self.dz)


def add_sensor_features(solid: VoxelSolid, params: Params) -> None:
    sx0 = params.sensor_x
    sy0 = params.sensor_y
    sx1 = sx0 + params.sensor_board_length
    sy1 = sy0 + params.sensor_board_width
    pad = params.sensor_pad_size
    z0 = params.floor_thickness
    z1 = z0 + params.sensor_standoff_height
    offsets = (
        (sx0 + 2.0, sy0 + 2.0),
        (sx1 - pad - 2.0, sy0 + 2.0),
        (sx0 + 2.0, sy1 - pad - 2.0),
        (sx1 - pad - 2.0, sy1 - pad - 2.0),
    )
    for x0, y0 in offsets:
        solid.fill_box(x0, y0, z0, x0 + pad, y0 + pad, z1)

    cap_z1 = params.floor_thickness + params.sensor_capture_height
    ct = params.sensor_capture_thickness
    solid.fill_box(sx0 - ct, sy0 - ct, z0, sx1 + ct, sy0, cap_z1)
    solid.fill_box(sx0 - ct, sy1, z0, sx1 + ct, sy1 + ct, cap_z1)
    solid.fill_box(sx0 - ct, sy0, z0, sx0, sy1, cap_z1)
    solid.fill_box(sx1, sy0, z0, sx1 + ct, sy1, cap_z1)

    for cx in (params.outer_length / 2.0 - params.sensor_center_spacing / 2.0, params.outer_length / 2.0 + params.sensor_center_spacing / 2.0):
        solid.fill_cylinder_z(cx, params.outer_width / 2.0, params.sensor_tube_outer_diameter / 2.0, params.floor_thickness, params.floor_thickness + params.sensor_tube_height)
        solid.clear_cylinder_z(cx, params.outer_width / 2.0, params.sensor_hole_diameter / 2.0, 0, params.floor_thickness + params.sensor_tube_height)


def add_esp_corner_clip(solid: VoxelSolid, params: Params, x_corner: float, y_corner: float, x_dir: int, y_dir: int) -> None:
    side_x0 = x_corner if x_dir > 0 else x_corner - params.esp_capture_side_segment_length
    side_y0 = y_corner - params.esp_capture_wall if y_dir > 0 else y_corner
    solid.fill_box(
        side_x0,
        side_y0,
        params.floor_thickness,
        side_x0 + params.esp_capture_side_segment_length,
        side_y0 + params.esp_capture_wall,
        params.esp_capture_top_z,
    )

    end_x0 = x_corner - params.esp_capture_wall if x_dir > 0 else x_corner
    end_y0 = y_corner - params.esp_capture_wall if y_dir > 0 else y_corner + params.esp_capture_wall - params.esp_capture_end_segment_length
    solid.fill_box(
        end_x0,
        end_y0,
        params.floor_thickness,
        end_x0 + params.esp_capture_wall,
        end_y0 + params.esp_capture_end_segment_length,
        params.esp_capture_top_z,
    )

    shelf_x0 = x_corner if x_dir > 0 else x_corner - params.esp_support_shelf_length
    shelf_y0 = y_corner if y_dir > 0 else y_corner - params.esp_support_shelf_width
    solid.fill_box(
        shelf_x0,
        shelf_y0,
        params.esp_support_z - params.esp_support_shelf_height,
        shelf_x0 + params.esp_support_shelf_length,
        shelf_y0 + params.esp_support_shelf_width,
        params.esp_support_z,
    )

    lip_x0 = x_corner if x_dir > 0 else x_corner - params.esp_capture_lip_length
    lip_y0 = y_corner if y_dir > 0 else y_corner - params.esp_capture_lip_width
    solid.fill_box(
        lip_x0,
        lip_y0,
        params.esp_lip_z0,
        lip_x0 + params.esp_capture_lip_length,
        lip_y0 + params.esp_capture_lip_width,
        params.esp_capture_top_z,
    )


def add_esp_cradle(solid: VoxelSolid, params: Params) -> None:
    for x_corner, x_dir in ((params.esp_capture_x0, 1), (params.esp_capture_x1, -1)):
        for y_corner, y_dir in ((params.esp_capture_y0, 1), (params.esp_capture_y1, -1)):
            add_esp_corner_clip(solid, params, x_corner, y_corner, x_dir, y_dir)


def add_mount_ears(solid, params: Params) -> None:
    ear_w = params.mount_ear_width
    ear_p = params.mount_ear_projection
    z0 = params.mount_ear_z0
    z1 = params.mount_ear_z1
    g_z0 = 0.0  # Gusset starts at floor
    g_z1 = params.mount_ear_gusset_height  # Gusset height
    g_d = params.mount_ear_gusset_depth
    hole_r = params.mount_hole_diameter / 2.0

    ears = (
        # (ear_x0, ear_y0, gusset_y0)
        (0.0,                              -ear_p,                             -g_d),
        (params.outer_length - ear_w,      -ear_p,                             -g_d),
        (0.0,                              params.outer_width,                 params.outer_width),
        (params.outer_length - ear_w,      params.outer_width,                 params.outer_width),
    )

    for ear_x0, ear_y0, gusset_y0 in ears:
        # Main flange (3mm tall at corners).
        solid.fill_box(ear_x0, ear_y0, z0, ear_x0 + ear_w, ear_y0 + ear_p, z1)
        # Wall-side gusset reinforcement.
        solid.fill_box(ear_x0, gusset_y0, g_z0, ear_x0 + ear_w, gusset_y0 + g_d, g_z1)
        # Through-hole for screw into desk.
        hole_cx = ear_x0 + ear_w / 2.0
        hole_cy = ear_y0 + ear_p / 2.0
        solid.clear_cylinder_z(hole_cx, hole_cy, hole_r, z0 - 0.01, z1 + 0.01)


def build_body(params: Params, resolution: float) -> VoxelSolid:
    ear_p = params.mount_ear_projection
    grid_x = params.outer_length
    grid_y = params.outer_width + 2.0 * ear_p
    grid_z = params.body_height  # No extra height needed for floor-mounted ears

    raw_solid = VoxelSolid(grid_x, grid_y, grid_z, resolution)
    solid = OffsetSolid(raw_solid, dx=0.0, dy=ear_p, dz=0.0)

    solid.fill_box(0, 0, 0, params.outer_length, params.outer_width, params.body_height)
    solid.clear_box(params.wall, params.wall, params.floor_thickness, params.outer_length - params.wall, params.outer_width - params.wall, params.body_height)

    # Sensor features removed - now in lid
    add_esp_cradle(solid, params)
    add_mount_ears(solid, params)

    solid.clear_box(0, params.outer_width / 2.0 - params.usb_cutout_width / 2.0, params.usb_cutout_z0, params.wall, params.outer_width / 2.0 + params.usb_cutout_width / 2.0, params.usb_cutout_z0 + params.usb_cutout_height)

    for x_center in (params.mount_hole_offset_x, params.outer_length - params.mount_hole_offset_x):
        for y_center in (params.mount_hole_offset_y, params.outer_width - params.mount_hole_offset_y):
            solid.clear_cylinder_z(x_center, y_center, params.mount_hole_diameter / 2.0, params.body_height - 3.0, params.body_height)

    for x_center in params.latch_centers_x:
        solid.clear_box(x_center - params.latch_window_width / 2.0, 0, params.latch_window_z0, x_center + params.latch_window_width / 2.0, params.wall, params.latch_window_z0 + params.latch_window_height)
        solid.clear_box(x_center - params.latch_window_width / 2.0, params.outer_width - params.wall, params.latch_window_z0, x_center + params.latch_window_width / 2.0, params.outer_width, params.latch_window_z0 + params.latch_window_height)

    return raw_solid


def build_lid(params: Params, resolution: float) -> VoxelSolid:
    solid = VoxelSolid(params.outer_length, params.outer_width, params.lid_height, resolution)
    solid.fill_box(0, 0, params.lid_height - params.lid_top_thickness, params.outer_length, params.outer_width, params.lid_height)

    rx0 = params.lid_rim_x
    ry0 = params.lid_rim_y
    rx1 = rx0 + params.lid_rim_outer_length
    ry1 = ry0 + params.lid_rim_outer_width
    z1 = params.lid_rim_depth
    t = params.lid_rim_thickness

    solid.fill_box(rx0, ry0, 0, rx1, ry0 + t, z1)
    solid.fill_box(rx0, ry1 - t, 0, rx1, ry1, z1)
    solid.fill_box(rx0, ry0 + t, 0, rx0 + t, ry1 - t, z1)
    solid.fill_box(rx1 - t, ry0 + t, 0, rx1, ry1 - t, z1)

    for x_center in params.latch_centers_x:
        solid.fill_box(x_center - params.latch_tab_width / 2.0, ry0 - params.latch_tab_depth, params.latch_tab_z0, x_center + params.latch_tab_width / 2.0, ry0, params.latch_tab_z0 + params.latch_tab_height)
        solid.fill_box(x_center - params.latch_tab_width / 2.0, ry1, params.latch_tab_z0, x_center + params.latch_tab_width / 2.0, ry1 + params.latch_tab_depth, params.latch_tab_z0 + params.latch_tab_height)

    # Mounting bosses inside lid (these align with holes in body for screw mounting)
    boss_height = 2.5
    boss_radius = 2.0
    for x_center in (params.mount_hole_offset_x, params.outer_length - params.mount_hole_offset_x):
        for y_center in (params.mount_hole_offset_y, params.outer_width - params.mount_hole_offset_y):
            # Boss on underside of lid
            solid.fill_cylinder_z(x_center, y_center, boss_radius, 0, boss_height)
            # Clearance hole through boss for screw
            solid.clear_cylinder_z(x_center, y_center, params.mount_hole_diameter / 2.0, 0, params.lid_height)

    for y_center in params.vent_centers_y:
        for x_center in params.vent_centers_x:
            solid.clear_box(x_center - params.vent_slot_length / 2.0, y_center - params.vent_slot_width / 2.0, params.lid_height - params.lid_top_thickness, x_center + params.vent_slot_length / 2.0, y_center + params.vent_slot_width / 2.0, params.lid_height)

    # Sensor holes - simple pass-through cutouts in lid
    for cx in (params.outer_length / 2.0 - params.sensor_center_spacing / 2.0, params.outer_length / 2.0 + params.sensor_center_spacing / 2.0):
        # Clear hole for ultrasonic transducer (16.8mm diameter, full lid height)
        solid.clear_cylinder_z(cx, params.outer_width / 2.0, params.sensor_hole_diameter / 2.0, 0, params.lid_height)

    return solid


def calc_normal(p1, p2, p3, resolution: float) -> tuple[float, float, float]:
    ax = (p2[0] - p1[0]) * resolution
    ay = (p2[1] - p1[1]) * resolution
    az = (p2[2] - p1[2]) * resolution
    bx = (p3[0] - p1[0]) * resolution
    by = (p3[1] - p1[1]) * resolution
    bz = (p3[2] - p1[2]) * resolution
    nx = ay * bz - az * by
    ny = az * bx - ax * bz
    nz = ax * by - ay * bx
    length = math.sqrt(nx * nx + ny * ny + nz * nz)
    return (0.0, 0.0, 0.0) if not length else (nx / length, ny / length, nz / length)


def write_binary_stl(path: Path, triangles, resolution: float, name: str) -> None:
    header = f"Desk Sense {name}".encode("ascii", "replace")[:80].ljust(80, b"\0")
    with path.open("wb") as handle:
        handle.write(header)
        handle.write(struct.pack("<I", len(triangles)))
        for tri in triangles:
            handle.write(struct.pack("<3f", *calc_normal(*tri, resolution)))
            for point in tri:
                handle.write(struct.pack("<3f", point[0] * resolution, point[1] * resolution, point[2] * resolution))
            handle.write(struct.pack("<H", 0))


def validate_manifold(triangles) -> tuple[bool, int]:
    edges: Counter[tuple[tuple[int, int, int], tuple[int, int, int]]] = Counter()
    for tri in triangles:
        a, b, c = tri
        for edge in ((a, b), (b, c), (c, a)):
            edges[tuple(sorted(edge))] += 1
    bad_edges = sum(1 for count in edges.values() if count != 2)
    return bad_edges == 0, bad_edges


def connected_components(solid: VoxelSolid) -> int:
    visited = bytearray(len(solid.data))
    components = 0
    neighbors = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))
    for k in range(solid.nz):
        for j in range(solid.ny):
            for i in range(solid.nx):
                idx = solid._index(i, j, k)
                if not solid.data[idx] or visited[idx]:
                    continue
                components += 1
                stack = [(i, j, k)]
                visited[idx] = 1
                while stack:
                    cx, cy, cz = stack.pop()
                    for dx, dy, dz in neighbors:
                        nx, ny, nz = cx + dx, cy + dy, cz + dz
                        if 0 <= nx < solid.nx and 0 <= ny < solid.ny and 0 <= nz < solid.nz:
                            nidx = solid._index(nx, ny, nz)
                            if solid.data[nidx] and not visited[nidx]:
                                visited[nidx] = 1
                                stack.append((nx, ny, nz))
    return components


def bbox_mm(triangles, resolution: float) -> tuple[float, float, float]:
    xs = [vertex[0] for tri in triangles for vertex in tri]
    ys = [vertex[1] for tri in triangles for vertex in tri]
    zs = [vertex[2] for tri in triangles for vertex in tri]
    return ((max(xs) - min(xs)) * resolution, (max(ys) - min(ys)) * resolution, (max(zs) - min(zs)) * resolution)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Desk Sense STL exports.")
    parser.add_argument("--resolution", type=float, default=0.4, help="Voxel resolution in mm.")
    parser.add_argument("--output-dir", type=Path, default=Path(__file__).resolve().parent, help="Directory for STL output.")
    args = parser.parse_args()

    params = Params()
    out_dir = args.output_dir.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    if params.actual_wiring_gap < params.wiring_gap_target:
        raise SystemExit(f"Wiring gap {params.actual_wiring_gap:.1f} mm is below target {params.wiring_gap_target:.1f} mm.")

    jobs = {"BOX": build_body(params, args.resolution), "LID": build_lid(params, args.resolution)}
    for suffix, solid in jobs.items():
        components = connected_components(solid)
        if components != 1:
            raise SystemExit(f"{suffix} mesh has {components} disconnected solid components.")
        triangles = solid.triangles()
        manifold, bad_edges = validate_manifold(triangles)
        if not manifold:
            raise SystemExit(f"{suffix} mesh is not manifold ({bad_edges} bad edges).")
        bbox = bbox_mm(triangles, args.resolution)
        write_binary_stl(out_dir / f"desk_sense_{suffix}.stl", triangles, args.resolution, suffix)
        print(f"{suffix}: {len(triangles)} triangles, bbox={bbox[0]:.1f}x{bbox[1]:.1f}x{bbox[2]:.1f} mm, manifold=yes, components={components}")
    print(
        "Stack: "
        f"body={params.body_height:.1f} mm, "
        f"lid={params.lid_height:.1f} mm, "
        f"ESP support={params.esp_support_z - params.floor_thickness:.1f} mm above inner floor, "
        f"wiring gap={params.actual_wiring_gap:.1f} mm, "
        f"USB z={params.usb_cutout_z0:.1f}-{params.usb_cutout_z0 + params.usb_cutout_height:.1f} mm"
    )


if __name__ == "__main__":
    main()
