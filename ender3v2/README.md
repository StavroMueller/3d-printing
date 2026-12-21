# Ender 3 V2 — setup, profiles and everything learned

Notes from tuning an Ender 3 V2 for PETG, Nov–Dec 2026. See `AUDIT_LOG.md` for the dated
history of every change and what it did. Files:

- `gcode/start.gcode`, `gcode/end.gcode` — reference copy of the start/end G-code. The copy that
  actually prints is inside `presets/printer/*.ini`; `make check` lints both.
- `presets/{printer,print,filament}/` — exact mirror of the PrusaSlicer preset files. `make pull`
  refreshes it, `make push` sends it back. `presets/ACTIVE.txt` records which were selected.
- `bundles/*.ini` — importable config bundles (File > Import > Import Config Bundle) for setting
  up a fresh PrusaSlicer. The `presets/` mirror is newer than these.
- `printer-state/` — EEPROM dumps from `make snapshot` (optional, needs USB).

Do **not** use Import Config on a partial `.ini`: it creates a phantom printer preset with a bare
`G28` start G-code that ignores the mesh. If bed leveling ever shows OFF mid-print, that is why.

## Hardware

| Item | Value |
|---|---|
| Printer | Creality Ender 3 V2, CR Touch probe |
| Firmware | mriscoc Professional 2.1.3, build `Ender3V2-422-BLTUBL-MPC` (UBL leveling, MPC temp control) |
| Serial | 250000 baud (not 115200). macOS: `/dev/cu.usbserial-14140`. Opening the port does not reset the board. |
| Extruder | Aftermarket geared extruder, Capricorn Bowden tube |
| Hotend | Stock. Practical PETG limit ~6 mm³/s. No silicone sock. |
| Nozzle | 0.6 mm (also have 0.4) |
| Bed | Creality carborundum textured glass; smooth glass on the reverse. No enclosure. |
| Mesh | UBL slot 0, 9x9, stored in EEPROM. Fade OFF. |
| E-steps | 112, set by the owner on the screen 2026-12-21 (was the stock 93, about 17% lean for the geared extruder). An estimate, not yet measured with a 100 mm extrusion test. |
| Z offset | Around -1.32 to -1.39, set LIVE on the first layer, never by paper. |
| Network | None. Prints from microSD. PrusaSlicer cannot print over USB. |

Quick USB session (printer must be idle, not printing from SD):

```
ASDF_PYTHON_VERSION=3.14.7 python3 -I -c '
import serial,time
s=serial.Serial("/dev/cu.usbserial-14140",250000,timeout=2); time.sleep(2)
for c in [b"M420 V\n", b"M851\n", b"M92\n", b"M503\n"]:
    s.write(c); time.sleep(1.5); print(s.read_all().decode(errors="ignore"))'
```

## Marlin commands that matter

| Command | What it does |
|---|---|
| `G28` | Home. **Disables bed leveling.** Must be followed by `M420 S1`. |
| `M420 S1` | Enable leveling with the mesh in EEPROM. Never probes. Fails silently (`Failed to enable Bed Leveling`) if no mesh. |
| `M420 Z0` | Fade off. With fade on, a live-tuned Z offset drifts low over the first 10 mm and the nozzle plows into the print ~1 mm up. |
| `M420 V` | Print the mesh. Use it to confirm leveling is ON. |
| `M421 I<x> J<y> Z<h>` | Edit one mesh point. Used once to fix a bogus -1.37 at (8,8): `M421 I8 J8 Z0.04`. |
| `M851 Z<n>` | Z probe offset. |
| `M92 E<n>` | E-steps. |
| `M221 S<n>` | Flow %. |
| `M500` | Store to EEPROM. Nothing survives power-off without it. |
| `M503` | Dump settings. |

Marlin G-code has no conditionals, so the start script cannot abort on a missing mesh.
Options: look for the grid from `M420 V`, an OctoPrint response plugin, or Klipper.

## Mesh and Z offset: the order that works

1. Clean the bed, heat it to print temp, soak 5 min.
2. Level (probe the grid). Store Settings.
3. Start a real print. Live-adjust Z on the first layer until lines are slightly squished with no gaps and no ridges.
4. Store Settings again, in the pause or right after.

Mesh and Z offset are additive. The paper test and the purge line are both unreliable on this
printer. Fade must be off (`M420 Z0` in the start G-code) or the live-tuned value is wrong
after the first few mm.

Textured glass needs the nozzle ~0.05–0.1 mm closer than smooth glass.

## Bed adhesion (PETG on glass)

- Glass surface runs 5–10 °C under the setpoint. First layer bed 90 °C, then 85.
- Textured carborundum side: PETG needs glue stick. Bare, it does not stick at all.
- Smooth side: sticks with glue stick; bare glass sticks *too* well and can chip the glass.
- Clean with dish soap and running water only. Simple Green, vinegar and alcohol all left a
  surfactant film that killed adhesion. Alcohol alone is not a cleaner.
- 0.6 nozzle needs first-layer width ≥ nozzle (0.7 mm). First layer 15 mm/s, fan off 3 layers.
- PLA sticks to either side bare.

## Filament

**Inland PETG+ transparent purple**

- Temp tower (0.4 nozzle): 230 °C print, 235 first layer, bed 80/85.
- 0.6 nozzle at 0.3 mm layers: 240–250 °C. Walls not fusing to each other = too cold or too much fan; go to 250 and fan max 25%.
- Hygroscopic. Spool from June was at 35% RH and bubbled, blobbed and strung. Drying to ~15% RH fixed it. Keep in the dryer.
- Extrusion multiplier 0.95–0.98 once E-steps are right. Don't go past 1.02 or under 0.94; outside that the printer-side flow is wrong.
- Retraction 4 mm @ 40 mm/s after the geared extruder (was 6).
- Volumetric cap 6 mm³/s in the filament preset. 11 caused wispy top layers on the stock hotend.

**Inland TPU 95A transparent green**: 225/220 °C, bed 50/45, multiplier 1.08, volumetric 1.8, retract 1.5 @ 20, no lift/wipe, fan 60–90 off first 2.

## Slicer settings that fixed specific problems

| Symptom | Fix |
|---|---|
| Infill not bonding to walls | Infill/perimeters overlap 25% → 40% (Print > Advanced). Then infill speed 40. |
| Top layer ridged, lines too far apart | Under-extrusion: check flow first. Top pattern Monotonic (not Archimedean/Concentric). Top solid layers 5 at 0.3 mm. Top speed 20. |
| Lighter/matte bands on transparent walls | Fan and speed changes. Lock min fan = max fan; "slow down if layer time below" 5 s; disable dynamic overhang fan/speed. |
| Perimeter not adhering a few layers up | Fan kicking in at layer 4 too hard. Lower max fan, use dynamic fan, or no fan. |
| Walls not fusing to each other | Temp +10, fan max 25, perimeters 30/25 mm/s, check Bowden tube seated in the heat break. |
| Filament dragged between islands, blobs riding the nozzle | Wet filament. Dry it. Then retraction 4 mm, wipe on. |
| Wavy walls, missed perimeters | Loose Y belt. Tension it. |
| Scraping ~1 mm into the print | Mesh fade. `M420 Z0`. |
| First layer thin in one corner with a mesh | Leveling OFF: phantom printer preset with bare `G28`. Or a bogus mesh point: check `M420 V`. |
| Dim/glittery transparent | Use the Clear bundle: 0.3 layers, 100% aligned rectilinear, 245 °C, no fan, overlap 35%, slow. |

Other settings used: scarf seams, seam rear, organic supports (contact 0.3, off by default),
ironing top-only at 10–15% flow / 15 mm/s for a glassy top, variable layer height
(select object, press L, Adaptive then Smooth) for domed parts. For a final cosmetic
print on the 0.6 nozzle use 0.2 mm layers; 0.4 nozzle 0.12–0.16.

## Temperature tower

gaaZolee Smart compact temperature calibration tower, PETG: https://www.thingiverse.com/thing:2729076
Hottest floor at the bottom. Set 250, add `M104 S245 … S230` custom G-code at each floor in
the preview slider. Downloaded pre-sliced towers may contain `M92 E137` and `G29`; strip them.

## Open items

- E-steps set to 112 on 2026-12-21 but never measured. A 100 mm extrusion test would trim it; then tune the slicer multiplier 0.95–0.98.
- Wall-to-wall fusing still marginal on the 0.6 nozzle; next test is 250 °C, fan 25, and reseating the Bowden tube.
