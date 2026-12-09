"""Compasso (the compass), round two - HOST COPY for the compasso-maniglia spike: concepts/compasso/compasso.py with the Maniglia
cassette's land, keys and nut traps on the up edge, a shoulder with two tills either side of it, the finger well gone, and the lid
relief stepped at the hinge root. Every change carries the mark  #CM  so it can be merged back; main() lives in compasso_maniglia.py.


One idea: the lid is a compass. Two panels on filament-pin hinges; lift the fold and the lid stands as an
A-frame whose foot bar drops into a rack on the case, and the case stays flat on the desk as the foot,
with the charger left in it as ballast. Round two: M3 clamped seams, captive hold-down teeth, TPU nests,
TPU feet and pads.  Run:  cd corredo && python3 -I concepts/compasso/compasso.py
Frame: x along the case (front hinge at x = 0, the user sits at -x), y across, z up from the PETG underside
(the TPU feet stand FOOT below z = 0).
"""
import os, sys, json, itertools, glob
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE))); sys.path.insert(0, HERE)
import kit, render
from handle import M                           #CM the Maniglia generator, loaded unchanged: its interface numbers are used, never retyped
from kit import WALL, FLOOR
from manifold3d import Manifold, CrossSection, OpType, JoinType

# --- Parameters (everything about the gear and the bag comes from kit) ---------------------------
NAME = "compasso"
LENGTH, WIDTH = 345.0, 245.0
FOOT, PAD = 0.3, 0.3                           # TPU feet stand this proud underneath, laptop pads this proud on top
H = 42.4                                       # PETG height; closed envelope = FOOT + H + PAD
#CM The Maniglia cassette rides on the up edge. The lid stays WIDTH wide; the tray grows a crest beside it.
LID_GAP = 0.4                                  #CM lid edge to the cassette's mounting face
FACE_Y = WIDTH + LID_GAP                       #CM the cassette's y = 0
HEIGHT = FACE_Y + M.BAND                       #CM closed size across, handle stowed
HEIGHT_MAX = 270.0                             #CM NOT a measurement. The owner measured the bag's compartment at 254 mm tall and has said a taller
                                               #   case is fine "the way the bag closes"; this limit rests on that statement alone.
HANDLE_X = 171.0                               #CM middle of the cassette: over the loaded centre of mass, not over the seam (see SEAM_REL)
CLOSED = (LENGTH, HEIGHT, FOOT + H + PAD)
assert CLOSED[0] <= kit.size("bag")[0] + 1e-6 and CLOSED[2] <= kit.size("bag")[2] + 1e-6, "closed case is too long or too thick for the bag"
assert HEIGHT <= HEIGHT_MAX, "taller than the owner's word allows"
assert abs(CLOSED[2] - M.CASE_T) < 1e-6, "the cassette is made for another thickness"
CORNER, EDGE = 8.0, 1.2
LID = 4.2
Z_LID = H - LID                                # underside of the lid = top of the tray walls
SKIN = 1.0                                     # lid skin left over the charger, the tall coil stack and the ball
BARREL, PIN = 3.0, 1.1                         # hinge barrel radius, bore radius for 1.75 mm filament
AXIS_Z = H - BARREL
FRONT_X, MID_X, BAR_X = 3.0, 191.0, 341.0      # tray hinge, lid fold, foot bar (also the closing latch)
PLATE_GAP = 3.6
RAIL, REAR = 6.0, 7.0
TILTS, TILT = (36.0, 40.0, 44.0), 40.0
SEAT_Z = Z_LID - 0.5
SEG = 48
# M3 hardware the owner has: socket caps 6/8/10/12 (20 each), 20 (40), 25 and 30 (15 each), 150 nuts.
M3 = dict(bore=1.7, head_r=2.75, head_h=3.0, cbore_r=3.1, cbore_h=3.2, nut_af=5.5, nut_h=2.4, slot_w=5.7, slot_t=2.6)
STOCK = {6: 20, 8: 20, 10: 20, 12: 20, 20: 40, 25: 15, 30: 15}
# TPU nests
GRIP, TW, NF, GAP = kit.TPU_GRIP, 1.2, 0.8, 0.2    # undersize, wall, ring floor, nest-to-PETG play
COIL_SLACK = 0.3                                   # cable coils are estimates: their pockets run oversize and hold with nails
SHEET = 0.6
TPU_SPEED = 1.8                                    # mm3/s
# Seam walls. Spine (along x): head side 5.6 + nut side 6.0, M3x8. Cross seams: 4.8 + 5.6, M3x6.
SP_H, SP_N, XS_H, XS_N = 5.6, 6.0, 4.8, 5.6
SCREW_Z, TONGUE_Z = 14.0, 29.0
# MacBook facts that devices.json does not hold (ASSUMED, to be measured)
HINGE_UP, BASE_T, SCREEN, OPEN_DEG = 11.0, 11.4, 215.0, 110.0
MU_TPU, MU_PETG = 0.6, 0.25                        # ASSUMED friction on a desk

def box(x0, x1, y0, y1, z0, z1):
    return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])

def rod(r, x, z, y0=0.0, y1=WIDTH):
    return Manifold.cylinder(y1 - y0, r, r, SEG).rotate([-90, 0, 0]).translate([x, y0, z])

def tube(r, x, y, z0, z1, r1=None):
    return Manifold.cylinder(z1 - z0, r, r if r1 is None else r1, SEG).translate([x, y, z0])

def union(items):
    return Manifold.batch_boolean(list(items), OpType.Add)

def swing(m, deg, x, z):
    """Rotate about the Y-parallel line through (x, z); positive lifts the +X side."""
    return m.translate([-x, 0, -z]).rotate([0, -deg, 0]).translate([x, 0, z])

def xz(points, y0, y1):
    """Prism: polygon in (x, z), extruded from y0 to y1."""
    return Manifold.extrude(CrossSection([[(x, -z) for x, z in points]]), y1 - y0).rotate([-90, 0, 0]).translate([0, y0, 0])

def yz(points, x0, x1):
    """Prism: polygon in (y, z), extruded from x0 to x1."""
    return xz(points, -x1, -x0).rotate([0, 0, 90])

def prof(cs, y0, y1):
    """A CrossSection drawn in (x, z), extruded from y0 to y1."""
    return Manifold.extrude(cs.mirror([0, 1]), y1 - y0).rotate([-90, 0, 0]).translate([0, y0, 0])

OUTLINE = kit.rounded_rect(LENGTH, WIDTH, CORNER).translate([LENGTH / 2, WIDTH / 2])
_inset = Manifold.extrude(OUTLINE.offset(-EDGE, JoinType.Round, 2.0, 48), 0.01)
ENVELOPE = Manifold.batch_hull([_inset, Manifold.extrude(OUTLINE, H - 2 * EDGE).translate([0, 0, EDGE]), _inset.translate([0, 0, H - 0.01])])
#CM the taller outline: the tray is cut from it (square against the cassette), the lid keeps WIDTH but loses its two rounded corners on the up edge
OUTLINE_T = kit.rounded_rect(LENGTH, HEIGHT, CORNER).translate([LENGTH / 2, HEIGHT / 2])
_inset_t = Manifold.extrude(OUTLINE_T.offset(-EDGE, JoinType.Round, 2.0, 48), 0.01)
ENVELOPE_T = Manifold.batch_hull([_inset_t, Manifold.extrude(OUTLINE_T, H - 2 * EDGE).translate([0, 0, EDGE]), _inset_t.translate([0, 0, H - 0.01])])
TRAY_PLAN = OUTLINE_T ^ CrossSection.square([LENGTH + 2, FACE_Y + 1]).translate([-1, -1])
ENVELOPE_LID = (ENVELOPE_T ^ box(-1, LENGTH + 1, -1, WIDTH, -1, H + 1)) - yz([(WIDTH - 0.6, H + 0.01), (WIDTH + 0.01, H - 0.6), (WIDTH + 0.01, H + 0.01)], -1, LENGTH + 1)

# --- M3 joints: one canonical screw + captured nut, placed by a frame ------------------------------
def cylx(r, x0, x1, seg=32):
    return Manifold.cylinder(x1 - x0, r, r, seg).rotate([0, 90, 0]).translate([x0, 0, 0])

def joint(origin, along, up, a, b, length, access=0.5, slot=40.0):
    """Screw axis `along`, head seat `a` before the origin, nut face `b` after it; the nut slot and the teardrop
    roof of the counterbore open toward `up` (which is print-up for the part that holds them). Returns
    (cutter, screw, nut) in case coordinates."""
    assert length in STOCK
    m = M3
    cbore = Manifold.batch_hull([cylx(m["cbore_r"], -a - m["cbore_h"] - access, -a), box(-a - m["cbore_h"] - access, -a, -0.05, 0.05, 0, 1.25 * m["cbore_r"])])
    cut = cylx(m["bore"], -a - 0.01, -a + length + 0.2) + cbore + box(b, b + m["slot_t"], -m["slot_w"] / 2, m["slot_w"] / 2, -3.3, slot)
    screw = cylx(m["head_r"], -a - m["head_h"], -a) + cylx(1.5, -a - 0.01, -a + length)
    nut = Manifold.extrude(CrossSection.circle(m["nut_af"] / 2 / np.cos(np.pi / 6), 6), m["nut_h"]).rotate([0, 90, 0]).translate([b + 0.1, 0, 0]) - cylx(1.52, b, b + 3)
    d, u = np.asarray(along, float), np.asarray(up, float)
    f = np.column_stack([d, np.cross(u, d), u, np.asarray(origin, float)])
    return cut.transform(f), screw.transform(f), nut.transform(f)

# --- Layout: a spine along x and two staggered cross seams make four bays, one TPU nest in each -------
def inner(name, rot=False, grip=GRIP):
    x, y, _ = kit.size(name)
    return (y + 2 * grip, x + 2 * grip) if rot else (x + 2 * grip, y + 2 * grip)

G = GAP + TW
XR = LENGTH - REAR
VX, VY = inner("voyager_half")
SP0 = WALL + VY + 2 * G                       # spine: left face, seam plane, right face
YS, SP1 = SP0 + SP_H, SP0 + SP_H + SP_N
XL1 = XR - (VX + 2 * G); XL0 = XL1 - XS_H - XS_N; XL = XL0 + XS_H      # left cross seam (voyager bay behind it)
XRS0 = 200.0; XRS = XRS0 + XS_H; XRS1 = XRS0 + XS_H + XS_N            # right cross seam
BAYS = {"a": (RAIL, XL0, WALL, SP0), "b": (XL1, XR, WALL, SP0), "c": (RAIL, XRS0, SP1, WIDTH - WALL), "d": (XRS1, XR, SP1, WIDTH - WALL)}
RC = kit.size("usbc_cable")[0] / 2 + COIL_SLACK
CX = RAIL + 0.3 + RC                           # coils touch the front rail
X2 = CX + RC + TW                              # second row starts here
FX, FY = inner("fiio"); CHX, CHY = inner("charger"); CDX, CDY = inner("ac_cord"); LX, LY = inner("voyager_legs", grip=0.0)
TBX, TBY = inner("trackball", True); BR = kit.size("ball")[0] / 2
BALL_SEAT = 6.1
BALL_Z = FLOOR - (BR - np.sqrt(BR ** 2 - BALL_SEAT ** 2))
c15, iem_h = kit.size("usbc_cable")[2], kit.size("iem")[2]
DAM = 4.6                                      # PETG dam between player and charger: the charger must not lean on bare TPU when the case rides on edge
CH_Y0 = WALL + G + FY + TW + 0.2 + DAM + 0.2 + TW
V_STACK = 2 * kit.size("voyager_half")[2] + SHEET + 0.2
#CM the land: HOST_WALL of solid PETG behind the cassette's face, as far as the trackball's corner lets it run
LAND_Y = FACE_Y - M.HOST_WALL
LAND_X0, LAND_X1 = HANDLE_X - M.CAS_X, min(HANDLE_X + M.CAS_X, XR - G - TBX + 3.2)
SEAM_REL = XRS - HANDLE_X                      #CM where the right cross seam lies under the cassette
#CM a pocket in the room the finger well gave back. devices.json has no such item: this entry is LOCAL to the spike and an estimate.
kit.DEVICES.setdefault("adapter", {"size": [56.0, 24.0, 16.0], "corner_radius": 3.0, "grams": 30, "status": "estimate",
                                   "what": "A small adapter or travel hub with its pigtail (placeholder; not in devices.json)."})
AX, AY = inner("adapter")
# pocket: bay, device(s) bottom first, centre, kind, wall heights above the pocket base (lo, hi), full-height stretches at angles `up`, nail size
POCKETS = {
    "coil_a":   dict(bay="a", holds=["usbc_cable", "usbc_cable"], c=(CX, WALL + G + RC), kind="coil", lo=NF, hi=2 * c15, up=(45, 135, 225, 315), nail=2.6, stays=True),
    "coil_c":   dict(bay="a", holds=["keyboard_cables", "iem"], c=(CX, SP0 - G - RC), kind="coil", lo=NF, hi=30.0, up=(45, 135, 225, 315), relief=True),
    "fiio":     dict(bay="a", holds=["fiio"], c=(X2 + FX / 2, WALL + G + FY / 2), kind="ring", lo=8.0, hi=kit.size("fiio")[2], up=(90, 270), nail=2.6, scoop=0),
    "charger":  dict(bay="a", holds=["charger"], c=(X2 + CHX / 2, CH_Y0 + CHY / 2), kind="bare", lo=14.0, hi=14.0, up=(), relief=True, stays=True),
    "voyager":  dict(bay="b", holds=["voyager_half", "voyager_half"], c=((XL1 + XR) / 2, (WALL + SP0) / 2), kind="bare", lo=10.0, hi=V_STACK, up=(45, 135, 225, 315), wide=20.0, nail=1.5, scoop=180),
    "coil_b":   dict(bay="c", holds=["usbc_cable", "usbc_cable"], c=(CX, WIDTH - WALL - G - RC), kind="coil", lo=NF, hi=2 * c15, up=(45, 135, 225, 315), nail=2.6, stays=True),
    "cord":     dict(bay="c", holds=["ac_cord"], c=(X2 + CDX / 2, SP1 + G + CDY / 2), kind="ring", lo=12.0, hi=kit.size("ac_cord")[2], up=(0, 180), nail=2.6, stays=True, scoop=90),
    "legs":     dict(bay="c", holds=["voyager_legs"], c=(X2 + LX / 2, LAND_Y - G - LY / 2), kind="ring", lo=8.0, hi=kit.size("voyager_legs")[2], up=(0, 180), nail=2.6, scoop=270),   #CM against the land
    "adapter":  dict(bay="c", holds=["adapter"], c=(XRS0 - G - AX / 2, LAND_Y - G - AY / 2), kind="ring", lo=8.0, hi=kit.size("adapter")[2], up=(0, 180), nail=2.6, scoop=270),   #CM where the finger well was
    "ball":     dict(bay="d", holds=["ball"], c=(XRS1 + G + BR + GRIP, (SP1 + WIDTH - WALL) / 2), kind="ball", lo=15.0, hi=15.0, up=(), relief=True, scoop=0),
    "trackball": dict(bay="d", holds=["trackball"], c=(XR - G - TBX / 2, (SP1 + WIDTH - WALL) / 2), kind="ring", lo=14.0, hi=14.0, up=(), rot=True, scoop=180),
}
ESTIMATES = [k for k, p in POCKETS.items() if any(kit.DEVICES[n]["status"] == "estimate" for n in p["holds"])]

def base_z(key):
    p = POCKETS[key]
    return BALL_Z if p["kind"] == "ball" else FLOOR - (0.2 if key == "charger" else 0.0) + (NF if p["kind"] == "ring" else 0.0)

def stack(key):
    """[(device, z of its underside)]"""
    z, out = base_z(key) + (0.1 if key == "charger" else 0.0), []
    for n in POCKETS[key]["holds"]:
        out.append((n, z)); z += kit.size(n)[2] + (SHEET + 0.2 if key == "voyager" else 0.0)
    return out

def top_z(key):
    n, z = stack(key)[-1]
    return z + kit.size(n)[2]

def dims(key):
    p = POCKETS[key]
    return inner(p["holds"][0], p.get("rot", False), 0.0 if key == "legs" else GRIP)

def footprint(key, grow=0.0):
    p = POCKETS[key]; d = kit.DEVICES[p["holds"][0]]
    if p["kind"] in ("coil", "ball"):
        return CrossSection.circle((RC if p["kind"] == "coil" else BR + GRIP) + grow, 96)
    x, y = dims(key)
    return kit.rounded_rect(x + 2 * grow, y + 2 * grow, max(d.get("corner_radius", 2.0) + (0.0 if key == "legs" else GRIP) + grow, 0.6))

def reach(key, ang):
    """(direction in degrees, distance from the pocket centre to its inner edge) for a nominal angle; 45-type angles go to a box's corners."""
    p = POCKETS[key]
    if p["kind"] in ("coil", "ball"):
        return ang, (RC if p["kind"] == "coil" else BR + GRIP)
    x, y = dims(key)
    if ang % 90 == 0:
        return ang, (x / 2 if ang in (0, 180) else y / 2)
    sx, sy = (1 if ang in (45, 315) else -1), (1 if ang in (45, 135) else -1)
    r = kit.DEVICES[p["holds"][0]].get("corner_radius", 2.0) + GRIP
    return float(np.degrees(np.arctan2(sy * y, sx * x))), float(np.hypot(x / 2, y / 2) - r * (np.sqrt(2) - 1))

for key, p in POCKETS.items():                 # every pocket inside its bay, under the lid or in a relief
    x0, x1, y0, y1 = BAYS[p["bay"]]; b = footprint(key, 0.0 if p["kind"] == "coil" else TW).translate(p["c"]).bounds()
    assert b[0] >= x0 + 0.19 and b[2] <= x1 - 0.19 and b[1] >= y0 + 0.19 and b[3] <= y1 - 0.19, "%s leaves bay %s: %s" % (key, p["bay"], [round(v, 1) for v in b])
    assert top_z(key) <= (H - SKIN - 0.05 if p.get("relief") else Z_LID - 0.3), "%s too tall: %.2f" % (key, top_z(key))
assert Z_LID - top_z("voyager") >= 1.0, "the hand-measured keyboard stack needs 1 mm of give"
assert XL <= kit.USABLE[0] and XRS <= kit.USABLE[0] and LENGTH - XL <= kit.USABLE[0] and YS <= kit.USABLE[1]
_land2d = CrossSection.square([LAND_X1 - LAND_X0, M.HOST_WALL]).translate([LAND_X0, LAND_Y])                 #CM no pocket, wall or play in the land
for key, p in POCKETS.items():
    assert (footprint(key, TW + GAP - 0.01).translate(p["c"]) ^ _land2d).area() < 1e-6, "%s runs into the land" % key
assert LAND_X0 <= HANDLE_X + M.BOLT_X[0] - 5 and LAND_X1 >= HANDLE_X + M.BOLT_X[-1] + 5, "a bolt has no land behind it"
#CM the seam passes between the cassette's bolts at +27 and +45 (no key there): the top-entered nut trap at +27 must clear the seam's tongue,
#   the bottom-entered one at +45 must clear the seam's runner. Maniglia asks for |SEAM_REL| < 4; this is the one change asked of its interface.
assert 27.0 + M.NUT_AF / 2 + 2.4 <= SEAM_REL <= 45.0 - M.NUT_AF / 2 - XS_N, "seam under a bolt or a key: SEAM_REL = %.1f" % SEAM_REL

# --- The geometry of the compass --------------------------------------------------------------
L1, L2 = MID_X - FRONT_X, BAR_X - MID_X

def lectern(tilt):
    t = np.radians(tilt)
    apex = np.array([FRONT_X + L1 * np.cos(t), AXIS_Z + L1 * np.sin(t)])
    drop = apex[1] - SEAT_Z
    assert drop < L2, "strut too short for %g degrees" % tilt
    seat = np.array([apex[0] + np.sqrt(L2 ** 2 - drop ** 2), SEAT_Z])
    return apex, seat, np.degrees(np.arctan2(seat[1] - apex[1], seat[0] - apex[0]))

NOTCHES = [float(lectern(t)[1][0]) for t in TILTS]
segs = lambda y0, y1, n: [(y0 + i * (y1 - y0) / n + 0.2, y0 + (i + 1) * (y1 - y0) / n - 0.2) for i in range(n)]
FRONT_SEGS, MID_SEGS = segs(8.0, WIDTH - 8.0, 9), segs(4.0, WIDTH - 4.0, 9)
STAYS = [k for k, p in POCKETS.items() if p.get("stays")]
for key in STAYS:                              # brief: no rack notch over a pocket that is occupied in stand mode
    b = footprint(key, TW).translate(POCKETS[key]["c"]).bounds()
    assert all(n - 3.3 > b[2] or n + 3.3 < b[0] for n in NOTCHES), "rack crosses %s" % key

# Where the screws go. Spine: heads in the left bays, nuts dropped into the right flange from above.
SPINE_X = (14.0, 66.0, 124.0, 178.0, 242.0, 296.0, 331.0)
XSEAM_L_Y, XSEAM_R_Y = (10.0, 36.0, 62.0, 141.5), (168.0, 202.0, 236.0)
GATE = (68.0, 135.0, 10.0)                     # cable gate from the charger into the (empty) keyboard bay: y0, y1, sill z
LIDBOSS_X = {"front": (30.0, 96.0, 162.0), "back": (220.0, 272.0, 318.0)}
BOSS_Z = H - SKIN - M3["cbore_r"]              # screw axis in a lid boss / tooth cheek: the head just clears the skin
BOSS_LO = BOSS_Z - 4.6
TOOTH_X, TOOTH_Y, TOOTH_L, TOOTH_W = 15.5, (WIDTH / 2 - 82.0, WIDTH / 2 + 82.0), 21.0, 13.6
TOOTH_UP, TOOTH_DN = H - BOSS_Z, 3.1           # tooth body above / below its pivot when stowed
LIP_U, LIP_T, LIP_REACH, SHOE_T = TOOTH_UP + PAD + BASE_T + 0.3, 2.0, 2.0, 1.2
CLIP_Y, CLIP_W, CLIP_R = (13.0, WIDTH - 13.0), 10.0, 4.0
# TPU on the outside: runners pressed into the underside where the stand's reactions land, pads on the laptop panel, a grip liner
RUN_W, RUN_T, RUN_IN = 4.4, 0.5 + FOOT, 0.5     # runner width, thickness, recess depth
STEM = dict(r=1.4, hole=1.5, top=4.3, bulb=1.9, room=2.05)
RUNNERS = {  # name: (axis, fixed coordinate, from, to)
    "runner-front-l": ("y", 3.5, 6.0, YS - 1.0), "runner-front-r": ("y", 3.5, YS + 1.0, WIDTH - 6.0),
    "runner-spine-f": ("x", YS + SP_N / 2, 10.0, XRS - 1.0), "runner-spine-r": ("x", YS + SP_N / 2, XRS + 1.0, 335.0),
    "runner-cross-l": ("y", XL + XS_N / 2, 5.0, SP0 - 2.0), "runner-cross-r": ("y", XRS + XS_N / 2, SP1 + 2.0, WIDTH - 5.0),
    "runner-rear-l": ("y", 341.6, 23.0, YS - 1.0), "runner-rear-r": ("y", 341.6, YS + 1.0, WIDTH - 23.0)}
PADS = [(58.0, TOOTH_Y[0]), (58.0, TOOTH_Y[1]), (106.0, 22.0), (106.0, WIDTH - 22.0), (152.0, 22.0), (152.0, WIDTH - 22.0)]
PAD_R = 4.5
#CM The grip: the case rides in the bag on its y = 0 edge (keyboard and charger low); the up edge carries the Maniglia cassette.
#   (WELL and the TPU liner are gone.) Either side of the cassette the crest is a shoulder with two tills: open-topped cells, each with a
#   TPU park whose slots hold two dongles by their plugs.
TILL = dict(w=24.0, wall=2.4, inset=6.1, floor=1.8, skin=2.4, haunch=5.0)
_t0 = M.CAS_X + 0.5 + TILL["inset"]; _tp = TILL["w"] + TILL["wall"]
TILL_X = [HANDLE_X - _t0 - _tp - TILL["w"], HANDLE_X - _t0 - TILL["w"], HANDLE_X + _t0, HANDLE_X + _t0 + _tp]      # low-x wall of each cell
TILL_KIND = ("c", "a", "a", "c")
USB = {"a": dict(plug=(12.0, 4.5, 11.75), grip=-0.3, head=(14.5, 6.5, 6.5)),       # plug shells from the USB standard, typed from memory: CHECK.
       "c": dict(plug=(8.25, 2.4, 6.65), grip=-0.15, head=(12.0, 6.0, 10.0))}      # heads are placeholders for the picture
PARK_FLOOR = 1.0
BAR_Y1, NOTCH_Y1 = LAND_Y + 1.8, LAND_Y + 2.1   #CM the foot bar stops short of the cassette's nut traps; its last seat is the inner 2.1 mm of the land
HEEL = 6.0                                      #CM the lid's corner beside the short bar end belongs to the tray: a post of the rear shoulder
ROOT, ROOT_PLAY = 5.5, 0.1                      #CM lid relief over the tall coil stack: this far behind the front hinge the skin stays thick

# --- TPU parts that press into the PETG: runners, pads, clips, grip liner ---------------------------
def stem(x, cut):
    s = STEM; t = s["top"]
    if cut:
        return (tube(s["hole"], x, 0, RUN_IN - 0.1, t) + tube(s["hole"], x, 0, t - 0.01, t + 0.6, s["room"]) + tube(s["room"], x, 0, t + 0.59, t + 1.7)
                + tube(s["room"], x, 0, t + 1.69, t + 3.6, 0.3))
    return tube(s["r"], x, 0, RUN_IN - 0.1, t) + tube(s["r"], x, 0, t - 0.01, t + 0.6, s["bulb"]) + tube(s["bulb"], x, 0, t + 0.59, t + 1.3) + tube(s["bulb"], x, 0, t + 1.29, t + 2.5, 1.0)

def runner(length, cut=False):
    """Strip lying along +x from 0, pad underside at z = -FOOT, mushroom stems standing up into the wall above."""
    xs = np.linspace(7.0, length - 7.0, max(2, int(round(length / 32.0)) + 1))
    pad = box(-0.15, length + 0.15, -RUN_W / 2 - 0.1, RUN_W / 2 + 0.1, -1, RUN_IN) if cut else box(0, length, -RUN_W / 2, RUN_W / 2, -FOOT, RUN_IN)
    return pad + union([stem(x, cut) for x in xs])

def place_runner(m, spec):
    axis, c, a, b = spec
    return m.translate([a, c, 0]) if axis == "x" else m.rotate([0, 0, 90]).translate([c, a, 0])

def pad(cut=False):
    disc = tube(PAD_R + 0.15, 0, 0, -1, RUN_IN) if cut else tube(PAD_R, 0, 0, -PAD, RUN_IN)
    return disc + stem(0, cut)

def on_lid(m, x, y):
    return m.mirror([0, 0, 1]).translate([x, y, H])

def clip(cut=False):
    """Rear corner foot and closing latch in one: a TPU post pushed up through the rear rail; its head is a U that snaps round the foot bar."""
    g = 0.1 if cut else 0.0
    if cut:
        return box(BAR_X - CLIP_R - g, LENGTH + 1, -CLIP_W / 2 - g, CLIP_W / 2 + g, -1, H + 1) + box(XR + 0.3, LENGTH - 1.3, -CLIP_W / 2 - 2.2, CLIP_W / 2 + 2.2, -1, 1.0)
    post = box(BAR_X - CLIP_R, LENGTH, -CLIP_W / 2, CLIP_W / 2, 0, AXIS_Z + 1.6) ^ ENVELOPE.translate([0, -WIDTH / 2, 0])
    post -= rod(BARREL + 0.05, BAR_X, AXIS_Z, -20, 20) + box(BAR_X - 2.5, BAR_X + 2.5, -20, 20, AXIS_Z, H + 1)
    return post + box(BAR_X - CLIP_R, LENGTH - 1.5, -CLIP_W / 2, CLIP_W / 2, -FOOT, 0.1) + box(XR + 0.5, LENGTH - 1.5, -CLIP_W / 2 - 2.0, CLIP_W / 2 + 2.0, -FOOT, 0.9)

def till(x0, kind=None):                         #CM (liner() is gone)
    """A cell in the shoulder, open toward +y. Its roof leans in at 45 degrees so only %g mm is bridged. kind None: the cutter;
    'a' or 'c': the TPU park that presses into its bottom, with two slots that grip a dongle's plug."""
    t = TILL; z0, z1, w, h = t["skin"], H - t["skin"], t["w"], t["haunch"]
    prof = [(x0, z1 - h), (x0 + h, z1), (x0 + w - h, z1), (x0 + w, z1 - h), (x0 + w, z0), (x0, z0)]
    y0 = FACE_Y + t["floor"]
    if kind is None:
        return xz(prof, y0, HEIGHT + 1)
    (pl, pt, pd), g = USB[kind]["plug"], USB[kind]["grip"]
    body = xz(prof, y0, y0 + PARK_FLOOR + pd)
    for zc in (z0 + (z1 - z0) * 0.25, z0 + (z1 - z0) * 0.75):
        body -= box(x0 + w / 2 - pt / 2 - g, x0 + w / 2 + pt / 2 + g, y0 + PARK_FLOOR, HEIGHT, zc - pl / 2 - g, zc + pl / 2 + g)
        body += box(x0 - 0.25, x0 + 0.1, y0 + 2.0, y0 + 4.0, zc - 5, zc + 5) + box(x0 + w - 0.1, x0 + w + 0.25, y0 + 2.0, y0 + 4.0, zc - 5, zc + 5)   # press beads
    return body
till.__doc__ = till.__doc__ % (TILL["w"] - 2 * TILL["haunch"])

def dongle(i, slot):
    """A stand-in dongle parked in till i (for pictures and clash checks only)."""
    k = USB[TILL_KIND[i]]; (pl, pt, pd), (hl, ht, hd) = k["plug"], k["head"]
    t = TILL; z0, z1 = t["skin"], H - t["skin"]; xc = TILL_X[i] + t["w"] / 2; zc = z0 + (z1 - z0) * (0.25 + 0.5 * slot); y0 = FACE_Y + t["floor"] + PARK_FLOOR
    return box(xc - pt / 2, xc + pt / 2, y0, y0 + pd + 0.1, zc - pl / 2, zc + pl / 2) + box(xc - ht / 2, xc + ht / 2, y0 + pd, y0 + pd + hd, zc - hl / 2, zc + hl / 2)

def crest():
    """#CM What the tray grows on its up edge: (add, cut). Shoulders beside the cassette, the land behind its face, four keys; then the
    cassette's eight nut traps and bores, the tills, and the rack and fold clearances cut again but only as far as the lid still reaches."""
    cx = lambda x: HANDLE_X + x
    notch = box(cx(-M.CAS_X) - 0.5, cx(M.CAS_X) + 0.5, FACE_Y, HEIGHT + 1, -1, H + 1)
    add = (box(0, LENGTH, FACE_Y, HEIGHT, 0, H) - notch + box(LAND_X0, LAND_X1, LAND_Y, FACE_Y, 0, Z_LID) + box(BAR_X - HEEL + 0.3, LENGTH, NOTCH_Y1, FACE_Y + 0.1, 0, H)) ^ ENVELOPE_T
    add -= yz([(FACE_Y - 0.01, H - 0.6), (FACE_Y + 0.6, H + 0.01), (FACE_Y - 0.01, H + 0.01)], -1, LENGTH + 1)      # the same bevel as the lid's edge: the joint is a drawn line
    add += union([M.cham(M.rect(x - M.KEY_W / 2, x + M.KEY_W / 2, -0.1, M.KEY_H), 0, H, 0.6).translate([HANDLE_X, FACE_Y, 0]) for x in M.KEY_X])
    cut = [RACK_CUT ^ box(LAND_X0, LAND_X1, LAND_Y - 1, NOTCH_Y1, 0, H + 1), rod(3.9, MID_X, AXIS_Z, LAND_Y - 1, MID_SEGS[-1][1] + 0.6),
           place_runner(runner(RUNNERS["runner-cross-r"][3] - RUNNERS["runner-cross-r"][2], True), RUNNERS["runner-cross-r"])]
    for x, z in zip(M.BOLT_X, M.BOLT_Z):                                  # the cassette's z = 0 face is the plane of the TPU feet
        zc, low = z - FOOT, z < M.ZM
        cut.append(M.teardrop_y(M.M3_CLEAR / 2, cx(x), zc, FACE_Y - 6.5, FACE_Y + 1))
        cut.append(box(cx(x) - M.NUT_AF / 2, cx(x) + M.NUT_AF / 2, FACE_Y - 4.9, FACE_Y - 4.9 + M.NUT_T, -1 if low else zc - M.NUT_C, zc + M.NUT_C if low else H + 1))
    return add, union(cut + [till(x0) for x0 in TILL_X])

# --- Tray ---------------------------------------------------------------------------------------
def tongue(axis, c, a, b, zc, h, grow=0.0):
    """V ridge on a seam face: it carries the shear so the screws only clamp. axis 'x': seam plane y = c; 'y': plane x = c."""
    pts = [(c + 0.01, zc - h - grow), (c - 0.75 * h - grow, zc - 0.25 * h - grow), (c - 0.75 * h - grow, zc + 0.25 * h + grow), (c + 0.01, zc + h + grow)]
    return yz(pts, a, b) if axis == "x" else xz(pts, a, b)

TRAY_TONGUES = [("x", YS, 8.0, LENGTH - 8.0), ("y", XL, 3.0, GATE[0] - 4.0), ("y", XL, GATE[1] + 3.5, SP0 - 1.5), ("y", XRS, SP1 + 2.0, WIDTH - 3.0)]
JOINTS = {"tray": [], "front": [], "back": []}     # (cutter, screw, nut, length, what)
for x in SPINE_X:
    JOINTS["tray"].append(joint((x, YS, SCREW_Z), (0, 1, 0), (0, 0, 1), SP_H - M3["cbore_h"], SP_N - M3["slot_t"] - 1.2, 8) + (8, "spine"))
for y in XSEAM_L_Y:
    JOINTS["tray"].append(joint((XL, y, SCREW_Z), (1, 0, 0), (0, 0, 1), XS_H - 3.0, XS_N - M3["slot_t"] - 1.2, 6) + (6, "cross seam"))
for y in XSEAM_R_Y:
    JOINTS["tray"].append(joint((XRS, y, SCREW_Z), (1, 0, 0), (0, 0, 1), XS_H - 3.0, XS_N - M3["slot_t"] - 1.2, 6) + (6, "cross seam"))
for side in ("front", "back"):
    for x in LIDBOSS_X[side]:
        JOINTS[side].append(joint((x, YS, BOSS_Z), (0, 1, 0), (0, 0, -1), 1.8, 1.8, 6, access=12.0) + (6, "lid seam"))   #CM M3x6 as on the cross seams: the cassette takes eight of the twenty M3x8
for y in TOOTH_Y:
    JOINTS["front"].append(joint((TOOTH_X, y, BOSS_Z), (0, 1, 0), (0, 0, -1), 9.0, 8.4, 20, access=12.0) + (20, "tooth pivot"))
RACK_CUT = union([rod(3.2, x, SEAT_Z + 0.2, -1, WIDTH + 1) + box(x - 3.2, x + 3.2, -1, WIDTH + 1, SEAT_Z + 0.2, H + 1) for x in NOTCHES])
GATE_CUT = box(XL0 - 2.0, XL1 + 2.0, GATE[0], GATE[1], GATE[2], H + 1)

def build_tray():
    body = Manifold.extrude(TRAY_PLAN, Z_LID) ^ ENVELOPE_T                 #CM square against the cassette; no finger well
    body -= union([box(x0, x1, y0, y1, FLOOR, H + 1) for x0, x1, y0, y1 in BAYS.values()])
    dam_y = WALL + G + FY + TW + 0.2
    body += box(X2 - TW, X2 + CHX, dam_y, dam_y + DAM, FLOOR - 0.1, FLOOR + 12.0)
    cuts = []                                                             #CM
    cx, cy = POCKETS["charger"]["c"]
    cuts.append(Manifold.extrude(footprint("charger", TW + 0.3), 1.0).translate([cx, cy, FLOOR - 0.2]))
    cuts.append(tube(BALL_SEAT, *POCKETS["ball"]["c"], -1, FLOOR + 1))
    cuts += [RACK_CUT, rod(3.9, MID_X, AXIS_Z, -1, WIDTH + 1), rod(3.3, BAR_X, AXIS_Z, -1, WIDTH + 1), GATE_CUT]
    cuts += [clip(True).translate([0, y, 0]) for y in CLIP_Y]
    for side in LIDBOSS_X:                                                # the lid's seam bosses sit down into the spine
        cuts += [box(x - 5.4, x + 6.4, SP0 - 0.1, SP1 + 0.1, BOSS_LO - 0.4, H + 1) for x in LIDBOSS_X[side]]
    cuts += [place_runner(runner(spec[3] - spec[2], True), spec) for spec in RUNNERS.values()]
    body -= union(cuts)
    for i, (y0, y1) in enumerate(FRONT_SEGS):                            # front hinge: barrels on the rail, troughs for the lid's
        if i % 2 == 0:
            body += rod(BARREL, FRONT_X, AXIS_Z, y0, y1) + box(0, RAIL, y0, y1, Z_LID - 0.1, AXIS_Z)
        else:
            body -= rod(4.6, FRONT_X, AXIS_Z, y0 - 0.4, y1 + 0.4)
    body -= rod(PIN, FRONT_X, AXIS_Z, -1, WIDTH + 1)
    grow, trap = crest(); body = body + grow - trap                       #CM
    big = 1000.0
    left, right = body ^ box(-big, big, -big, YS, -big, big), body ^ box(-big, big, YS, big, -big, big)
    right += tongue(*TRAY_TONGUES[0], TONGUE_Z, 1.6) ^ box(0, LENGTH, 0, WIDTH, 0, Z_LID); left -= tongue(*TRAY_TONGUES[0], TONGUE_Z, 1.6, 0.15)
    fl, rl = left ^ box(-big, XL, -big, big, -big, big), left ^ box(XL, big, -big, big, -big, big)
    fr, rr = right ^ box(-big, XRS, -big, big, -big, big), right ^ box(XRS, big, -big, big, -big, big)
    for t in TRAY_TONGUES[1:3]:
        rl += tongue(*t, TONGUE_Z, 1.6); fl -= tongue(*t, TONGUE_Z, 1.6, 0.15)
    rr += tongue(*TRAY_TONGUES[3], TONGUE_Z, 1.6); fr -= tongue(*TRAY_TONGUES[3], TONGUE_Z, 1.6, 0.15)
    holes = union([j[0] for j in JOINTS["tray"]])
    return [p - holes for p in (fl, rl, fr, rr)]

# --- Lid: two panels, each in two halves, printed outside-face down -------------------------------
def knuckle(axis_x, side, y0, y1):
    a, b = sorted((axis_x - side * BARREL, axis_x + side * (PLATE_GAP + 0.05)))
    c, d = sorted((axis_x, axis_x + side * (PLATE_GAP + 0.05)))
    return rod(BARREL, axis_x, AXIS_Z, y0, y1) + box(a, b, y0, y1, AXIS_Z, H) + box(c, d, y0, y1, Z_LID, AXIS_Z + 0.1)

def lid_boss(x):
    return box(x - 5.0, x + 5.0, YS - SP_H, YS + SP_N, BOSS_LO, Z_LID + 0.1)

TB_PAD = Z_LID - top_z("trackball") - 0.5

def build_lid():
    fx0, fx1, bx0 = FRONT_X + PLATE_GAP, MID_X - PLATE_GAP, MID_X + PLATE_GAP
    front = box(fx0, fx1, 0, WIDTH, Z_LID, H)
    front += union([knuckle(FRONT_X, +1, *s) for i, s in enumerate(FRONT_SEGS) if i % 2 == 1] + [knuckle(MID_X, -1, *s) for i, s in enumerate(MID_SEGS) if i % 2 == 0])
    front += union([lid_boss(x) for x in LIDBOSS_X["front"]])
    cuts = []
    for y in TOOTH_Y:                                                     # the captive teeth: cheeks under the panel, a window through it
        front += box(TOOTH_X - 4.6, TOOTH_X + 4.6, y - 12.2, y - 7.0, BOSS_LO, Z_LID + 0.1) + box(TOOTH_X - 4.6, TOOTH_X + 4.6, y + 7.0, y + 12.2, BOSS_LO, Z_LID + 0.1)
        cuts.append(box(TOOTH_X - TOOTH_UP - 0.1, TOOTH_X + TOOTH_L + 0.3, y - 7.0, y + 7.0, Z_LID - 1, H + 1) - box(TOOTH_X + TOOTH_L - 1.6, TOOTH_X + TOOTH_L + 1, y - 8, y + 8, Z_LID - 2, Z_LID + 1.2))
        cuts.append(box(TOOTH_X + TOOTH_L + 0.29, TOOTH_X + TOOTH_L + 5.0, y - 5.0, y + 5.0, H - 2.4, H + 1))          # nail notch to flick the tooth up
    for key in ("charger", "coil_c"):                                     # thinned skin over the things taller than the tray
        cx, cy = POCKETS[key]["c"]
        cuts.append(Manifold.extrude(footprint(key, 0.6 - (GRIP if key == "charger" else 0.0)), H - SKIN - Z_LID + 1).translate([cx, cy, Z_LID - 1]))
    cuts[-1] -= box(0, fx0 + ROOT, 0, WIDTH, top_z("coil_c") + ROOT_PLAY, H)   #CM the hinge root keeps %.1f mm of skin, not SKIN: the stack clears it by ROOT_PLAY
    cuts += [on_lid(pad(True), x, y) for x, y in PADS]
    cuts.append(rod(PIN, FRONT_X, AXIS_Z, -1, WIDTH + 1) + rod(PIN, MID_X, AXIS_Z, -1, WIDTH + 1))
    front -= union(cuts)
    back = box(bx0, BAR_X, 0, WIDTH, Z_LID, H) + union([knuckle(MID_X, +1, *s) for i, s in enumerate(MID_SEGS) if i % 2 == 1])
    back += union([lid_boss(x) for x in LIDBOSS_X["back"]]) + tube(9.0, *POCKETS["trackball"]["c"], Z_LID - TB_PAD, Z_LID + 0.1)
    bx, by = POCKETS["ball"]["c"]
    back -= Manifold.sphere(BR + 0.3, 64).translate([bx, by, BALL_Z + BR])
    for y in CLIP_Y:                                                     # windows where the clips reach the bare bar
        back -= box(BAR_X - CLIP_R - 0.6, BAR_X + 1, y - CLIP_W / 2 - 1, y + CLIP_W / 2 + 1, 0, H + 1)
    back += rod(BARREL, BAR_X, AXIS_Z, 0.5, WIDTH - 0.5)
    back -= box(BAR_X - HEEL, LENGTH + 1, BAR_Y1, WIDTH + 1, 0, H + 1)      #CM the bar and the panel beside it stop short of the land
    back -= rod(PIN, MID_X, AXIS_Z, -1, WIDTH + 1)
    out, big, zc = [], 1000.0, Z_LID + LID / 2
    for name, m, (a, b) in (("front", front ^ ENVELOPE_LID, (fx0 + 3, fx1 - 3)), ("back", back ^ ENVELOPE_LID, (bx0 + 3, BAR_X - 6))):
        l, r = m ^ box(-big, big, -big, YS, -big, big), m ^ box(-big, big, YS, big, -big, big)
        r += tongue("x", YS, a, b, zc, 1.2); l -= tongue("x", YS, a, b, zc, 1.2, 0.15)
        holes = union([j[0] for j in JOINTS[name]])
        out += [l - holes, r - holes]
    return out

# --- The captive hold-down: a tooth on an M3 pivot, with a TPU shoe -------------------------------
def build_tooth():
    """Stowed pose, centred on y = 0, pivot at (TOOTH_X, BOSS_Z). It lies flush in its window pointing up the panel; swung 90 degrees
    its top face lands flat on the window's front wall, so the laptop pushes it shut, never open."""
    sq = lambda u0, u1, w0, w1: CrossSection.square([u1 - u0, w1 - w0]).translate([u0, w0])
    cs = sq(0, TOOTH_L, -TOOTH_DN, TOOTH_UP) + (CrossSection.circle(TOOTH_UP, 48) ^ sq(-9, 9, -TOOTH_DN, 9))
    cs -= sq(TOOTH_L - 2.0, TOOTH_L + 1, -9, 1.3)                         # the tip rests on a ledge so it cannot fall inward
    rib = lambda g: CrossSection([[(10.4 - g, -TOOTH_DN - 0.01), (13.6 + g, -TOOTH_DN - 0.01), (14.3 + g, -TOOTH_DN + 1.9 + g), (9.7 - g, -TOOTH_DN + 1.9 + g)]])
    cs -= rib(0.1) + CrossSection.circle(M3["bore"], 32)
    shoe = sq(7.5, LIP_U + LIP_T, -TOOTH_DN - SHOE_T, -TOOTH_DN) + sq(LIP_U, LIP_U + LIP_T, -TOOTH_DN - SHOE_T - LIP_REACH, -TOOTH_DN - SHOE_T + 0.01) + rib(0.0)
    put = lambda c: prof(c, -TOOTH_W / 2, TOOTH_W / 2).translate([TOOTH_X, 0, BOSS_Z])
    return put(cs), put(shoe)

# --- TPU nests: one per bay; thin walls round each pocket, ring floors, tie bars; everything else is air ------
def build_nest(bay, solid_petg):
    x0, x1, y0, y1 = BAYS[bay]
    keys = [k for k, p in POCKETS.items() if p["bay"] == bay]
    solids = [box(x0 + GAP, x1 - GAP, y0 + GAP, y1 - GAP, FLOOR, FLOOR + NF) - box(x0 + GAP + 3, x1 - GAP - 3, y0 + GAP + 3, y1 - GAP - 3, 0, 9)]
    holes, nails = [], []
    for k in keys:
        p = POCKETS[k]; cx, cy = p["c"]; zb = base_z(k)
        ring = footprint(k, TW) - footprint(k)
        n = p.get("nail", 0.0)
        lo, hi = zb + p["lo"], zb + p["hi"] + (n + 0.5 if n else 0.0)
        wall = Manifold.extrude(ring, lo - FLOOR)
        if p["up"]:
            keep = union([box(0, 300, -p.get("wide", 9.0), p.get("wide", 9.0), 0, 99).rotate([0, 0, reach(k, a)[0]]) for a in p["up"]])
            wall += Manifold.extrude(ring, hi - FLOOR) ^ keep
        solids.append(wall.translate([cx, cy, FLOOR]))
        if p["kind"] == "ring":
            dx, dy = dims(k)
            solids.append(Manifold.extrude(footprint(k, TW) - footprint(k, -min(9.0, 0.28 * min(dx, dy))), NF).translate([cx, cy, FLOOR]))
        for a in (p["up"] if n else ()):                                  # 45-degree nails that keep the top of the stack down
            d, r = reach(k, a); z = zb + p["hi"] + 0.3
            nails.append(xz([(r + 0.4, z - 0.3), (r - n, z + n + 0.1), (r + 0.4, z + n + 0.1)], -4, 4).rotate([0, 0, d]).translate([cx, cy, 0]))
        solids += [box(x0 + GAP, x1 - GAP, cy - 2.0, cy + 2.0, FLOOR, FLOOR + NF), box(cx - 2.0, cx + 2.0, y0 + GAP, y1 - GAP, FLOOR, FLOOR + NF)]
        holes.append(Manifold.extrude(footprint(k), 60).translate([cx, cy, zb if p["kind"] == "ring" else FLOOR - 1]))
        if "scoop" in p:                                                  # thumb scoop
            d, r = reach(k, p["scoop"]); t = np.radians(d)
            holes.append(tube(9.0, cx + r * np.cos(t), cy + r * np.sin(t), zb + 5.0, 60))
    m = union(solids) - union(holes) + union(nails) - GATE_CUT - RACK_CUT - solid_petg
    return m ^ box(x0 + GAP, x1 - GAP, y0 + GAP, y1 - GAP, FLOOR, Z_LID - 0.1)

def build_sheet():
    """Interleaf between the keyboard halves, keycaps to keycaps: a perforated TPU sheet, the give for a hand-measured stack."""
    x, y = dims("voyager")
    cs = kit.rounded_rect(x - 1.2, y - 1.2, 7.0)
    holes = CrossSection.batch_boolean([CrossSection.circle(8.2, 6).translate([i, j]) for i in np.arange(-56, 57, 18.67) for j in np.arange(-56, 57, 18.67)], OpType.Add)
    return Manifold.extrude(cs - holes, SHEET)

# --- Build every part (case coordinates, closed) ---------------------------------------------------
print("Compasso + Maniglia: closed %g x %g x %g in a %s bag; rack notches at x = %s for tilts %s" % (*CLOSED, list(kit.size("bag")), [round(n, 1) for n in NOTCHES], list(TILTS)))
PETG, TPU, STEEL = "PETG", "TPU", "steel"
ITEMS = {}                                            # name: dict(m=solid closed, mat, group, printed as)

def add(name, m, mat, group, part=None):
    ITEMS[name] = dict(m=m, mat=mat, group=group, part=part or name)

for n, m in zip(("tray-fl", "tray-rl", "tray-fr", "tray-rr"), build_tray()):
    add(n, m, PETG, "tray")
for n, m in zip(("lid-front-l", "lid-front-r", "lid-back-l", "lid-back-r"), build_lid()):
    add(n, m, PETG, n[4:].split("-")[0])
tooth0, shoe0 = build_tooth()
for i, y in enumerate(TOOTH_Y):
    add("tooth-%d" % (i + 1), tooth0.translate([0, y, 0]), PETG, "tooth", "tooth"); add("shoe-%d" % (i + 1), shoe0.translate([0, y, 0]), TPU, "tooth", "shoe")
for i, (x, y) in enumerate(PADS):
    add("pad-%d" % (i + 1), on_lid(pad(), x, y), TPU, "front", "pad")
for i, y in enumerate(CLIP_Y):
    add("clip-%d" % (i + 1), clip().translate([0, y, 0]), TPU, "tray", "clip")
for n, spec in RUNNERS.items():
    add(n, place_runner(runner(spec[3] - spec[2]), spec), TPU, "tray")
for i, x0 in enumerate(TILL_X):                       #CM (the liner is gone)
    add("park-%d" % (i + 1), till(x0, TILL_KIND[i]), TPU, "tray", "park-" + TILL_KIND[i])
_petg = union([v["m"] for v in ITEMS.values() if v["mat"] == PETG] + [clip(True).translate([0, y, 0]) for y in CLIP_Y])
_petg += box(LAND_X0 - GAP, LAND_X1 + GAP, LAND_Y - GAP, FACE_Y, 0, H)       #CM the nests keep their play off the land
for bay in BAYS:
    add("nest-" + bay, build_nest(bay, _petg), TPU, "tray")
vx, vy = POCKETS["voyager"]["c"]
add("sheet", build_sheet().translate([vx, vy, stack("voyager")[1][1] - SHEET - 0.1]), TPU, "tray")
HARDWARE = []                                         # (kind, solid, group, length, what)
for group, js in JOINTS.items():
    for cut, screw, nut, length, what in js:
        HARDWARE.append(("screw", screw, group, length, what)); HARDWARE.append(("nut", nut, group, length, what))
used = {}
for kind, _, _, length, what in HARDWARE:
    if kind == "screw":
        used[length] = used.get(length, 0) + 1
for _k, _n in M.facts["hardware"]["total"].items():   #CM the handle's own screws count against the same stock
    if _k.startswith("M3x"):
        used[int(_k[3:])] = used.get(int(_k[3:]), 0) + _n
assert all(used[k] <= STOCK[k] for k in used), "more screws than the owner has: %s" % used
DEV = []
for key, p in POCKETS.items():
    for n, z in stack(key):
        g = kit.ghost(n)
        DEV.append((n, key, (g.rotate([0, 0, 90]) if p.get("rot") else g).translate([p["c"][0], p["c"][1], z])))

if __name__ == "__main__":
    print("this is the host half; run compasso_maniglia.py")
