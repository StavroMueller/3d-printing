; ===== Ender 3 V2 + CR Touch — END G-CODE (MARLIN — retired 2026-12-23, kept for rollback) =====
M117 Finishing...
G91                         ; relative positioning
G1 E-2 F2700                ; retract a bit
G1 E-2 Z0.2 F2400           ; retract a bit more and raise Z
G1 X5 Y5 F3000              ; wipe out
G1 Z10                      ; raise Z another 10 mm
G90                         ; absolute positioning

G1 X0 Y220 F3000            ; present the print (bed forward)

M106 S0                     ; turn off part cooling fan
M104 S0                     ; turn off hotend
M140 S0                     ; turn off bed

M84 X Y E                   ; disable X, Y, E steppers (leave Z locked so the head doesn't drop)
M117 Print complete
; ===== END END G-CODE =====
