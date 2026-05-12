# Desk Sense CAD

This folder contains the revised under-desk enclosure for a stacked **HC-SR04 / HC-SR04P** ultrasonic module and an **ESP32 DevKit-class** board.

## Stack layout

- **Bottom layer:** HC-SR04 / HC-SR04P on **1.5 mm** body-floor standoffs.
- **Top layer:** ESP32 DevKit held in **4 retained corner clips** instead of screw posts, with the PCB underside **9.6 mm above the inner floor**.
- **Inter-board gap:** about **6.5 mm** between the top of the sensor PCB and the underside of the ESP32 PCB.
- **USB alignment:** the ESP32 is intentionally shifted toward the USB wall so the connector sits close to the short-edge cutout.

## Main dimensions

- **Footprint:** **70 x 60 mm** (body) / **70 x 84 mm** (with mounting ears)
- **Body:** **22.0 mm** tall
- **Snap-fit lid:** **4.5 mm** overall height
- **Installed total height:** **26.5 mm**
- **Mounting ears:** **12 x 12 mm** at each top corner of the body, top flush with lid top.
- The checked-in STL files are generated at **0.4 mm voxel resolution**. The body lands exactly at **22.0 mm** in the exported mesh, the mounting-ear top rounds to about **22.8 mm**, and the lid rounds up slightly to about **4.8 mm**.

## Why this revision is shorter

The previous body was made taller to accommodate hole-based ESP standoffs and a high USB opening. This revision removes that assumption:

- the ESP32 no longer needs PCB mounting holes
- the board is captured by four corner clips instead of sitting on tall screw posts
- the board is moved closer to the USB wall
- the USB-C opening is reduced and lowered to match the new board position

If your specific sensor board has unusually tall backside components, increase the `esp_support_gap` parameter and regenerate.

## Revised features

- **Retained ESP32 cradle:** four printed corner clips with support shelves and light retaining lips.
- **Dedicated HC-SR04 capture:** low capture walls plus board pads on the floor.
- **Straight-down sensing path:** two **16.8 mm** transducer pass-through holes with surrounding guide tubes.
- **USB-C side cutout:** **12.0 x 7.5 mm** opening on the short edge, lowered to align with the USB-shifted ESP32.
- **Snap-fit lid:** unchanged lid geometry with inner rim and side latch tabs.
- **Under-desk mounting ears:** four external ears at the body top corners, each with a **4.3 mm** clearance hole for an **M4** wood screw into the desk underside. Ear tops are flush with the lid top so both bear flat against the desk. Small wall-side gussets reinforce the joint against screw torque. Total assembled footprint with ears: **70 x 84 mm**.
- **Legacy lid corner holes:** the four through-holes in the lid corners remain from earlier revisions but are not used by the ear-based mount; you can ignore them.
- **Lid vent slots:** vent array in the lid top panel.

## Mounting workflow

1. Print, populate, and close the enclosure (lid snapped onto body).
2. Hold the closed assembly against the underside of the desk, sensor pointing **down** at the floor.
3. Drive four M4 wood screws **upward from below** through the four corner ears into the desk. Pan/truss/washer-head screws work directly; no countersink is needed.
4. To service the electronics, unscrew, then unsnap the lid.

## Board assumptions

- **ESP32 DevKit:** about **52 x 28 mm** PCB, USB-C on a short edge, and reasonably clear PCB corners for the corner clips.
- **HC-SR04 / HC-SR04P:** about **45 x 20 mm** PCB, with transducers on **26 mm** centers.
- **Wiring:** short soldered wires for **VCC / GND / TRIG / ECHO** between boards.

## Printing notes

- Print `desk_sense_BOX.stl` with the **sensor floor on the print bed**. This grows the mounting ears upward as well-supported features (no overhangs) and produces a clean rim for the snap fit.
- Print `desk_sense_LID.stl` with the **outer top face on the bed**.
- PETG is recommended for heat tolerance under a desk.
- Use **0.20 mm** layers and **3+ perimeters**.
- Test-fit your specific ESP32 board before committing to permanent wiring. If your board outline, USB connector, or cable overmold differs, adjust the parameters and regenerate.

## Files

- `desk_sense_box.scad` - parametric OpenSCAD model
- `generate_stl.py` - pure-Python STL generator and validator
- `desk_sense_BOX.stl` - ready-to-slice body
- `desk_sense_LID.stl` - ready-to-slice lid

## Regenerate

```bash
python3 cad/generate_stl.py
```
