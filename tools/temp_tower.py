#!/usr/bin/env python3
"""temp_tower: two pillars printed in temperature bands, to pick a filament temperature.

Stringing shows as hairs across the 20 mm gap between the pillars (every layer travels it,
so each band uses the preset's real retraction, wipe and travel). Bonding shows by trying a
fingernail between the walls of each band. The coolest band with no split walls is the pick.

Reading it needs no ruler: a groove runs round both pillars at every band change, and the
front of the left pillar carries one raised tab in band 1, two in band 2, and so on.

Sliced by the real slicer with the repo presets (tools/slice.py), so only the nozzle
temperature changes from band to band. Bands run from the hottest at the bottom upwards.

    make temp-tower MAT=silk TEMPS=230,225,220,215,210   # writes sliced/temp-tower-silk.gcode
    make upload G=sliced/temp-tower-silk.gcode PRINT=1
"""
from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import slice as slicer  # noqa: E402

PILLAR, GAP, BASE_H, BAND_H = 10.0, 20.0, 0.9, 4.8  # mm; base and bands are whole 0.3 mm layers
GROOVE_DEPTH = 0.8                   # mm into each pillar, one layer either side of a band change
TAB_W, TAB_GAP, TAB_OUT, TAB_H = 1.3, 0.7, 1.5, 2.4  # band-number tabs on the left pillar's front


def box(x0, y0, z0, x1, y1, z1) -> list[str]:
    v = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    faces = [(0, 2, 1), (1, 2, 3), (4, 5, 6), (5, 7, 6), (0, 1, 4), (1, 5, 4),
             (2, 6, 3), (3, 6, 7), (0, 4, 2), (2, 4, 6), (1, 3, 5), (3, 7, 5)]
    out = []
    for a, b, c in faces:
        out += ["facet normal 0 0 0", " outer loop"] + [f"  vertex {v[i][0]} {v[i][1]} {v[i][2]}" for i in (a, b, c)] + [" endloop", "endfacet"]
    return out


def tower_stl(path: Path, bands: int, lh: float) -> None:
    half = GAP / 2 + PILLAR
    lines = ["solid tower"]
    lines += box(-half - 3, -PILLAR / 2 - 3, 0, half + 3, PILLAR / 2 + 3, BASE_H)  # base slab ties the pillars down
    # pillars as a stack: full section, then a narrower one where each groove is
    cuts = [BASE_H + k * BAND_H for k in range(1, bands)]
    z = BASE_H
    spans = []
    for c in cuts:
        spans += [(z, c - lh, 0.0), (c - lh, c + lh, GROOVE_DEPTH)]
        z = c + lh
    spans.append((z, BASE_H + bands * BAND_H, 0.0))
    for z0, z1, d in spans:
        lines += box(-half + d, -PILLAR / 2 + d, z0, -GAP / 2 - d, PILLAR / 2 - d, z1)
        lines += box(GAP / 2 + d, -PILLAR / 2 + d, z0, half - d, PILLAR / 2 - d, z1)
    # band-number tabs, sunk 0.5 mm into the left pillar's front face so they fuse with it
    left_mid = -(GAP / 2 + PILLAR / 2)
    for k in range(1, bands + 1):
        zmid = BASE_H + (k - 0.5) * BAND_H
        width = k * TAB_W + (k - 1) * TAB_GAP
        for i in range(k):
            x0 = left_mid - width / 2 + i * (TAB_W + TAB_GAP)
            lines += box(x0, -PILLAR / 2 - TAB_OUT, zmid - TAB_H / 2, x0 + TAB_W, -PILLAR / 2 + 0.5, zmid + TAB_H / 2)
    path.write_text("\n".join(lines + ["endsolid tower", ""]))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mat", required=True, choices=sorted(slicer.MATERIALS))
    ap.add_argument("--temps", required=True, help="comma list, hottest first, e.g. 230,225,220,215,210")
    args = ap.parse_args()
    temps = [int(t) for t in args.temps.split(",")]
    if sorted(temps, reverse=True) != temps or not all(170 <= t <= 260 for t in temps):
        ap.error("temps must run hottest first, 170-260 C")
    if not slicer.slicer_binary():
        sys.exit("no PrusaSlicer CLI found (see tools/slice.py)")

    config = slicer.merged_config(args.mat)
    lh, flh = float(config["layer_height"]), float(config["first_layer_height"])
    config["first_layer_temperature"] = config["temperature"] = str(temps[0])
    hooks = []
    for k, t in enumerate(temps):
        z = BASE_H + k * BAND_H                   # band k starts at this height
        n = round(z / lh)                         # layer_num whose bottom is z (layer n spans z..z+lh)
        hooks.append(f"{{if layer_num == {n}}}M104 S{t}\\nRESPOND MSG=\"temp tower band {k + 1}: {t} C\"{{endif}}")
    config["layer_gcode"] = config.get("layer_gcode", "") + "\\n" + "".join(hooks)

    slicer.OUT.mkdir(exist_ok=True)
    gcode = slicer.OUT / f"temp-tower-{args.mat}.gcode"
    with tempfile.TemporaryDirectory() as d:
        stl = Path(d) / "temp-tower.stl"
        tower_stl(stl, len(temps), lh)
        r, notes = slicer.slice_and_read(config, stl, gcode)
    print(f"wrote {gcode.relative_to(slicer.REPO)}")
    print(f"  bands bottom to top: {', '.join(f'{k + 1} tab{'s' * bool(k)} = {t} C' for k, t in enumerate(temps))}")
    print(f"  ({BAND_H:g} mm each above a {BASE_H:g} mm base; a groove marks every change)")
    print(f"  time {r['time']}, {r['grams']} g, peak flow {r['peak_flow']:.1f} mm3/s")
    for n in notes:
        print(f"  note: {n}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
