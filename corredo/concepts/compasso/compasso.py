"""Compasso (the compass), round three - a Corredo concept.

One idea: the lid is a compass. Two panels on filament-pin hinges; lift the fold and the lid stands as an
A-frame whose foot bar drops into a rack on the case, and the case stays flat on the desk as the foot,
with the charger left in it as ballast. Round two: M3 clamped seams, captive hold-down teeth, TPU nests,
TPU feet and pads. Round three: the up edge carries the Maniglia swing handle (modules/maniglia) over the centre of mass,
bolted to a land in the tray. Onda (the wave): the up edge is one drawn line, swelling out of the wall in a curvature-continuous S to the handle and back, and the lid latch lives in the rear wave.  Run:  cd corredo && python3 -I concepts/compasso/compasso.py
Frame: x along the case (front hinge at x = 0, the user sits at -x), y across (the up edge is y = WIDTH and beyond; in stand
mode that is the user's left), z up from the PETG underside (the TPU feet stand FOOT below z = 0).
"""
import os, sys, json, itertools, glob
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
CORREDO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, CORREDO); sys.path.insert(0, os.path.join(CORREDO, "modules", "maniglia"))
import kit, render, maniglia
from kit import WALL, FLOOR
from manifold3d import Manifold, CrossSection, OpType, JoinType

# --- Parameters (everything about the gear and the bag comes from kit) ---------------------------
NAME = "compasso"
OWNER_LINE_1 = ""                              # the "if found" plate inside the lid: two lines of relief text. EMPTY prints a blank plate.
OWNER_LINE_2 = ""                              #   (about 18 characters a line at the default size; the build refuses a line that does not fit)
NEST_VERSION = 1                               # raise it when a nest is re-cut: each nest carries its bay letter and this number
TRACKER = dict(name="Apple AirTag", dia=31.9, thick=8.0, grams=11)     # the tracker pocket is cut for this disc, standing on edge
LENGTH, WIDTH = 345.0, 245.0
FOOT, PAD = 0.3, 0.3                           # TPU feet stand this proud underneath, laptop pads this proud on top
H = 42.4                                       # PETG height; closed envelope = FOOT + H + PAD
# The Maniglia cassette rides on the up edge, made for this case's PETG thickness with soles as proud as its feet. Its interface numbers
# are read from it, never retyped. The lid stays WIDTH wide; the tray grows a land behind it and a ramp at each end.
M = maniglia.cassette(case_t=H, sole_proud=FOOT)
LID_GAP = 0.4                                  # lid edge to the cassette's mounting face
FACE_Y = WIDTH + LID_GAP                       # the cassette's y = 0
HEIGHT = FACE_Y + M.BAND                       # closed size across, handle stowed
HEIGHT_MAX = 270.0                             # NOT a measurement. The owner measured the bag's compartment at 254 mm tall and has said a taller
                                               #   case is fine "the way the bag closes"; this limit rests on that statement alone.
HANDLE_X = 171.0                               # middle of the cassette: over the loaded centre of mass, not over the seam (see SEAM_REL)
# Two TPU skids on the y = 0 edge, the one the case rides on in the bag: each slides down over two dovetail rails and is shut in by the lid.
SKID = dict(x=(20.0, 300.0), w=24.0, proud=1.8, sink=0.6, z0=3.0, rails=(6.0, 18.0), root=2.0, crest=3.6, rail_h=1.2)
ACROSS = HEIGHT + SKID["proud"]                # closed size across, skids to crest
CLOSED = (LENGTH, ACROSS, FOOT + H + PAD)
assert CLOSED[0] <= kit.size("bag")[0] + 1e-6 and CLOSED[2] <= kit.size("bag")[2] + 1e-6, "closed case is too long or too thick for the bag"
assert ACROSS <= HEIGHT_MAX, "taller than the owner's word allows"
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
M3 = dict(bore=1.7, head_r=2.75, head_h=3.0, cbore_r=3.1, cbore_h=3.2, nut_af=5.5, nut_h=2.4, slot_w=6.0, slot_t=2.9)
STOCK = {6: 20, 8: 20, 10: 20, 12: 20, 20: 40, 25: 15, 30: 15}
# TPU nests
GRIP, TW, NF, GAP = kit.TPU_GRIP, 1.2, 0.8, 0.2    # undersize, wall, ring floor, nest-to-PETG play
COIL_SLACK = 0.3                                   # cable coils are estimates: their pockets run oversize and hold with nails
SHEET = 0.6
TPU_SPEED = 1.8                                    # mm3/s
# Seam walls. Spine (along x): head side 5.6 + nut side 6.0, M3x8. Cross seams: 4.8 + 5.6, M3x6.
SP_H, SP_N, XS_H, XS_N = 5.6, 6.0, 4.8, 5.6
SCREW_Z, TONGUE_Z = 29.0, 14.0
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

R2 = lambda x0, x1, y0, y1: CrossSection.square([x1 - x0, y1 - y0]).translate([x0, y0])

def text2d(s, cap, fatten=0.12):
    """Relief lettering: DejaVu Sans Bold outlines from matplotlib, capital height `cap`, fattened a little, lower left corner at the origin.
    Nothing is read through plastic or by colour in this case; what must be read is relief 0.6 mm deep in strokes of 1.2 mm or more (see
    stroke()), which this face reaches at a 7 mm capital."""
    from matplotlib.textpath import TextPath
    from matplotlib.font_manager import FontProperties
    tp = TextPath((0, 0), s, size=10, prop=FontProperties(family="DejaVu Sans", weight="bold"))
    loops = [q[:-1] for q in tp.to_polygons() if len(q) > 3]
    turn = sum(float(np.sum(q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1])) for q in loops)
    cs = CrossSection([(q if turn > 0 else q[::-1]).tolist() for q in loops])      # outlines anticlockwise, counters clockwise: the positive fill keeps the holes
    ref = TextPath((0, 0), "H", size=10, prop=FontProperties(family="DejaVu Sans", weight="bold")).get_extents().height
    b = cs.bounds()
    cs = cs.translate([-b[0], -b[1]]).scale([cap / ref, cap / ref]).offset(fatten, JoinType.Round, 2.0, 24)
    return cs.translate([-cs.bounds()[0], -cs.bounds()[1]])

SEG7 = {"0": "abcdef", "1": "bc", "2": "abdeg", "3": "abcdg", "4": "bcfg", "5": "acdfg", "6": "acdefg", "7": "abc", "8": "abcdefg", "9": "abcdfg"}

def digit2d(ch, w, h, t=1.2):
    """A seven-bar numeral, every bar and every gap at least t wide: small numbers that a 0.6 mm nozzle can still cut."""
    m = (h - t) / 2
    bar = {"a": (0, w, h - t, h), "g": (0, w, m, m + t), "d": (0, w, 0, t), "f": (0, t, m, h), "b": (w - t, w, m, h), "e": (0, t, 0, m + t), "c": (w - t, w, 0, m + t)}
    return CrossSection.batch_boolean([R2(*bar[k]) for k in SEG7[ch]], OpType.Add)

def stroke(cs, width=1.2):
    """Share of a letter's area that a nozzle path of `width` can fill: 1.0 means no stroke is thinner."""
    r = width / 2 - 0.03
    return cs.offset(-r, JoinType.Round, 2.0, 24).offset(r, JoinType.Round, 2.0, 24).area() / cs.area()

OUTLINE = kit.rounded_rect(LENGTH, WIDTH, CORNER).translate([LENGTH / 2, WIDTH / 2])
_inset = Manifold.extrude(OUTLINE.offset(-EDGE, JoinType.Round, 2.0, 48), 0.01)
ENVELOPE = Manifold.batch_hull([_inset, Manifold.extrude(OUTLINE, H - 2 * EDGE).translate([0, 0, EDGE]), _inset.translate([0, 0, H - 0.01])])

# --- M3 joints: one canonical screw + captured nut, placed by a frame ------------------------------
def cylx(r, x0, x1, seg=32):
    return Manifold.cylinder(x1 - x0, r, r, seg).rotate([0, 90, 0]).translate([x0, 0, 0])

def joint(origin, along, up, a, b, length, access=0.5, slot=40.0):
    """Screw axis `along`, head seat `a` before the origin, nut face `b` after it; the nut slot opens toward `up` (which is
    print-up for the part that holds it). The counterbore and its access tunnel are plain circles; with kit.TEARDROP_HOLES
    they get a teardrop roof toward `up` instead. Returns
    (cutter, screw, nut) in case coordinates."""
    assert length in STOCK
    m = M3
    cbore = cylx(m["cbore_r"], -a - m["cbore_h"] - access, -a)
    if kit.TEARDROP_HOLES:
        cbore = Manifold.batch_hull([cbore, box(-a - m["cbore_h"] - access, -a, -0.05, 0.05, 0, 1.25 * m["cbore_r"])])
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
# the land: HOST_WALL of solid PETG behind the cassette's face, as far as the trackball's corner lets it run
LAND_Y = FACE_Y - M.HOST_WALL
LAND_X0, LAND_X1 = HANDLE_X - M.CAS_X, min(HANDLE_X + M.CAS_X, XR - G - TBX + 3.2)
SEAM_REL = XRS - HANDLE_X                      # where the right cross seam lies under the cassette
# The tracker pocket, in the room the finger well gave back: the disc stands on edge in a TPU slot under solid lid, so nothing shows outside.
# Not in devices.json (the owner has not said which tracker): the size is the TRACKER parameter above.
kit.DEVICES.setdefault("tracker", {"size": [TRACKER["dia"], TRACKER["thick"], TRACKER["dia"]], "corner_radius": 2.0, "grams": TRACKER["grams"], "status": "published",
                                   "what": TRACKER["name"] + ", standing on edge."})
TRX, TRY = inner("tracker")
# pocket: bay, device(s) bottom first, centre, kind, wall heights above the pocket base (lo, hi), full-height stretches at angles `up`, nail size
POCKETS = {
    "coil_a":   dict(bay="a", holds=["usbc_cable", "usbc_cable"], c=(CX, WALL + G + RC), kind="coil", lo=NF, hi=2 * c15, up=(45, 135, 225, 315), nail=2.6, stays=True),
    "coil_c":   dict(bay="a", holds=["keyboard_cables", "iem"], c=(CX, SP0 - G - RC), kind="coil", lo=NF, hi=30.0, up=(45, 135, 225, 315), relief=True),
    "fiio":     dict(bay="a", holds=["fiio"], c=(X2 + FX / 2, WALL + G + FY / 2), kind="ring", lo=8.0, hi=kit.size("fiio")[2], up=(90, 270), nail=2.6, scoop=0),
    "charger":  dict(bay="a", holds=["charger"], c=(X2 + CHX / 2, CH_Y0 + CHY / 2), kind="bare", lo=14.0, hi=14.0, up=(), relief=True, stays=True),
    "voyager":  dict(bay="b", holds=["voyager_half", "voyager_half"], c=((XL1 + XR) / 2, (WALL + SP0) / 2), kind="bare", lo=10.0, hi=V_STACK, up=(45, 135, 225, 315), wide=20.0, nail=1.5, scoop=180),
    "coil_b":   dict(bay="c", holds=["usbc_cable", "usbc_cable"], c=(CX, WIDTH - WALL - G - RC), kind="coil", lo=NF, hi=2 * c15, up=(45, 135, 225, 315), nail=2.6, stays=True),
    "cord":     dict(bay="c", holds=["ac_cord"], c=(X2 + CDX / 2, SP1 + G + CDY / 2), kind="ring", lo=12.0, hi=kit.size("ac_cord")[2], up=(0, 180), nail=2.6, stays=True, scoop=90),
    "legs":     dict(bay="c", holds=["voyager_legs"], c=(X2 + LX / 2, LAND_Y - G - LY / 2), kind="ring", lo=8.0, hi=kit.size("voyager_legs")[2], up=(0, 180), nail=2.6, scoop=270),
    "tracker":  dict(bay="c", holds=["tracker"], c=(MID_X - PLATE_GAP - 6.0 - TRX / 2, LAND_Y - G - TRY / 2), kind="ring", lo=14.0, hi=14.0, up=()),   # wholly under the front panel, clear of the fold
    "ball":     dict(bay="d", holds=["ball"], c=(XRS1 + G + BR + GRIP, (SP1 + WIDTH - WALL) / 2), kind="ball", lo=15.0, hi=15.0, up=(), relief=True, scoop=0),
    "trackball": dict(bay="d", holds=["trackball"], c=(XR - G - TBX / 2, (SP1 + WIDTH - WALL) / 2), kind="ring", lo=14.0, hi=14.0, up=(), rot=True, scoop=180),
}
ESTIMATES = [k for k, p in POCKETS.items() if any(kit.DEVICES[n]["status"] == "estimate" for n in p["holds"])]

def base_z(key):
    p = POCKETS[key]
    return BALL_Z if p["kind"] == "ball" else FLOOR - (0.2 if key == "charger" else 0.0) + (NF if p["kind"] == "ring" or key == "voyager" else 0.0)      # the keyboard lies on four TPU pads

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
_land2d = CrossSection.square([LAND_X1 - LAND_X0, M.HOST_WALL]).translate([LAND_X0, LAND_Y])                 # no pocket, wall or play in the land
for key, p in POCKETS.items():
    assert (footprint(key, TW + GAP - 0.01).translate(p["c"]) ^ _land2d).area() < 1e-6, "%s runs into the land" % key
assert LAND_X0 <= HANDLE_X + M.BOLT_X[0] - 5 and LAND_X1 >= HANDLE_X + M.BOLT_X[-1] + 5, "a bolt has no land behind it"
# The seam passes between the cassette's bolts at +27 and +45 (no key there): the top-entered nut trap at +27 must clear the seam's tongue,
#   the bottom-entered one at +45 must clear the seam's runner. That is the second seam window Maniglia's interface allows.
assert M.SEAM_WINDOW[0] <= SEAM_REL <= M.SEAM_WINDOW[1], "seam under a bolt or a key: SEAM_REL = %.1f" % SEAM_REL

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
SPINE_X = (22.0, 66.0, 124.0, 170.0, 247.0, 296.0, 322.0)   # the end ones stand 16 mm off the side walls for a driver; the fifth stands clear of the angle number behind the 40 degree notch
XSEAM_L_Y, XSEAM_R_Y = (18.0, 40.0, 62.0, 141.5), (176.0, 200.0, 224.0)
GATE = (68.0, 135.0, 10.0)                     # opening between bays a and b: the stowed charger's knob stands in it; in use the player's cable runs through it to the charger. y0, y1, sill z
LIDBOSS_X = {"front": (30.0, 96.0, 162.0), "back": (220.0, 272.0, 318.0)}
BOSS_Z = H - SKIN - M3["cbore_r"]              # screw axis in a lid boss / tooth cheek: the head just clears the skin
BOSS_LO = BOSS_Z - 4.6
TOOTH_X, TOOTH_Y, TOOTH_L, TOOTH_W = 15.5, (WIDTH / 2 - 82.0, WIDTH / 2 + 82.0), 21.0, 13.6
TOOTH_UP, TOOTH_DN = H - BOSS_Z, 3.1           # tooth body above / below its pivot when stowed
LIP_U, LIP_T, LIP_REACH, SHOE_T = TOOTH_UP + PAD + BASE_T + 0.3, 2.0, 2.0, 1.2
CLIP_Y, CLIP_W, CLIP_R = (13.0, WIDTH - 13.0), 10.0, 4.0
# TPU on the outside: runners pressed into the underside where the stand's reactions land, pads on the laptop panel
KEEL, RUN_W = maniglia.KEEL, maniglia.KEEL["w"]  # every runner and pad is a maniglia.keel_strip: a dovetail keel in an undercut channel
assert abs(KEEL["slope"] - SKID["rail_h"] / ((SKID["crest"] - SKID["root"]) / 2)) < 1e-9, "the keel's flank has the slope of the skid rail's, the one proven in print"
RUN_SHIFT, RUN_FILLET = 0.2, {"front": 0.5, "cross": 0.4}   # the cross runners sit this far off their flange's middle, toward the bay; PETG added at the wall's foot inside the bays
RUNNERS = {  # name: (axis, fixed coordinate, from, to)
    "runner-front-l": ("y", 3.5, 6.0, YS - 1.0), "runner-front-r": ("y", 3.5, YS + 1.0, WIDTH - 6.0),
    "runner-spine-f": ("x", YS + SP_N / 2, 10.0, XRS - 1.0), "runner-spine-r": ("x", YS + SP_N / 2, XRS + 1.0, 335.0),
    "runner-cross-l": ("y", XL + XS_N / 2 + RUN_SHIFT, 5.0, SP0 - 2.0), "runner-cross-r": ("y", XRS + XS_N / 2 + RUN_SHIFT, SP1 + 2.0, WIDTH - 5.0),
    "runner-rear-l": ("y", 341.6, 23.0, YS - 1.0), "runner-rear-r": ("y", 341.6, YS + 1.0, WIDTH - 23.0)}
PADS = [(58.0, TOOTH_Y[0]), (58.0, TOOTH_Y[1]), (106.0, 22.0), (106.0, WIDTH - 22.0), (152.0, 22.0), (152.0, WIDTH - 22.0)]
PAD_L = 14.0                                    # a laptop pad is 14 mm of the same strip, lying across the case: across the way the laptop would slide on the stand
# The grip: the case rides in the bag on its y = 0 edge (keyboard and charger low); the up edge carries the Maniglia cassette, which stands
# M.BAND proud of it. Onda: at each end the tray's wall swells up to the cassette's top in one S curve with no corner and no kink (its
# curvature is zero where it leaves the wall and where it arrives), RAMP['run'] long. It leads the bag's lining over the cassette's end.
RAMP = dict(wall=1.8, gap=0.5, run=54.0)
BAR_Y1, NOTCH_Y1 = LAND_Y + 1.8, LAND_Y + 2.1   # the foot bar stops short of the cassette's nut traps; its last seat is the inner 2.1 mm of the land
HEEL = 6.0                                      # the lid's corner beside the short bar end belongs to the tray: a corner post of the tray
# Durability (a case that is knocked about in a bag). No drop has been tested: these are sections chosen from the geometry.
JUNCTION = 1.5                                  # 45 degree fillet where every bay's floor meets its walls
GUSSET_MAX = 6.0                                # a triangular post up each outer corner of the tray, as big as the gear in that corner lets it be
BUMPER = dict(z0=3.0, long=30.0, proud=2.6, seat=0.35)   # a keel strip standing up each corner, on the diagonal, in the 3.3 mm the round corner leaves
COIL_PLAY = 0.4                                 # lid skin over the tall coil stack: the stack's own height plus this (it was cut SKIN thin)
# The closure (scatto): one PETG hook spring standing in the rear wave, hard against the cassette's end. Shutting the lid cams its nose back
# and it snaps over a raked lip in the back panel's edge; a fingertip in the hollow of its cap draws it back. It slides into its pocket from
# the wave's end face and the cassette shuts it in: no screw. y figures are from the cassette's face (FACE_Y) unless they say otherwise.
LATCH = dict(wide=12.0, beam=1.8, y0=0.9, reach=2.4, lip=1.8, clear=0.3, rake=15.0, foot_z=(3.0, 8.0), foot_y=7.9, travel=3.3, cap=2.4, cap_y=6.5,
             hollow=(5.0, 1.2), play=0.15, lead=1.0)
LATCH["root_z"] = LATCH["foot_z"][1] + (LATCH["foot_y"] - LATCH["y0"] - LATCH["beam"])        # the foot's 45 degree shoulder ends where the beam begins
ROOT, ROOT_PLAY = 5.5, 0.1                      # lid relief over the tall coil stack: this far behind the front hinge the skin stays thick

# --- TPU parts that press into the PETG: runners, pads, clips ---------------------------------------
def runner(length, cut=False):
    """Strip lying along +x from 0, foot at z = -FOOT, its dovetail keel up in the wall above (cut=True: the channel)."""
    return maniglia.keel_strip(length, FOOT, cut)

def runner_fillets():
    """PETG added at the foot of a wall inside a bay, where a keel channel would leave under 1.2 mm of the wall: 0.5 mm along the front
    rail, 0.4 mm along the two cross-seam nut flanges. Each stands from the floor to 1.2 mm over the channel's roof and ends at 45 degrees."""
    out = []; top = KEEL["deep"] + 1.2
    for n, face, t in (("runner-front-l", RAIL, RUN_FILLET["front"]), ("runner-front-r", RAIL, RUN_FILLET["front"]), ("runner-cross-l", XL1, RUN_FILLET["cross"]), ("runner-cross-r", XRS1, RUN_FILLET["cross"])):
        _, c, a, b = RUNNERS[n]
        out.append(xz([(face - 0.1, top + t + 0.1), (face + t, top), (face + t, FLOOR - 0.1), (face - 0.1, FLOOR - 0.1)], a - 1.2, b + 1.2))
    return union(out)

def keel_facts(weight_N):
    """How every TPU part is held, and what the keel strips are reckoned to stand. The forces are estimates from assumed figures."""
    k = KEEL; hold = maniglia.keel_hold(); mu = 0.6; drag = mu * weight_N; lift = drag * (1 - hold["assumed"]["friction"]) / (1 + hold["assumed"]["friction"])
    end_mm2 = k["crest"] * (k["tall"] - k["shoulder"]) + k["w"] * k["shoulder"] / 2
    lens = {n: sp[3] - sp[2] for n, sp in RUNNERS.items()}
    return {"principle": "one strip section for every runner, pad and handle sole: a TPU foot whose back is a dovetail keel, pressed into an undercut channel in the PETG's bed face; undercut on all four sides; no glue",
            "from_the_skid": {"proven_in_print": "coupon 9: PETG rail root %g, crest %g, height %g, TPU slid over it with no modelled clearance" % (SKID["root"], SKID["crest"], SKID["rail_h"]),
                              "kept": "the flank's slope (%.2f mm up per mm of undercut)" % k["slope"],
                              "changed": ["the TPU is the male part: the strips have no open end to slide in from, and a TPU strip wide enough to wrap a PETG rail with 2.4 mm lips would be 8.4 mm wide on flanges of 5.6 to 6",
                                          "neck %g where the skid's PETG root is %g: nothing in TPU under 2.4" % (k["neck"], SKID["root"]),
                                          "undercut %g a side where the skid's is %g: a %g mm neck and 1.2 mm of PETG either side leave 1.0 mm of undercut in all in a 6 mm flange" % (k["under"], (SKID["crest"] - SKID["root"]) / 2, k["neck"]),
                                          "%g mm of play a side: the channel's mouth is on the bed, where the first layer spreads, and a solid keel cannot stretch the way the skid's slab does" % k["play"]]},
            "keel_mm": {a: (list(v) if isinstance(v, tuple) else round(v, 2)) for a, v in k.items()},
            "smallest_sections_mm": {"TPU": {"neck": k["neck"], "crest": k["crest"], "foot": k["w"], "strip_height": round(k["tall"] + FOOT, 2)},
                                     "PETG": {"round_every_channel_from_0.7_mm_above_the_bed": min(min(KEEL_WALL.values()), M.SOLE_WALL), "by_part": dict(KEEL_WALL, **{"handle-sole": M.SOLE_WALL}),
                                              "channel_roof_bridge": round(k["roof"], 2), "lid_left_over_a_pad_channel": round(H - Z_LID - k["deep"], 2),
                                              "beside_the_foot_at_the_bed": "the foot's recess flares to the face at 45 degrees, so the PETG beside it starts thin and reaches 1.2 mm within 0.7 mm of height: 0.7 mm at the bed on the spine flange, 0.5 on the cross flanges' seam side, and nothing at the front and rear rails where the recess meets the outside edge chamfer. All as with the old 0.5 mm recess, which was the same width."}},
            "local_thickening": {"front_rail_mm": RUN_FILLET["front"], "cross_seam_nut_flanges_mm": RUN_FILLET["cross"], "cross_runners_moved_toward_the_bay_mm": RUN_SHIFT,
                                 "what": "a fillet at the wall's foot inside bays a and c (front rail) and b and d (cross seams), from the floor to z = %.1f with a 45 degree top; the nests stand %g mm off it" % (k["deep"] + 1.2, GAP)},
            "hold_estimate": dict(hold, whole_part_N={"pad": round(hold["N_per_mm_of_strip"] * (PAD_L - 2 * k["shoulder"])), "shortest_runner_mm": min(lens.values())},
                                  pressing_in="the same force per mm as pulling out: the lead has the flank's slope. Worked in a few mm at a time."),
            "dragged_over_a_table_edge": {"assumed": "the whole carried weight on one runner, TPU on the table at mu %g" % mu, "drag_N": round(drag, 1),
                                          "along_the_strip": "the keel's raked end and the foot's end bear on the channel's end: %.1f MPa on %.1f mm2, and the rake pulls the end in, not out" % (drag / end_mm2, end_mm2),
                                          "across_the_strip": "the foot's 45 degree shoulder turns the push into at most %.1f N of lift; caught on only 10 mm of strip that is %.1f N/mm against %.1f held" % (lift, lift / 10, hold["N_per_mm_of_strip"])},
            "fingernail": "the foot stands %g mm proud with its sides and ends sunk in the 45 degree mouth: there is no edge or flap to get under. Removal is with a blade levered under one end, then pliers." % FOOT,
            "other_TPU_parts": {"skids": "PETG dovetail rails, TPU slid over them: proven in print, unchanged", "cable clips": "a barbed TPU foot (neck 3.0, barbs 4.2, 8 long) pressed into a T slot in the back panel: the same idea at the same scale, unchanged, not yet printed",
                                "rear clips": "a 10 x 8 mm TPU post pushed up through the rear rail and snapped round the foot bar: no stems, unchanged", "tooth shoes": "a TPU dovetail rib (3.2 at the neck, 4.6 at the crest, 1.9 high) slid sideways into the PETG tooth: no stems, passed in print with coupon 6, unchanged",
                                "handle skin": "wraps the grip, held by its two lips in grooves: no stems, unchanged"}}

def place_runner(m, spec):
    axis, c, a, b = spec
    return m.translate([a, c, 0]) if axis == "x" else m.rotate([0, 0, 90]).translate([c, a, 0])

def pad(cut=False):
    return maniglia.keel_strip(PAD_L, PAD, cut).translate([-PAD_L / 2, 0, 0]).rotate([0, 0, 90])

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

# --- Skids, cable clips ------------------------------------------------------------------------------
def skid_rails(x0, cut=False):
    """Two PETG dovetail rails standing in a shallow recess of the y = 0 wall; they run up the wall, so they print without overhang."""
    k = SKID; out = []
    for dx in k["rails"]:
        xc, a, b = x0 + dx, k["root"] / 2, k["crest"] / 2
        r = Manifold.extrude(CrossSection([[(xc - a, k["sink"] + 0.01), (xc - b, k["sink"] - k["rail_h"]), (xc + b, k["sink"] - k["rail_h"]), (xc + a, k["sink"] + 0.01)]]), Z_LID - k["z0"]).translate([0, 0, k["z0"]])
        out.append(r if cut else r - yz([(-1.0, k["z0"] - 0.01), (0.0, k["z0"] - 0.01), (-1.0, k["z0"] + 1.0)], xc - 3, xc + 3))      # the proud part starts on a 45 degree ramp
    return union(out)

def skid(x0):
    """A TPU skid: a slab standing SKID['proud'] off the wall, its foot in the recess, slid down over the rails with the lid open."""
    k = SKID
    return (box(x0, x0 + k["w"], -k["proud"], 0, EDGE, Z_LID - 0.2) + box(x0, x0 + k["w"], -0.01, k["sink"], k["z0"], Z_LID - 0.2)) - skid_rails(x0, True)

CABLE = dict(at=((222.0, 231.0), (222.0, 172.0)), long=8.0, bore=4.2, wall=1.6, mouth=2.4, flange=(12.0, 1.6))

def cable_slot(x, y):
    """T slot in the inside face of the back panel; it widens toward the outside face, which is the bed, so it prints as cut."""
    z = Z_LID
    pts = [(-1.6, z - 0.1), (-1.6, z + 1.2), (-2.2, z + 1.8), (-2.2, z + 3.0), (2.2, z + 3.0), (2.2, z + 1.8), (1.6, z + 1.2), (1.6, z - 0.1)]
    return xz(pts, y - CABLE["long"] / 2 - 0.15, y + CABLE["long"] / 2 + 0.15).translate([x, 0, 0])

def cable_clip(x, y):
    """A TPU C on a barbed foot, one profile extruded: pressed into its T slot it hangs under the strut and takes a 3 to 5 mm cable."""
    c = CABLE; fw, ft = c["flange"]; r = c["bore"] / 2; zc = -ft - r - c["wall"]
    cs = R2(-fw / 2, fw / 2, -ft, 0) + (CrossSection.circle(r + c["wall"], 48) - CrossSection.circle(r, 48) - R2(0, r + c["wall"] + 1, -c["mouth"] / 2, c["mouth"] / 2)).translate([0, zc])
    cs += R2(-r - c["wall"] + 0.2, r + c["wall"] - 0.2, zc + r, -ft + 0.01) - CrossSection.circle(r, 48).translate([0, zc])
    cs += CrossSection([[(1.5, -0.01), (1.5, 1.2), (2.1, 1.8), (2.1, 2.3), (1.5, 2.9), (-1.5, 2.9), (-2.1, 2.3), (-2.1, 1.8), (-1.5, 1.2), (-1.5, -0.01)]])
    return prof(cs, y - c["long"] / 2, y + c["long"] / 2).translate([x, 0, Z_LID])

def ease(t):
    """The wave's law: 0 to 1 with no slope and no curvature at either end, so the line leaves the wall and meets the cassette without a kink."""
    return 6 * t ** 5 - 15 * t ** 4 + 10 * t ** 3

def wave_y(x, s):
    """Outer face of the wave at the cassette's front (s = -1) or rear (s = +1) end, at case x."""
    t = np.clip(s * (x - HANDLE_X) - M.CAS_X - RAMP["gap"], 0, RAMP["run"]) / RAMP["run"]
    return WIDTH + (HEIGHT - WIDTH) * (1 - ease(t))

def ramp(s):
    """The wave at the cassette's front (s = -1) or rear (s = +1) end: solid, the tray wall swelling out to the cassette's top over RAMP['run'].
    It is part of the tray quadrant, not of the cassette shell: on the tray it is an upright prism, so its plan can be any line at no cost in
    overhang, while the shell's ends hold its clamp screws 5.5 mm in and the shell is already 208 mm on a 210 mm bed. Its edges carry the
    case's own EDGE chamfer, cut as one print layer a step; above the tray wall it stands clear of the lid and stops where it would be a fin."""
    xe, xt = HANDLE_X + s * (M.CAS_X + RAMP["gap"]), HANDLE_X + s * (M.CAS_X + RAMP["gap"] + RAMP["run"])
    line = [(float(x), float(wave_y(x, s))) for x in np.linspace(xe, xt, 65)]
    pts = [(xe, WIDTH - 10.0)] + line + [(xt, WIDTH - 10.0)]
    plan = CrossSection([pts if s < 0 else pts[::-1]])
    back = lambda y: R2(min(xe, xt) - 1, max(xe, xt) + 1, y, HEIGHT + 1)
    low = plan ^ back(WIDTH - 0.05)                                       # fused to the wall's outer face
    high = (plan ^ back(FACE_Y)).offset(-0.6, JoinType.Round, 2.0, 24).offset(0.6, JoinType.Round, 2.0, 24) ^ plan      # clear of the lid; nothing under 1.2 mm
    steps = 4; dz = EDGE / steps                                          # 0.3 mm: one print layer a step
    inset = lambda cs, k: cs.offset(-(steps - k) * dz, JoinType.Round, 2.0, 24)
    out = [Manifold.extrude(low, Z_LID - EDGE).translate([0, 0, EDGE]), Manifold.extrude(high, H - EDGE - Z_LID + 0.01).translate([0, 0, Z_LID - 0.01])]
    for k in range(steps):                                                # the chamfer, under and over
        out.append(Manifold.extrude(inset(plan, k) ^ back(WIDTH - EDGE - 0.1), dz + 0.001).translate([0, 0, k * dz]))
        out.append(Manifold.extrude(inset(high, k), dz).translate([0, 0, H - (k + 1) * dz]))
    return union([m for m in out if m.volume() > 0])

def crest():
    """What the tray grows on its up edge: (add, cut). The land behind the cassette's face with its four keys, a ramp at each end and the
    rear corner post; then the cassette's eight nut traps and bores, and the rack and fold clearances cut again but only as far as the
    lid still reaches."""
    cx = lambda x: HANDLE_X + x
    add = box(LAND_X0, LAND_X1, LAND_Y, FACE_Y, 0, Z_LID) + (box(BAR_X - HEEL + 0.3, LENGTH, NOTCH_Y1, WIDTH, 0, H) ^ ENVELOPE) + ramp(-1) + ramp(+1)
    add += union([M.cham(M.rect(x - M.KEY_W / 2, x + M.KEY_W / 2, -0.1, M.KEY_H), 0, H, 0.6).translate([HANDLE_X, FACE_Y, 0]) for x in M.KEY_X])
    cut = [RACK_CUT ^ box(LAND_X0, LAND_X1, LAND_Y - 1, NOTCH_Y1, 0, H + 1), rod(3.9, MID_X, AXIS_Z, LAND_Y - 1, MID_SEGS[-1][1] + 0.6),
           place_runner(runner(RUNNERS["runner-cross-r"][3] - RUNNERS["runner-cross-r"][2], True), RUNNERS["runner-cross-r"])]
    for x, z in zip(M.BOLT_X, M.BOLT_Z):                                  # the cassette's z = 0 face is the case's PETG underside
        zc, low = z, z < M.ZM
        cut.append(M.teardrop_y(M.M3_CLEAR / 2, cx(x), zc, FACE_Y - 6.5, FACE_Y + 1))
        cut.append(box(cx(x) - M.NUT_AF / 2, cx(x) + M.NUT_AF / 2, FACE_Y - 4.9, FACE_Y - 4.9 + M.NUT_T, -1 if low else zc - M.NUT_C, zc + M.NUT_C if low else H + 1))
    return add, union(cut)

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
        JOINTS[side].append(joint((x, YS, BOSS_Z), (0, 1, 0), (0, 0, -1), 1.8, 1.8, 6, access=12.0) + (6, "lid seam"))   # M3x6 as on the cross seams: the cassette takes eight of the twenty M3x8
for y in TOOTH_Y:
    JOINTS["front"].append(joint((TOOTH_X, y, BOSS_Z), (0, 1, 0), (0, 0, -1), 9.0, 8.4, 20, access=12.0) + (20, "tooth pivot"))
RACK_CUT = union([rod(3.2, x, SEAT_Z + 0.2, -1, WIDTH + 1) + box(x - 3.2, x + 3.2, -1, WIDTH + 1, SEAT_Z + 0.2, H + 1) for x in NOTCHES])
GATE_CUT = box(XL0 - 2.0, XL1 + 2.0, GATE[0], GATE[1], GATE[2], H + 1)

# The player is used where it lies: FiiO M3 Pro, ports on the short edge toward the front (they open into the first cable pocket, which is
# empty once its cable is in use), buttons on the long edge toward the charger. Window positions are generous because they are NOT measured.
FIIO_USE = dict(ports=30.0, buttons=56.0, lip=1.0, dam_z=3.0)
# The charger (Anker A2345) cannot be used where it is stowed: its USB-C face lies 4.6 mm from the dam and its mains inlet against the spine.
# With the stand up and the keyboard out it is lifted into the empty keyboard bay and stood ON END in the rear corner by the y = 0 wall:
# flat it cannot lie behind the foot bar at 36 degrees (80 mm of bay against 92.5), and only on end do the inlet (53 mm up) and most of
# the ports clear the 38 mm walls. Knob end up; inlet face on the outer wall, so the mains plug passes over it to the user's right; USB-C
# face toward the open bay and the laptop's side. Its seat is a TPU ring on the floor (part of nest b) and the two walls.
KNOB = dict(proud=10.0, dia=20.0)               # ASSUMED, NOT MEASURED: how far the knob stands out of its short end, and its diameter
PLUG = dict(usb=(12.0, 7.0, 35.0), mains=(22.0, 16.0, 35.0))      # plug bodies with their cable bend, as blocks: width, thickness, reach (assumed)
_cl, _cw, _ct = kit.size("charger")
SEAT = (XR - G - _ct, XR - G, WALL + G, WALL + G + _cw)          # the working seat in plan: x0, x1, y0, y1
assert XR - G - _ct - (NOTCHES[0] + BARREL + 0.3) > 30.0, "the charger's seat is not clear of the foot bar in its rearmost notch"
assert SP0 - G - SEAT[3] >= PLUG["usb"][2], "no room for the USB-C plugs in front of the working charger"
_kx = POCKETS["charger"]["c"][0] + _cl / 2      # stowed, the knob end points at the opening in the cross seam and the knob stands in it
assert KNOB["proud"] <= XL1 - _kx - 0.5 and GATE[2] + 1.0 <= FLOOR + _ct / 2 - KNOB["dia"] / 2, "the knob does not fit the opening: measure it"

def charger_knob_stowed():
    cx, cy = POCKETS["charger"]["c"]
    return cylx(KNOB["dia"] / 2, _kx, _kx + KNOB["proud"]).translate([0, cy, stack("charger")[0][1] + _ct / 2])

def charger_work():
    """The charger in its working seat, for pictures, clash checks and the tipping sums: dict(body, knob, usb, mains, com)."""
    x0, x1, y0, y1 = SEAT; z0 = FLOOR + NF
    g = kit.ghost("charger").rotate([0, 90, 0]); b = g.bounding_box()
    body = g.translate([x1 - b[3], y0 - b[1], z0 - b[2]])
    (uw, ut, ur), (mw, mt, mr) = PLUG["usb"], PLUG["mains"]; xc, zc = (x0 + x1) / 2, z0 + _cl / 2
    usb = union([box(x1 - 8.0 - ut / 2, x1 - 8.0 + ut / 2, y1, y1 + ur, z0 + _cl * f - uw / 2, z0 + _cl * f + uw / 2) for f in (0.2, 0.4, 0.6, 0.8)])
    return dict(body=body, knob=tube(KNOB["dia"] / 2, xc, (y0 + y1) / 2, z0 + _cl, z0 + _cl + KNOB["proud"]), usb=usb,
                mains=box(xc - mw / 2, xc + mw / 2, y0 - mr, y0, zc - mt / 2, zc + mt / 2), com=(xc, (y0 + y1) / 2, zc))

ANGLE_DIGIT = (3.6, 5.8)                        # width and height of the numbers beside the rack notches

def angle_marks():
    """[(CrossSection in plan, label)]: 36, 40, 44 sunk in the spine top, one digit on each flange with the seam between them, each number
    hard against its own notch (behind it for 36 and 40, in front for 44, where the lid's seam boss leaves no room behind)."""
    out = []
    for n, tilt, side in zip(NOTCHES, TILTS, (+1, +1, -1)):
        w, h = ANGLE_DIGIT; x0 = n + 3.6 if side > 0 else n - 3.6 - h
        for ch, (ya, yb) in zip("%d" % tilt, ((YS, SP1), (SP0, YS))):
            g = digit2d(ch, w, h)
            assert stroke(g) > 0.9 and (yb - ya - w) / 2 >= 0.99, (stroke(g), (yb - ya - w) / 2)
            out.append((g.rotate(-90).translate([x0, (ya + yb) / 2 + w / 2]), "%d" % tilt))
    return out

# --- Durability: junction fillets, corner posts, corner bumpers, the lid catch --------------------------------------------
def _wind(points):
    """Points ordered the way xz() and yz() want them."""
    a = sum(x0 * z1 - x1 * z0 for (x0, z0), (x1, z1) in zip(points, points[1:] + points[:1]))
    return points if a < 0 else points[::-1]

def junction_fillets(grow=0.0):
    """A 45 degree fillet of JUNCTION round the foot of every bay's walls: the floor-to-wall corner is where a dropped tray starts to crack."""
    t, f, out = JUNCTION + grow, FLOOR - 0.1, []
    for x0, x1, y0, y1 in BAYS.values():
        out += [xz(_wind([(x0 - 0.1, f), (x0 + t, f), (x0 - 0.1, FLOOR + t + 0.1)]), y0, y1), xz(_wind([(x1 + 0.1, f), (x1 - t, f), (x1 + 0.1, FLOOR + t + 0.1)]), y0, y1),
                yz(_wind([(y0 - 0.1, f), (y0 + t, f), (y0 - 0.1, FLOOR + t + 0.1)]), x0, x1), yz(_wind([(y1 + 0.1, f), (y1 - t, f), (y1 + 0.1, FLOOR + t + 0.1)]), x0, x1)]
    return union(out)

TRAY_CORNERS = {"front-low": ("a", (RAIL, WALL), (1, 1)), "front-up": ("c", (RAIL, WIDTH - WALL), (1, -1)), "rear-low": ("b", (XR, WALL), (-1, 1)), "rear-up": ("d", (XR, WIDTH - WALL), (-1, -1))}

def _tri(cx, cy, sx, sy, g, back=0.0):
    pts = [(cx - sx * back, cy - sy * back), (cx + sx * g, cy - sy * back), (cx - sx * back, cy + sy * g)]
    return CrossSection([pts if sx * sy > 0 else pts[::-1]])

def gusset_size(name):
    """The biggest corner post (legs along both walls) that stays a nest wall and its play clear of every pocket in that bay."""
    bay, (cx, cy), (sx, sy) = TRAY_CORNERS[name]
    gear = CrossSection.batch_boolean([footprint(k, TW + GAP + 0.2).translate(list(p["c"])) for k, p in POCKETS.items() if p["bay"] == bay]
                                      + ([R2(SEAT[0] - TW - GAP, SEAT[1] + GAP, SEAT[2] - GAP, SEAT[3] + TW + GAP)] if bay == "b" else []), OpType.Add)     # and of the charger's working seat
    for g in np.arange(GUSSET_MAX, 1.99, -0.5):
        if (_tri(cx, cy, sx, sy, g) ^ gear).area() < 0.01:
            return float(g)
    return 0.0

GUSSET = {n: gusset_size(n) for n in TRAY_CORNERS}

def gussets(grow=0.0):
    out = [Manifold.extrude(_tri(cx, cy, sx, sy, GUSSET[n] + grow, 0.1), Z_LID - FLOOR + 0.1).translate([0, 0, FLOOR - 0.1]) for n, (bay, (cx, cy), (sx, sy)) in TRAY_CORNERS.items() if GUSSET[n] > 0]
    return union(out) if out else Manifold()

BUMPER_AT = {"bumper-1": ((0.0, 0.0), (1, 1)), "bumper-2": ((0.0, WIDTH), (1, -1)), "bumper-3": ((LENGTH, 0.0), (-1, 1)), "bumper-4": ((LENGTH, WIDTH), (-1, -1))}

def bumper_frame(name):
    (cx, cy), (sx, sy) = BUMPER_AT[name]; d = np.array([sx, sy]) / np.sqrt(2); s0 = CORNER * (np.sqrt(2) - 1) + BUMPER["seat"]
    return np.array([[0, d[1], d[0], cx + s0 * d[0]], [0, -d[0], d[1], cy + s0 * d[1]], [1, 0, 0, BUMPER["z0"]], [0, 0, 0, 1.0]])

def bumper(name, cut=False, flat=False):
    """A keel strip standing up a corner of the tray, foot outward on the diagonal. The round corner leaves 3.3 mm inside the case's
    length and width; the foot stands in it, cut off square at the case's length. cut=True: its channel; flat=True: lying foot down."""
    f = bumper_frame(name); m = maniglia.keel_strip(BUMPER["long"], BUMPER["proud"], cut).transform(f[:3])
    if cut:
        return m
    m = m ^ box(0, LENGTH, -50, HEIGHT + 50, 0, H)
    return m.transform(np.linalg.inv(f)[:3]) if flat else m

LATCH_X = (HANDLE_X + M.CAS_X + RAMP["gap"], HANDLE_X + M.CAS_X + RAMP["gap"] + LATCH["wide"])      # flush with the wave's end face
LATCH_PIVOT = (FACE_Y + LATCH["y0"] + LATCH["beam"] / 2, LATCH["root_z"] + (H - LATCH["cap"] - LATCH["root_z"]) / 3)      # an end-loaded beam's tip turns about a point a third of the way up
_lip_z = lambda y: Z_LID + LATCH["lip"] - (WIDTH - y) * np.tan(np.radians(LATCH["rake"]))       # the lip's top: highest at the lid's edge, falling inward

def latch_profile():
    """The hook spring in (y, z): a wedge foot, a beam LATCH['beam'] thick, a nose raked to the lip with a 45 degree lead on top, and a cap
    with a finger hollow that lies flush in the wave's top. (foot, whole) as CrossSections."""
    c = LATCH; F = FACE_Y; yi = F + c["y0"]; yo = yi + c["beam"]; top = H - 0.1; tip = WIDTH - c["reach"]
    under = lambda y: _lip_z(y) + c["clear"]
    foot = [(yi, c["foot_z"][0]), (F + c["foot_y"], c["foot_z"][0]), (F + c["foot_y"], c["foot_z"][1]), (yo, c["root_z"]), (yi, c["root_z"])]
    body = [(yi, c["foot_z"][0]), (F + c["foot_y"], c["foot_z"][0]), (F + c["foot_y"], c["foot_z"][1]), (yo, c["root_z"]), (yo, top - c["cap"]),
            (F + c["cap_y"], top - c["cap"]), (F + c["cap_y"], top - 0.6), (F + c["cap_y"] - 0.6, top), (tip + (top - under(tip) - 0.5), top), (tip, under(tip) + 0.5), (tip, under(tip)), (yi, under(yi))]
    r, d = c["hollow"]; hy = yi + c["beam"] / 2 + 0.8
    return CrossSection([foot]), CrossSection([body]) - CrossSection.circle(r, 64).translate([hy, top + r - d])

def _yz_solid(cs, x0, x1):
    """A CrossSection drawn in (y, z), extruded from x0 to x1."""
    return Manifold.extrude(cs, x1 - x0).transform(np.array([[0, 0, 1.0, x0], [1.0, 0, 0, 0], [0, 1.0, 0, 0]]))

def latch(drawn=0.0):
    """The hook spring in the case, shut; drawn > 0: its nose drawn back that many mm, shown as a turn about LATCH_PIVOT (for pictures and clash checks)."""
    m = _yz_solid(latch_profile()[1], *LATCH_X)
    if drawn:
        a = np.degrees(drawn / (_lip_z(WIDTH) - LATCH_PIVOT[1]))
        up = box(0, LENGTH, 0, HEIGHT + 9, LATCH_PIVOT[1], H + 9)               # only what stands above the pivot turns; the foot stays in its seat
        m = (m - up) + (m ^ up).translate([0, -LATCH_PIVOT[0], -LATCH_PIVOT[1]]).rotate([-a, 0, 0]).translate([0, LATCH_PIVOT[0], LATCH_PIVOT[1]])
    return m

def latch_pocket():
    """Cut in the rear wave, open at its end face (the latch slides in along x; the cassette's end then shuts it in) and at the top: the foot's
    seat with a 45 degree roof, the room the beam bends into, which widens upward, and a rebate the cap draws back into."""
    c = LATCH; F = FACE_Y; p = c["play"]; yo = F + c["y0"] + c["beam"]; top = H - 0.1 - c["cap"]
    foot, _ = latch_profile()
    room = CrossSection([[(F + c["y0"] - p, c["root_z"] - 0.5), (yo + p, c["root_z"] - 0.5), (yo + c["travel"], top - 1.5), (F + c["cap_y"] + c["travel"] + 0.2, top - 1.5), (F + c["cap_y"] + c["travel"] + 0.2, H + 1),
                          (F - 0.1, H + 1), (F - 0.1, Z_LID), (F + c["y0"] - p, Z_LID)]])
    return _yz_solid(foot.offset(p, JoinType.Miter, 2.0) + room, LATCH_X[0] - 1, LATCH_X[1] + 0.2)

def latch_lid_cut():
    """In the back panel's edge: the notch the nose lies in, over a lip whose top is raked LATCH['rake'] degrees (a lifting lid pulls the nose
    in, not off), and a 45 degree lead under the lip that cams the nose back as the lid comes down."""
    c = LATCH; x0, x1 = LATCH_X[0] - 0.4, LATCH_X[1] + 0.4; yn = WIDTH - c["reach"] - 0.4
    notch = yz(_wind([(yn, _lip_z(yn)), (WIDTH + 1, _lip_z(WIDTH + 1)), (WIDTH + 1, H + 1), (yn, H + 1)]), x0, x1)
    return notch + yz(_wind([(WIDTH - c["lead"], Z_LID - 0.01), (WIDTH + 0.01, Z_LID - 0.01), (WIDTH + 0.01, Z_LID + c["lead"])]), x0, x1)

def latch_spring():
    """The beam as a cantilever, end-loaded at the nose: strain and force with the nose drawn clear of the lip. Not tested."""
    c = LATCH; L = _lip_z(WIDTH) - c["root_z"]; d = c["reach"] + 0.4; EI = 2000.0 * c["wide"] * c["beam"] ** 3 / 12
    e = LATCH_PIVOT[0] - (WIDTH - c["reach"] / 2)                          # the lip's pull acts this far inboard of the beam's middle
    return {"beam_mm": [round(L, 1), c["wide"], c["beam"]], "drawn_back_mm": d, "bending_strain_percent": round(150 * c["beam"] * d / L ** 2, 2), "force_at_the_nose_N": round(3 * EI * d / L ** 3, 1),
            "rake_deg": c["rake"], "rake_that_just_holds_without_friction_deg": round(float(np.degrees(np.arctan(1.5 * e / L))), 1), "assumed": {"E_MPa": 2000.0, "method": "beam bending only; not tested"}}

assert latch_spring()["bending_strain_percent"] <= 1.5 and LATCH["rake"] > latch_spring()["rake_that_just_holds_without_friction_deg"], latch_spring()
assert wave_y(LATCH_X[1] + 0.2, +1) - (FACE_Y + LATCH["cap_y"] + LATCH["travel"] + 0.2) >= 4.0, "the wave is too thin behind the latch's pocket"

def build_tray():
    body = Manifold.extrude(OUTLINE, Z_LID) ^ ENVELOPE
    body -= union([box(x0, x1, y0, y1, FLOOR, H + 1) for x0, x1, y0, y1 in BAYS.values()])
    dam_y = WALL + G + FY + TW + 0.2
    body += box(X2 - TW, X2 + CHX, dam_y, dam_y + DAM, FLOOR - 0.1, FLOOR + 12.0)
    fcx = POCKETS["fiio"]["c"][0]                                         # the dam is cut low beside the player's buttons
    body -= box(fcx - FIIO_USE["buttons"] / 2, fcx + FIIO_USE["buttons"] / 2, dam_y - 0.1, dam_y + DAM + 0.1, FLOOR + FIIO_USE["dam_z"], H)
    cuts = []
    cx, cy = POCKETS["charger"]["c"]
    cuts.append(Manifold.extrude(footprint("charger", TW + 0.3), 1.0).translate([cx, cy, FLOOR - 0.2]))
    cuts.append(tube(BALL_SEAT, *POCKETS["ball"]["c"], -1, FLOOR + 1))
    cuts += [RACK_CUT, rod(3.9, MID_X, AXIS_Z, -1, WIDTH + 1), rod(3.3, BAR_X, AXIS_Z, -1, WIDTH + 1), GATE_CUT]
    cuts += [clip(True).translate([0, y, 0]) for y in CLIP_Y]
    for side in LIDBOSS_X:                                                # the lid's seam bosses sit down into the spine
        cuts += [box(x - 5.4, x + 6.4, SP0 - 0.1, SP1 + 0.1, BOSS_LO - 0.4, H + 1) for x in LIDBOSS_X[side]]
    cuts += [place_runner(runner(spec[3] - spec[2], True), spec) for spec in RUNNERS.values()]
    gear = union([Manifold.extrude(footprint(k, 0.3), 6.0).translate([p["c"][0], p["c"][1], FLOOR - 0.5]) for k, p in POCKETS.items()]
                 + [box(SEAT[0] - 0.3, SEAT[1] + G, SEAT[2] - G, SEAT[3] + 0.3, FLOOR - 0.5, FLOOR + 6)])     # no fillet under or against a device, nor under the charger's working seat
    body += (runner_fillets() + (junction_fillets() - gear) + gussets()) ^ union([box(x0, x1, y0, y1, 0, H) for x0, x1, y0, y1 in BAYS.values()])
    body -= union(cuts)
    for i, (y0, y1) in enumerate(FRONT_SEGS):                            # front hinge: barrels on the rail, troughs for the lid's
        if i % 2 == 0:
            body += rod(BARREL, FRONT_X, AXIS_Z, y0, y1) + box(0, RAIL, y0, y1, Z_LID - 0.1, AXIS_Z)
        else:
            body -= rod(4.6, FRONT_X, AXIS_Z, y0 - 0.4, y1 + 0.4)
    body -= rod(PIN, FRONT_X, AXIS_Z, -1, WIDTH + 1)
    grow, trap = crest(); body = body + grow - trap
    body -= latch_pocket()
    body -= union([bumper(n, True) for n in BUMPER_AT])
    marks = union([Manifold.extrude(g, 0.7).translate([0, 0, Z_LID - 0.6]) for g, _ in angle_marks()])
    assert abs((body ^ marks).volume() - marks.volume() * 6 / 7) < 0.5, "an angle number is not on plain spine"
    body -= marks
    for x0 in SKID["x"]:                                                  # skid seats: a recess 0.6 deep (1.2 of wall stays) and two rails
        seat = box(x0 - 0.1, x0 + SKID["w"] + 0.1, -1, SKID["sink"], SKID["z0"], H)
        assert abs((body ^ box(x0, x0 + SKID["w"], 0.05, WALL - 0.05, SKID["z0"], Z_LID - 3.5)).volume() - SKID["w"] * (WALL - 0.1) * (Z_LID - 3.5 - SKID["z0"])) < 1.0, "a skid sits on a notch"
        body = body - seat + skid_rails(x0)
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
FOUND = dict(x=(210.0, 322.0), y=(60.0, 90.0), deep=0.6, cap=7.0)      # the "if found" plate, inside the back panel over the keyboard

def found_plate():
    """(recess, letters): a sunk panel inside the back lid and, standing in it, the owner's two lines, mirrored because they are read from inside."""
    (x0, x1), (y0, y1), d = FOUND["x"], FOUND["y"], FOUND["deep"]
    letters = []
    for line, yc in ((OWNER_LINE_1, y0 + (y1 - y0) * 0.70), (OWNER_LINE_2, y0 + (y1 - y0) * 0.28)):
        if line.strip():
            g = text2d(line.strip(), FOUND["cap"]); b = g.bounds()
            assert b[2] <= x1 - x0 - 4.0, "'%s' is %.0f mm long; the plate takes %.0f" % (line, b[2], x1 - x0 - 4.0)
            assert stroke(g) > 0.93, "'%s' has strokes under 1.2 mm" % line
            letters.append(Manifold.extrude(g.mirror([1, 0]).translate([(x0 + x1) / 2 + b[2] / 2, yc - b[3] / 2]), d + 0.05).translate([0, 0, Z_LID]))
    return box(x0, x1, y0, y1, Z_LID - 0.1, Z_LID + d), letters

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
        roof = H - SKIN if key == "charger" else min(H - SKIN, top_z(key) + COIL_PLAY)        # the charger fills the height; the coil stack does not
        cuts.append(Manifold.extrude(footprint(key, 0.6 - (GRIP if key == "charger" else 0.0)), roof - Z_LID + 1).translate([cx, cy, Z_LID - 1]))
    cuts[-1] -= box(0, fx0 + ROOT, 0, WIDTH, top_z("coil_c") + ROOT_PLAY, H)   # the hinge root keeps full section above the stack, which clears it by ROOT_PLAY
    cuts += [on_lid(pad(True), x, y) for x, y in PADS]
    cuts.append(rod(PIN, FRONT_X, AXIS_Z, -1, WIDTH + 1) + rod(PIN, MID_X, AXIS_Z, -1, WIDTH + 1))
    front -= union(cuts)
    tx, ty = POCKETS["tracker"]["c"]                                      # a bar over the tracker: it cannot ride up out of its slot
    front += box(tx - 8.0, tx + 8.0, ty - 2.5, ty + 2.5, top_z("tracker") + 0.5, Z_LID + 0.1)
    back = box(bx0, BAR_X, 0, WIDTH, Z_LID, H) + union([knuckle(MID_X, +1, *s) for i, s in enumerate(MID_SEGS) if i % 2 == 1])
    back += union([lid_boss(x) for x in LIDBOSS_X["back"]]) + tube(9.0, *POCKETS["trackball"]["c"], Z_LID - TB_PAD, Z_LID + 0.1)
    bx, by = POCKETS["ball"]["c"]
    back -= Manifold.sphere(BR + 0.3, 64).translate([bx, by, BALL_Z + BR])
    for y in CLIP_Y:                                                     # windows where the clips reach the bare bar
        back -= box(BAR_X - CLIP_R - 0.6, BAR_X + 1, y - CLIP_W / 2 - 1, y + CLIP_W / 2 + 1, 0, H + 1)
    back += rod(BARREL, BAR_X, AXIS_Z, 0.5, WIDTH - 0.5)
    back -= box(BAR_X - HEEL, LENGTH + 1, BAR_Y1, WIDTH + 1, 0, H + 1)      # the bar and the panel beside it stop short of the land
    back -= rod(PIN, MID_X, AXIS_Z, -1, WIDTH + 1)
    back -= union([cable_slot(x, y) for x, y in CABLE["at"]]) + latch_lid_cut()
    recess, letters = found_plate()
    back = back - recess + union(letters) if letters else back - recess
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
TAG_CAP = 7.0

def nest_tag(bay, keys, solid_petg):
    """(add, cut): the bay letter and NEST_VERSION. Where the nest has free floor against the bay's edge the tag is a small floor plate with
    raised letters; where the pocket fills the bay (the keyboard) the letters are cut through the pocket wall as a stencil."""
    x0, x1, y0, y1 = BAYS[bay]
    g = text2d("%s%d" % (bay.upper(), NEST_VERSION), TAG_CAP); w, h = g.bounds()[2:]
    assert stroke(g) > 0.93, stroke(g)
    taken = CrossSection.batch_boolean([footprint(k, TW + 0.4).translate(POCKETS[k]["c"]) for k in keys], OpType.Add)
    pw, ph = w + 2.4, h + 2.4
    spots = [(x, y) for y in (y0 + GAP, y1 - GAP - ph) for x in np.arange(x0 + GAP, x1 - GAP - pw, 2.0)] + [(x, y) for x in (x0 + GAP, x1 - GAP - pw) for y in np.arange(y0 + GAP, y1 - GAP - ph, 2.0)]
    for x, y in spots:
        if (R2(x, x + pw, y, y + ph) ^ taken).area() < 1e-6 and (box(x, x + pw, y, y + ph, FLOOR + 0.05, FLOOR + 6) ^ solid_petg).volume() < 1e-3:
            return box(x, x + pw, y, y + ph, FLOOR, FLOOR + NF) + Manifold.extrude(g, 0.65).translate([x + 1.2, y + 1.2, FLOOR + NF - 0.05]), None
    k = keys[0]; cx, cy = POCKETS[k]["c"]; dy = dims(k)[1] / 2
    bars = CrossSection.batch_boolean([R2(u - 0.6, u + 0.6, -1, h + 1) for u in (w * 0.27, w * 0.80)], OpType.Add)         # stencil bridges: no counter falls out
    return None, prof((g - bars).translate([cx - w / 2, base_z(k) + 2.0]), cy + dy - 0.5, cy + dy + TW + 0.5)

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
    if bay == "a":
        fx, fy = POCKETS["fiio"]["c"]; zb = base_z("fiio") + FIIO_USE["lip"]; u = FIIO_USE
        m -= box(X2 - TW - 2.5, X2 + 1.0, fy - u["ports"] / 2, fy + u["ports"] / 2, zb, H)                        # ports: jack and USB-C, into the cable pocket
        m -= box(fx - u["buttons"] / 2, fx + u["buttons"] / 2, fy + FY / 2 - 0.5, fy + FY / 2 + TW + 0.5, zb, H)      # buttons, toward the cut dam
        m -= box(fx - u["buttons"] / 2, fx + u["buttons"] / 2, fy + FY / 2 - 4.0, fy + FY / 2 + TW + 0.5, top_z("fiio") + 0.2, H)             # and the nail that stood on that wall
    tag, stencil = nest_tag(bay, keys, solid_petg)
    m = m + tag if tag is not None else m - stencil
    if bay == "b":                                                        # four floor pads for the keyboard; the rear one by the y = 0 wall is the charger's seat
        sx0, sx1, sy0, sy1 = SEAT; q = 14.0
        m += box(sx0 - 0.5, sx1 + 0.3, y0 + GAP, sy1 + 0.5, FLOOR, FLOOR + NF) - box(sx0 + 8.0, sx1 - 8.0, sy0 + 8.0, sy1 - 8.0, 0, 9)
        m += union([box(a, a + q, b, b + q, FLOOR, FLOOR + NF) for a, b in ((x0 + GAP, y0 + GAP), (x0 + GAP, y1 - GAP - q), (x1 - GAP - q, y1 - GAP - q))])
        m -= box(sx0, sx1, sy0, sy1, FLOOR + NF, H)                       # the charger's square corner where the keyboard's is round
    return m ^ box(x0 + GAP, x1 - GAP, y0 + GAP, y1 - GAP, FLOOR, Z_LID - 0.1) - (runner_fillets() + runner_fillets().translate([GAP, 0, 0]) + junction_fillets(GAP) + gussets(GAP))     # the nest stands GAP off the fillets and corner posts too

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

def add(name, m, mat, group, part=None, flat=None):
    ITEMS[name] = dict(m=m, mat=mat, group=group, part=part or name, flat=flat)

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
for i, x0 in enumerate(SKID["x"]):
    add("skid-%d" % (i + 1), skid(x0), TPU, "tray", "skid")
for i, (x, y) in enumerate(CABLE["at"]):
    add("cable-%d" % (i + 1), cable_clip(x, y), TPU, "back", "cable")
for n in BUMPER_AT:                                   # two hands: the corners on one diagonal take the same strip
    add(n, bumper(n), TPU, "tray", "bumper-a" if n in ("bumper-1", "bumper-4") else "bumper-b", bumper(n, flat=True))
add("latch", latch(), PETG, "latch", "latch", latch().rotate([0, -90, 0]))
def bumper_wall(name, above=1.0, limit=3.0):
    """Least PETG round a corner bumper's channel, from `above` mm inside its seat (nearer the face the round corner itself is the limit):
    the channel is grown sideways, inward, up and down until it breaks out of the tray quadrant that carries it."""
    f = bumper_frame(name); d = f[:2, 2]
    ch = (maniglia.keel_strip(BUMPER["long"], BUMPER["proud"], True) ^ box(-5, BUMPER["long"] + 5, -9, 9, above, 9)).transform(f[:3])
    host = max((k for k in ITEMS if k.startswith("tray-")), key=lambda k: (ITEMS[k]["m"] ^ Manifold.hull(bumper(name, True))).volume())
    whole = ITEMS[host]["m"] + bumper(name, True)
    for t in np.arange(0.1, limit + 0.01, 0.1):
        moves = [(np.cos(w) * (t - 0.01), np.sin(w) * (t - 0.01), 0) for w in np.radians(np.arange(0, 360, 30)) if np.cos(w) * d[0] + np.sin(w) * d[1] > -0.1] + [(0, 0, t - 0.01), (0, 0, 0.01 - t)]
        if (union([ch.translate(list(v)) for v in moves]) - whole).volume() > 0.01:
            return round(float(t - 0.1), 1)
    return limit

BUMPER_WALL = {n: bumper_wall(n) for n in BUMPER_AT}
assert min(BUMPER_WALL.values()) >= 1.2, BUMPER_WALL
_bb = union([v["m"] for v in ITEMS.values()]).bounding_box()
assert _bb[0] >= -1e-6 and _bb[3] <= LENGTH + 1e-6 and _bb[1] >= -SKID["proud"] - 1e-6 and _bb[4] <= HEIGHT + 1e-6 and _bb[2] >= -FOOT - 1e-6 and _bb[5] <= H + PAD + 1e-6, "something stands out of the closed size"
KEEL_WALL = {}                                  # least PETG round every keel channel, measured on the part that carries it
for n, spec in list(RUNNERS.items()) + [("pad-%d" % (i + 1), xy) for i, xy in enumerate(PADS)]:
    up = (lambda m: m.mirror([0, 0, 1]).translate([0, 0, H])) if n.startswith("pad") else (lambda m: m)       # the lid's bed face is its top
    ch = up(on_lid(pad(True), *spec)) if n.startswith("pad") else place_runner(runner(spec[3] - spec[2], True), spec)
    host = max((k for k in ITEMS if k.startswith("lid-front" if n.startswith("pad") else "tray-")), key=lambda k: (up(ITEMS[k]["m"]) ^ Manifold.hull(ch)).volume())
    KEEL_WALL[n] = maniglia.channel_wall(ch, up(ITEMS[host]["m"]))[0]
    assert KEEL_WALL[n] >= 1.2, "%s: %.1f mm of PETG round its channel" % (n, KEEL_WALL[n])
_petg = union([v["m"] for v in ITEMS.values() if v["mat"] == PETG] + [clip(True).translate([0, y, 0]) for y in CLIP_Y])
_petg += box(LAND_X0 - GAP, LAND_X1 + GAP, LAND_Y - GAP, FACE_Y, 0, H)       # the nests keep their play off the land
for bay in BAYS:
    add("nest-" + bay, build_nest(bay, _petg), TPU, "tray")
vx, vy = POCKETS["voyager"]["c"]
add("sheet", build_sheet().translate([vx, vy, stack("voyager")[1][1] - SHEET - 0.1]), TPU, "tray")
HARDWARE = []                                        # (kind, solid, group, length, what)
for group, js in JOINTS.items():
    for cut, screw, nut, length, what in js:
        HARDWARE.append(("screw", screw, group, length, what)); HARDWARE.append(("nut", nut, group, length, what))
used = {}
for kind, _, _, length, what in HARDWARE:
    if kind == "screw":
        used[length] = used.get(length, 0) + 1
for _k, _n in M.facts["hardware"]["total"].items():   # the handle's own screws count against the same stock
    if _k.startswith("M3x"):
        used[int(_k[3:])] = used.get(int(_k[3:]), 0) + _n
assert all(used[k] <= STOCK[k] for k in used), "more screws than the owner has: %s" % used
DEV = []
for key, p in POCKETS.items():
    for n, z in stack(key):
        g = kit.ghost(n)
        DEV.append((n, key, (g.rotate([0, 0, 90]) if p.get("rot") else g).translate([p["c"][0], p["c"][1], z])))

# Round four, TPU only: nests a, c and d re-cut for the owner's real cables, plus three lift-out trays. See cable_nests.py.
# POCKETS keeps the round-three pockets, because the rigid proof (silk, printed) was cut for them; free to change for the final.
import cable_nests
_cable_items, DEV, CABLE_FACTS = cable_nests.build(sys.modules[__name__])
for _n, _m in _cable_items.items():
    add(_n, _m, TPU, "tray")

# --- The handle, placed on the case ------------------------------------------------------------------
PLACE = [HANDLE_X, FACE_Y, 0.0]                      # cassette frame -> case frame: its z = 0 face is the case's PETG underside
GRIP_Y = FACE_Y + M.SILL + M.RISE                    # underside of the bar when out: where the fingers pull
HANDLE_MAT = {"skin": TPU, "soles": TPU, "cas-screws": STEEL, "pin-l": STEEL, "pin-r": STEEL, "grip-screws": STEEL, "bolts": STEEL}
screw_g = lambda length: 0.45 + 0.055 * length
NUT_G = 0.35
HANDLE_STEEL_G = {"cas-screws": 4 * screw_g(30) + 4 * NUT_G, "pin-l": screw_g(12) + NUT_G + 0.1, "pin-r": screw_g(12) + NUT_G + 0.1,
                  "grip-screws": 4 * screw_g(12) + 4 * NUT_G, "bolts": 8 * screw_g(8) + 8 * NUT_G}
FILL = {"tray": 0.85, "lid": 0.70, "shell": 0.85, "grip": 0.85}     # estimated share of solid weight once sliced (thick walls and panels carry infill)

def handle(angle):
    """name -> dict(m, mat, g): the whole cassette with its mounting bolts, links at `angle` (0 stowed, M.SWING out)."""
    out = {}
    for k, m in {**M.fixed(host=False), **M.pose(angle, angle), "bolts": M.bolts}.items():
        mat = HANDLE_MAT.get(k, PETG); m = m.translate(PLACE)
        g = HANDLE_STEEL_G[k] if mat == STEEL else m.volume() / 1000 * kit.DENSITY[mat] * FILL.get(k.split("-")[0], 1.0)
        out[k] = dict(m=m, mat=mat, g=g)
    return out

ASSEMBLY = ["1 press the TPU into the four tray quadrants while they are apart: runners (start one end of the keel in its channel and work along with the back of a spoon; nothing is glued), rear clips",
            "2 drop the spine and cross-seam nuts into their slots, bolt the four quadrants together on a flat table (M3x8 spine, M3x6 cross seams)",
            "2b press a bumper into each corner of the tray; slide the latch, foot first and cap up, into its pocket in the end face of the rear wave (the cassette will shut it in)",
            "3 bolt the two halves of each lid panel (M3x6); press in the six pads (each from one end to the other); hang the two teeth on their M3x20 pivots with their shoes on; press the two cable clips into the back panel",
            "4 assemble the handle cassette on the bench (its own four M3x30 and two pins), press in its soles",
            "5 drop the cassette's four bottom nuts into the land from below and tape over them, turn the tray over, drop in the four top nuts, offer the cassette up on its keys and run in eight M3x8 from outside",
            "6 lay the nests in their bays, the sheet between the keyboard halves",
            "7 lid: push the 1.75 mm filament pin through the fold, then through the front hinge; slide the two skids down their rails and close the lid on them",
            "tools: the M3 hex key and a strip of tape; no step needs a third hand"]

def main():
    """Checks, STLs, facts.json and the sheet. Kept out of import so coupons.py can reuse the built parts above."""
    STOWED, OUT = handle(0.0), handle(M.SWING)
    CW = charger_work()
    HANDLES = {"stowed": STOWED, "out": OUT}
    solid = lambda hd, mats=(PETG, TPU, STEEL): union([v["m"] for v in hd.values() if v["mat"] in mats])
    BEFORE = dict(note="round three as last reported, with the honeycomb panel and the crest shoulders", petg_hours=50.6, tpu_hours=15.8, printed_estimated_g=940, designs=38, pieces=62, plates=17, hang_deg=0.79)

    # --- Print orientation, checks, STLs -----------------------------------------------------------------
    def bed(m, how=None):
        m = {"flip": lambda: m.rotate([180, 0, 0]), "side": lambda: m.rotate([90, 0, 0]), None: lambda: m}[how]()
        lo = m.bounding_box()[:3]
        return m.translate([-lo[0], -lo[1], -lo[2]])

    HOW = {"lid": ("flip", "outside face", "none; hinge barrels start tangent to the bed, tooth-window ledges are short bridges and each pad channel closes under a %.1f mm bridge" % KEEL["roof"]),
           "tray": (None, "floor", "none; runner channels open from the bed at 45 degrees or steeper and close under a %.1f mm bridge; on the two right quadrants the nut-trap roofs bridge %g mm; the waves are upright prisms and the latch pocket's roof is 45 degrees" % (KEEL["roof"], M.NUT_T)),
           "tooth": ("side", "side (profile on the bed)", "none"), "shoe": ("side", "side (profile on the bed)", "none"), "nest": (None, "floor", "none; nails are 45 degree"),
           "insert": (None, "floor", "none; the foot widens at 45 degrees"), "sheet": (None, "flat", "none"), "pad": ("flip", "foot", "none"), "clip": (None, "foot", "none"), "runner": (None, "foot", "none"),
           "bumper": (None, "foot", "none"), "latch": (None, "side (profile on the bed)", "none"),
           "skid": ("side", "its outer face (dovetail slots open upward)", "none"),
           "cable": ("side", "side (profile on the bed)", "none")}
    PRINT, facts_parts, grams = {}, [], {}
    for name, v in ITEMS.items():
        if v["part"] in PRINT:
            PRINT[v["part"]]["count"] += 1; continue
        how, face, supports = HOW[v["part"].split("-")[0]]
        PRINT[v["part"]] = dict(m=bed(v["flat"] if v["flat"] is not None else v["m"], how), mat=v["mat"], face=face, supports=supports, count=1)
    for label, (m, mat, face, count, supports) in M.PRINT.items():      # the handle's own parts, already lying on the bed
        if label != "host-stub":
            PRINT["handle-" + label] = dict(m=m, mat=mat, face=face, supports=supports, count=count)
    for old in glob.glob(os.path.join(HERE, NAME + "-*.stl")):
        os.remove(old)
    petg_min = tpu_mm3 = 0.0
    for label, pr in PRINT.items():
        f = kit.check_part(label, pr["m"], pr["mat"])
        assert f["fits_bed"] and f["pieces"] == 1 and f["on_bed_z0"], label
        est = f["solid_grams"] * FILL.get(label.replace("handle-", "").split("-")[0], 1.0)
        f.update(bed_face=pr["face"], count=pr["count"], supports=pr["supports"], estimated_grams=round(est, 1), stl="%s-%s.stl" % (NAME, label))
        if pr["mat"] == TPU:
            f["print_hours_at_1.8mm3s"] = round(pr["m"].volume() * pr["count"] / TPU_SPEED / 3600, 2); tpu_mm3 += pr["m"].volume() * pr["count"]
        else:
            f["print_minutes_estimated_each"] = round(M.print_minutes(pr["m"], PETG)); petg_min += M.print_minutes(pr["m"], PETG) * pr["count"]
        grams[label] = est
        facts_parts.append(f)
        kit.to_mesh(pr["m"]).export(os.path.join(HERE, "%s-%s.stl" % (NAME, label)))
    for v in ITEMS.values():
        v["g"] = grams[v["part"]]
    case_parts = [f for f in facts_parts if not f["part"].startswith("handle-")]
    w_solid = sum(f["solid_grams"] * f["count"] for f in case_parts); w_est = sum(f["estimated_grams"] * f["count"] for f in case_parts)
    used_case = {}
    for kind, _, _, length, what in HARDWARE:
        if kind == "screw":
            used_case[length] = used_case.get(length, 0) + 1
    hw_case = sum(n * screw_g(k) for k, n in used_case.items()) + len(HARDWARE) / 2 * NUT_G
    hw_handle = sum(HANDLE_STEEL_G.values()); w_handle = sum(v["g"] for v in STOWED.values())
    w_gear = sum(kit.DEVICES[n]["grams"] for n, _, _ in DEV)
    carried = w_est + hw_case + w_handle + w_gear
    nuts = len(HARDWARE) // 2 + M.facts["hardware"]["total"]["M3 nut"]
    assert nuts <= 150
    tpu_hours = tpu_mm3 / TPU_SPEED / 3600
    print("printed case: <= %d g solid, about %d g as sliced; its hardware %d g; handle %d g (%d printed, %d steel); gear %d g; carried about %d g" % (
        w_solid, w_est, hw_case, w_handle, w_handle - hw_handle, hw_handle, w_gear, carried))
    print("print time, not sliced: PETG about %.0f h (shell volume + 20 %% infill at 70 %% of 6 mm3/s), TPU %.1f cm3 = %.1f h at %.1f mm3/s" % (petg_min / 60, tpu_mm3 / 1000, tpu_hours, TPU_SPEED))
    print("M3 used:", {("M3x%d" % k): "%d of %d" % (used[k], STOCK[k]) for k in sorted(used)}, "nuts %d of 150" % nuts)

    # --- Poses ---------------------------------------------------------------------------------------
    open_deg = 180.0 + np.degrees(np.arcsin((AXIS_Z - BARREL + FOOT) / (BAR_X + BARREL - FRONT_X)))

    def mover(mode, tilt=TILT):
        """group -> transform for a pose: 'closed', ('swing', degrees) or 'stand'. The handle rides with the tray."""
        same = lambda m: m
        undone = lambda m: latch(LATCH["reach"] + 0.4)                               # the latch drawn back off the lid
        if mode == "closed":
            return dict(tray=same, front=same, back=same, tooth=same, latch=same)
        if mode == "swing":
            f = lambda m: swing(m, tilt, FRONT_X, AXIS_Z)
            return dict(tray=same, front=f, back=f, tooth=f, latch=undone)
        apex, seat, strut = lectern(tilt)
        f = lambda m: swing(m, tilt, FRONT_X, AXIS_Z)
        g = lambda m: swing(m, strut, MID_X, AXIS_Z).translate([apex[0] - MID_X, 0, apex[1] - AXIS_Z])
        return dict(tray=same, front=f, back=g, tooth=lambda m: f(swing(m, 90.0, TOOTH_X, BOSS_Z)), latch=same)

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

    def pairs(parts, others=None):
        """Every pair inside `parts`, or each of `parts` against each of `others`; overlaps over 0.005 mm3 only."""
        todo = itertools.combinations(parts, 2) if others is None else ((a, b) for a in parts for b in others)
        src = parts if others is None else others
        out = {}
        for a, b in todo:
            v = overlap(parts[a], src[b])
            if v > 0.005:
                out["%s/%s" % (a, b)] = round(v, 2)
        return out

    worst = lambda d: max(d.values()) if d else 0.0
    hm = lambda hd: {"handle:" + k: v["m"] for k, v in hd.items()}

    def hardware_check(parts, hw, hd):
        """Case screws and nuts against every case part and the cassette; the cassette's steel (its mounting bolts and their nuts in the land
        included) against every case part and the case's screws. Each screw's own bore is excepted by construction."""
        everything = union(list(parts.values())); cas = solid(hd, (PETG, TPU)); steel_h = solid(hd, (STEEL,))
        s = [overlap(m, everything) + overlap(m, cas) for kind, m, _ in hw if kind == "screw"]; n = [overlap(m, everything) + overlap(m, cas) for kind, m, _ in hw if kind == "nut"]
        screws = [m for kind, m, _ in hw if kind == "screw"]
        ss = [overlap(a, b) for a, b in itertools.combinations(screws, 2)] + [overlap(a, steel_h) for a in screws]
        return {"screws_vs_parts_worst_mm3": round(max(s), 3), "nuts_vs_parts_worst_mm3": round(max(n), 3), "screws_vs_screws_worst_mm3": round(max(ss), 3),
                "handle_steel_vs_case_parts_mm3": round(kit.clash(steel_h, everything), 3)}

    clash = {}
    parts, hw = posed("closed")
    petg_all = union([m for k, m in parts.items() if ITEMS[k]["mat"] == PETG]); tpu_all = union([m for k, m in parts.items() if ITEMS[k]["mat"] == TPU])
    h_petg = solid(STOWED, (PETG,)) + solid(OUT, (PETG,))
    clash["devices_vs_closed_petg_mm3"] = {"%s@%s" % (n, k): round(overlap(g, petg_all) + overlap(g, h_petg), 2) for n, k, g in DEV}
    squeeze = {}
    for n, k, g in DEV:
        squeeze[k] = round(squeeze.get(k, 0.0) + overlap(g, tpu_all), 1)
    clash["devices_vs_tpu_squeeze_mm3"] = squeeze
    dev_dev = sum(overlap(a, b) for (_, _, a), (_, _, b) in itertools.combinations(DEV, 2))
    clash["devices_vs_each_other_mm3"] = round(dev_dev, 2)
    print("(a) devices vs closed PETG and handle: worst %.2f mm3; vs each other %.2f; TPU squeeze (grip pockets only) %s" % (worst(clash["devices_vs_closed_petg_mm3"]), dev_dev, squeeze))
    assert worst(clash["devices_vs_closed_petg_mm3"]) < 0.01 and dev_dev < 0.01
    assert all(squeeze[k] < 0.05 for k in squeeze if POCKETS[k]["kind"] == "coil" or k == "legs"), "an estimate-sized pocket squeezes"
    closed_pairs = pairs(parts)
    clash["closed_parts_pairs_over_zero_mm3"] = closed_pairs
    print("(b) closed parts vs each other: %d parts, worst %.2f mm3 %s" % (len(parts), worst(closed_pairs), closed_pairs))
    assert worst(closed_pairs) < 0.01
    knob = charger_knob_stowed()
    clash["stowed_charger_knob_vs_everything_mm3"] = round(kit.clash(knob, petg_all) + kit.clash(knob, tpu_all) + sum(kit.clash(knob, g) for n, k, g in DEV if k != "charger"), 2)
    assert clash["stowed_charger_knob_vs_everything_mm3"] < 0.01
    for state, hd in HANDLES.items():
        c = clash["handle_" + state] = {"handle_vs_closed_case_pairs_over_zero_mm3": pairs(hm(hd), parts), "hardware_closed": hardware_check(parts, hw, hd)}
        print("    handle %-6s: its parts vs the closed case worst %.2f mm3; screws and nuts vs every part %s" % (state, worst(c["handle_vs_closed_case_pairs_over_zero_mm3"]), c["hardware_closed"]))
        assert worst(c["handle_vs_closed_case_pairs_over_zero_mm3"]) < 0.01 and max(c["hardware_closed"].values()) < 0.01
    clash["handle_internal"] = {k: v for k, v in M.clash.items() if k != "intended"}
    gear_all = union([g for _, _, g in DEV]); fixed = union([m for k, m in parts.items() if ITEMS[k]["group"] == "tray"])
    sweep, lid_y = {s: {} for s in HANDLES}, []
    for deg in (4.0, 12.0, 30.0, 45.0, 60.0, 75.0, 90.0, 110.0, 135.0, 160.0, round(open_deg, 1)):
        p2, _ = posed("swing", deg)
        lid = union([m for k, m in p2.items() if ITEMS[k]["group"] not in ("tray", "latch")]); lid_y.append(lid.bounding_box()[4])
        base = kit.clash(lid, fixed) + kit.clash(lid, gear_all) + kit.clash(lid, p2["latch"])              # the latch is drawn back off the lid
        for state, hd in HANDLES.items():
            sweep[state]["%g" % deg] = round(base + kit.clash(lid, solid(hd)), 2)
    clash["lid_swing_vs_tray_nests_gear_handle_mm3"] = sweep
    lid_clear = FACE_Y - max(lid_y); clash["lid_edge_to_handle_face_mm"] = round(lid_clear, 2)
    print("(c) lid through its swing vs tray, nests, gear and handle: stowed %s; out %s; the lid's edge stays %.2f mm from the cassette" % (sweep["stowed"], sweep["out"], lid_clear))
    assert max(max(s.values()) for s in sweep.values()) < 0.01 and lid_clear > 0.3
    _lift, _ = posed("swing", 0.2)                                         # the latch: the lid lifted 0.2 degrees (1 mm there) runs into it shut, and past it drawn back
    _lid1 = union([m for k, m in _lift.items() if ITEMS[k]["group"] not in ("tray", "latch")])
    _off = sum(kit.clash(union([m for k, m in posed("swing", d)[0].items() if ITEMS[k]["group"] not in ("tray", "latch")]), _lift["latch"]) for d in (0.0, 0.2, 0.5, 1.0, 2.0))
    c0 = LATCH; _lip = box(LATCH_X[0], LATCH_X[1], WIDTH - c0["reach"], WIDTH, Z_LID, Z_LID + 0.8)
    _seat = union([parts[k] for k in parts if ITEMS[k]["group"] == "tray"]) + solid(STOWED)
    _bent = latch(c0["reach"] + 0.4)
    catch_facts = dict(latch_spring(), shut_blocks_a_lifting_lid_mm3=round(kit.clash(_lid1, parts["latch"]), 2), drawn_back_clears_it_mm3=round(_off, 2),
                       nose_over_the_lip_mm2=round((parts["lid-back-r"] ^ _lip).volume() / 0.8, 1), nose_clear_above_the_lip_mm=c0["clear"],
                       shut_vs_tray_lid_and_handle_mm3=round(kit.clash(parts["latch"], _seat) + kit.clash(parts["latch"], union([parts[k] for k in parts if k.startswith("lid")])), 3),
                       drawn_back_vs_tray_and_handle_mm3=round(kit.clash(_bent, _seat), 3), wave_left_behind_the_pocket_mm=round(float(wave_y(LATCH_X[1] + 0.2, +1) - (FACE_Y + c0["cap_y"] + c0["travel"] + 0.2)), 1),
                       end_play_mm=round(0.2 + RAMP["gap"], 1), stands_proud_mm=round(float(parts["latch"].bounding_box()[5] - H), 2))
    print("    lid latch: shut it blocks the lid lifted 0.2 degrees by %.1f mm3, drawn back %.2f; %.1f mm2 of nose over the lip; %.1f N at the nose, %.2f %% strain" % (
        catch_facts["shut_blocks_a_lifting_lid_mm3"], catch_facts["drawn_back_clears_it_mm3"], catch_facts["nose_over_the_lip_mm2"], catch_facts["force_at_the_nose_N"], catch_facts["bending_strain_percent"]))
    assert catch_facts["shut_blocks_a_lifting_lid_mm3"] > 1.0 and catch_facts["drawn_back_clears_it_mm3"] < 0.01 and catch_facts["nose_over_the_lip_mm2"] > 8.0
    assert catch_facts["shut_vs_tray_lid_and_handle_mm3"] < 0.01 and catch_facts["drawn_back_vs_tray_and_handle_mm3"] < 0.01 and catch_facts["stands_proud_mm"] <= 0
    tooth_sweep = {}
    for deg in (15.0, 30.0, 45.0, 60.0, 75.0, 90.0):
        t = union([swing(ITEMS[k]["m"], deg, TOOTH_X, BOSS_Z) for k in ("tooth-2", "shoe-2")])          # the tooth nearer the handle
        tooth_sweep["%g" % deg] = round(kit.clash(t, ITEMS["lid-front-r"]["m"]) + kit.clash(t, fixed) + kit.clash(t, solid(OUT)), 2)
    clash["tooth_swing_vs_lid_tray_handle_mm3"] = tooth_sweep
    print("    tooth through its 90 degrees vs its panel, the tray and the handle: %s" % tooth_sweep)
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
        parts_s, hw_s = posed("stand", tilt)
        geo = stand_geo(tilt)
        hard = union([m for k, m in parts_s.items() if not k.startswith("shoe")]); shoes = union([m for k, m in parts_s.items() if k.startswith("shoe")])
        base, screen = macbook(tilt, True); shut = macbook(tilt, False)[0]
        pp = pairs(parts_s); geo["parts_pairs_over_zero_mm3"] = pp          # the foot bar lies tangent in its notch: slivers under 0.1 mm3
        stay = union([g for _, k, g in DEV if k in STAYS and k != "charger"])
        every = union([m for k, m in parts_s.items() if k != "sheet"])          # the interleaf sheet leaves with the keyboard
        geo["charger_working_in_bay_b_mm3"] = {k: round(kit.clash(CW[k], every) + sum(kit.clash(CW[k], m) for m in macbook(tilt, True)) + kit.clash(CW[k], solid(STOWED)) + kit.clash(CW[k], stay), 2) for k in ("body", "knob", "usb", "mains")}
        assert max(geo["charger_working_in_bay_b_mm3"].values()) < 0.01, geo["charger_working_in_bay_b_mm3"]
        geo["foot_bar_to_charger_mm"] = round(SEAT[0] - (stand_geo(tilt)["notch_x_mm"] + BARREL), 1)
        geo["ballast_left_in_vs_stand_mm3"] = round(kit.clash(stay, union([m for k, m in parts_s.items() if not k.startswith("nest")])), 2)
        for state, hd in HANDLES.items():
            cas = solid(hd)
            geo["handle_" + state] = {"macbook_closed_vs_stand_mm3": round(kit.clash(shut, hard) + kit.clash(shut, cas), 2),
                                      "macbook_open_vs_stand_and_shoes_mm3": round(kit.clash(base, hard + shoes) + kit.clash(screen, hard + shoes) + kit.clash(base + screen, cas), 2),
                                      "handle_vs_case_pairs_over_zero_mm3": pairs(hm(hd), parts_s), "hardware": hardware_check(parts_s, hw_s, hd)}
            g2 = geo["handle_" + state]
            assert g2["macbook_closed_vs_stand_mm3"] < 0.01 and g2["macbook_open_vs_stand_and_shoes_mm3"] < 0.01 and worst(g2["handle_vs_case_pairs_over_zero_mm3"]) < 0.01 and max(g2["hardware"].values()) < 0.01
        geo["macbook_underside_above_handle_mm"] = round(float(base.bounding_box()[2] - (H + PAD)), 1)
        assert worst(pp) < 0.1 and geo["ballast_left_in_vs_stand_mm3"] < 0.01, pp
        stand_facts.append(geo)
        print("(e) stand %2.0f deg: rear edge %.0f, hinge line %.0f mm; MacBook closed/open clash, handle stowed %.2f/%.2f, out %.2f/%.2f; parts worst %.2f %s; ballast clash %.2f; laptop clears the handle by %.1f mm" % (
            tilt, geo["rear_edge_lift_mm"], geo["hinge_line_height_mm"], geo["handle_stowed"]["macbook_closed_vs_stand_mm3"], geo["handle_stowed"]["macbook_open_vs_stand_and_shoes_mm3"],
            geo["handle_out"]["macbook_closed_vs_stand_mm3"], geo["handle_out"]["macbook_open_vs_stand_and_shoes_mm3"], worst(pp), pp, geo["ballast_left_in_vs_stand_mm3"], geo["macbook_underside_above_handle_mm"]))

    # --- Where the weight is: hanging from the grip ------------------------------------------------------------
    centre = lambda m: kit.to_mesh(m).center_mass

    def case_loads(parts=None, only=None, work=False):
        """[(grams, x, y, z)]: the printed case, its hardware, and the gear in it (only: the pockets that stay in)."""
        parts = parts or {k: v["m"] for k, v in ITEMS.items()}
        out = [(ITEMS[k]["g"], *centre(m)) for k, m in parts.items()] + [(hw_case, LENGTH / 2, YS, H / 2)]
        for n, k, g in DEV:
            if only is None or k in only:
                b = g.bounding_box(); out.append((kit.DEVICES[n]["grams"], *CW["com"]) if work and k == "charger" else (kit.DEVICES[n]["grams"], (b[0] + b[3]) / 2, (b[1] + b[4]) / 2, (b[2] + b[5]) / 2))
        return np.array(out)

    handle_loads = lambda hd: np.array([(v["g"], *centre(v["m"])) for v in hd.values()])
    com = lambda l: (l[:, :1] * l[:, 1:]).sum(axis=0) / l[:, 0].sum()
    l_case, l_out = case_loads(), handle_loads(OUT)
    com_case, com_all = com(l_case), com(np.vstack([l_case, l_out]))

    def hang(handle_x):
        """(degrees off level, + = the rear end hangs low; centre of mass from the grip's centre along the edge) for the cassette's middle at handle_x."""
        c = com(np.vstack([l_case, l_out + [0, handle_x - HANDLE_X, 0, 0]]))
        return float(np.degrees(np.arctan2(c[0] - handle_x, GRIP_Y - c[1]))), float(c[0] - handle_x)

    hang_deg, hang_off = hang(HANDLE_X)
    hang_on_seam = hang(XRS)[0]
    lean = float(np.degrees(np.arctan2(com_all[2] - M.ZM, GRIP_Y - com_all[1])))
    # the limit was 1.0 until round four: the 3.5 m cord is heavier. Fine for the proof; for the final move HANDLE_X about 3 mm toward the front and put 1.0 back
    assert abs(hang_deg) < 1.5, "the case does not hang level: move HANDLE_X toward %.1f" % com_case[0]
    all_l = np.vstack([l_case, l_out]); rear_g = float(all_l[all_l[:, 1] > XRS, 0].sum())
    n_rear = sum(1 for x in M.BOLT_X if HANDLE_X + x > XRS); snatch = M.SNATCH / M.STATIC
    splice = {"seam_under_cassette_at_mm": round(SEAM_REL, 1), "bolts_front_of_seam": len(M.BOLT_X) - n_rear, "bolts_rear_of_seam": n_rear,
              "carried_rear_of_seam_g": round(rear_g), "per_rear_bolt_N_in_100N_snatch": round(rear_g * 9.81e-3 * snatch / n_rear, 1),
              "rear_bolt_head_on_sill_MPa": round(rear_g * 9.81e-3 * snatch / n_rear / (np.pi * 2.75 * 2 * 1.8), 2), "allow_across_layers_MPa": M.S_ACROSS,
              "note": "worst case: the rear quadrants hang on their %d bolts alone, as if the seam's screws, its tongue and the spine were not there" % n_rear}
    print("carried by the handle: %.1f N (the handle's static design load is %.0f N); loaded centre of mass x %.1f, y %.1f, z %.1f; grip at x %.1f, y %.1f -> hangs %+.2f deg (on the seam it would be %+.1f), leans %.2f deg across" % (
        carried * 9.81e-3, M.STATIC, *com_all, HANDLE_X, GRIP_Y, hang_deg, hang_on_seam, lean))

    # --- Stability: tipping about the outermost TPU on each side, sliding on it ----------------------------------
    X_FRONT, X_REAR = 3.5 - RUN_W / 2, LENGTH - 1.5
    CABLE_PULL, KEEPER_Z = 2.0, AXIS_Z + FOOT                             # a sideways tug on the laptop's cable, toward the handle edge; the height of the rear clip that holds it
    Y_FAR = 6.0                                                           # outermost TPU toward y = 0 (the user's right)
    Y_HANDLE = FACE_Y + M.SOLE["y"] + M.SOLE["w"] / 2                     # the cassette's TPU soles (the user's left)
    BALLAST = {"none": [], "charger": ["charger"], "charger_and_spare_cables": ["charger", "coil_a", "coil_b"], "charger_cables_and_mains_cord": list(STAYS)}
    l_stow = handle_loads(STOWED)

    def tipping(tilt, ballast, work=True):
        parts_s, _ = posed("stand", tilt); t = np.radians(tilt)
        s_cm, n_cm = S0 + MAC_Y / 2 + 20.0, BARREL + PAD + kit.size("macbook")[2] / 2      # brief: screen open puts the CoM 20 mm behind centre
        l = np.vstack([case_loads(parts_s, ballast, work), l_stow, [(kit.DEVICES["macbook"]["grams"], FRONT_X + s_cm * np.cos(t) - n_cm * np.sin(t), WIDTH / 2, 0)]])
        w = l[:, 0] * 9.81e-3; push_z = stand_geo(tilt)["hinge_line_height_mm"] + SCREEN        # screen taken upright: the longest lever
        far, near = (w * (l[:, 2] - Y_FAR)).sum() / push_z, (w * (Y_HANDLE - l[:, 2])).sum() / push_z
        port_z = stand_geo(tilt)["rear_edge_lift_mm"]; pull = lambda z: float(((w * (Y_HANDLE - l[:, 2])).sum() - CABLE_PULL * z) / push_z)
        return {"total_weight_N": round(float(w.sum()), 1), "push_height_mm": round(push_z, 1), "backward_push_N": round(float((w * (X_REAR - l[:, 1])).sum() / push_z), 1),
                "forward_pull_N": round(float((w * (l[:, 1] - X_FRONT)).sum() / push_z), 1), "sideways_N": round(float(min(far, near)), 1),
                "sideways_over_far_edge_N": round(float(far), 1), "sideways_over_handle_edge_N": round(float(near), 1),
                "sideways_over_handle_edge_with_2N_cable_pull_N": {"cable_free_from_the_port_at_%d_mm" % port_z: round(pull(port_z), 1), "cable_held_in_the_rear_clip_at_%.0f_mm" % KEEPER_Z: round(pull(KEEPER_Z), 1)},
                "slides_at_N": {"tpu_mu_%.1f" % mu: round(float(mu * w.sum()), 1) for mu in (0.6, 0.7, 0.8)} | {"bare_petg_mu_%.2f" % MU_PETG: round(float(MU_PETG * w.sum()), 1)}}

    tip = {name: {"%d" % t: tipping(t, b) for t in TILTS} for name, b in BALLAST.items()}
    tip_stowed = {"%d" % t: tipping(t, BALLAST["charger"], False) for t in TILTS}             # for comparison only: the charger cannot be used there
    w_ch = kit.DEVICES["charger"]["grams"] * 9.81e-3; z_plug = _cl / 2
    charger_facts = {"position": "on end, knob up, in the rear corner of bay b: big face on the rear rail, inlet face on the y = 0 wall", "seat_xy_mm": [round(v, 1) for v in SEAT],
        "located_by": "the rear rail and the outer wall (through nest b's TPU) and a TPU ring pad 0.8 mm thick on the floor, part of nest b; nothing stands in the keyboard's space, so nothing stops it tipping forward but its weight",
        "clear_in_front_of_usb_face_mm": round(SP0 - G - SEAT[3], 1), "inlet_centre_above_wall_top_mm": round(FLOOR + NF + _cl / 2 - Z_LID, 1), "behind_inlet": "open air over the outer wall",
        "top_mm_above_floor": round(NF + _cl + KNOB["proud"], 1), "foot_bar_to_charger_mm_at_36_40_44": [round(SEAT[0] - (n + BARREL), 1) for n in NOTCHES],
        "own_stability_N_at_plug_height": {"tips_forward_toward_the_strut": round(w_ch * _ct / 2 / z_plug, 1), "tips_along_the_rail": round(w_ch * _cw / 2 / z_plug, 1), "slides_on_tpu_mu_0.6": round(0.6 * w_ch, 1)},
        "cables": "laptop cable from the USB-C face into the rear TPU clip at y = %g (empty while the foot bar is in the rack), under the bar, up to the clip under the strut; mains cord over the outer wall and back into the rear clip at y = %g. A tug then lands on a clip, not on the charger" % (CLIP_Y[1], CLIP_Y[0]),
        "knob": dict(KNOB, status="ASSUMED, not measured", stowed="stands in the opening of the cross seam (room %.1f mm)" % (XL1 - _kx), working="points up"),
        "opening_between_bays": "kept as cut (no print time either way): stowed, the knob's relief; in use, the player's USB-C cable runs through it to the charger",
        "assumed": ["knob 10 mm proud, 20 mm across, centred on its end", "plug blocks: USB-C 12 x 7 x 35, mains 22 x 16 x 35", "the charger may stand on its end (no vent or foot there)", "the bar clips take a 3 to 6 mm cable; a flat figure-8 cord may need pressing in edgewise"],
        "tipping_at_charger_stowed_for_comparison": tip_stowed}
    for name in BALLAST:
        k = tip[name]["44"]
        print("tipping at 44 deg, ballast %-30s: back %.1f N, forward %.1f N, sideways %.1f N over the far edge and %.1f N over the handle edge; slides at %.1f N on TPU mu 0.6" % (
            name, k["backward_push_N"], k["forward_pull_N"], k["sideways_over_far_edge_N"], k["sideways_over_handle_edge_N"], k["slides_at_N"]["tpu_mu_0.6"]))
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
    w_carry = carried * 9.81e-3
    # the lid's skin behind the front hinge, over the tall coil stack (the flaw the hinge coupon was cut to show)
    probe = (FRONT_X + PLATE_GAP + 1.4, POCKETS["coil_c"]["c"][1] - 7.0)
    root_skin = round((box(probe[0] - 0.1, probe[0] + 0.1, probe[1] - 0.1, probe[1] + 0.1, 30, 50) ^ ITEMS["lid-front-l"]["m"]).volume() / 0.04, 2)
    land_depth = {}
    tray_r = ITEMS["tray-fr"]["m"] + ITEMS["tray-rr"]["m"]
    for x in M.BOLT_X:                                                    # solid PETG behind the cassette's face beside each nut trap
        p = box(HANDLE_X + x + M.NUT_AF / 2 + 0.3, HANDLE_X + x + M.NUT_AF / 2 + 0.5, FACE_Y - 20, FACE_Y, 20.0, 20.2)
        land_depth["%+g" % x] = round((p ^ tray_r).volume() / 0.04, 1)
    assert min(land_depth.values()) >= M.HOST_WALL - 0.05 and root_skin >= 2.0

    # --- The second pass: what each feature is, what it costs ---------------------------------------------------
    # 1. the laptop panel as a beam from the front hinge to the fold, the laptop's weight spread along it (the honeycomb is gone: solid plate)
    E_PETG, SANDWICH, t3 = 2000.0, 0.92, LID ** 3 / 12                    # MPa, assumed; a sliced 4.2 mm plate (1.2 skins, 20 % infill) against a solid one
    relief2d = CrossSection.batch_boolean([footprint(k, 0.6 - (GRIP if k == "charger" else 0.0)).translate(POCKETS[k]["c"]) for k in ("charger", "coil_c")], OpType.Add)
    panel2d = R2(FRONT_X + PLATE_GAP, MID_X - PLATE_GAP, 0, WIDTH) - relief2d
    xs = np.linspace(FRONT_X, MID_X, 189); q = kit.DEVICES["macbook"]["grams"] * 9.81e-3 * np.cos(np.radians(TILT)) / L1
    sag0 = 0.0
    for x in xs:
        w_all = (panel2d ^ R2(x - 0.5, x + 0.5, -1, WIDTH + 1)).area()
        u = x - FRONT_X; ei = E_PETG * t3 * SANDWICH * w_all if w_all > 1 else 1e12                      # the knuckle zones are taken as stiff
        sag0 += (q * u * (L1 - u) / 2) * (u / 2 if u < L1 / 2 else (L1 - u) / 2) / ei * (xs[1] - xs[0])
    # 2. standing on the skids on its y = 0 edge
    up = lambda zlo, zhi, y0: float(np.degrees(np.arctan2(min(com_all[2] - zlo, zhi - com_all[2]), com_all[1] + y0)))
    stand_edge = {"through_thickness_deg": round(up(EDGE, Z_LID - 0.2, SKID["proud"]), 1), "through_thickness_before_on_the_bare_edge_deg": round(up(EDGE, H - EDGE, 0.0), 1),
                  "along_length_deg": round(float(np.degrees(np.arctan2(min(com_all[0] - SKID["x"][0], SKID["x"][1] + SKID["w"] - com_all[0]), com_all[1] + SKID["proud"]))), 1),
                  "base_mm": {"through_thickness": round(Z_LID - 0.2 - EDGE, 1), "along_length": SKID["x"][1] + SKID["w"] - SKID["x"][0]},
                  "com_above_floor_mm": round(float(com_all[1] + SKID["proud"]), 1)}
    lap_over = (kit.size("macbook")[0] - WIDTH) / 2
    t44c = tip["charger"]["44"]["sideways_over_handle_edge_with_2N_cable_pull_N"]
    second = {
        "design_rule": "nothing is read through plastic or by colour: every mark is relief 0.6 mm deep in strokes of 1.2 mm or more; no magnets, no latch indicator",
        "1_laptop_panel": {"status": "honeycomb removed on the owner's word: the panel is the solid plate again, sealed over every pocket", "midspan_sag_under_laptop_mm": round(float(sag0), 2),
            "method": "simply supported beam, hinge to fold (%.0f mm), 1.55 kg x cos %g deg spread evenly, E = %g MPa (assumed), sliced plate at %.2f of solid, the 1 mm skins over the charger and the coil stack ignored. Not tested" % (L1, TILT, E_PETG, SANDWICH),
            "hinge_root": "%.1f mm over the coil stack, full %.1f mm elsewhere" % (root_skin, LID)},
        "2_skids": {"status": "done", "proud_mm": SKID["proud"], "closed_height_mm": {"before": HEIGHT, "after": ACROSS, "limit": HEIGHT_MAX}, "at_x_mm": [[x, x + SKID["w"]] for x in SKID["x"]],
            "capture": "each slides down over two PETG dovetail rails in a 0.6 mm recess of the wall with the lid open; the closed lid sits on its foot. No glue. In stand mode the rear one is held by fit alone.",
            "standing_on_edge_tip_angle": stand_edge, "thumb_notch": "there is no thumb notch on the y = 0 wall in this build; the skids stand clear of the fold and rack cuts (x 187 to 258), asserted",
            "costs": "1.8 mm of height; the wall behind each skid is 1.2 mm; the rails stand 0.6 mm proud of the wall under the skid"},
        "3_player_in_place": {"status": "done with a compromise on the buttons", "ports": "TPU end wall opened %g mm wide down to %g mm above the pocket floor; plugs lie in the first cable pocket (70 mm round), empty once its cable is in use" % (FIIO_USE["ports"], FIIO_USE["lip"]),
            "buttons": "TPU side wall opened %g mm and the PETG dam cut down to %g mm beside it; the trench to the charger is %.1f mm wide, so the buttons are pressed with a fingertip's edge or a nail, not a thumb" % (FIIO_USE["buttons"], FIIO_USE["dam_z"], CH_Y0 - (POCKETS["fiio"]["c"][1] + FY / 2)),
            "capture": "re-run: see clash_mm3.items_free_to_move_1.5mm", "to_measure": ["jack and USB-C centres from the player's corner and their height above its back", "first and last button along the long edge", "which face of the charger carries its USB ports"],
            "costs": "one of the player's two hold-down nails; 56 mm of the dam (the charger still bears on %.0f mm of it at each end)" % ((CHX + TW - FIIO_USE["buttons"]) / 2)},
        "4_tracker": {"status": "done; the card slots went with the shoulders", "tracker": dict(TRACKER, pocket="stands on edge in a TPU slot in bay c under solid lid with a bar over it; lift the lid and pinch it out, no tool",
            radio="PETG and TPU pass Bluetooth and UWB; the nearest steel is the cassette's M3 bolts about %.0f mm away - a small unknown, test it" % (FACE_Y - POCKETS["tracker"]["c"][1]))},
        "5_cable_guide": {"status": "done with a compromise: two clips across the top of the strut; the keeper at the gate is removed (it stood on an end of the charger with no port)", "clips": "two TPU clips pressed into T slots inside the back panel at (x, y) %s; closed, they hang in the free corners of the trackball bay" % (list(CABLE["at"]),),
            "why": "below those corners the panel lies 1 to 2 mm above the keyboard and the trackball when closed: no room for a clip, and clips on the outside face would stand out of the 43 mm",
            "sideways_tip_at_44deg_with_charger_and_2N_pull_N": t44c, "costs": "two T slots 3 mm deep leave 1.2 mm of panel; one small TPU design, two pieces"},
        "6_angle_numbers": {"status": "done", "where": "sunk 0.6 mm in the spine top, one digit on each flange, hard against its own notch: behind it for 36 and 40, in front of it for 44 (the lid's seam boss is behind)",
            "numerals": "seven-bar figures %g x %g mm with 1.2 mm bars: the bold typeface only reaches a 1.2 mm stroke at 7 mm, wider than a spine flange" % ANGLE_DIGIT, "costs": "the fifth spine screw moved from x = 242 to 247 to clear the 40"},
        "7_if_found_plate": {"status": "done; blank until OWNER_LINE_1 and OWNER_LINE_2 are set", "lines": [OWNER_LINE_1, OWNER_LINE_2], "plate_mm": [FOUND["x"][1] - FOUND["x"][0], FOUND["y"][1] - FOUND["y"][0], FOUND["deep"]],
            "where": "inside the back panel over the keyboard, on the left half", "letters": "DejaVu Sans Bold, %g mm high, standing in the recess flush with the face, mirrored so they read from inside" % FOUND["cap"]},
        "8_phone_slot": {"status": "not done: no room", "why": "the laptop is %.1f mm wide on a %.1f mm case: it overhangs the handle edge by %.1f mm and passes %.1f mm above the cassette, so nothing can stand there beside it; behind the fold that edge is behind the screen" % (
            kit.size("macbook")[0], ACROSS, lap_over - (HEIGHT - WIDTH), min(g["macbook_underside_above_handle_mm"] for g in stand_facts))},
        "9_nest_tags": {"status": "done; nest b by stencil", "version": NEST_VERSION, "how": "round four dropped the tags on A and C; D: letter and number raised 0.6 mm on a floor tab in a free corner; B: cut through the keyboard pocket's wall as a stencil, because that pocket fills its bay"}}
    # --- The print ledger: one row per plate --------------------------------------------------------------------
    rows = [("tray front left", ["tray-fl"], "medium", "largest PETG job; 190 x 155 footprint, 42 mm walls, no enclosure: corners may lift - brim, glue stick, draught shield"),
            ("tray rear left", ["tray-rl"], "medium", "as above; carries the rear skid rails on its outer wall"),
            ("tray front right", ["tray-fr"], "high", "204.8 mm long on a 210 mm bed (5 mm to spare, no room for a brim along x), with the land, nut traps and a wave: lay it square, brim on the y sides only, check the first layer at both ends"),
            ("tray rear right", ["tray-rr"], "medium", "nut-trap roofs bridge 2.9 mm; the wave is an upright solid prism with the latch's pocket in its end face"),
            ("laptop panel left", ["lid-front-l"], "medium", "flat plate, outside face down: a large first layer that shows - level bed, glue stick; thin 1 mm skin over the charger; the tooth pivots and pads go in afterwards"),
            ("laptop panel right", ["lid-front-r"], "medium", "as above"),
            ("back panel left", ["lid-back-l"], "low", "flat plate, 8.7 mm tall; the owner's lines are islands in a 0.6 mm recess on the top face"),
            ("back panel right", ["lid-back-r"], "low", "flat plate; two T slots open upward"),
            ("handle A: shells, links, springs, cups", ["handle-shell", "handle-link", "handle-spring-soft", "handle-spring-standard", "handle-spring-firm", "handle-cup"], "high", "the shells are 208 mm on a 210 mm bed: lay them along x, 3 mm skirt not brim; small springs and cups want a slow, cool layer"),
            ("handle B, teeth and latch: grips, teeth, lid latch", ["handle-grip", "tooth", "latch"], "low", "small parts"),
            ("nest a", ["nest-a"], "high", "Bowden TPU, 179 x 147, 21 separate wavy walls 1.3 mm thick and 30 mm tall: strings between them, dry filament"),
            ("nest b", ["nest-b"], "medium", "one loop round the keyboard, 37 mm tall at the corners"), ("nest c", ["nest-c"], "high", "194 x 82, thick sockets and solid posts: long print"), ("nest d", ["nest-d"], "low", "low walls, two 37 mm wells"),
            ("lift-out trays", ["insert-fiio", "insert-plug", "insert-cord"], "low", "three open boxes"),
            ("interleaf sheet", ["sheet"], "low", "0.6 mm perforated sheet: two layers, will string in the holes"),
            ("TPU smalls: runners, clips, pads, shoes, soles, skids, corner bumpers, cable clips, handle skin", [k for k in PRINT if PRINT[k]["mat"] == TPU and k.split("-")[0] in ("runner", "clip", "pad", "shoe", "skid", "cable", "bumper")] + ["handle-sole", "handle-skin"], "medium", "many islands: print in two or three sittings by kind to keep travel short; the 194 mm runner lies along x; the skin is a long thin shell")
            ]
    by = {f["part"]: f for f in facts_parts}; ledger_rows = []
    for name, labels, risk, why in rows:
        mat = PRINT[labels[0]]["mat"]
        hours = sum((by[k]["print_minutes_estimated_each"] * by[k]["count"] / 60) if mat == PETG else by[k]["print_hours_at_1.8mm3s"] for k in labels)
        ledger_rows.append({"plate": name, "material": mat, "parts": {k: by[k]["count"] for k in labels}, "hours": round(hours, 1), "grams": round(sum(by[k]["estimated_grams"] * by[k]["count"] for k in labels)), "risk": risk, "why": why})
    assert sorted(k for r in rows for k in r[1]) == sorted(PRINT), "a part is on no plate, or on two"
    tot = lambda mat, key: round(sum(r[key] for r in ledger_rows if r["material"] == mat), 1)
    ledger = {"rows": ledger_rows, "plates": {"before_second_pass": BEFORE["plates"], "after": len(rows), "PETG": sum(1 for r in ledger_rows if r["material"] == PETG), "TPU": sum(1 for r in ledger_rows if r["material"] == TPU)},
              "designs": {"before_second_pass": BEFORE["designs"], "after": len(PRINT)}, "pieces": {"before_second_pass": BEFORE["pieces"], "after": sum(q["count"] for q in PRINT.values())},
              "totals": {"PETG": {"hours": tot(PETG, "hours"), "grams": tot(PETG, "grams")}, "TPU": {"hours": tot(TPU, "hours"), "grams": tot(TPU, "grams")}},
              "longest_single_part": max(({"part": f["part"], "hours": round(f["print_minutes_estimated_each"] / 60, 1)} for f in facts_parts if "print_minutes_estimated_each" in f), key=lambda q: q["hours"]),
              "method": "not sliced. PETG: shell volume (1.2 mm of every surface) plus 20 % infill, at 70 % of 6 mm3/s; TPU: volume at 1.8 mm3/s. Grams as sliced are estimates (fill factors).",
              "riskiest": ["tray front right: 204.8 mm on the 210 mm bed - de-risked by keeping it under the limit with 5 mm spare, floor-down with no supports, 45 degree haunches under every roof, and by cutting its land as coupon 8 first",
                           "nests a and c in Bowden TPU - de-risked by whole-loop 1.2 mm walls, tie bars on the floor, nothing needing retraction inside a wall, and coupon 5 (two pockets) before the full nests",
                           "handle shells: 208 mm on the 210 mm bed with the detent and pivot geometry - de-risked by coupon 8, which is the handle's first print with every spring strength"],
              "rules_checked": {"supports": "none on any part", **({"longest_bridge_mm": 12.0, "longest_bridge_is": "the 12 mm access channel of a lid seam screw, teardrop roofed"} if kit.TEARDROP_HOLES else
                                   {"longest_bridge_mm": round(float(M.BAR_T - M.R_UNDER * np.sqrt(2)), 1),
                                    "longest_bridge_is": "the web of the handle's TPU skin, which now prints upside down as a long arch; in PETG the longest are the %.1f mm flat roofs over the handle's sunk screw heads (nut-slot roofs %.1f, runner and pad channels %.1f)" % (2 * M3["cbore_r"], M3["slot_w"], KEEL["roof"]),
                                    "horizontal_round_holes": {"shape": "plain circles, no teardrop roofs (kit.TEARDROP_HOLES = False)", "largest_mm": 2 * M3["cbore_r"],
                                                               "largest_is": "the head counterbore of every seam screw, and the same bore run on as the 12 mm access tunnel of the lid seam and tooth pivot screws",
                                                               "others_mm": {"M3 clearance bores": 2 * M3["bore"], "hinge and rack pin bores": "as before, always round"}}}), "thinnest_wall_mm": 1.2, "relief": "0.6 mm deep, strokes 1.2 mm or more (asserted per glyph)",
                                "least_moving_clearance_mm": LID_GAP, "press_fits": "TPU into PETG, line to line or 0.25 mm beads"}}
    print("second pass: laptop panel solid again, sag %.2f mm" % sag0)
    print("             standing on the skids: %s; closed %g x %.1f x %g; 2 N cable pull at 44 deg: %s" % (stand_edge, LENGTH, ACROSS, CLOSED[2], t44c))
    print("print ledger: %d plates (%d before the second pass), %d designs, %d pieces; PETG %.1f h %d g, TPU %.1f h %d g; longest single part %s" % (
        len(rows), BEFORE["plates"], len(PRINT), ledger["pieces"]["after"], tot(PETG, "hours"), tot(PETG, "grams"), tot(TPU, "hours"), tot(TPU, "grams"), ledger["longest_single_part"]))
    for r in ledger_rows:
        print("   %-70s %-4s %5.1f h %4d g  %s" % (r["plate"][:70], r["material"], r["hours"], r["grams"], r["risk"]))

    # --- Durability: what was thickened, and what a knock on the handle puts into the land. Reasoned from sections; nothing here is a drop test.
    knock = 100.0; rows_z = sorted(set(M.BOLT_Z)); arm2 = sum(4 * z * z for z in rows_z)
    lever = {"bar_out": M.SILL + M.RISE + M.GRIP_TALL / 2, "bar_stowed": M.BAND}
    bolt = {k: round(knock * h * max(rows_z) / arm2, 1) for k, h in lever.items()}
    assert knock == M.KNOCK; kn = M.knocks["knock_%.0fN_shared" % knock]; kn_old = M.knocks["the_plain_%gx%g_link_by_the_same_rule" % (M.LINK_W, M.LINK_T)]["shared"]["stress"]
    chx, chy = dims("charger"); skin_coil = H - min(H - SKIN, top_z("coil_c") + COIL_PLAY)
    durability = {
        "status": "sections chosen from the geometry; no impact analysis and no drop test exists. Designed for PETG.",
        "1_corner_drop": {"junction_fillet_mm": JUNCTION, "where": "a 45 degree fillet round the foot of every wall of all four bays (floor 1.2 to wall 1.8 was a square corner), left out under each device and under the charger's working seat",
                          "corner_posts_mm": GUSSET, "corner_posts_are": "a triangular post, floor to lid, inside each outer corner of the tray; its legs are as long as the gear in that corner allows (the rear low corner is the charger's working seat)",
                          "walls_and_floor": "outer wall %g and floor %g are not thickened: every pocket is cut against them" % (WALL, FLOOR),
                          "height_stack": "charger %.1f + floor under it %.1f + lid skin %.1f = %.1f = the PETG height; with feet %.1f and pads %.1f that is the bag's %.0f. Under and over the charger nothing can grow. Elsewhere the floor could only grow by lifting a nest, and every nest is cut to its bay." % (kit.size("charger")[2], FLOOR - 0.2, SKIN, H, FOOT, PAD, kit.size("bag")[2])},
        "2_bumpers": {"corners": "a TPU keel strip %g mm long up each of the four corners, on the diagonal, in the keel channel proven principle (KEEL); it stands %.1f mm proud of the round corner" % (BUMPER["long"], BUMPER["proud"] - BUMPER["seat"]),
                      "room": "a %g mm corner radius leaves %.1f mm on the diagonal inside the case's own length and width; the bumper stands in that, so the closed size does not change" % (CORNER, CORNER * (np.sqrt(2) - 1)),
                      "petg_round_channels_mm": BUMPER_WALL, "z_mm": [BUMPER["z0"], BUMPER["z0"] + BUMPER["long"]],
                      "edges": {"y0_edge": "the two skids, 1.8 mm proud (unchanged)", "up_edge": "the handle cassette and its two waves stand 21.2 mm proud of it; a skid there would never touch",
                                "front_and_rear_ends": "none: the case is exactly as long as the bag (%g mm), so nothing can stand proud of the ends except in the corners" % LENGTH,
                                "top_and_bottom_faces": "runners and pads, 0.3 mm proud (unchanged); the thickness is at the bag's %g mm" % kit.size("bag")[2]}},
        "3_handle": {"sideways_knock_N": knock, "lever_from_the_mounting_face_mm": {k: round(v, 1) for k, v in lever.items()},
                     "worst_bolt_tension_N": bolt, "how": "the cassette rocks on one edge of its mounting face; eight M3 in two rows %s mm from that edge share the moment in proportion to their distance" % rows_z,
                     "land": "each nut bears on about 17 mm2 of PETG behind 4.9 mm of land: tens of N against several hundred. The land and bolts are not the weak point.",
                     "links": "bar out, %.0f N sideways on the grip's top edge: %.1f MPa of flatwise bending in each link (the plain %g x %g plate it replaces: %.1f by the same rule; PETG yields near 45 to 50). The link keeps its %g x %g section at the pin, is %.1f thick at the foot and %.1f between, and swells to %.1f wide where the boss ends (maniglia.py: knock(), asserted)" % (
                         knock, kn["link_flatwise_bending_MPa"]["stress"], M.LINK_W, M.LINK_T, kn_old, M.LINK_W, M.LINK_T, M.LINK_T + M.BOSS, M.LINK_T + M.RIB, M.LINK_W + M.BELLY),
                     "weak_point": "now the grip's own prongs (one flange of one half, from the solid middle to the pin): %.1f MPa in the same knock, a margin of %.1f on the 25 MPa allowable; the link has %.1f. Everything behind them (pocket edge, pivot screw, nut, head) has as much or more: %s" % (
                         kn["grip_prong_bending_MPa"]["stress"], kn["grip_prong_bending_MPa"]["safety_factor"], kn["link_flatwise_bending_MPa"]["safety_factor"],
                         {k: v["safety_factor"] for k, v in kn.items() if isinstance(v, dict) and k not in ("link_flatwise_bending_MPa", "grip_prong_bending_MPa")}),
                     "one_link_takes_it_all": "a knock on one end of the bar puts up to twice that on one link and one prong: both then sit at the allowable (margin %.1f), about half of yield in PETG" % M.knocks["knock_%.0fN_all_on_one_link" % knock]["governing_safety_factor"],
                     "end_knock": "along the case a knock on the cassette's end goes into the four keys (each %g x %g mm of bearing), long before the %g mm gap to the ramp closes" % (M.KEY_H, H, RAMP["gap"]),
                     "ramps": "solid waves (they were tubes with 1.8 mm walls, then 45 degree prisms): they are bag-lining ramps and an exposed corner; the rear one carries the latch's pocket at its thick end"},
        "4_lid_skins": {"over_the_coil_stack_mm": {"before": SKIN, "after": round(skin_coil, 2), "why": "the stack is %.1f high; the skin was cut %.1f thin over it. The coils are estimates: play over them is now %.1f mm, it was %.1f" % (top_z("coil_c"), SKIN, COIL_PLAY, H - SKIN - top_z("coil_c"))},
                        "over_the_charger_mm": {"before": SKIN, "after": SKIN, "window_mm": [round(chx, 1), round(chy, 1)], "why": "the height stack is closed; no rib or dome fits inside it (the laptop lies on the outside 0.3 mm above, the charger fills the inside)",
                                                "in_the_bag": "the charger stands %.1f mm under the skin, so a blow on the skin lands on the charger, not on a span" % (H - SKIN - top_z("charger")),
                                                "cure": "a skin of 2 mm needs a case 1 mm thicker than the bag's cap"}},
        "5_hinge": {"root_over_the_coil_stack_mm": round(H - top_z("coil_c") - ROOT_PLAY, 1), "panel_behind_the_root_mm": {"before": SKIN, "after": round(skin_coil, 2)},
                    "pin": "1.75 mm filament, unchanged: an M3 screw is at most 30 mm long against a %g mm hinge line, so steel would mean several short pins and re-bored knuckles, which the passed hinge coupon does not justify. Use a PETG offcut for the pin whatever the case is printed in." % WIDTH},
        "6_closure": dict(catch_facts, what="scatto: one PETG hook spring standing in the rear wave against the cassette's end; its nose lies in a notch of the back panel's edge over a lip raked %g degrees" % LATCH["rake"],
                          why_it_stays="the lip's rake is steeper than the angle at which a lifting lid would unroll the hook, so a pull on the lid draws the nose in; nothing of it stands proud of the wave or the lid, and a flat thing sliding over it has nothing to push",
                          shut_sign="the nose is cammed back %.1f mm by the lid's edge and snaps home against the wave: heard and felt" % LATCH["reach"],
                          one_hand="fingertip in the cap's hollow, thumb on the wave's outer face: pinch %.1f mm, lift the lid's edge with the next finger. The lid does not spring up by itself." % (LATCH["reach"] + 0.4),
                          hardware="none: it slides into the wave's end face and the cassette shuts it in",
                          points="one sprung point, 50 to 62 mm ahead of the foot bar on the handle edge, plus the two TPU clips round the foot bar at the rear corners; a second sprung point would need a second hand or a linkage across the case",
                          unproven="the spring, the rake and the bridged lip are drawn, not printed: coupon 11"),
        "brittle_material_flags": ["handle springs: 1.5 % bending strain at full lift was drawn for PETG; silk PLA may crack there. Print the springs in PETG.",
                                   "hinge pin: use a PETG offcut, not silk PLA filament", "the latch's beam bends in the plane of its layers at %.2f %% strain when drawn back; print it in PETG, not silk PLA" % catch_facts["bending_strain_percent"],
                                   "the 1 mm skin over the charger and the 1.2 mm floor are the thin sheets a brittle print will crack first"],
        "ranked_remaining_risks": ["1 handle links with the bar out, knocked sideways (see 3)", "2 the 1 mm lid skin over the charger with the charger taken out", "3 flat drop on a face: four tray quadrants hang on one row of M3 at z = 14 and a tongue; the seams are passed for fit, not for impact",
                                   "4 the far rear corner of the lid (one latch only, on the handle edge: the low edge has 1.8 mm of room and is held by its TPU clip alone)", "5 silk PLA anywhere a part flexes: springs, cable-clip slots, nut-slot roofs"]}
    facts = {"name": "Compasso", "round": 3, "slug": NAME, "closed_size_mm": [LENGTH, round(ACROSS, 1), round(CLOSED[2], 1)], "bag_mm": list(kit.size("bag")),
             "envelope": {"length_and_thickness_within_bag": True, "height_mm": round(ACROSS, 1), "height_limit_mm": HEIGHT_MAX,
                          "height_limit_rests_on": "the owner's statement that a taller case is fine the way the bag closes; the measured compartment is 254 mm tall, so the crest stands %.1f mm above it" % (ACROSS - 254.0),
                          "height_stack_mm": {"skids": SKID["proud"], "lid and tray": WIDTH, "lid edge to cassette face": LID_GAP, "handle band": M.BAND}, "bar_top_when_out_mm": round(ACROSS + M.RISE, 1)},
             "height_stack_mm": {"feet_proud": FOOT, "petg": H, "laptop_pads_proud": PAD},
             "tpu_attachment": keel_facts(float(w_carry)),
             "parts": facts_parts,
             "weight_g": {"printed_solid_upper_bound": round(w_solid), "printed_estimated": round(w_est), "fill_factors": FILL, "hardware": round(hw_case), "handle_printed": round(w_handle - hw_handle),
                          "handle_hardware": round(hw_handle), "gear": w_gear, "carried_total": round(carried)},
             "print_time": {"petg_hours": round(petg_min / 60, 1), "tpu_hours": round(tpu_hours, 1), "method": "not sliced. PETG: shell volume (1.2 mm of every surface) plus 20 % infill, at 70 % of 6 mm3/s; TPU: volume at 1.8 mm3/s"},
             "hardware": {"screws": {("M3x%d" % k): {"used": used[k], "in_stock": STOCK[k], "case": used_case.get(k, 0), "handle": used[k] - used_case.get(k, 0)} for k in sorted(used)},
                          "by_use": {w: sum(1 for h in HARDWARE if h[0] == "screw" and h[4] == w) for w in sorted(set(h[4] for h in HARDWARE))} | {"handle: " + k: v for k, v in M.facts["hardware"].items() if k != "total"},
                          "nuts": {"used": nuts, "in_stock": 150}, "lock_washers": M.facts["hardware"]["total"]["M3 lock washer"], "flat_washers": 0, "counterbore_mm": [2 * M3["cbore_r"], M3["cbore_h"]],
                          "filament_pins_1.75mm": ["front hinge, about 240 mm", "lid fold, about 240 mm"], "magnets": 0},
             "counts": {"petg_designs": sum(1 for q in PRINT.values() if q["mat"] == PETG), "tpu_designs": sum(1 for q in PRINT.values() if q["mat"] == TPU),
                        "pieces": sum(q["count"] for q in PRINT.values()), "structural_minimum": "8 PETG shells: 345 x 245 does not fit 210 x 210, so tray and each lid panel are split once each way or once across"},
             "tpu": {"volume_cm3": round(tpu_mm3 / 1000, 1), "print_hours_at_1.8mm3s": round(tpu_hours, 1), "budget_hours": 12},
             "stand": {"drawn_tilt_deg": TILT, "positions": stand_facts, "assumed": {"hinge_above_underside_mm": HINGE_UP, "base_thickness_mm": BASE_T, "push_point_above_hinge_mm": SCREEN},
                       "stays_in_the_case": {k: POCKETS[k]["holds"] for k in STAYS},
                       "note": "With the charger plugged in the mains cord and one USB-C cable are in use, so the honest ballast is the charger alone; the other sets are listed for comparison."},
             "tipping": {"by_ballast_then_tilt": tip, "meets_8N_all_directions_at_44deg_with_charger": MEETS_8N,
                         "pivots": "outermost TPU on each side: front runner, rear clips, the runner ends at y = %g (far edge, the user's right) and the handle's soles at y = %.1f (the user's left)" % (Y_FAR, Y_HANDLE),
                         "friction_assumed": {"tpu_on_smooth_table": "0.6 to 0.8 (assumption, not measured)", "bare_petg": MU_PETG}},
             "laptop_on_panel": {"pitches_off_without_teeth_at_N": round(float(pitch_free), 1), "pull_per_tooth_at_8N_poke_N": round(float(tooth_pull), 1), "tpu_lip_shear_MPa": round(float(lip_mpa), 2),
                                 "slide_load_on_teeth_N": round(float(slide_on_teeth), 1), "lid_skin_behind_front_hinge_over_coil_stack_mm": root_skin},
             "handle": {"module": "modules/maniglia (its own facts.json holds the mechanism, loads and detent)", "middle_x_mm": HANDLE_X, "mounting_face_y_mm": FACE_Y, "thickness_mm": M.CASE_T, "soles_proud_mm": M.SOLE_PROUD,
                        "finger_opening_mm": M.facts["finger_opening_mm"], "carried_N": round(float(w_carry), 1), "static_design_load_N": M.STATIC,
                        "loaded_com_xyz_mm": [round(float(v), 1) for v in com_all], "grip_xy_mm": [HANDLE_X, round(GRIP_Y, 1)], "hang_angle_deg": round(hang_deg, 2), "com_from_grip_centre_mm": round(hang_off, 1),
                        "hang_angle_if_on_the_seam_deg": round(hang_on_seam, 1), "lean_across_thickness_deg": round(lean, 2), "sign": "+ means the rear end (x = LENGTH) hangs low",
                        "nut_traps": {"bottom_entered_x_mm": [HANDLE_X + x for x, z in zip(M.BOLT_X, M.BOLT_Z) if z < M.ZM], "top_entered_under_the_lid_x_mm": [HANDLE_X + x for x, z in zip(M.BOLT_X, M.BOLT_Z) if z > M.ZM]},
                        "solid_PETG_behind_face_at_each_bolt_mm": land_depth, "land_mm": {"deep": M.HOST_WALL, "from_x": LAND_X0, "to_x": LAND_X1, "ordinary_wall_from_there_to_x": HANDLE_X + M.CAS_X},
                        "splice": splice, "flat_on_table_slides_at_N": {"tpu_mu_0.6": round(0.6 * w_carry, 1), "bare_petg": round(MU_PETG * w_carry, 1)}},
             "cassette_ends": {"finish": "Onda: a solid wave on the tray at each end, %g mm long, full height, %g mm off the cassette's end; its line has no slope and no curvature where it leaves the wall or meets the cassette, and is %.0f degrees at its steepest" % (RAMP["run"], RAMP["gap"], np.degrees(np.arctan(1.875 * (HEIGHT - WIDTH) / RAMP["run"]))),
                               "front_x_mm": [round(HANDLE_X - M.CAS_X - RAMP["gap"] - RAMP["run"], 1), HANDLE_X - M.CAS_X - RAMP["gap"]],
                               "rear_x_mm": [HANDLE_X + M.CAS_X + RAMP["gap"], round(HANDLE_X + M.CAS_X + RAMP["gap"] + RAMP["run"], 1)], "cassette_stands_proud_mm": M.BAND,
                               "worse_without_shoulders": "the cassette's long face and its grip are no longer flanked: a knock on the up edge lands on the shells; the up edge outside the land is the ordinary %g mm wall again" % WALL},
             "charger_in_use": charger_facts, "durability": durability, "second_pass": second, "print_ledger": ledger, "assembly_order": ASSEMBLY,
             "clash_mm3": clash,
             "cable_nests": dict(CABLE_FACTS, note="nests a, c, d and the three inserts come from cable_nests.py; 'pockets' below is the round-three layout the PETG was cut for"),
             "pockets": {k: {"holds": p["holds"], "bay": p["bay"], "centre": [round(p["c"][0], 1), round(p["c"][1], 1)], "top_z": round(float(top_z(k)), 1),
                             "room_above_mm": round(float((H - SKIN if p.get("relief") else Z_LID) - top_z(k)), 1)} for k, p in POCKETS.items()},
             "pockets_sized_from_estimates": ESTIMATES}
    json.dump(facts, open(os.path.join(HERE, "facts.json"), "w"), indent=1)

    # --- Sheet ------------------------------------------------------------------------------------------
    if "--no-render" not in sys.argv:
        import trimesh
        T = trimesh.transformations
        LOOK = {PETG: (render.PETG, 0.25), TPU: (render.TPU, 0.12), STEEL: (np.array([0.62, 0.63, 0.66]), 0.6), "device": (render.DEVICE, 0.15), "ball": (render.ACCENT, 0.5), "mac": (render.ALUMINIUM, 0.35),
                "light": (np.clip(render.PETG * 1.45, 0, 1), 0.3), "dark": (render.PETG * 0.72, 0.2), "hand": (np.array([0.80, 0.62, 0.50]), 0.1)}
        H_LOOK = {k: "light" for k in ("link-l", "link-r", "cups-l", "cups-r", "spring-l", "spring-r")}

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

        def groups(parts, hw=(), hd=STOWED, gear=(), mac=(), clip_box=None):
            cut = (lambda m: m ^ clip_box) if clip_box is not None else (lambda m: m)
            g = {look: [] for look in LOOK}
            for k, m in parts.items():
                g[ITEMS[k]["mat"]].append(cut(m))
            g[STEEL] += [cut(m) for _, m, _ in hw]
            for k, v in (hd or {}).items():
                g[H_LOOK.get(k, v["mat"])].append(cut(v["m"]))
            g["device"] += [cut(m) for n, _, m in gear if n != "ball"]
            g["ball"] += [cut(m) for n, _, m in gear if n == "ball"]
            g["mac"] += list(mac)
            return g

        pc, hc = posed("closed"); po, ho = posed("swing", open_deg); ps, hs = posed("stand", TILT)
        stays = [d if d[1] != "charger" else (d[0], d[1], CW["body"] + CW["knob"]) for d in DEV if d[1] in STAYS]      # in use: the charger in its working seat
        flip = np.array([[1, 0, 0, 0], [0, -1, 0, HEIGHT], [0, 0, -1, H + PAD + 0.01], [0, 0, 0, 1.0]])
        racks = {k: [] for k in LOOK}
        for tilt in TILTS:
            p, h = posed("stand", tilt)
            keep = p if tilt == TILT else {k: m for k, m in p.items() if k.startswith("lid")}
            g = groups(keep, h if tilt == TILT else [], STOWED if tilt == TILT else None)
            for k in g:
                racks[k] += g[k]
        racks["mac"] = macbook(TILT, True)
        # close-up: the T of the spine and the right cross seam (nests lifted out), and one tooth up, one down, on a piece of panel
        tray_only = {k: m for k, m in pc.items() if k.startswith("tray")}
        seam = groups(tray_only, [h for h in hc if h[2] in ("spine", "cross seam")], None, clip_box=box(150, 262, 126, 244, -1, SCREW_Z))          # sectioned on the screw axes
        near = box(-5, 60, TOOTH_Y[0] - 40, TOOTH_Y[0] + 40, 20, 80)
        up = {k: m for k, m in posed("stand", 0.0)[0].items() if k in ("lid-front-l", "tooth-1", "shoe-1", "pad-1")}
        dn = {k: m for k, m in pc.items() if k in ("lid-front-l", "tooth-1", "shoe-1", "pad-1")}
        pv = [h for h in posed("stand", 0.0)[1] if h[2] == "tooth pivot"]
        closeup = scene(seam, move=T.translation_matrix([-150, -126, 0]))
        closeup += scene(groups(up, pv, None, clip_box=near), move=T.translation_matrix([125, -TOOTH_Y[0] + 40, -20]))
        closeup += scene(groups(dn, pv, None, clip_box=near), move=T.translation_matrix([200, -TOOTH_Y[0] + 40, -20]))
        # the handle's story: out with four fingers in it; hanging on a plumb line; the land opened
        hand = box(-44, 44, M.SILL + 3.0, M.SILL + 25.0, M.ZM - 30, M.ZM + 30).translate(PLACE)
        out_g = groups(pc, [], OUT); out_g["hand"] = [hand ^ box(-1, 400, 0, 400, -FOOT, 99)]
        hung = T.translation_matrix([0, 0, 60]) @ T.rotation_matrix(np.radians(hang_deg), [0, 1, 0], [HANDLE_X, 0, GRIP_Y]) @ T.rotation_matrix(np.pi / 2, [1, 0, 0])
        hang_g = groups(pc, [], OUT); hang_g["hand"] = [hand]
        hang_g["dark"] = [Manifold.cylinder(GRIP_Y - com_all[1] + 30, 0.7, 0.7, 12).rotate([-90, 0, 0]).translate([HANDLE_X, com_all[1] - 30, H + PAD + 1.5])]
        hang_g["ball"] = [Manifold.sphere(5.0, 32).translate([com_all[0], com_all[1], H + PAD + 1.5])]
        cutb = box(LAND_X0 - 24, HANDLE_X + M.CAS_X + 24, LAND_Y - 12, HEIGHT + 1, -1, H + 1) - box(HANDLE_X, HANDLE_X + 80, FACE_Y - 3.6, 400, -1, 99)      # right of the middle the land is cut through its nut traps
        lift = [0, 14, 62]; in_host = box(-200, 200, -20, -2.35, -5, 50).translate(PLACE)
        land_g = {PETG: [pc["tray-fr"] ^ cutb] + [v["m"].translate(lift) for k, v in STOWED.items() if v["mat"] == PETG and k not in H_LOOK], "dark": [pc["tray-rr"] ^ cutb],
                  TPU: [v["m"].translate(lift) for v in STOWED.values() if v["mat"] == TPU],
                  STEEL: [STOWED["bolts"]["m"] ^ in_host, (STOWED["bolts"]["m"] - in_host).translate(lift)] + [v["m"].translate(lift) for k, v in STOWED.items() if v["mat"] == STEEL and k != "bolts"]}
        # the second pass: the panel from below, the case on its skids, the player in use, the crest's small things, the cable's way down
        ball = lambda pt, r=1.9: Manifold.sphere(r, 16).translate(list(pt))
        wire = lambda pts, r=1.9: union([Manifold.batch_hull([ball(a, r), ball(b, r)]) for a, b in zip(pts[:-1], pts[1:])])
        fxc, fyc = POCKETS["fiio"]["c"]; zf = base_z("fiio") + kit.size("fiio")[2] / 2
        use_box = box(-1, XL1 + 1, -3, SP0 + 2, -1, H + 1)
        in_use = groups({k: m for k, m in pc.items() if k in ("tray-fl", "tray-rl", "nest-a", "skid-1")}, [], None, [d for d in DEV if d[1] == "fiio"], clip_box=use_box)
        in_use["dark"] = [cylx(3.2, X2 - 15, X2 - 0.4).translate([0, fyc - 9, zf]), box(X2 - 13, X2 - 0.4, fyc + 4, fyc + 14, zf - 3, zf + 3),
                          wire([(X2 - 15, fyc - 9, zf), (52, 20, 8), (30, 30, 6), (22, 50, 5), (30, 64, 5)], 1.3),
                          wire([(X2 - 13, fyc + 9, zf), (60, 48, 9), (62, 62, 16), (70, 84, 22), (100, 96, 14), (XL0 - 6, 100, 16), (XL1 + 8, 100, 14)])]
        crest_box = box(-1, MID_X + 4, 196, HEIGHT + 30, -1, H + 1)
        crest_g = groups({k: m for k, m in pc.items() if k.startswith(("tray", "nest-c"))}, [], STOWED, [d for d in DEV if d[1] in ("tracker", "legs", "coil_b")], clip_box=crest_box)
        mvs = mover("stand", TILT); pt = lambda f, q: (lambda b: [(b[0] + b[3]) / 2, (b[1] + b[4]) / 2, (b[2] + b[5]) / 2])(f(ball(q, 0.5)).bounding_box())
        port = pt(mvs["front"], (FRONT_X + S0 + MAC_Y - 14, WIDTH / 2 + kit.size("macbook")[0] / 2, H + PAD + 5))
        zc = Z_LID - CABLE["flange"][1] - CABLE["wall"] - CABLE["bore"] / 2
        c1, c2 = [pt(mvs["back"], (x, y, zc)) for x, y in CABLE["at"]]
        usb_end = [SEAT[1] - 8.0, SEAT[3] + PLUG["usb"][2], FLOOR + NF + _cl * 0.6]; clip_top = lambda i: [BAR_X, CLIP_Y[i], AXIS_Z + FOOT]
        guide = groups(ps, hs, STOWED, stays, macbook(TILT, True)); guide["dark"] = [CW["usb"], CW["mains"]]
        guide["ball"] = [wire([usb_end, [usb_end[0] + 6, 200, 46], clip_top(1), [300, CLIP_Y[1] - 4, 22], [248, 226, 16], [c1[0] + 10, c1[1], c1[2] - 20], c1, [c1[0], c1[1] + 22, c1[2] + 6], [port[0], port[1] + 12, port[2] - 6], port]),
                         wire([[CW["com"][0], SEAT[2] - PLUG["mains"][2], CW["com"][2]], [334, -30, 50], clip_top(0), [372, CLIP_Y[0], 10], [400, 30, -FOOT + 2]], 2.4)]
        layout, x, y, rowh = {PETG: [], TPU: []}, 0.0, 0.0, 0.0
        order = sorted(PRINT, key=lambda k: (PRINT[k]["mat"] != PETG, -PRINT[k]["m"].bounding_box()[3]))
        for label in order:
            pr = PRINT[label]
            for _ in range(pr["count"]):
                b = pr["m"].bounding_box()
                if x + b[3] > 900:
                    x, y, rowh = 0.0, y - rowh - 14, 0.0
                layout[pr["mat"]].append(pr["m"].translate([x - b[0], y - b[4], 0])); x += b[3] - b[0] + 12; rowh = max(rowh, b[4] - b[1])
        g40 = stand_facts[TILTS.index(TILT)]
        render.sheet(os.path.join(HERE, NAME + ".png"),
                     "Compasso, round three: %g x %.1f x %g closed" % (LENGTH, ACROSS, CLOSED[2]),
                     [("Closed, up edge toward you: handle stowed, a wave at each end", scene(groups(pc)), 68, 22),
                      ("Handle out, four fingers in it (block 88 x 22)", scene(out_g), 68, 22),
                      ("The edge it rides on: two TPU skids on dovetail rails", scene(groups(pc)), -108, 14),
                      ("Underside: TPU runners, clips, and the handle's four soles", scene(groups(pc), lift=0.0, move=flip), -60, 40),
                      ("Open and packed, from above", scene(groups(po, ho, STOWED, DEV)), -90, 89.9),
                      ("Open and packed", scene(groups(po, ho, STOWED, DEV)), -55, 38),
                      ("Hanging from the grip: %.1f deg off level" % abs(hang_deg), scene(hang_g, move=hung), -90, 4),
                      ("Handle lifted off: keys, bores, nuts in their traps", scene(land_g), 80, 24),
                      ("Stand with the MacBook Pro 14, from the user's side", scene(groups(ps, hs, STOWED, stays, macbook(TILT, True))), -152, 18),
                      ("Stand from the side: rack at %s deg" % "/".join("%d" % t for t in TILTS), scene(racks), -90, 0),
                      ("Stand from behind: the charger moved to the keyboard bay", scene(groups(ps, hs, STOWED, stays, macbook(TILT, True))), 35, 30),
                      ("Charger in use, on end in bay b: cables (red) held in the two rear clips", scene(guide), -28, 30),
                      ("M3 seams cut open; the tooth, up and stowed", closeup, -70, 50),
                      ("Player in use: charger gone to bay b, its cable through the opening", scene(in_use), -100, 62),
                      ("Up edge opened: tracker on edge under the lid, land, front ramp", scene(crest_g), 108, 50),
                      ("Printed parts, as they lie on the bed", scene(layout, lift=0.0), -75, 52)], columns=4, pixel=0.42)
    print("done")


if __name__ == "__main__":
    main()
