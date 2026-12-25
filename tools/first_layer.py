#!/usr/bin/env python3
"""first_layer: a one-layer test square for setting the Z offset live, no slicer needed.

Temperatures, first-layer width, height, speed and extrusion multiplier come from the same repo
presets `make slice` uses (tools/slice.py MATERIALS), so the test prints like a real first layer.
The square is centred on the bed, inside the probed mesh and clear of the glass clips. It goes
through START_PRINT (home, load mesh, purge) and END_PRINT like any print.

While it prints, babystep Z in Mainsail (-0.01 on gaps, +0.01 on ridges or scraping), then
Z_OFFSET_APPLY_PROBE, and SAVE_CONFIG after it finishes (README: Level, mesh and Z offset).

    make first-layer MAT=silk            # writes sliced/first-layer-silk.gcode
    make upload G=sliced/first-layer-silk.gcode PRINT=1
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import slice as slicer  # noqa: E402  (tools/slice.py: presets and material names)

CENTRE = (110.0, 110.0)  # nozzle coordinates; bed is 220 x 220 in the slicer's bed_shape
PERIMETERS = 2


def build(material: str, size: float) -> str:
    c = slicer.merged_config(material)
    first = lambda k: c[k].split(",")[0].strip()  # multi-extruder values are comma lists
    h = float(c["first_layer_height"])
    w = float(c["first_layer_extrusion_width"])
    nozzle = float(first("nozzle_diameter"))
    if w < nozzle:
        raise SystemExit(f"first_layer_extrusion_width {w} < nozzle {nozzle}; nothing sticks (2026-11-23)")
    mult = float(first("extrusion_multiplier"))
    speed = float(c["first_layer_speed"])  # mm/s
    cap = float(first("filament_max_volumetric_speed") or 0)
    area = (w - h) * h + math.pi * (h / 2) ** 2  # PrusaSlicer's rounded-rectangle bead
    if cap and area * speed > cap:
        speed = cap / area
    e_per_mm = area / (math.pi * (float(first("filament_diameter")) / 2) ** 2) * mult
    spacing = w - h * (1 - math.pi / 4)  # bead overlap PrusaSlicer uses for solid infill
    bed, temp = first("first_layer_bed_temperature"), first("first_layer_temperature")
    f = speed * 60

    out = [
        f"; first-layer Z offset test: {size:.0f} x {size:.0f} mm, {material}, layer {h} mm, width {w} mm,",
        f"; {speed:.1f} mm/s, multiplier {mult}, {e_per_mm:.5f} mm filament per mm. Made by tools/first_layer.py.",
        "SET_PRINT_STATS_INFO TOTAL_LAYER=1",
        f"START_PRINT BED={bed} EXTRUDER={temp}",
        "G90", "M83", "M107 ; fan off on the first layer",
        "SET_PRINT_STATS_INFO CURRENT_LAYER=1",
    ]
    x0, y0 = CENTRE[0] - size / 2, CENTRE[1] - size / 2
    x1, y1 = x0 + size, y0 + size

    def line(x, y, length):
        return f"G1 X{x:.3f} Y{y:.3f} E{length * e_per_mm:.5f} F{f:.0f}"

    out += ["G1 Z2 F600", f"G0 X{x0:.3f} Y{y0:.3f} F6000", f"G1 Z{h} F600"]
    for i in range(PERIMETERS):  # loops, outside in
        a, b, cx, cy = x0 + i * spacing, y0 + i * spacing, x1 - i * spacing, y1 - i * spacing
        if i:
            out.append(f"G1 X{a:.3f} Y{b:.3f} F{f:.0f}")
        out += [line(cx, b, cx - a), line(cx, cy, cy - b), line(a, cy, cx - a), line(a, b, cy - b)]
    # serpentine fill inside the loops, lines along X
    inset = PERIMETERS * spacing
    fx0, fx1 = x0 + inset, x1 - inset
    y = y0 + inset
    out.append(f"G1 X{fx0:.3f} Y{y:.3f} F{f:.0f}")
    left = True
    while y <= y1 - inset + 1e-6:
        out.append(line(fx1 if left else fx0, y, fx1 - fx0))
        left = not left
        y += spacing
        if y <= y1 - inset + 1e-6:
            out.append(f"G1 Y{y:.3f} E{spacing * e_per_mm:.5f} F{f:.0f}")  # step over at the edge, extruding
    out += ["END_PRINT", ""]
    return "\n".join(out)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mat", required=True, choices=sorted(slicer.MATERIALS))
    ap.add_argument("--size", type=float, default=70.0, help="square side in mm (default 70)")
    args = ap.parse_args()
    if not 20 <= args.size <= 150:
        ap.error("--size must be 20-150 mm")
    slicer.OUT.mkdir(exist_ok=True)
    path = slicer.OUT / f"first-layer-{args.mat}.gcode"
    path.write_text(build(args.mat, args.size))
    print(f"wrote {path.relative_to(slicer.REPO)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
