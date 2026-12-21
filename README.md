# 3d-printing

Home base for every 3D printing project and for the printer's settings. If a setting, preset
or fix is not in this repo, it is not real. Each project gets a top-level folder; the printer
itself lives in `ender3v2/`.

| Folder | What |
|---|---|
| `ender3v2/` | Printer facts, start/end G-code, PrusaSlicer presets (mirrored from the app), audit log of every change |
| `trackball/` | Trifoglio trackball for the Ploopy Nano 2 |
| `corredo/` | Corredo carry case and laptop stand |
| `tools/` | `printlab.py`, the state-management tool behind the Makefile; `slice.py`, G-code without the PrusaSlicer window |

## Daily workflow

```
make pull        # after changing anything in PrusaSlicer: copies live presets here, shows the diff
make log T='...' # say what you changed, why, and (later) what happened
make check       # lint + drift + "did you log it?"  — also runs on every commit
git commit
```

```
make push        # after editing a preset in the repo: copies it back into PrusaSlicer (quit the app first)
make snapshot    # optional, printer on USB: records E-steps, Z offset, mesh, PID into ender3v2/printer-state/
make hooks       # one-time: install the pre-commit hook on a fresh clone
```

`make check` fails the commit when:

- a start G-code is missing `M420 S1` after `G28`, has fade on, probes with `G29`, or sets `M92`;
- a 0.6 nozzle print preset has a first-layer width under the nozzle size;
- a live PrusaSlicer preset differs from the repo copy (run `make pull` or `make push`);
- presets or G-code changed without an entry in `ender3v2/AUDIT_LOG.md`.

It warns (but does not fail) on the softer lessons: infill overlap under 35%, Archimedean or
concentric tops, fewer than 4 top layers at 0.3 mm, filament volumetric cap above 6 mm³/s,
PETG first-layer bed under 85 °C, extrusion multiplier outside 0.92–1.05. Each message cites
the audit-log date where that mistake was made.

## Rules

1. Change presets in PrusaSlicer, then `make pull`. Or change them here and `make push`. Never both at once.
2. Every preset or firmware change gets an audit entry **before** the commit, with the result filled in after the next print.
3. Printer-side values (E-steps, Z offset, mesh) are recorded with `make snapshot` when the printer is on USB, otherwise by hand in the audit log.
4. New projects: one folder, a README with parts to print, material, orientation, supports, and a status section. Copy the trackball README's shape.
5. Print settings live in two layers. `ender3v2/presets` says how this printer prints a filament. A project's
   `print.toml` says how that object should be printed (layer height, walls, infill) and holds only what differs.
   Every project has two profiles in it: `proof`, tuned for speed and for testing fits, and `final`, tuned for quality.
   `make slice MAT=silk|petg|tpu FOR=proof|final STL='...'` lays one over the other and writes G-code to `sliced/`.

Requires Python 3 (`.tool-versions` pins 3.14.7 for asdf) and pyserial only for `make snapshot`.
