; ===== Ender 3 V2 (Klipper) — START G-CODE (PrusaSlicer) =====
; Since 2026-12-23 the printer runs Klipper. The real start sequence is the START_PRINT macro
; in ../klipper/printer.cfg: bed heat, home, BED_MESH_PROFILE LOAD=default, nozzle heat, purge.
; It never probes. If no mesh is saved, BED_MESH_PROFILE LOAD stops the print with
; "Unknown profile" instead of printing unleveled (the Marlin-era silent failure).
; Requires autoemit_temperature_commands = 0 in the printer preset, or PrusaSlicer heats first.
; Marlin version (rollback): marlin/start.gcode
SET_PRINT_STATS_INFO TOTAL_LAYER={total_layer_count}
START_PRINT BED=[first_layer_bed_temperature] EXTRUDER=[first_layer_temperature]
; ===== END START G-CODE =====
