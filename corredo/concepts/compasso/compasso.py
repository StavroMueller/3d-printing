"""Compasso (the compass), round two - a Corredo concept.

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
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
import kit, render
from kit import WALL, FLOOR
from manifold3d import Manifold, CrossSection, OpType, JoinType

# --- Parameters (everything about the gear and the bag comes from kit) ---------------------------
NAME = "compasso"
LENGTH, WIDTH = 345.0, 245.0
FOOT, PAD = 0.3, 0.3                           # TPU feet stand this proud underneath, laptop pads this proud on top
H = 42.4                                       # PETG height; closed envelope = FOOT + H + PAD
CLOSED = (LENGTH, WIDTH, FOOT + H + PAD)
assert all(c <= b + 1e-6 for c, b in zip(CLOSED, kit.size("bag"))), "closed case does not fit the bag"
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
# pocket: bay, device(s) bottom first, centre, kind, wall heights above the pocket base (lo, hi), full-height stretches at angles `up`, nail size
POCKETS = {
    "coil_a":   dict(bay="a", holds=["usbc_cable", "usbc_cable"], c=(CX, WALL + G + RC), kind="coil", lo=NF, hi=2 * c15, up=(45, 135, 225, 315), nail=2.6, stays=True),
    "coil_c":   dict(bay="a", holds=["keyboard_cables", "iem"], c=(CX, SP0 - G - RC), kind="coil", lo=NF, hi=30.0, up=(45, 135, 225, 315), relief=True),
    "fiio":     dict(bay="a", holds=["fiio"], c=(X2 + FX / 2, WALL + G + FY / 2), kind="ring", lo=8.0, hi=kit.size("fiio")[2], up=(90, 270), nail=2.6, scoop=0),
    "charger":  dict(bay="a", holds=["charger"], c=(X2 + CHX / 2, CH_Y0 + CHY / 2), kind="bare", lo=14.0, hi=14.0, up=(), relief=True, stays=True),
    "voyager":  dict(bay="b", holds=["voyager_half", "voyager_half"], c=((XL1 + XR) / 2, (WALL + SP0) / 2), kind="bare", lo=10.0, hi=V_STACK, up=(45, 135, 225, 315), wide=20.0, nail=1.5, scoop=180),
    "coil_b":   dict(bay="c", holds=["usbc_cable", "usbc_cable"], c=(CX, WIDTH - WALL - G - RC), kind="coil", lo=NF, hi=2 * c15, up=(45, 135, 225, 315), nail=2.6, stays=True),
    "cord":     dict(bay="c", holds=["ac_cord"], c=(X2 + CDX / 2, SP1 + G + CDY / 2), kind="ring", lo=12.0, hi=kit.size("ac_cord")[2], up=(0, 180), nail=2.6, stays=True, scoop=90),
    "legs":     dict(bay="c", holds=["voyager_legs"], c=(X2 + LX / 2, WIDTH - WALL - G - LY / 2), kind="ring", lo=8.0, hi=kit.size("voyager_legs")[2], up=(0, 180), nail=2.6, scoop=270),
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
# The grip: the case rides in the bag on its y = 0 edge (keyboard and charger low); the y = WIDTH edge is up and carries a finger well
WELL = dict(x0=143.0, x1=XRS0, depth=26.0, lip_z=20.0, lip_t=4.2, liner=1.2)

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

def liner():
    w = WELL; yi = WIDTH - w["lip_t"]; t = w["liner"]; z1 = w["lip_z"]
    u = box(w["x0"] + 0.2, w["x1"] - 0.2, yi - t, WIDTH, z1 - t, z1) + box(w["x0"] + 0.2, w["x1"] - 0.2, WIDTH - t, WIDTH, 9.2, z1) + box(w["x0"] + 0.2, w["x1"] - 0.2, yi - t, yi, 9.2, z1)
    return u + yz([(yi - 0.01, 9.2), (yi + 0.7, 9.2), (yi + 0.7, 9.8), (yi - 0.01, 10.5)], w["x0"] + 0.2, w["x1"] - 0.2)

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
        JOINTS[side].append(joint((x, YS, BOSS_Z), (0, 1, 0), (0, 0, -1), SP_H - M3["cbore_h"], SP_N - M3["slot_t"] - 1.2, 8, access=12.0) + (8, "lid seam"))
for y in TOOTH_Y:
    JOINTS["front"].append(joint((TOOTH_X, y, BOSS_Z), (0, 1, 0), (0, 0, -1), 9.0, 8.4, 20, access=12.0) + (20, "tooth pivot"))
RACK_CUT = union([rod(3.2, x, SEAT_Z + 0.2, -1, WIDTH + 1) + box(x - 3.2, x + 3.2, -1, WIDTH + 1, SEAT_Z + 0.2, H + 1) for x in NOTCHES])
GATE_CUT = box(XL0 - 2.0, XL1 + 2.0, GATE[0], GATE[1], GATE[2], H + 1)

def build_tray():
    w = WELL; yi = WIDTH - w["lip_t"]; cav = yi - w["liner"] - w["depth"]
    body = Manifold.extrude(OUTLINE, Z_LID) ^ ENVELOPE
    body -= union([box(x0, x1, y0, y1, FLOOR, H + 1) for x0, x1, y0, y1 in BAYS.values()])
    dam_y = WALL + G + FY + TW + 0.2
    body += box(X2 - TW, X2 + CHX, dam_y, dam_y + DAM, FLOOR - 0.1, FLOOR + 12.0)
    body += box(w["x0"] - WALL, w["x1"] + 0.1, cav - WALL, WIDTH - WALL + 0.1, FLOOR - 0.1, Z_LID)          # the finger well's cup
    cuts = [box(w["x0"], w["x1"], cav, yi, FLOOR, H + 1), box(w["x0"], w["x1"], yi - 0.1, WIDTH + 1, w["lip_z"] - w["liner"], H + 1),
            box(w["x0"], w["x1"], WIDTH - w["liner"], WIDTH + 1, 9.0, w["lip_z"]), yz([(yi - 0.01, 9.0), (yi + 0.8, 9.0), (yi + 0.8, 9.9), (yi - 0.01, 10.7)], w["x0"], w["x1"])]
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
    back -= rod(PIN, MID_X, AXIS_Z, -1, WIDTH + 1)
    out, big, zc = [], 1000.0, Z_LID + LID / 2
    for name, m, (a, b) in (("front", front ^ ENVELOPE, (fx0 + 3, fx1 - 3)), ("back", back ^ ENVELOPE, (bx0 + 3, BAR_X - 6))):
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
print("Compasso: closed %g x %g x %g in a %s bag; rack notches at x = %s for tilts %s" % (*CLOSED, list(kit.size("bag")), [round(n, 1) for n in NOTCHES], list(TILTS)))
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
add("liner", liner(), TPU, "tray")
_petg = union([v["m"] for v in ITEMS.values() if v["mat"] == PETG] + [clip(True).translate([0, y, 0]) for y in CLIP_Y])
_petg += box(WELL["x0"] - 0.1, WELL["x1"] + 0.1, WIDTH - WELL["lip_t"] - WELL["liner"] - WELL["depth"] - 0.1, WIDTH, 0, H)   # nothing of a nest inside the finger well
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
assert all(used[k] <= STOCK[k] for k in used), "more screws than the owner has: %s" % used
DEV = []
for key, p in POCKETS.items():
    for n, z in stack(key):
        g = kit.ghost(n)
        DEV.append((n, key, (g.rotate([0, 0, 90]) if p.get("rot") else g).translate([p["c"][0], p["c"][1], z])))

def main():
    """Checks, STLs, facts.json and the sheet. Kept out of import so coupons.py can reuse the built parts above."""
    # --- Print orientation, checks, STLs -----------------------------------------------------------------
    def bed(m, how=None):
        m = {"flip": lambda: m.rotate([180, 0, 0]), "side": lambda: m.rotate([90, 0, 0]), "end": lambda: m.rotate([0, -90, 0]), None: lambda: m}[how]()
        lo = m.bounding_box()[:3]
        return m.translate([-lo[0], -lo[1], -lo[2]])

    HOW = {"lid": ("flip", "outside face", "none; hinge barrels start tangent to the bed, tooth-window ledges and pad recesses are short bridges"),
           "tray": (None, "floor", "none; runner channels are 3.8 mm bridges on the first layers"), "tooth": ("side", "side (profile on the bed)", "none"),
           "shoe": ("side", "side (profile on the bed)", "none"), "liner": ("end", "end (profile on the bed)", "none"), "nest": (None, "floor", "none; nails are 45 degree"),
           "sheet": (None, "flat", "none"), "pad": (None, "pad face", "none"), "clip": (None, "foot", "none"), "runner": (None, "pad face", "none")}
    FILL = {"tray": 0.85, "lid": 0.70}                   # estimated share of solid weight once sliced (thick seam walls and panels carry infill)
    PRINT, facts_parts, grams = {}, [], {}
    for name, v in ITEMS.items():
        if v["part"] in PRINT:
            PRINT[v["part"]]["count"] += 1; continue
        kind = v["part"].split("-")[0]
        how, face, supports = HOW[kind]
        PRINT[v["part"]] = dict(m=bed(v["m"], how), mat=v["mat"], face=face, supports=supports, count=1)
    for old in glob.glob(os.path.join(HERE, NAME + "-*.stl")):
        os.remove(old)
    tpu_mm3 = 0.0
    for label, pr in PRINT.items():
        f = kit.check_part(label, pr["m"], pr["mat"])
        assert f["fits_bed"] and f["pieces"] == 1 and f["on_bed_z0"], label
        est = f["solid_grams"] * FILL.get(label.split("-")[0], 1.0)
        f.update(bed_face=pr["face"], count=pr["count"], supports=pr["supports"], estimated_grams=round(est, 1))
        if pr["mat"] == TPU:
            f["print_hours_at_1.8mm3s"] = round(pr["m"].volume() * pr["count"] / TPU_SPEED / 3600, 2); tpu_mm3 += pr["m"].volume() * pr["count"]
        grams[label] = est
        facts_parts.append(f)
        kit.to_mesh(pr["m"]).export(os.path.join(HERE, "%s-%s.stl" % (NAME, label)))
    for v in ITEMS.values():
        v["g"] = grams[v["part"]]
    w_solid = sum(f["solid_grams"] * f["count"] for f in facts_parts); w_est = sum(f["estimated_grams"] * f["count"] for f in facts_parts)
    w_hw = sum(used[k] * (0.45 + 0.055 * k) for k in used) + len(HARDWARE) / 2 * 0.35
    w_gear = sum(kit.DEVICES[n]["grams"] for n, _, _ in DEV)
    tpu_hours = tpu_mm3 / TPU_SPEED / 3600
    print("printed: <= %d g solid, about %d g as sliced; hardware %d g; gear %d g; carried about %d g" % (w_solid, w_est, w_hw, w_gear, w_est + w_hw + w_gear))
    print("TPU: %.1f cm3, %.1f h at %.1f mm3/s  (nests %.1f cm3)" % (tpu_mm3 / 1000, tpu_hours, TPU_SPEED, sum(v["m"].volume() for k, v in ITEMS.items() if k.startswith("nest")) / 1000))
    print("M3 used:", {("M3x%d" % k): "%d of %d" % (used[k], STOCK[k]) for k in sorted(used)}, "nuts %d of 150" % (len(HARDWARE) // 2))

    # --- Poses ---------------------------------------------------------------------------------------
    open_deg = 180.0 + np.degrees(np.arcsin((AXIS_Z - BARREL + FOOT) / (BAR_X + BARREL - FRONT_X)))

    def mover(mode, tilt=TILT):
        """group -> transform for a pose: 'closed', ('swing', degrees) or 'stand'."""
        same = lambda m: m
        if mode == "closed":
            return dict(tray=same, front=same, back=same, tooth=same)
        if mode == "swing":
            f = lambda m: swing(m, tilt, FRONT_X, AXIS_Z)
            return dict(tray=same, front=f, back=f, tooth=f)
        apex, seat, strut = lectern(tilt)
        f = lambda m: swing(m, tilt, FRONT_X, AXIS_Z)
        g = lambda m: swing(m, strut, MID_X, AXIS_Z).translate([apex[0] - MID_X, 0, apex[1] - AXIS_Z])
        return dict(tray=same, front=f, back=g, tooth=lambda m: f(swing(m, 90.0, TOOTH_X, BOSS_Z)))

    def posed(mode, tilt=TILT):
        mv = mover(mode, tilt)
        return {k: mv[v["group"]](v["m"]) for k, v in ITEMS.items()}, [(kind, mv[g](m), what) for kind, m, g, _, what in HARDWARE]

    MAC_Y = kit.size("macbook")[1]
    S0 = TOOTH_X - FRONT_X + TOOTH_DN + SHOE_T + 0.05         # laptop front edge up the panel from the hinge: it leans on the two shoes

    def macbook(tilt, opened):
        """The laptop on the panel. opened: base and screen as two solids (BASE_T is an assumption), else the closed ghost from kit."""
        f = lambda m: swing(m.translate([FRONT_X + S0 + MAC_Y / 2, WIDTH / 2, H + PAD]), tilt, FRONT_X, AXIS_Z)
        g = kit.ghost("macbook").rotate([0, 0, 90])
        if not opened:
            return [f(g)]
        big = 1000.0
        base, screen = g ^ box(-big, big, -big, big, -1, BASE_T), g ^ box(-big, big, -big, big, BASE_T, big)
        return [f(base), f(swing(screen, -OPEN_DEG, MAC_Y / 2 - 4.0, BASE_T + 2.0))]

    def stand_geo(tilt):
        t = np.radians(tilt); apex, seat, strut = lectern(tilt)
        rear = FOOT + AXIS_Z + (S0 + MAC_Y) * np.sin(t) + (BARREL + PAD) * np.cos(t)
        return {"tilt_deg": tilt, "rear_edge_lift_mm": round(rear, 1), "front_edge_lift_mm": round(FOOT + AXIS_Z + S0 * np.sin(t) + (BARREL + PAD) * np.cos(t), 1),
                "hinge_line_height_mm": round(rear + HINGE_UP * np.cos(t), 1), "notch_x_mm": round(float(seat[0]), 1), "strut_deg_from_desk": round(-strut, 1),
                "laptop_overhang_past_fold_mm": round(S0 + MAC_Y - L1 - BARREL, 1)}

    # --- Clash proofs ---------------------------------------------------------------------------------
    def overlap(a, b):
        p, q = a.bounding_box(), b.bounding_box()
        if any(p[i] > q[i + 3] or q[i] > p[i + 3] for i in range(3)):
            return 0.0
        return kit.clash(a, b)

    def pairs(parts):
        out = {}
        for a, b in itertools.combinations(parts, 2):
            v = overlap(parts[a], parts[b])
            if v > 0.005:
                out["%s/%s" % (a, b)] = round(v, 2)
        return out

    def worst(d):
        return max(d.values()) if d else 0.0

    clash = {}
    parts, hw = posed("closed")
    petg_all = union([m for k, m in parts.items() if ITEMS[k]["mat"] == PETG]); tpu_all = union([m for k, m in parts.items() if ITEMS[k]["mat"] == TPU])
    clash["devices_vs_closed_petg_mm3"] = {"%s@%s" % (n, k): round(overlap(g, petg_all), 2) for n, k, g in DEV}
    squeeze = {}
    for n, k, g in DEV:
        squeeze[k] = round(squeeze.get(k, 0.0) + overlap(g, tpu_all), 1)
    clash["devices_vs_tpu_squeeze_mm3"] = squeeze
    dev_dev = sum(overlap(a, b) for (_, _, a), (_, _, b) in itertools.combinations(DEV, 2))
    clash["devices_vs_each_other_mm3"] = round(dev_dev, 2)
    print("(a) devices vs closed PETG: worst %.2f mm3; vs each other %.2f; TPU squeeze (grip pockets only) %s" % (worst(clash["devices_vs_closed_petg_mm3"]), dev_dev, squeeze))
    assert worst(clash["devices_vs_closed_petg_mm3"]) < 0.01 and dev_dev < 0.01
    assert all(squeeze[k] < 0.05 for k in squeeze if POCKETS[k]["kind"] == "coil" or k == "legs"), "an estimate-sized pocket squeezes"
    closed_pairs = pairs(parts)
    clash["closed_parts_pairs_over_zero_mm3"] = closed_pairs
    print("(b) closed parts vs each other: %d parts, worst %.2f mm3 %s" % (len(parts), worst(closed_pairs), closed_pairs))

    def hardware_check(parts, hw):
        everything = union(parts.values())
        s = [overlap(m, everything) for kind, m, _ in hw if kind == "screw"]; n = [overlap(m, everything) for kind, m, _ in hw if kind == "nut"]
        ss = [overlap(a[1], b[1]) for a, b in itertools.combinations([h for h in hw if h[0] == "screw"], 2)]
        return {"screws_vs_parts_worst_mm3": round(max(s), 3), "nuts_vs_parts_worst_mm3": round(max(n), 3), "screws_vs_screws_worst_mm3": round(max(ss), 3)}

    clash["hardware_closed"] = hardware_check(parts, hw)
    print("    screws and nuts vs every part (their own bores excepted by construction): %s" % clash["hardware_closed"])
    gear_all = union([g for _, _, g in DEV]); fixed = union([m for k, m in parts.items() if ITEMS[k]["group"] == "tray"])
    sweep = {}
    for deg in (4.0, 12.0, 30.0, 60.0, 90.0, 135.0, round(open_deg, 1)):
        p2, _ = posed("swing", deg)
        lid = union([m for k, m in p2.items() if ITEMS[k]["group"] != "tray"])
        sweep["%g" % deg] = round(kit.clash(lid, fixed) + kit.clash(lid, gear_all), 2)
    clash["lid_swing_vs_tray_nests_gear_mm3"] = sweep
    print("(c) lid through its swing vs tray, nests and gear: %s" % sweep)
    tooth_sweep = {}
    for deg in (15.0, 30.0, 45.0, 60.0, 75.0, 90.0):
        t = union([swing(ITEMS[k]["m"], deg, TOOTH_X, BOSS_Z) for k in ("tooth-1", "shoe-1")])
        tooth_sweep["%g" % deg] = round(kit.clash(t, ITEMS["lid-front-l"]["m"]) + kit.clash(t, fixed), 2)
    clash["tooth_swing_vs_lid_and_tray_mm3"] = tooth_sweep
    print("    tooth through its 90 degrees vs its panel and the tray: %s" % tooth_sweep)
    # Nothing floats: nudge every item 1.5 mm each way (2.5 mm up); something must stop it. -y is "down" when the case rides on edge.
    rest = union([petg_all, tpu_all])
    loose = {}
    for i, (n, k, g) in enumerate(DEV):
        others = rest + union([h for j, (_, _, h) in enumerate(DEV) if j != i])
        q = g.bounding_box(); c = [(q[0] + q[3]) / 2, (q[1] + q[4]) / 2, 0]
        core = g.translate([-c[0], -c[1], 0]).scale([1 - 0.8 / (q[3] - q[0]), 1 - 0.8 / (q[4] - q[1]), 1]).translate(c)      # the item less its TPU squeeze
        free = [d for d, v in (("-x", (-1.5, 0, 0)), ("+x", (1.5, 0, 0)), ("-y", (0, -1.5, 0)), ("+y", (0, 1.5, 0)), ("+z", (0, 0, 2.5))) if kit.clash(core.translate(list(v)), others) < 0.5]
        if free:
            loose["%s@%s" % (n, k)] = free
    clash["items_free_to_move_1.5mm"] = loose
    print("(d) items not stopped within 1.5 mm (2.5 mm upward): %s" % (loose or "none"))
    stand_facts = []
    for tilt in TILTS:
        parts, hw = posed("stand", tilt)
        geo = stand_geo(tilt)
        hard = union([m for k, m in parts.items() if not k.startswith("shoe")]); shoes = union([m for k, m in parts.items() if k.startswith("shoe")])
        geo["macbook_closed_vs_stand_mm3"] = round(kit.clash(macbook(tilt, False)[0], hard), 2)
        base, screen = macbook(tilt, True)
        geo["macbook_open_vs_stand_and_shoes_mm3"] = round(kit.clash(base, hard + shoes) + kit.clash(screen, hard + shoes), 2)
        pp = pairs(parts); geo["parts_pairs_over_zero_mm3"] = pp
        geo["hardware"] = hardware_check(parts, hw)
        stay = union([g for _, k, g in DEV if k in STAYS])
        geo["ballast_left_in_vs_stand_mm3"] = round(kit.clash(stay, union([m for k, m in parts.items() if not k.startswith("nest")])), 2)
        stand_facts.append(geo)
        print("(e) stand %2.0f deg: rear edge %.0f, hinge line %.0f mm; MacBook closed/open clash %.2f/%.2f; parts worst %.2f %s; ballast clash %.2f; hw %s" % (
            tilt, geo["rear_edge_lift_mm"], geo["hinge_line_height_mm"], geo["macbook_closed_vs_stand_mm3"], geo["macbook_open_vs_stand_and_shoes_mm3"], worst(pp), pp,
            geo["ballast_left_in_vs_stand_mm3"], geo["hardware"]))

    # --- Stability: tipping about the TPU runners, sliding on them ------------------------------------------
    X_FRONT, X_REAR, Y_LEFT, Y_RIGHT = 3.5 - RUN_W / 2, LENGTH - 1.5, 6.0, WIDTH - 6.0   # outermost TPU on each side
    BALLAST = {"none": [], "charger": ["charger"], "charger_and_spare_cables": ["charger", "coil_a", "coil_b"], "charger_cables_and_mains_cord": list(STAYS)}

    def loads(tilt, ballast):
        parts, _ = posed("stand", tilt)
        t = np.radians(tilt)
        s_cm, n_cm = S0 + MAC_Y / 2 + 20.0, BARREL + PAD + kit.size("macbook")[2] / 2      # brief: screen open puts the CoM 20 mm behind centre
        out = [(kit.DEVICES["macbook"]["grams"], FRONT_X + s_cm * np.cos(t) - n_cm * np.sin(t), WIDTH / 2)]
        for k, m in parts.items():
            c = kit.to_mesh(m).center_mass
            out.append((ITEMS[k]["g"], c[0], c[1]))
        out.append((w_hw, LENGTH / 2, YS))
        for n, k, g in DEV:
            if k in ballast:
                b = g.bounding_box(); out.append((kit.DEVICES[n]["grams"], (b[0] + b[3]) / 2, (b[1] + b[4]) / 2))
        return np.array(out)

    def tipping(tilt, ballast):
        l = loads(tilt, ballast); w = l[:, 0] * 9.81e-3; geo = stand_geo(tilt); t = np.radians(tilt)
        push_z = geo["hinge_line_height_mm"] + SCREEN                      # screen taken upright: the longest lever
        back, fwd = (w * (X_REAR - l[:, 1])).sum() / push_z, (w * (l[:, 1] - X_FRONT)).sum() / push_z
        side = min((w * (l[:, 2] - Y_LEFT)).sum(), (w * (Y_RIGHT - l[:, 2])).sum()) / push_z
        side_edge = min((w * l[:, 2]).sum(), (w * (WIDTH - l[:, 2])).sum()) / push_z
        return {"total_weight_N": round(float(w.sum()), 1), "push_height_mm": round(push_z, 1), "backward_push_N": round(float(back), 1), "forward_pull_N": round(float(fwd), 1),
                "sideways_N": round(float(side), 1), "sideways_about_case_edge_N": round(float(side_edge), 1),
                "slides_at_N": {"tpu_mu_%.1f" % mu: round(float(mu * w.sum()), 1) for mu in (0.6, 0.7, 0.8)} | {"bare_petg_mu_%.2f" % MU_PETG: round(float(MU_PETG * w.sum()), 1)}}

    tip = {name: {"%d" % t: tipping(t, b) for t in TILTS} for name, b in BALLAST.items()}
    for name in BALLAST:
        k = tip[name]["44"]
        print("tipping at 44 deg, ballast %-30s: back %.1f N, forward %.1f N, sideways %.1f N (%.1f about the case edge); slides at %.1f N on TPU mu 0.6 (bare PETG %.1f N)" % (
            name, k["backward_push_N"], k["forward_pull_N"], k["sideways_N"], k["sideways_about_case_edge_N"], k["slides_at_N"]["tpu_mu_0.6"], k["slides_at_N"]["bare_petg_mu_0.25"]))
    t44 = tip["charger"]["44"]
    MEETS_8N = all(t44[k] >= 8.0 for k in ("backward_push_N", "forward_pull_N", "sideways_N"))
    # the laptop on the panel: a poke at the screen pitches it about the fold unless the teeth hold its front edge
    t = np.radians(44.0); lap_w = kit.DEVICES["macbook"]["grams"] * 9.81e-3
    arm = (L1 + BARREL - (S0 + MAC_Y / 2 + 20.0)) * np.cos(t) - (BARREL + PAD + kit.size("macbook")[2] / 2) * np.sin(t)
    pitch_free = lap_w * arm / (SCREEN + 25.0)
    tooth_pull = (8.0 * (SCREEN + 25.0) - lap_w * arm) / (L1 + BARREL - S0) / 2
    lip_mpa = tooth_pull / (TOOTH_W * LIP_T)
    slide_on_teeth = lap_w * np.sin(t)
    print("laptop alone pitches off the panel at %.1f N; with an 8 N poke each TPU lip carries %.1f N (%.2f MPa shear); the two teeth carry %.1f N of slide" % (pitch_free, tooth_pull, lip_mpa, slide_on_teeth))
    # carried by the grip: the well's PETG lip as a beam built in at both ends and along the floor (floor ignored, so conservative)
    w_carry = (w_est + w_hw + w_gear) * 9.81e-3
    span = WELL["x1"] - WELL["x0"]; core = WELL["lip_t"] - WELL["liner"]
    lip_stress = (w_carry * span / 12) * (core / 2) / ((WELL["lip_z"] - WELL["liner"] - FLOOR) * core ** 3 / 12)
    all_loads = [(ITEMS[k]["g"], *kit.to_mesh(v["m"]).center_mass[:2]) for k, v in ITEMS.items()] + [(kit.DEVICES[n]["grams"], (g.bounding_box()[0] + g.bounding_box()[3]) / 2, (g.bounding_box()[1] + g.bounding_box()[4]) / 2) for n, _, g in DEV]
    al = np.array(all_loads); cmx, cmy = (al[:, 0] * al[:, 1]).sum() / al[:, 0].sum(), (al[:, 0] * al[:, 2]).sum() / al[:, 0].sum()
    hang = np.degrees(np.arctan2(cmx - (WELL["x0"] + WELL["x1"]) / 2, WIDTH - cmy))
    print("carried by the grip: %.1f N; lip stress %.1f MPa (PETG yields near 45); loaded CoM at x %.0f, y %.0f -> hangs %.0f deg off plumb; flat on a table it slides at %.1f N (TPU mu 0.6) vs %.1f N bare PETG" % (
        w_carry, lip_stress, cmx, cmy, hang, 0.6 * w_carry, MU_PETG * w_carry))

    facts = {"name": "Compasso", "round": 2, "slug": NAME, "closed_size_mm": list(CLOSED), "bag_mm": list(kit.size("bag")),
             "height_stack_mm": {"feet_proud": FOOT, "petg": H, "laptop_pads_proud": PAD},
             "parts": facts_parts,
             "weight_g": {"printed_solid_upper_bound": round(w_solid), "printed_estimated": round(w_est), "fill_factors": FILL, "hardware": round(w_hw), "gear": w_gear, "carried_total": round(w_est + w_hw + w_gear)},
             "hardware": {"screws": {("M3x%d" % k): {"used": used[k], "in_stock": STOCK[k]} for k in sorted(used)},
                          "by_use": {w: sum(1 for h in HARDWARE if h[0] == "screw" and h[4] == w) for w in sorted(set(h[4] for h in HARDWARE))},
                          "nuts": len(HARDWARE) // 2, "washers": 0, "counterbore_mm": [2 * M3["cbore_r"], M3["cbore_h"]],
                          "filament_pins_1.75mm": ["front hinge, about 240 mm", "lid fold, about 240 mm"], "magnets": 0},
             "counts": {"petg_designs": sum(1 for q in PRINT.values() if q["mat"] == PETG), "tpu_designs": sum(1 for q in PRINT.values() if q["mat"] == TPU),
                        "pieces": sum(q["count"] for q in PRINT.values()), "structural_minimum": "8 PETG shells: 345 x 245 does not fit 210 x 210, so tray and each lid panel are split once each way or once across"},
             "tpu": {"volume_cm3": round(tpu_mm3 / 1000, 1), "print_hours_at_1.8mm3s": round(tpu_hours, 1), "budget_hours": 12},
             "stand": {"drawn_tilt_deg": TILT, "positions": stand_facts, "assumed": {"hinge_above_underside_mm": HINGE_UP, "base_thickness_mm": BASE_T, "push_point_above_hinge_mm": SCREEN},
                       "stays_in_the_case": {k: POCKETS[k]["holds"] for k in STAYS},
                       "note": "With the charger plugged in the mains cord and one USB-C cable are in use, so the honest ballast is the charger alone; the other sets are listed for comparison."},
             "tipping": {"by_ballast_then_tilt": tip, "meets_8N_all_directions_at_44deg_with_charger": MEETS_8N,
                         "pivots": "outermost TPU: front runner, rear clips, clip sides; 'about_case_edge' lets the case rock 0.3 mm onto its PETG edge first",
                         "friction_assumed": {"tpu_on_smooth_table": "0.6 to 0.8 (assumption, not measured)", "bare_petg": MU_PETG}},
             "laptop_on_panel": {"pitches_off_without_teeth_at_N": round(float(pitch_free), 1), "pull_per_tooth_at_8N_poke_N": round(float(tooth_pull), 1), "tpu_lip_shear_MPa": round(float(lip_mpa), 2),
                                 "slide_load_on_teeth_N": round(float(slide_on_teeth), 1)},
             "grip": {"up_edge": "y = %g (keyboard and charger ride low)" % WIDTH, "well_mm": [span, WELL["depth"], round(Z_LID - WELL["lip_z"], 1)], "carried_N": round(float(w_carry), 1),
                      "lip_section_mm": [round(core, 1), round(WELL["lip_z"] - WELL["liner"] - FLOOR, 1)], "lip_stress_MPa": round(float(lip_stress), 1),
                      "loaded_com_xy_mm": [round(float(cmx)), round(float(cmy))], "hang_angle_deg": round(float(hang), 1),
                      "flat_on_table_slides_at_N": {"tpu_mu_0.6": round(0.6 * w_carry, 1), "bare_petg": round(MU_PETG * w_carry, 1)}},
             "clash_mm3": clash,
             "pockets": {k: {"holds": p["holds"], "bay": p["bay"], "centre": [round(p["c"][0], 1), round(p["c"][1], 1)], "top_z": round(float(top_z(k)), 1),
                             "room_above_mm": round(float((H - SKIN if p.get("relief") else Z_LID) - top_z(k)), 1)} for k, p in POCKETS.items()},
             "pockets_sized_from_estimates": ESTIMATES}
    json.dump(facts, open(os.path.join(HERE, "facts.json"), "w"), indent=1)

    # --- Sheet ------------------------------------------------------------------------------------------
    if "--no-render" not in sys.argv:
        import trimesh
        LOOK = {PETG: (render.PETG, 0.25), TPU: (render.TPU, 0.12), STEEL: (np.array([0.62, 0.63, 0.66]), 0.6), "device": (render.DEVICE, 0.15), "ball": (render.ACCENT, 0.5), "mac": (render.ALUMINIUM, 0.35)}

        def scene(groups, lift=FOOT, move=None):
            """groups: {look: [solids]}. One merged mesh per look, so the renderer never holds dozens of meshes."""
            out = []
            for look, solids in groups.items():
                solids = [s for s in solids if s.volume() > 0]
                if solids:
                    mesh = trimesh.util.concatenate([kit.to_mesh(s) for s in solids])
                    mesh.apply_translation([0, 0, lift])
                    if move is not None:
                        mesh.apply_transform(move)
                    out.append((mesh, *LOOK[look]))
            return out

        def groups(parts, hw, gear=(), mac=(), clip_box=None):
            cut = (lambda m: m ^ clip_box) if clip_box is not None else (lambda m: m)
            g = {PETG: [cut(m) for k, m in parts.items() if ITEMS[k]["mat"] == PETG], TPU: [cut(m) for k, m in parts.items() if ITEMS[k]["mat"] == TPU],
                 STEEL: [cut(m) for _, m, _ in hw], "device": [cut(m) for n, _, m in gear if n != "ball"], "ball": [cut(m) for n, _, m in gear if n == "ball"], "mac": list(mac)}
            return g

        pc, hc = posed("closed"); po, ho = posed("swing", open_deg); ps, hs = posed("stand", TILT)
        stays = [d for d in DEV if d[1] in STAYS]
        flip = np.array([[1, 0, 0, 0], [0, -1, 0, WIDTH], [0, 0, -1, H + PAD + 0.01], [0, 0, 0, 1.0]])
        racks = {PETG: [], TPU: [], STEEL: [], "mac": []}
        for tilt in TILTS:
            p, h = posed("stand", tilt)
            keep = p if tilt == TILT else {k: m for k, m in p.items() if k.startswith("lid")}
            g = groups(keep, h if tilt == TILT else [])
            for k in (PETG, TPU, STEEL):
                racks[k] += g[k]
        racks["mac"] = macbook(TILT, True)
        # close-up: the T of the spine and the right cross seam (nests lifted out), and one tooth up, one down, on a piece of panel
        tray_only = {k: m for k, m in pc.items() if k.startswith("tray")}
        seam = groups(tray_only, [h for h in hc if h[2] in ("spine", "cross seam")], clip_box=box(150, 262, 126, 246, -1, SCREW_Z))          # sectioned on the screw axes
        near = box(-5, 60, TOOTH_Y[0] - 40, TOOTH_Y[0] + 40, 20, 80)
        up = {k: m for k, m in posed("stand", 0.0)[0].items() if k in ("lid-front-l", "tooth-1", "shoe-1", "pad-1")}
        dn = {k: m for k, m in pc.items() if k in ("lid-front-l", "tooth-1", "shoe-1", "pad-1")}
        pv = [h for h in posed("stand", 0.0)[1] if h[2] == "tooth pivot"]
        closeup = scene(seam, move=trimesh.transformations.translation_matrix([-150, -126, 0]))
        closeup += scene(groups(up, pv, clip_box=near), move=trimesh.transformations.translation_matrix([125, -TOOTH_Y[0] + 40, -20]))
        closeup += scene(groups(dn, pv, clip_box=near), move=trimesh.transformations.translation_matrix([200, -TOOTH_Y[0] + 40, -20]))
        layout, x, y, rowh = {PETG: [], TPU: []}, 0.0, 0.0, 0.0
        order = sorted(PRINT, key=lambda k: (PRINT[k]["mat"] != PETG, -PRINT[k]["m"].bounding_box()[3]))
        for label in order:
            pr = PRINT[label]
            for _ in range(pr["count"]):
                b = pr["m"].bounding_box()
                if x + b[3] > 900:
                    x, y, rowh = 0.0, y - rowh - 14, 0.0
                layout[pr["mat"]].append(pr["m"].translate([x, y - b[4], 0])); x += b[3] + 12; rowh = max(rowh, b[4])
        g40 = stand_facts[TILTS.index(TILT)]
        render.sheet(os.path.join(HERE, NAME + ".png"),
                     "Compasso, round two - the lid stands as a compass on the case: hinge line %.0f mm up at %.0f deg, %g x %g x %g closed" % (g40["hinge_line_height_mm"], TILT, *CLOSED),
                     [("Closed, up-edge toward you: the green lip is the grip", scene(groups(pc, [])), 62, 24),
                      ("Open and packed, from above", scene(groups(po, ho, DEV)), -90, 89.9),
                      ("Open and packed", scene(groups(po, ho, DEV)), -55, 38),
                      ("Stand with the MacBook Pro 14, from the user's side", scene(groups(ps, hs, stays, macbook(TILT, True))), -152, 18),
                      ("Stand from the side: rack at %s deg" % "/".join("%d" % t for t in TILTS), scene(racks), -90, 0),
                      ("Stand from behind: charger, cord and spare cables stay in", scene(groups(ps, hs, stays, macbook(TILT, True))), 35, 30),
                      ("M3 seams cut open on the screw axes; the tooth, up and stowed", closeup, -70, 50),
                      ("Underside: TPU runners under hinge line, seams and rack; clips are the rear feet", scene(groups(pc, []), lift=0.0, move=flip), -60, 40),
                      ("Printed parts, as they lie on the bed", scene(layout, lift=0.0), -75, 52)], columns=3, pixel=0.45)
    print("done")


if __name__ == "__main__":
    main()
