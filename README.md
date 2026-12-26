# 3d-printing

Home base for every 3D printing project and for the printer's settings. If a setting, preset
or fix is not in this repo, it is not real. Each project gets a top-level folder; the printer
itself lives in `ender3v2/`.

| Folder | What |
|---|---|
| `ender3v2/` | Printer facts, Klipper `printer.cfg`, start/end G-code, PrusaSlicer presets (mirrored from the app), audit log of every change |
| `trackball/` | Trifoglio trackball for the Ploopy Nano 2 |
| `corredo/` | Corredo carry case and laptop stand |
| `saliscendi/` | Saliscendi hinged screen for 6x6 slides |
| `tools/` | `printlab.py`, the state-management tool behind the Makefile; `slice.py`, G-code without the PrusaSlicer window |

## Daily workflow

```
make pull        # after changing anything in PrusaSlicer: copies live presets here, shows the diff
make cfg-pull    # after a SAVE_CONFIG on the printer (PID, mesh, Z offset): copies the Pi's printer.cfg here
make log T='...' # say what you changed, why, and (later) what happened
make check       # lint + drift + "did you log it?"  — also runs on every commit
git commit
```

```
make push        # after editing a preset in the repo: copies it back into PrusaSlicer (quit the app first)
make cfg-push    # after editing ender3v2/klipper/printer.cfg: uploads it to the Pi (RESTART=1 reloads Klipper)
make snapshot    # optional, Pi online: records E-steps, Z offset, mesh, PID into ender3v2/printer-state/
make hooks       # one-time: install the pre-commit hook on a fresh clone
```

`make check` fails the commit when:

- a start G-code does not go through `START_PRINT` (or `G28` + `BED_MESH_PROFILE LOAD`), still
  uses Marlin's `M420`, probes every print (`G29`/`BED_MESH_CALIBRATE`), or overrides E-steps;
- a printer preset is not the `klipper` G-code flavor, or auto-emits temperatures before `START_PRINT`;
- `printer.cfg` has E-steps other than 112 (rotation_distance 28.571), mesh fade on, or a
  `START_PRINT` that skips loading the mesh;
- a 0.6 nozzle print preset has a first-layer width under the nozzle size;
- a live PrusaSlicer preset differs from the repo copy (run `make pull` or `make push`), or the
  Pi's `printer.cfg` differs from the repo copy (`make cfg-pull` or `make cfg-push`). Drift checks
  run in `make check`, not in the commit hook;
- presets, G-code or `printer.cfg` changed without an entry in `ender3v2/AUDIT_LOG.md`.

It warns (but does not fail) on the softer lessons: infill overlap under 35%, Archimedean or
concentric tops, fewer than 4 top layers at 0.3 mm, filament volumetric cap above 6 mm³/s,
PETG first-layer bed under 85 °C, extrusion multiplier outside 0.92–1.05, no saved mesh or PID
in `printer.cfg`, object labels off (Mainsail cannot exclude objects). Each message cites
the audit-log date where that mistake was made.

## Rules

1. Change presets in PrusaSlicer, then `make pull`. Or change them here and `make push`. Never both at once.
   Same for `printer.cfg`: `SAVE_CONFIG` on the printer then `make cfg-pull`, or edit here then `make cfg-push`
   (which refuses if the Pi has newer `SAVE_CONFIG` data).
2. Every preset or firmware change gets an audit entry **before** the commit, with the result filled in after the next print.
3. Printer-side values (E-steps, Z offset, mesh, PID) live in `ender3v2/klipper/printer.cfg` (`make cfg-pull`); `make snapshot` records a readable summary.
4. New projects: one folder, a README with parts to print, material, orientation, supports, and a status section. Copy the trackball README's shape.
5. Print settings live in two layers. `ender3v2/presets` says how this printer prints a filament. A project's
   `print.toml` says how that object should be printed (layer height, walls, infill) and holds only what differs.
   Every project has two profiles in it: `proof`, tuned for speed and for testing fits, and `final`, tuned for quality.
   `make slice MAT=silk|petg|tpu FOR=proof|final STL='...'` lays one over the other and writes G-code to `sliced/`.

Requires Python 3 (`.tool-versions` pins 3.14.7 for asdf), stdlib only. The Pi is reached at
`printer.local` (override with `PRINTER_HOST=...`).
