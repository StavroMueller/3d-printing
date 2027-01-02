# Ender 3 V2 audit log

Every change to the printer, firmware settings, slicer presets or workflow, with what it was
meant to fix, what actually happened, and the lesson. Newest at the bottom. Add an entry with
`make log` before committing a preset change. If a change is not here, it did not happen.

Format: **date** — change — *why* — **result** — lesson.

---

## 2026-11-09 — Start/end G-code written; mesh loads instead of probing
- Start G-code: `G28` then `M420 S1`, `M420 V`. End G-code retract/park.
- *Why:* prints had "weird offsets". `G28` disables leveling in Marlin, so the saved mesh was never used.
- **Result:** worked once the right printer preset was active (see 11-10).
- Lesson: Marlin cannot abort on a missing mesh (no conditionals). `M420 V` is the only built-in check.

## 2026-11-09 — Temp tower, Inland PETG+ transparent purple, 0.4 nozzle
- gaaZolee tower, 220–260 °C. Downloaded pre-sliced G-code contained `M92 E137` and `G29`; both stripped.
- **Result:** 230 °C print, 235 first layer, bed 80. Owner: "230 is about the right temp."
- Lesson: never trust a downloaded G-code's header. Check for `M92`, `G29`, `M851` before sending.
- Feedback: "just tell me which one to download, don't gen your own" — do not generate models when a known-good one exists.
- Feedback: "you don't have to slice it, it's already gcode" / "don't overcomplicate" — PrusaSlicer has no USB print; microSD is the path.

## 2026-11-10 — Phantom printer preset found; first layer thin front-right
- Import Config on a partial `.ini` had created a printer preset with bare `G28` start G-code. Bed Leveling was OFF.
- Fix: switch to the "Modified Gcode" printer preset; delete the phantom.
- 9x9 mesh had a bogus point (8,8) = -1.37. `M421 I8 J8 Z0.04` + `M500`.
- Z offset had drifted to -1.65 and crushed layers.
- **Result:** leveling ON confirmed with `M420 V` during the next print.
- Lesson: only import presets with Import Config **Bundle**. After any import, open Printer Settings and read the start G-code.

## 2026-11-13 — Scraping, globs on nozzle, dragged strings
- Owner: "the head drags filament along ... globs of filament that ride up the nozzle ... scraping off as it builds."
- Tried: retraction tweaks, Z offset, bed temps. Partial help only.
- **Result:** root cause was wet filament (spool open since June, 35% RH).
- Lesson: when PETG bubbles, strings and blobs all at once, dry it before touching any setting.

## 2026-11-17 — Capricorn tube, geared extruder, filament dryer
- Hardware: Capricorn Bowden, geared extruder (E-steps NOT recalibrated), dryer.
- Dried PETG to ~15% RH. Retraction 6 → 4 mm @ 40.
- **Result:** bubbling, blobs and rough layers gone. Owner: "it is working great, no need for your checks."
- Lesson: a geared extruder changes E-steps; this came back as a 120% flow requirement on 11-27.
- Feedback: once it works, stop running diagnostics unless asked.

## 2026-11-20 — Clear PETG bundle (0.4 nozzle) and TPU preset
- `0.30mm CLEAR PETG @Ender3V2` + `Inland PETG+ Transparent Purple CLEAR`: 0.3 layers, 100% aligned rectilinear, 245 °C, no fan, overlap 35%, slow. TPU 95A preset.
- Feedback: "just let me download it through this UI" — deliver files, not instructions to retype.
- **Result:** not yet evaluated for transparency.

## 2026-11-22 — First purge/first extrusion never sticks
- Owner: "the first protrusion from the nozzle when it picks up and puts back down never sticks ... it sticks eventually."
- Tried: priming/wipe changes. "same problem but a little less bad."
- Lesson: this was a bed-prep and Z-offset symptom, resolved by the 11-23/11-27 work, not by slicer changes.

## 2026-11-23 — Textured glass side: nothing sticks
- Owner flipped to the textured side. Cleaned with Simple Green, vinegar, alcohol. "Does not stick AT ALL."
- Bed is Creality carborundum glass, previously used only with PLA.
- Tried: bed 95 ("seemed to stick a bit"), nozzle closer, 0.7 mm first-layer width for the 0.6 nozzle. No glue stick on hand.
- **Result:** dish soap + running water, 90 °C first layer, soak, nozzle 0.05–0.1 closer. Smooth side sticks better.
- Lesson: Simple Green and vinegar leave a surfactant film. Alcohol does not remove it. Soap and water only.
- Lesson: glass runs 5–10 °C below setpoint. "Filament climbs the nozzle" on this bed = too far from the glass.
- Owner asked "would a 0.4 nozzle just be better" — no; the fix was width ≥ nozzle and bed prep.

## 2026-11-25 — Paper-set Z offset floats; mesh vs offset confusion
- Owner: set offset by paper (-1.19), print floats, live-tuned to -1.39, then everything above scrapes.
- "wait so does the mesh set its own z index?" — no; mesh and Z offset are additive.
- **Result:** the scrape above the first layer was mesh **fade** (`M420 Z10`): the live offset was being faded out over 10 mm.
- Fix: `M420 Z0` in the start G-code. Z offset set LIVE on a real first layer, then stored.
- Lesson: never set Z by paper on this printer. Never leave fade on with a live-tuned offset.

## 2026-11-26 — Perimeters not adhering a few layers up; infill fine
- Fan was ramping at layer 4. Lowered fan, enabled dynamic fan speeds.
- Owner, four photos: "This looks so bad." Wispy tops, rough walls. Spool at 15% RH so not moisture.
- **Result:** volumetric cap 11 → 6 mm³/s (stock hotend) fixed the wispy tops.
- Lesson: at 0.3 mm layers and 0.65 width the 0.6 nozzle hits the hotend limit at ~30 mm/s; the slicer must cap it.

## 2026-11-27 — Prints "coming out great"; loose Y belt
- Owner found the Y belt lying slack on the rail and tightened it.
- **Result:** wavy walls and perimeter misses gone.
- Owner: prints better at ~120% screen flow. E-steps on the geared extruder ~17% low.
- Proposed `M92 E112` + `M500`. Owner: "I'm not gonna do that proper fix, too much." Quick fix via screen offered. **Not confirmed applied.**
- Lesson: check belts before blaming the slicer for wall quality.

## 2026-12-01 — Infill not bonding to walls
- Infill/perimeters overlap was 25%. → 40%.
- Live preset check 12-09 confirms 40% is in `0.30mm PETG 0.6 nozzle @Ender3V2 V2`.

## 2026-12-02 — Top layer ridged, "lines too far apart" (photo)
- Top pattern was Archimedean chords; top solid layers 3.
- → Monotonic, 5 top layers, top speed 20–25. Flow checked first (lean flow is the primary cause).
- Live preset 12-09: monotonic, 5 layers, top speed 25. Multiplier set to 1.00.

## 2026-12-03 — Lighter/matte band on transparent wall (photo)
- Diagnosis: fan/speed change (layer-time slowdown + overhang fan) → more opaque band.
- Advice: lock min fan = max fan, slowdown threshold 5 s, disable dynamic overhang fan.
- Live preset 12-09: owner instead set fan 20–30, dynamic fan ON at 80/60/35/20, slowdown 15 s. Colour bands will persist with those values; accepted trade-off for overhangs.

## 2026-12-06 — Layer height for final prints
- Keep 0.3 for working prints. 0.2 on the 0.6 nozzle for cosmetic; variable layer height (L key, Adaptive + Smooth) for domes.
- Lesson: layer height does not fix top-surface ridges.

## 2026-12-08 — Outer walls not fusing to each other or the infill
- Still open. Plan: 250 °C, fan max 25, perimeters 30/25, infill 35, multiplier 1.00, confirm volumetric 6 is in the *filament* preset, reseat the Bowden tube in the heat break.
- Live preset 12-09: temp 240/245, fan 20–30, perimeter 40/25, infill 50. The 250/25 test has not been run yet.

## 2026-12-09 — Repo becomes home base; drift found
- Moved gcode, bundles and notes into `~/git/3d-printing/ender3v2`. Added this log and `tools/printlab.py`.
- **Drift found by the first `make check`:** both live printer presets still had `M420 Z10` (fade ON). The repo `start.gcode` had `Z0` since 11-25, but the fix never made it into the PrusaSlicer printer preset. Owner had set fade to 0 on the printer screen and stored it, but `M420 Z10` in the start G-code sets fade again at every print start, so the printer-side change was overridden and every print since 11-25 still ran with fade on. Fixed in the repo copy and pushed to PrusaSlicer the same day (`make push`, app was closed). Printer EEPROM and start G-code now both say 0.
- Lesson: the slicer's printer preset is the source of truth for start G-code, not a file in a repo. Hence `make check` runs before every commit and diffs live presets against the repo.
- Live filament preset has `filament_max_volumetric_speed = 11`; the 6 cap lives in the print preset. PrusaSlicer uses the lower of the two, so it is effective, but the check flags the filament value so it does not get lost if the print preset changes.
- Feedback: "the USB snapshot steps should be optional, it won't always be plugged in" — `make snapshot` is a separate target, never part of `check` or the commit hook, and exits 0 with "skipped" when the port is absent.

## 2026-12-10 — Overture TPU 95A black presets for the 0.6 nozzle
- New filament preset 'Overture TPU 95A Black 0.6' and print preset '0.30mm TPU 0.6 nozzle @Ender3V2', derived from the PETG 0.6 V2 presets with the Inland TPU recipe: 230/225 C, bed 50/45, multiplier 1.05, cap 2.5 mm3/s, retract 1.5 at 20, no lift or wipe, fan 60-90 off first 2 layers, 3 perimeters, gyroid 25%, 15-30 mm/s
- *Why:* Owner is buying black TPU for the Corredo case
- **Result:** Not printed yet

## 2026-12-10 — TPU 0.6 config bundle
- bundles/Ender3V2_0.6_nozzle_TPU_bundle.ini: the Overture TPU print and filament presets as one importable bundle, no printer section
- *Why:* Owner wants to import, not type
- **Result:** TODO (fill in after the next print)

## 2026-12-11 — Silk PLA presets and bundle for the 0.6 nozzle
- Filament 'Silk PLA 0.6' (220/215 C, bed 60, fan 100, cap 6) and print '0.30mm Silk PLA 0.6 nozzle @Ender3V2' (3 perimeters, gyroid 20%, outer walls 25 mm/s), plus bundles/Ender3V2_0.6_nozzle_Silk_PLA_bundle.ini
- *Why:* Owner is out of PETG and has silk PLA; for Corredo test pieces only
- **Result:** Not printed yet

## 2026-12-18 — Silk PLA preset named for the spool
- Filament preset renamed 'Overture Silk PLA Gold 0.6' (vendor, colour); values unchanged
- *Why:* Owner: Overture silk PLA, gold
- **Result:** TODO (fill in after the next print)

## 2026-12-18 — Silk PLA bonding pass
- Filament 230/230 C (was 220/215), fan 50-70 off first 2 layers (was 100), cap 4 mm3/s (was 6), multiplier 1.03; print walls 25/20 mm/s (was 40/25), inner wall width 0.7, infill 35, solid 30; bundle rebuilt
- *Why:* Owner: silk PLA test piece, walls did not bond, same symptom as PETG on 12-08
- **Result:** Not printed yet. Two filaments with one symptom points at the machine: 100 mm extrusion test and Bowden reseat requested

## 2026-12-21 — make slice: headless slicing from repo presets
- tools/slice.py merges printer+print+filament presets, runs the prusa-slicer CLI, reads the G-code back (time, grams, temps, peak flow, bed bounds); output in sliced/ (git-ignored)
- *Why:* Owner wants G-code made in the cloud session, no PrusaSlicer step
- **Result:** Slices silk and TPU coupons here. Container has PrusaSlicer 2.7.2, owner's app is 2.9.6; no G-code from it printed yet

## 2026-12-21 — Plates clear of the glass clips
- *Why:* TODO
- **Result:** TODO (fill in after the next print)

## 2026-12-21 — Plates clear of the glass clips, slice check uses the bed shape
- plates.py packs into 210 x 190. slice.py checks extrusion against bed_shape and an 8 mm clip strip, drops the skirt when a plate fills the bed, centres on the bed, prints the slicer's warnings
- *Why:* Owner: glass clips reach 10 mm onto the glass at front and back (photo)
- **Result:** 11 plates (7 rigid, 4 TPU) sliced in the container, all inside X 5..215 and Y 12..208. Not printed yet

## 2026-12-21 — Per-project print settings
- corredo/print.toml and trackball/print.toml hold what differs from the printer presets. slice.py finds the nearest print.toml above the STL and lays it over the presets. Corredo rigid: 4 perimeters, 25% infill, 4 bottom layers. Trackball: 0.2 mm layers, palm rest 15% infill
- *Why:* Owner: each project folder should hold print configs optimised for that print
- **Result:** All 11 Corredo plates re-sliced with them. Not printed yet

## 2026-12-21 — Proof and final profiles per project
- print.toml in corredo and trackball now has proof and final sections. make slice takes FOR=proof or final. Corredo proof 0.3 layers, 2 perimeters, 10 percent infill. Corredo final 0.2 layers, 4 perimeters, 25 percent infill, 7 top and 6 bottom layers
- *Why:* Owner: every print gets a proof tuned for fit testing and speed, then a final tuned for quality
- **Result:** 22 Corredo files sliced. Rigid proof 56 h, final 91 h. TPU 12 h either way. Not printed yet

## 2026-12-21 — Silk PLA: longer retraction
- Filament override retract 5.5 mm at 45 mm/s (printer preset is 4 mm at 60). Temperature left at 230 until the wall-bond check is in. Bundle rebuilt
- *Why:* Owner photo of coupon 11 in silk at 230 C: heavy stringing between parts on every layer
- **Result:** Not printed yet

## 2026-12-21 — Silk walls still peel at 230 C: back to E-steps
- None to presets. Diagnosis: this log (11-17, 11-27) has E-steps about 17 percent low at 93 for the geared extruder, fix never confirmed. Start G-code sends M221 S100, so a 120 percent flow set on the screen is reset at every print start
- *Why:* Owner: fingernail goes between the outer walls of coupon 11 and splits them, after the hot and slow bonding pass
- **Result:** Asked owner to read Steps/mm for E on the screen and, if 93, set 112 and store
- Lesson: Read the printer README open items before tuning a filament recipe

## 2026-12-21 — E-steps 93 to 112
- Owner read E steps as 93 on the screen and set 112. Printer README updated
- *Why:* Silk and PETG walls not bonding; printer was feeding about 17 percent lean
- **Result:** TODO: reprint coupon 11 in silk and run the fingernail test

## 2026-12-22 — Klipper config for the move to Mainsail OS
- ender3v2/klipper printer.cfg, macros.cfg and README. New printer preset for Klipper. make slice takes FW=klipper. make check lints the Klipper preset by its START_PRINT macro. Extruder rotation_distance 28.571, equal to 112 steps per mm
- *Why:* Owner is putting Mainsail OS on a Raspberry Pi to control the printer. Board is 4.2.2
- **Result:** Not run on the printer. CR Touch offsets, z_offset, PID and the serial path are starting values to confirm

## 2026-12-23 — Pi (printer.local, MainsailOS): Moonraker crash-loop fixed
- *Why:* Mainsail showed 502 since 12-22; Moonraker killed with SIGILL on every start
- **Result:** Rebuilt markupsafe 3.0.4, charset_normalizer 3.5.3, streaming_form_data 2.1.0 from source in ~/moonraker-env. Moonraker active, API answers. Klipper still in error: no printer.cfg, and the Ender runs Marlin, not Klipper firmware. The Pi has never driven the printer.
- Lesson: Pi is a Model B Rev 2 (ARMv6). Updates can install prebuilt ARMv7 packages that crash it. If Moonraker dies with SIGILL after an update, rebuild the failing package with pip --no-binary.

## 2026-12-23 — Switch Ender 3 V2 from Marlin to Klipper (Pi at printer.local)
- Built Klipper v0.14.0-7-ge6c3e65fd for STM32F103, 28 KiB bootloader, USART1 250000 (klipper-ender3v2-20261223.bin, md5 725162c6258fd338dc902cac6620b262). New ender3v2/klipper/printer.cfg copied to the Pi. E-steps 112 -> rotation_distance 28.571. CR Touch is Z endstop, offsets X-45 Y-6.5 Z1.39 (start value). Mesh 6x6 at 10,10-185,210, fade_end 0. Last Marlin EEPROM saved to printer-state/marlin-final-2026-12-23.txt.
- *Why:* Owner chose Klipper so the Pi and Mainsail can drive the printer; Marlin needs microSD for every print
- **Result:** Flashed OK 2026-12-23 (MCU reports v0.14.0-7-ge6c3e65fd stm32f103xe, Klipper ready, extruder 26 °C, bed 28 °C). PID done 2026-12-23: hotend Kp 15.806 Ki 0.747 Kd 83.573 @245, bed Kp 67.521 Ki 2.981 Kd 382.340 @85 (saved). CR Touch check and homing OK 2026-12-23. Klipper mesh 2026-12-24 (6x6, bed 85 °C soaked 5 min): range 0.389 mm, left edge ~+0.2, right edge ~-0.1, a steady left-to-right slope not in the Marlin mesh (range ~0.17). Saved as default. PENDING: check X gantry level, live Z on first print + Z_OFFSET_APPLY_PROBE. Stock DWIN screen does not work under Klipper. PrusaSlicer start G-code still Marlin (M420 S1) and must move to START_PRINT; make check rules for M420 will need changing.
- Lesson: Marlin's MPC and UBL mesh do not carry over; Klipper uses PID and its own bed_mesh, both redone from scratch.

## 2026-12-25 — Presets, start/end G-code and make check moved to Klipper
- Both printer presets: gcode_flavor klipper, start = SET_PRINT_STATS_INFO TOTAL_LAYER + START_PRINT BED/EXTRUDER, end = END_PRINT, autoemit_temperature_commands 0 (else PrusaSlicer heats before START_PRINT), machine_limits_usage time_estimate_only (Klipper ignores M201/M203), pause = PAUSE, layer change sets CURRENT_LAYER for Mainsail, thumbnails 32x32+300x300. All print presets: gcode_label_objects firmware (exclude objects). gcode/start.gcode + end.gcode now call the macros; Marlin versions kept in gcode/marlin/. printlab: Klipper start-gcode lint (M420 is now an error), printer.cfg lint (E-steps 112, fade_end 0, START_PRINT loads mesh), Pi drift check, cfg-pull/cfg-push via Moonraker, snapshot over the network. Makefile: cfg targets; make log now quotes T.
- *Why:* Printer runs Klipper since 2026-12-23; Marlin M420 S1 in the start G-code would be ignored and print without the mesh
- **Result:** TODO: make push (PrusaSlicer closed), add Physical Printer (OctoPrint type, printer.local), first print

## 2026-12-25 — Live PrusaSlicer changes found by make pull
- Filament Inland PETG+ Transparent Purple 0.6 V2: temp 240 -> 250, first layer 245 -> 250 (the 12-08 250 C wall-fusing test). Print 0.30mm PETG 0.6 nozzle V2: infill 100% (repo) -> 20% (live). New: print 0.30mm Silk PLA 0.6 nozzle, print 0.30mm TPU 0.6 nozzle, filament Overture Silk PLA Gold 0.6, filament Overture TPU 95A Black 0.6. Active: Silk PLA print + Overture Silk PLA Gold.
- *Why:* Changed in PrusaSlicer without make pull; found 2026-12-25 while moving presets to Klipper
- **Result:** TODO: owner to say whether the 250 C test fixed wall fusing (12-08 open item)

## 2026-12-25 — printer.cfg: screws_tilt_adjust, idle_timeout 30 min, M600 macro
- [screws_tilt_adjust] at the 4 knobs (right ones ~17 mm inboard, probe cannot reach), CW-M4. [idle_timeout] 1800 s. [gcode_macro M600] -> PAUSE for slicer color changes.
- *Why:* Level the bed knobs before meshing; default 10 min idle timeout turned motors off, un-homed the printer and broke the first mesh attempt; Klipper has no M600
- **Result:** screws_tilt + idle_timeout live on the Pi 2026-12-25; M600 in repo only until next cfg-push

## 2026-12-25 — Right Z lead screw coupler set screws loose
- Owner found the right-side coupler set screws loose (dual Z lead screw mod).
- *Why:* Klipper mesh 2026-12-24 sloped ~0.3 mm left to right, unlike the Marlin mesh
- **Result:** TODO: tighten, level gantry, re-measure knobs, re-mesh
- Lesson: Check couplers and gantry level before blaming the mesh or the bed.

## 2026-12-25 — Corredo branch merged into the Klipper migration
- Kept from the PR: the live printer.cfg, the Klipper printer presets, printlab and the docs. Kept from the Corredo branch: corredo, make slice and tools/slice.py, the per-project print.toml files, the TPU and silk bundles, and the silk retraction of 5.5 mm at 45 that the PR's live copy predated. Dropped as superseded: the untested klipper/macros.cfg, klipper/README.md and the separate Klipper printer preset. slice.py now slices for Klipper only
- *Why:* Owner asked that PR 1 lose nothing from the Corredo session
- **Result:** make check passes. Coupon 11 slices and calls START_PRINT BED=60 EXTRUDER=230. Nothing printed under Klipper yet

## 2026-12-25 — Bed leveled with SCREWS_TILT_CALCULATE, new mesh
- Gantry re-leveled after the loose right coupler. Knobs (relative to front left) went from right side -1.7 mm to within 0.03 mm in five rounds; CW (looking down) raises a corner. First mesh after leveling was saved without re-homing: every point ~+1.0 mm (would print the first layer ~1 mm high). Re-homed on the hot bed, re-probed: range 0.193 mm, -0.076..+0.116, no left-right slope. Saved as default, cfg-pull.
- *Why:* Mesh 12-24 sloped 0.3 mm left to right; knob readings 12-25 showed 1.3-1.7 mm
- **Result:** Level and meshed. Z offset still the Marlin start value 1.39: PROBE_CALIBRATE, then set live on the first print.
- Lesson: Home again after turning knobs, before BED_MESH_CALIBRATE. Klipper keeps the old Z zero while the bed moves under it.

## 2026-12-25 — Slicing is CLI only; make upload; slicer drift check opt-in
- printlab upload (make upload G=... [PRINT=1]): sends G-code to Moonraker and refuses files without START_PRINT, with M420, probing mid-print or an E-steps override. make check no longer compares presets with the PrusaSlicer app unless SLICER=1; the Pi printer.cfg drift check stays. READMEs: headless workflow, re-home before meshing, CW direction, knob technique.
- *Why:* Owner: slicing is done by the CLI scripts and an agent, not the PrusaSlicer app on the Mac, so the app-drift check could only ever fail
- **Result:** Upload tested: Marlin-style file refused, a test file uploaded and deleted again. make check passes against the Pi.

## 2026-12-25 — Z offset 1.330 on the smooth glass
- PROBE_CALIBRATE (paper, bed 85, nozzle 150): 1.39 -> 1.320. First-layer test (tools/first_layer.py, 70 mm square, silk PLA 230/60, 0.3 x 0.7 mm, 15 mm/s) babystepped -0.01 live, Z_OFFSET_APPLY_PROBE -> 1.330, SAVE_CONFIG, cfg-pull. New make first-layer MAT=... target.
- *Why:* Last Klipper bring-up step; the Marlin value was a starting point only
- **Result:** Owner: looks right. Calipers: 0.27 mm for a 0.3 mm layer (slightly squished, as intended).
- Lesson: PROBE_CALIBRATE's Z already includes the current offset: Z 0 means the old offset was right. The paper check landed within 0.01 of the live-tuned value on smooth glass.

## 2026-12-26 — Silk PLA to 220 C from a temperature tower
- Overture Silk PLA Gold 0.6: temperature and first layer 230 -> 220 C; notes updated. New tools/temp_tower.py + make temp-tower (two pillars, groove and tab count per band). slice.py finds the macOS PrusaSlicer app's CLI.
- *Why:* Stringing on the coupons. 230 C was set to fix bonding that was really E-steps at 93.
- **Result:** Tower 230/225/220/215/210 printed on Klipper: no strings in any band, fingernail test fine in all. 220 picked as the middle with margin. Plate 1 and coupon 11 resliced at 220 (proof: 7h30m/110 g and 1h05m/13 g).
- Lesson: With E-steps 112 on Klipper the old stringing did not come back even at 230 C; the cause was the Marlin-era setup, not heat.

## 2026-12-26 — Silk PLA: no glue
- Silk preset notes and README: bare smooth glass, no glue stick
- *Why:* Owner: adhesion is fine without glue
- **Result:** Plate 1 and coupon 11 resliced and re-uploaded (notes only, G-code moves unchanged)

## 2026-12-26 — G-code named for the material it is sliced in
- slice.py drops the STL's design material (plate-PETG-1) from the G-code name when slicing in another material
- *Why:* Owner: a silk proof file named PETG is misleading
- **Result:** compasso-plate-1-silk-proof.gcode, compasso-test-11-knocks-plate-silk-proof.gcode; PETG-named copies removed from the Pi

## 2026-12-26 — Compasso plate 1 proof printed in silk PLA
- Printed compasso-plate-1-silk-proof.gcode (220 C, bed 60 soaked 10 min, bare smooth glass)
- *Why:* Fit proof of the organizer before PETG
- **Result:** Done in ~7h55m, no errors. Came off the glass cleanly once cool. Plate 2 proof sliced (12h05m, 176 g) and uploaded

## 2026-12-27 — Tree supports for the handle grip only
- corredo/print.toml: support_material = 1 for *handle-grip* (proof and final); plate 3 sliced without its grip half, grip sliced alone with supports
- *Why:* Plate 2 proof: the grip half's screw pockets printed as loose strands. Blanket supports on whole plates spread off the bed and towered under tray rims
- **Result:** Grip alone 1h12m/16 g, trees inside both counterbores (to z 6.6) and a low skirt under the bed-face chamfer. Plate 3 without grip 9h14m/130 g. Both uploaded, not printed

## 2026-12-28 — PETG-CF preset for a hardened steel nozzle
- New filament preset "Generic PETG-CF 0.6 steel" (from the PETG 0.6 V2 preset): abrasive, 250 C, bed 85/80, fan 25-40%, cap 5 mm3/s, density 1.30; `MAT=petgcf` in slice.py and the Makefile
- *Why:* Owner bought PETG-CF for the organizer and ordered a carbon steel 0.6 nozzle; brass would wear out fast
- **Result:** Temp tower sliced at 255/250/245/240/235 (33 min, 7.7 g). Nothing printed yet; brand not recorded. New nozzle needs a fresh Z offset before any print
- Lesson: the stock hotend is PTFE-lined to the nozzle: keep every band at or under 255 C

## 2027-01-01 — Avoid-crossing travel off for Corredo parts (Klipper "Timer too close")
- corredo/print.toml: avoid_crossing_perimeters = 0 in proof and final, rigid and TPU; grip note now says print both halves on one plate
- *Why:* Compasso plate 3 shut Klipper down three times ("MCU 'mcu' shutdown: Timer too close", 1h33-2h06 in, at 100% and 130% speed, original and rotated). With avoid-crossing on, PrusaSlicer wrote ~263 travel runs of 100-160 segments of ~0.07 mm at F10800 (over 2000 moves/s); plate 1, which printed fine, had 1. Ruled out: host load (0.35-0.7, no throttling), the crash position (8 sweeps there, cold and hot), the speed-up, the exact file. gcode_resolution does not touch travel
- **Result:** Re-sliced with it off: 0 such runs. Plates 3 (9h41), 4, 5, 6, 7 and both grip halves on one plate (2h43) all printed complete with no shutdown
- Lesson: on this Pi 1 + CH340 link, dense bursts of tiny fast moves are what break a print, not length. Count them in a new slice before a long print

## 2027-01-01 — Gantry re-levelled and new mesh after moving the printer
- Moved the printer; SCREWS_TILT_CALCULATE (cold, after G28) showed the right side ~0.85 mm off from the left on both front and rear: the right lead screw had turned, not the bed
- *Why:* A gantry tilt shows as both right corners off by the same amount; fix it at the lead screw, not the knobs
- **Result:** Three turns of the right lead screw (+1.34, then -1.10, then about 1/7 turn back). Corners now within 0.14 mm, knobs untouched. BED_MESH_CALIBRATE after 10 min at 60 C: range 0.244 mm, right column ~0.1 mm low. SAVE_CONFIG, cfg-pull; Z offset unchanged at 1.330
- Lesson: 8 mm/turn lead screws are touchy: 1/7 turn is ~1.1 mm. Turn in small steps and re-measure. The HTTP gcode endpoint times out (nginx 504) during a mesh; Klipper keeps probing, so poll bed_mesh, don't retry

## 2027-01-01 — Inland TPU 95A green preset for the 0.6 nozzle
- New filament preset "Inland TPU 95A Transparent Green 0.6" (the Overture TPU 0.6 preset with Inland colour and vendor; multiplier held at 1.05, the check ceiling); `MAT=tpugreen` in slice.py and the Makefile. TPU temp tower sliced at 235/230/225/220/215 (43 min, 7.5 g)
- *Why:* Owner is printing the Compasso TPU plates in Inland green; the last TPU print was very stringy. Spool drying 55 C / 6 h first
- **Result:** TODO (tower not printed yet)

## 2027-01-01 — Compasso round four: TPU nests re-cut for the real cables
- corredo/concepts/compasso/cable_nests.py: nest a gets wavy cable walls, nest c a winding channel for the 3.5 m mains cord plus sockets for both plug ends, nest d two small wells; three lift-out trays (over the player, the cord, the wall plug and legs). TPU plates repacked; rigid plates unchanged. Test 12 = both sockets and a strip of wavy wall
- *Why:* Owner's cord is 3.5 m, not 1.5 m; wanted places for the plug ends, free cable routing, nothing able to hit the lid, and no wasted space. Owner: TPU use does not matter, and the silk case is a test run, so rigid parts may change too
- **Result:** Not printed. Sliced in Inland green at 230/225: plates 8h51, 7h08, 1h14, 9h41 (284 g); test 12 3h14. The concept's clash, lid-swing and stand checks pass. Carried weight about 31 N against the handle's 27 N static figure (28 N before); hangs 1.4 degrees nose-down with a guessed 200 g cord
- For the final rigid print: move the handle about 3 mm toward the front, re-check the handle for 31 N, and lay the bays out for the real cord
- Lesson: wavy walls beat separate posts in TPU: 2,530 retractions and 5h04 against 7,668 and 8h24 for the same area
