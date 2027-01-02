# Ender 3 V2 — setup, profiles and everything learned

Notes from tuning an Ender 3 V2 for PETG, Nov–Dec 2026. Runs **Klipper** on a Raspberry Pi
(Mainsail at http://printer.local) since 2026-12-23; Marlin before that. See `AUDIT_LOG.md` for
the dated history of every change and what it did. Files:

- `klipper/printer.cfg` — the Klipper config, master copy. Includes the `START_PRINT` /
  `END_PRINT` macros and, at the bottom, the `SAVE_CONFIG` block (PID, mesh, Z offset) the Pi
  writes. `make cfg-pull` after any `SAVE_CONFIG`; `make cfg-push` after editing it here.
- `gcode/start.gcode`, `gcode/end.gcode` — reference copy of the slicer start/end G-code (now just
  calls to the macros). The copy that actually prints is inside `presets/printer/*.ini`;
  `make check` lints both. `gcode/marlin/` keeps the Marlin versions for rollback.
- `presets/{printer,print,filament}/` — the PrusaSlicer preset files `make slice` slices with. Edit
  them here; the PrusaSlicer app is not used (2026-12-25). `make pull`/`make push` still sync with
  the app if it is ever used again. `presets/ACTIVE.txt` is the app's last selection.
- `bundles/*.ini` — importable config bundles (File > Import > Import Config Bundle) for setting
  up a fresh PrusaSlicer. The `presets/` mirror is newer than these.
- `printer-state/` — `make snapshot` records of live Klipper state (over the network).
  `marlin-final-2026-12-23.txt` is the last Marlin EEPROM dump, taken before flashing Klipper.

Do **not** use Import Config on a partial `.ini`: it creates a phantom printer preset with a bare
`G28` start G-code that ignores the mesh. Under Klipper a print that does not go through
`START_PRINT` runs without the mesh; `make check` fails any start G-code that skips it.

## Hardware

| Item | Value |
|---|---|
| Printer | Creality Ender 3 V2, board 4.2.2 (STM32F103), CR Touch probe (also the Z endstop) |
| Firmware | **Klipper** v0.14.0-7-ge6c3e65fd since 2026-12-23. Built on the Pi: STM32F103, 28 KiB bootloader, USART1, 250000. Flashed from microSD (new filename each time). Before: mriscoc Marlin 2.1.3 `Ender3V2-422-BLTUBL-MPC`. |
| Host | Raspberry Pi Model B Rev 2 (ARMv6, 1 core, 512 MB), MainsailOS, `printer.local`. Printer on USB `/dev/serial/by-id/usb-1a86_USB_Serial-if00-port0`. |
| Screen | Stock DWIN screen is **blank under Klipper** (not supported). Use Mainsail, also on a phone. Driving it from the Pi's GPIO is possible but not done. |
| Z axis | Dual Z lead screw mod. Right coupler set screws found loose 2026-12-25 (likely the mesh's left-right slope). Mark both couplers to spot slipping. |
| Extruder | Aftermarket geared extruder, Capricorn Bowden tube |
| Hotend | Stock. Practical PETG limit ~6 mm³/s. No silicone sock. |
| Nozzle | 0.6 mm (also have 0.4) |
| Bed | Creality carborundum textured glass; smooth glass on the reverse. No enclosure. |
| Mesh | Klipper `bed_mesh` profile `default`, 6x6, probe area 10,10–185,210 (same grid as the old UBL mesh). `fade_end: 0` (fade OFF). Stored in the `SAVE_CONFIG` block. |
| Probe offset | X −45, Y −6.5 from the nozzle. The probe cannot reach the right ~45 mm of the bed. |
| PID | Hotend Kp 15.806 Ki 0.747 Kd 83.573 (@245 °C); bed Kp 67.521 Ki 2.981 Kd 382.340 (@85 °C). Calibrated 2026-12-23. Klipper has no MPC. |
| E-steps | 112 (geared extruder; confirmed in EEPROM 2026-12-23). Stock was 93. Klipper: rotation_distance 28.571. |
| Z offset | **1.330** on the smooth glass (2026-12-25): `PROBE_CALIBRATE` gave 1.320, then −0.01 babystepped live on a first-layer test; layer measured 0.27 mm for 0.3. Klipper `z_offset` is positive (Marlin used −1.32 to −1.39). Redo live (`make first-layer`) after flipping the glass or changing nozzle. |
| Network | Mainsail at http://printer.local. G-code goes up with `make upload` (Moonraker API) or Mainsail > G-Code Files > Upload. |

Quick status from the Mac: `make snapshot` (writes `printer-state/latest.txt`), or
`curl -s "http://printer.local/printer/objects/query?extruder&heater_bed&print_stats"`.

### Pi gotcha: Moonraker crash after updates

The Pi 1 is ARMv6. Mainsail's Update Manager can install Python packages built for ARMv7, and
Moonraker then dies with SIGILL ("illegal instruction"): Mainsail shows **502 Bad Gateway**.
Fix: find the package (`python -X faulthandler moonraker.py` names it) and rebuild it on the Pi,
`~/moonraker-env/bin/pip install --force-reinstall --no-deps --no-binary <pkg> <pkg>==<version>`.
Hit on 2026-12-22 by markupsafe, charset_normalizer and streaming_form_data.

## Klipper commands that matter

Type these in Mainsail's Console. `SAVE_CONFIG` writes results into `printer.cfg` on the Pi and
restarts Klipper; then `make cfg-pull` here.

| Command | What it does |
|---|---|
| `START_PRINT BED=.. EXTRUDER=..` | Slicer start: bed heat, `G28`, `BED_MESH_PROFILE LOAD=default`, nozzle heat, purge. Never probes. **Stops the print** if no mesh is saved. |
| `BED_MESH_CALIBRATE` | Probe a new 6x6 mesh (hot, soaked bed). Then `SAVE_CONFIG`. |
| `SCREWS_TILT_CALCULATE` | Probe at the 4 bed knobs, report how far to turn each (e.g. `CW 00:10` = 10 minutes on a clock face). Level with this before meshing. |
| `PROBE_CALIBRATE` / `Z_OFFSET_APPLY_PROBE` | Set the probe Z offset; the second one stores a live-babystepped offset. Then `SAVE_CONFIG`. |
| `PID_CALIBRATE HEATER=extruder TARGET=245` | Hotend PID (`heater_bed`, 85 for the bed). Then `SAVE_CONFIG`. |
| `BLTOUCH_DEBUG COMMAND=pin_down` / `pin_up` / `QUERY_PROBE` | CR Touch check: pin moves, `open` when free, `TRIGGERED` when pushed. |
| `SET_GCODE_OFFSET Z_ADJUST=±0.01` | Babystep Z (Mainsail's Z-offset buttons do this). |
| `M221 S<n>` | Flow %, still works. |
| `PAUSE` / `RESUME` / `CANCEL_PRINT` | Mainsail macros. `M600` (slicer color change) calls `PAUSE`. |

Klipper turns heaters and motors off after 30 idle minutes (`[idle_timeout]`). Motors off means
**un-homed**, and the dual Z screws can drift, so home again before probing.

## Marlin commands (retired 2026-12-23, rollback reference)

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

Marlin G-code has no conditionals, so the start script cannot abort on a missing mesh. That
was one reason for moving to Klipper. To roll back, flash a mriscoc `.bin` the same way, restore
settings from `printer-state/marlin-final-2026-12-23.txt`, and switch the presets back to
`gcode/marlin/` (and the `marlin2` flavor).

## Level, mesh and Z offset: the order that works (Klipper)

1. Check the gantry is level: printer off, measure frame top to X gantry at both ends; turn
   one lead screw by hand to match. Couplers tight (see Hardware, Z axis).
2. Clean the bed, heat it to print temp (85 °C), soak 5 min. Home (`G28`).
3. `SCREWS_TILT_CALCULATE`. Turn each knob as told; repeat until all are within ~00:03. Big
   corrections: do about two-thirds of each turn and both knobs on a side together, because a
   four-spring bed rocks across the diagonal. `CW` here means clockwise looking down at the bed,
   which raises that corner (confirmed 2026-12-25).
4. **`G28` again**, then `BED_MESH_CALIBRATE`, then `SAVE_CONFIG`. Turning the knobs moves the bed
   under the old Z reference; meshing without re-homing saved every point ~1 mm high (2026-12-25).
5. Start a real print (`make first-layer MAT=...` then `make upload G=... PRINT=1` is quickest). Babystep Z on the first layer (Mainsail Z-offset buttons) until lines are
   slightly squished with no gaps and no ridges. Then `Z_OFFSET_APPLY_PROBE` and `SAVE_CONFIG`
   (after the print; `SAVE_CONFIG` restarts Klipper).
6. `make cfg-pull`, `make log`, commit.

Mesh and Z offset are additive. The paper test and the purge line are both unreliable on this
printer. Fade must be off (`fade_end: 0`; `make check` enforces it) or the live-tuned value is
wrong after the first few mm.

Textured glass needs the nozzle ~0.05–0.1 mm closer than smooth glass.

## Bed adhesion (PETG on glass)

- Glass surface runs 5–10 °C under the setpoint. First layer bed 90 °C, then 85.
- Textured carborundum side: PETG needs glue stick. Bare, it does not stick at all.
- Smooth side: sticks with glue stick; bare glass sticks *too* well and can chip the glass.
- Clean with dish soap and running water only. Simple Green, vinegar and alcohol all left a
  surfactant film that killed adhesion. Alcohol alone is not a cleaner.
- 0.6 nozzle needs first-layer width ≥ nozzle (0.7 mm). First layer 15 mm/s, fan off 3 layers.
- PLA sticks to either side bare, no glue (owner, 2026-12-26: silk PLA on smooth glass).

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
| Scraping ~1 mm into the print | Mesh fade. Klipper `fade_end: 0` (Marlin: `M420 Z0`). |
| First layer thin in one corner with a mesh | Mesh not loaded: start G-code that skips `START_PRINT` (phantom preset). Or a bogus mesh point: check Mainsail's Heightmap page. |
| Mesh slopes steadily left to right | X gantry not level / dual Z screws out of step (loose coupler). Fix the gantry, then re-mesh. |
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

- Klipper bring-up done 2026-12-25 (PID, knobs, mesh, Z offset). Still open: the silk wall-bond fingernail test now that E-steps are 112 (AUDIT_LOG 12-21).
- E-steps are 112 (confirmed 2026-12-23) but never measured with a 100 mm extrude test; once done, flow back to 100 and tune the slicer multiplier 0.95–0.98.
- Wall-to-wall fusing still marginal on the 0.6 nozzle; next test is 250 °C, fan 25, and reseating the Bowden tube.
