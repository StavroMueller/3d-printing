; ===== Ender 3 V2 + CR Touch — START G-CODE (PrusaSlicer, MARLIN — retired 2026-12-23, kept for rollback) =====
; Requires a mesh already saved to EEPROM: Prepare > Level, set Z offset, then Store Settings (M500).
; This script NEVER probes. It only loads the saved mesh.

M117 Starting...
G90                         ; absolute positioning
M83                         ; relative extrusion
M220 S100                   ; reset feedrate multiplier
M221 S100                   ; reset flow multiplier

; --- Heat bed first, nozzle to a safe non-ooze temp while homing ---
M140 S[first_layer_bed_temperature]     ; start bed heating
M104 S150                               ; nozzle warm (no ooze)
M190 S[first_layer_bed_temperature]     ; wait for bed (mesh was probed on a hot bed; match it)

; --- Home and load the saved mesh ---
G28                         ; home all axes (this DISABLES bed leveling on Marlin)
M420 S1                     ; enable leveling using the mesh stored in EEPROM (never probes)
; If no valid mesh is saved, Marlin echoes "Failed to enable Bed Leveling", leaves leveling OFF
; and keeps printing. Marlin G-code has no conditionals, so a hard abort from here is not
; possible. See README "No-mesh behaviour" for how to get an abort via OctoPrint or Klipper.
M420 Z0                     ; fade OFF: mesh applied for the whole print (fade made the nozzle sink as layers climbed)
M420 V                      ; echo mesh and "Bed Leveling ON/OFF" to the terminal for a visible check

; --- Finish heating nozzle away from the bed ---
G1 Z20 F3000                ; lift nozzle
G1 X0 Y0 F5000              ; park at front-left
M104 S[first_layer_temperature]         ; start nozzle heating
M109 S[first_layer_temperature]         ; wait for nozzle

; --- Purge line (two passes, off the print area at X0.1/X0.4) ---
M117 Purging...
G92 E0                      ; reset extruder
G1 Z2.0 F3000               ; move Z up a little
G1 X0.1 Y20 Z0.28 F5000.0   ; move to start position
G1 X0.1 Y200.0 Z0.28 F1500.0 E15   ; draw the first line
G1 X0.4 Y200.0 Z0.28 F5000.0       ; move over slightly
G1 X0.4 Y20 Z0.28 F1500.0 E30      ; draw the second line
G92 E0                      ; reset extruder
G1 Z2.0 F3000               ; move Z up to avoid scratching the bed
G1 X5 Y20 Z0.28 F5000.0     ; move over to prevent blob squish
G92 E0
M117 Printing...
; ===== END START G-CODE =====
