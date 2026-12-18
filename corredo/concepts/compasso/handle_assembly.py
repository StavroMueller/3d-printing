"""Step-by-step pictures for assembling coupon 8 (the handle's first print), drawn from the real parts.

Run:  cd corredo && python3 -I concepts/compasso/handle_assembly.py     (writes tests/handle-assembly.png)
Colours tell the parts apart; they are not filament colours.
"""
import os, sys
import numpy as np, trimesh
from manifold3d import Manifold
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
import kit, render
import compasso as C

M = C.M
SHELL_A, SHELL_B = np.array([0.52, 0.24, 0.74]), np.array([0.70, 0.52, 0.88])
LINK, CUP, LEAF, STEEL, LAND = np.array([0.95, 0.55, 0.15]), np.array([0.20, 0.65, 0.80]), np.array([0.95, 0.85, 0.15]), np.array([0.62, 0.64, 0.67]), np.array([0.45, 0.45, 0.50])
LOOK = {"shell-a": SHELL_A, "shell-b": SHELL_B, "link": LINK, "cup": CUP, "leaf": LEAF, "steel": STEEL, "land": LAND}

def scene(parts, move=None):
    """parts: [(look, solid)]. One mesh per look, optionally moved as a whole."""
    out = []
    for look in LOOK:
        solids = [m for k, m in parts if k == look]
        if solids:
            m = M.union(solids)
            out.append((kit.to_mesh(move(m) if move else m), LOOK[look], 0.6 if look == "steel" else 0.25))
    return out

lift = lambda m, dz: m.translate([0, 0, dz])
on_edge = lambda m: m.rotate([90, 0, 0]).translate([0, 0, 30])            # mounting face down, as it sits on the case
nut = lambda x, y, z, flats_x=False: Manifold.cylinder(2.4, 3.175, 3.175, 6).rotate([0, 0, 30.0 if flats_x else 0.0]).translate([x, y, z])
bolt_only = lambda length, x, y, seat_z: M.screw(length, x, y, seat_z)

def moving(left, right):
    p = M.pose(left, right)
    return [("link", p["link-l"]), ("link", p["link-r"]), ("cup", p["cups-l"]), ("cup", p["cups-r"]), ("steel", p["pin-l"]), ("steel", p["pin-r"])]

_fx = M.fixed(host=False); spring_l, spring_r = _fx["spring-l"], _fx["spring-r"]     # both hook springs sit in the first shell
shell_a, shell_b = M.shell, M.turn(M.shell)
left_end = M.box(-M.CAS_X - 1, -58, -1, M.BAND + 1, -1, M.CASE_T + 1)

# 1  a pin: cup, M3x12, link tip, cup, lock washer, nut - pulled apart along the screw
a = M.ARM_R
pin = [("link", M.link), ("cup", lift(M.cup.translate([a, 0, M.LINK_T]), 9)), ("steel", bolt_only(12, a, 0, M.LINK_T + M.CUP_FLOOR + 22)),
       ("cup", lift(M.cup.rotate([180, 0, 0]).translate([a, 0, 0]), -9)),
       ("steel", M.cyl(3.1, a, 0, -17.0, -16.2) - M.cyl(1.6, a, 0, -18, -15)), ("steel", nut(a, 0, -25.0))]
step1 = scene(pin, lambda m: m.translate([0, 0, 30]))
# 2  shell A inside face up, a hook spring going into its pocket at the end wall (left end shown)
step2 = scene([("shell-a", shell_a ^ left_end), ("leaf", lift(spring_l, 14))])
# 3  both links on their sleeves, folded toward the middle
step3 = scene([("shell-a", shell_a), ("leaf", spring_l), ("leaf", spring_r)] + moving(0, 0))
# 4  shell B lowered on; nothing in it to fall out
step4 = scene([("shell-a", shell_a), ("leaf", spring_l), ("leaf", spring_r), ("shell-b", lift(shell_b, 34))] + moving(0, 0))
# 5  four M3x30 and their nuts, pulled out along the way they go in (cassette on its mounting face)
top = M.CASE_T - M.CBORE
right_screws = [bolt_only(30, M.PIVOT_X, M.PIVOT_Y, top + 24), bolt_only(30, M.CLAMP[0], M.CLAMP[1], top + 24)]
right_nuts = [nut(M.PIVOT_X, M.PIVOT_Y + 16, M.NUT_IN + 0.1, True), nut(M.CLAMP[0] + 16, M.CLAMP[1], M.NUT_IN + 0.1)]
hardware = right_screws + right_nuts + [M.turn(m) for m in right_screws + right_nuts]
closed = [("shell-a", shell_a), ("shell-b", shell_b)]
step5 = scene(closed + moving(0, 0) + [("steel", m) for m in hardware], on_edge)
# 6  done: links out against their stops
step6 = scene(closed + moving(M.SWING, M.SWING) + [("steel", M.cas_screws)], on_edge)
# 7  onto the land: the two land pieces in the cassette's frame, cassette lifted, eight M3x8 from the notch floor
land_box = C.box(C.HANDLE_X - M.CAS_X - 0.5, C.HANDLE_X + M.CAS_X + 0.5, C.LAND_Y - 1.2, C.HEIGHT + 1, -1, C.H + 1)
land = [(C.ITEMS[k]["m"] ^ land_box).translate([-C.HANDLE_X, -C.FACE_Y, 0]) for k in ("tray-fr", "tray-rr")]
up = lambda m: m.translate([0, 22, 0])
step7 = scene([("land", m) for m in land] + [(k, up(m)) for k, m in closed + moving(M.SWING, M.SWING)] + [("steel", up(M.cas_screws)), ("steel", M.bolts.translate([0, 46, 0]))],
              lambda m: m.rotate([90, 0, 0]).translate([0, 0, 60]))

render.sheet(os.path.join(HERE, "tests", "handle-assembly.png"), "Coupon 8: assembling the handle (colours tell parts apart, they are not filament colours)",
             [("1  Pin, twice: cup, M3x12, link tip, cup, lock washer, nut", step1, -70, 12),
              ("2  Shell on its outside face: a hook spring pressed in at each end wall", step2, -70, 50),
              ("3  Links on their sleeves: flat face down at the left end, boss down at the right", step3, -80, 50),
              ("4  Second shell lowered on: nothing in it to fall out", step4, -75, 22),
              ("5  Four M3x30 into the sunk holes; nuts slide in from top and ends", step5, -60, 24),
              ("6  Done: swing each link out to its stop and back", step6, -65, 22),
              ("7  Nuts in the land, cassette down on the keys, M3x8 from the notch floor", step7, -62, 24)], columns=3, pixel=0.2)
print("done")
