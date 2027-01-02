#!/usr/bin/env python3
"""slice: turn an STL into G-code with the repo's presets, no PrusaSlicer window.

    python3 -I tools/slice.py --mat silk --for proof part.stl [more.stl ...]

One G-code file per STL lands in sliced/ (git-ignored), named <stl>-<material>-<proof|final>.gcode
(the STL's design material, as in plate-PETG-1, is dropped when slicing in another material).
Settings come in two layers: the printer, print and filament presets in ender3v2/presets
(how this printer prints this filament), then the project's own print.toml, found in the
STL's folder or the nearest one above it (how this object should be printed). Each
project has two profiles there: proof, to test fits fast, and final, the one to keep. After each slice the G-code is
read back and its time, filament, temperatures and peak flow are printed, because
nobody looks at a preview here.

The STL is sliced where it sits: plates are centred on the bed, nothing is re-arranged.
"""
from __future__ import annotations

import argparse
import math
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
from fnmatch import fnmatch
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PRESETS = REPO / "ender3v2" / "presets"
OUT = REPO / "sliced"

PRINTER = "Creality Ender-3 V2 (0.6 mm nozzle) - Modified Gcode"  # Klipper since 2026-12-23, despite the name
MATERIALS = {  # name -> (print preset, filament preset)
    "silk": ("0.30mm Silk PLA 0.6 nozzle @Ender3V2", "Overture Silk PLA Gold 0.6"),
    "petg": ("0.30mm PETG 0.6 nozzle @Ender3V2 V2", "Inland PETG+ Transparent Purple 0.6 V2"),
    "petgcf": ("0.30mm PETG 0.6 nozzle @Ender3V2 V2", "Generic PETG-CF 0.6 steel"),  # hardened nozzle only
    "tpu": ("0.30mm TPU 0.6 nozzle @Ender3V2", "Overture TPU 95A Black 0.6"),
    "tpugreen": ("0.30mm TPU 0.6 nozzle @Ender3V2", "Inland TPU 95A Transparent Green 0.6"),
}
RIGID = {"silk", "petg", "petgcf"}  # a project's [rigid] section covers these; [tpu] covers the rest
# Keys that describe a preset rather than a print; all three presets carry them.
META = re.compile(r"^(inherits|compatible_\w+|\w*_settings_id|\w*_vendor|printer_model|printer_variant|default_\w+_profile)$")
CLIP_STRIP = 8.0  # mm at the bed's front and back that the glass clips may reach (clips: 10 mm onto a 235 mm glass)
FILAMENT_AREA = math.pi * (1.75 / 2) ** 2  # mm2
# The slicer binary: $PRUSA_SLICER, else `prusa-slicer` on PATH (Linux, the agent's container),
# else the macOS app's own CLI (it slices headlessly; no window opens).
MAC_APPS = [Path("/Applications/Original Prusa Drivers/PrusaSlicer.app/Contents/MacOS/PrusaSlicer"),
            Path("/Applications/PrusaSlicer.app/Contents/MacOS/PrusaSlicer"),
            Path.home() / "Applications/PrusaSlicer.app/Contents/MacOS/PrusaSlicer"]


def slicer_binary() -> str | None:
    import os
    env = os.environ.get("PRUSA_SLICER")
    if env:
        return env if Path(env).exists() or shutil.which(env) else None
    return shutil.which("prusa-slicer") or next((str(a) for a in MAC_APPS if a.exists()), None)


def read_preset(kind: str, name: str) -> dict[str, str]:
    path = PRESETS / kind / f"{name}.ini"
    keys = {}
    for line in path.read_text().splitlines():
        if line.startswith("#") or " = " not in line and not line.endswith(" ="):
            continue
        key, _, value = line.partition(" =")
        keys[key.strip()] = value.strip()
    return keys


def merged_config(material: str) -> dict[str, str]:
    """Printer, then print, then filament; a later preset wins a shared key."""
    print_name, filament_name = MATERIALS[material]
    config = {}
    for kind, name in (("printer", PRINTER), ("print", print_name), ("filament", filament_name)):
        config.update({k: v for k, v in read_preset(kind, name).items() if not META.match(k)})
    return config


def project_settings(stl: Path, material: str, profile: str) -> tuple[dict[str, str], Path | None]:
    """The project's print.toml settings for this STL: its profile and material section, then any matching file pattern."""
    found = next((d / "print.toml" for d in stl.resolve().parents if (d / "print.toml").exists()), None)
    if found is None:
        return {}, None
    section = tomllib.loads(found.read_text()).get(profile, {}).get("rigid" if material in RIGID else "tpu", {})
    settings = {k: v for k, v in section.items() if not isinstance(v, dict)}
    for pattern, narrowed in section.items():
        if isinstance(narrowed, dict) and fnmatch(stl.name, pattern):
            settings.update(narrowed)
    return {k: str(v) for k, v in settings.items()}, found


def run_slicer(config: dict[str, str], stl: Path, gcode: Path) -> str:
    with tempfile.NamedTemporaryFile("w", suffix=".ini", delete=False) as f:
        f.write("".join(f"{k} = {v}\n" for k, v in sorted(config.items())))
    (x0, x1), (y0, y1) = bed_limits(config)
    centre = f"{(x0 + x1) / 2:g},{(y0 + y1) / 2:g}"
    done = subprocess.run(
        [slicer_binary(), "--export-gcode", "--center", centre, "--load", f.name, "--output", str(gcode), str(stl)],
        capture_output=True, text=True)
    Path(f.name).unlink()
    if done.returncode or not gcode.exists():
        sys.exit(f"slicing {stl.name} failed:\n{done.stdout}{done.stderr}")
    return done.stdout + done.stderr


def report(gcode: Path) -> dict:
    """Read the G-code back: what the printer will really be told to do."""
    x = y = None
    feed = 0.0
    peak_flow, e_total = 0.0, 0.0
    lo, hi = [math.inf, math.inf], [-math.inf, -math.inf]
    nozzle, bed, facts = set(), set(), {}
    word = re.compile(r"([XYEFS])(-?\d*\.?\d+)")
    printing = False  # the start G-code's purge line is not part of the print
    for raw in gcode.read_text().splitlines():
        if raw.startswith(";"):
            printing = printing or raw.startswith(";LAYER_CHANGE")
            m = re.match(r"; (estimated printing time \(normal mode\)|filament used \[g\]|filament used \[mm\]) = (.+)", raw)
            if m:
                facts[m.group(1)] = m.group(2)
            continue
        line = raw.split(";")[0]
        w = {k: float(v) for k, v in word.findall(line)}
        if line.startswith(("M104", "M109")) and w.get("S"):
            nozzle.add(int(w["S"]))
        elif line.startswith(("M140", "M190")) and w.get("S"):
            bed.add(int(w["S"]))
        elif line.startswith("G1"):
            feed = w.get("F", feed)
            nx, ny, e = w.get("X", x), w.get("Y", y), w.get("E", 0.0)
            if printing and e > 0 and x is not None and (nx, ny) != (x, y):
                dist = math.hypot(nx - x, ny - y)
                peak_flow = max(peak_flow, e * FILAMENT_AREA / dist * feed / 60)
                e_total += e
                for i, v in enumerate((nx, ny)):
                    lo[i], hi[i] = min(lo[i], v), max(hi[i], v)
            x, y = nx, ny
    return dict(time=facts.get("estimated printing time (normal mode)", "?"),
                grams=facts.get("filament used [g]", "?"), nozzle=sorted(nozzle), bed=sorted(bed),
                peak_flow=peak_flow, x=(lo[0], hi[0]), y=(lo[1], hi[1]))


def bed_limits(config: dict[str, str]) -> tuple[tuple[float, float], tuple[float, float]]:
    """(x min, x max), (y min, y max) from the printer preset's bed_shape."""
    corners = [tuple(map(float, c.split("x"))) for c in config["bed_shape"].split(",")]
    xs, ys = zip(*corners)
    return (min(xs), max(xs)), (min(ys), max(ys))


def off_bed(r: dict, bed_x, bed_y) -> bool:
    return r["x"][0] < bed_x[0] or r["x"][1] > bed_x[1] or r["y"][0] < bed_y[0] or r["y"][1] > bed_y[1]


def gcode_stem(stem: str, material: str) -> str:
    """Drop the STL's design material (compasso-plate-PETG-1) when slicing it in another one,
    so a silk proof is not named PETG: compasso-plate-1."""
    parts = stem.split("-")
    if material.lower() not in (p.lower() for p in parts):
        parts = [p for p in parts if p.upper() not in {"PETG", "TPU", "PLA"}]
    return "-".join(parts)


def slice_and_read(config: dict[str, str], stl: Path, gcode: Path) -> tuple[dict, list[str]]:
    output = run_slicer(config, stl, gcode)
    lines = [line.strip() for line in output.splitlines() if line.strip()]
    # PrusaSlicer puts the file name on the line after a warning and the reason on the one after that.
    notes = [f"slicer warns: {lines[i + 2]}" for i, line in enumerate(lines[:-2]) if line.startswith("print warning")]
    return report(gcode), notes


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--mat", required=True, choices=sorted(MATERIALS))
    ap.add_argument("--for", dest="profile", required=True, choices=("proof", "final"), help="proof: fast fit test. final: the one to keep")
    ap.add_argument("stl", nargs="+", type=Path)
    args = ap.parse_args()
    if not slicer_binary():
        sys.exit("no PrusaSlicer CLI found: install the PrusaSlicer app (macOS), apt-get install prusa-slicer (Linux), or set PRUSA_SLICER=/path/to/binary")

    preset = merged_config(args.mat)
    cap = float(preset["filament_max_volumetric_speed"])
    OUT.mkdir(exist_ok=True)
    bad = 0
    bed_x, bed_y = bed_limits(preset)
    for stl in args.stl:
        gcode = OUT / f"{gcode_stem(stl.stem, args.mat)}-{args.mat}-{args.profile}.gcode"
        project, source = project_settings(stl, args.mat, args.profile)
        unknown = sorted(set(project) - set(preset))
        if unknown:
            sys.exit(f"{source}: not PrusaSlicer settings in the presets: {', '.join(unknown)}")
        config = {**preset, **project}
        r, notes = slice_and_read(config, stl, gcode)
        if off_bed(r, bed_x, bed_y):  # a plate that fills the bed leaves no room for the skirt; the purge line still primes
            r, notes = slice_and_read({**config, "skirts": "0"}, stl, gcode)
            notes.append("skirt dropped: the plate fills the bed")
        print(f"{gcode.relative_to(REPO)}\n  time {r['time']}, {r['grams']} g, nozzle {config['first_layer_temperature']}/{config['temperature']} C, "
              f"bed {config['first_layer_bed_temperature']}/{config['bed_temperature']} C\n"
              f"  peak flow {r['peak_flow']:.1f} mm3/s (cap {cap:g}), "
              f"X {r['x'][0]:.0f}..{r['x'][1]:.0f}, Y {r['y'][0]:.0f}..{r['y'][1]:.0f}")
        if project:
            print(f"  {source.relative_to(REPO)} [{args.profile}]: " + ", ".join(f"{k} {v}" for k, v in project.items()))
        else:
            print(f"  no {args.profile} settings for this material in the project's print.toml: printer presets only")
        for note in notes:
            print(f"  note: {note}")
        problems = []
        if r["peak_flow"] > cap * 1.10:  # short segments round a little high
            problems.append("flow over the filament's cap")
        if off_bed(r, bed_x, bed_y):
            problems.append("extrusion off the bed")
        if r["y"][0] < CLIP_STRIP or r["y"][1] > 220 - CLIP_STRIP:
            problems.append("extrusion in the glass clips' strip, front or back")
        start = f"START_PRINT BED={config['first_layer_bed_temperature']} EXTRUDER={config['first_layer_temperature']}"
        if start not in gcode.read_text():
            problems.append(f"the G-code does not call `{start}`")
        for p in problems:
            print(f"  PROBLEM: {p}")
        bad += bool(problems)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
