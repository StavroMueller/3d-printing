"""Compasso (the compass), round three - a Corredo concept.

One idea: the lid is a compass. Two panels on filament-pin hinges; lift the fold and the lid stands as an
A-frame whose foot bar drops into a rack on the case, and the case stays flat on the desk as the foot,
with the charger left in it as ballast. Round two: M3 clamped seams, captive hold-down teeth, TPU nests,
TPU feet and pads. Round three: the up edge is a crest - the Maniglia swing handle (modules/maniglia) inlaid over
the centre of mass, a shoulder either side with tills for dongles.  Run:  cd corredo && python3 -I concepts/compasso/compasso.py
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
# are read from it, never retyped. The lid stays WIDTH wide; the tray grows a crest beside it.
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
# the taller outline: the tray is cut from it (square against the cassette), the lid keeps WIDTH but loses its two rounded corners on the up edge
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
SPINE_X = (14.0, 66.0, 124.0, 178.0, 247.0, 296.0, 331.0)   # the fifth stands clear of the angle number behind the 40 degree notch
XSEAM_L_Y, XSEAM_R_Y = (10.0, 36.0, 62.0, 141.5), (168.0, 202.0, 236.0)
GATE = (68.0, 135.0, 10.0)                     # cable gate from the charger into the (empty) keyboard bay: y0, y1, sill z
LIDBOSS_X = {"front": (30.0, 96.0, 162.0), "back": (220.0, 272.0, 318.0)}
BOSS_Z = H - SKIN - M3["cbore_r"]              # screw axis in a lid boss / tooth cheek: the head just clears the skin
BOSS_LO = BOSS_Z - 4.6
TOOTH_X, TOOTH_Y, TOOTH_L, TOOTH_W = 15.5, (WIDTH / 2 - 82.0, WIDTH / 2 + 82.0), 21.0, 13.6
TOOTH_UP, TOOTH_DN = H - BOSS_Z, 3.1           # tooth body above / below its pivot when stowed
LIP_U, LIP_T, LIP_REACH, SHOE_T = TOOTH_UP + PAD + BASE_T + 0.3, 2.0, 2.0, 1.2
CLIP_Y, CLIP_W, CLIP_R = (13.0, WIDTH - 13.0), 10.0, 4.0
# TPU on the outside: runners pressed into the underside where the stand's reactions land, pads on the laptop panel, dongle parks in the crest
RUN_W, RUN_T, RUN_IN = 4.4, 0.5 + FOOT, 0.5     # runner width, thickness, recess depth
STEM = dict(r=1.4, hole=1.5, top=4.3, bulb=1.9, room=2.05)
RUNNERS = {  # name: (axis, fixed coordinate, from, to)
    "runner-front-l": ("y", 3.5, 6.0, YS - 1.0), "runner-front-r": ("y", 3.5, YS + 1.0, WIDTH - 6.0),
    "runner-spine-f": ("x", YS + SP_N / 2, 10.0, XRS - 1.0), "runner-spine-r": ("x", YS + SP_N / 2, XRS + 1.0, 335.0),
    "runner-cross-l": ("y", XL + XS_N / 2, 5.0, SP0 - 2.0), "runner-cross-r": ("y", XRS + XS_N / 2, SP1 + 2.0, WIDTH - 5.0),
    "runner-rear-l": ("y", 341.6, 23.0, YS - 1.0), "runner-rear-r": ("y", 341.6, YS + 1.0, WIDTH - 23.0)}
PADS = [(58.0, TOOTH_Y[0]), (58.0, TOOTH_Y[1]), (106.0, 22.0), (106.0, WIDTH - 22.0), (152.0, 22.0), (152.0, WIDTH - 22.0)]
PAD_R = 4.5
# The grip: the case rides in the bag on its y = 0 edge (keyboard and charger low); the up edge carries the Maniglia cassette.
# Either side of the cassette the crest is a shoulder with two tills: open-topped cells, each with a TPU park whose slots hold
# two dongles by their plugs.
TILL = dict(w=24.0, wall=2.4, inset=6.1, floor=1.8, skin=2.4, haunch=5.0)
_t0 = M.CAS_X + 0.5 + TILL["inset"]; _tp = TILL["w"] + TILL["wall"]
TILL_X = [HANDLE_X - _t0 - _tp - TILL["w"], HANDLE_X - _t0 - TILL["w"], HANDLE_X + _t0, HANDLE_X + _t0 + _tp]      # low-x wall of each cell
TILL_KIND = ("c", "a", "a", "c")
USB = {"a": dict(plug=(12.0, 4.5, 11.75), grip=-0.3, head=(14.5, 6.5, 6.5)),       # plug shells from the USB standard, typed from memory: CHECK.
       "c": dict(plug=(8.25, 2.4, 6.65), grip=-0.15, head=(12.0, 6.0, 10.0))}      # heads are placeholders for the picture
PARK_FLOOR = 1.0
BAR_Y1, NOTCH_Y1 = LAND_Y + 1.8, LAND_Y + 2.1   # the foot bar stops short of the cassette's nut traps; its last seat is the inner 2.1 mm of the land
HEEL = 6.0                                      # the lid's corner beside the short bar end belongs to the tray: a post of the rear shoulder
ROOT, ROOT_PLAY = 5.5, 0.1                      # lid relief over the tall coil stack: this far behind the front hinge the skin stays thick

# --- TPU parts that press into the PETG: runners, pads, clips, dongle parks -------------------------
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

CARD = dict(size=(15.0, 11.0, 1.0), slot=1.4, grip=-0.2, x=4.2)     # microSD; two slots in each USB-A park, beside the plugs
PARK_WALL = 1.2

def till(x0, kind=None, cards=False):
    """A cell in the shoulder, open toward +y. Its roof leans in at 45 degrees so only %g mm is bridged. kind None: the cutter;
    'a' or 'c': the TPU park that presses into its bottom - a floor, a wall round the cell and a sleeve round each slot, all in whole
    loops. Two slots grip a dongle by its plug; the 'a' park also takes two microSD cards on edge. cards=True: the cards themselves."""
    t = TILL; z0, z1, w, h = t["skin"], H - t["skin"], t["w"], t["haunch"]
    pts = [(x0, z1 - h), (x0 + h, z1), (x0 + w - h, z1), (x0 + w, z1 - h), (x0 + w, z0), (x0, z0)]
    y0 = FACE_Y + t["floor"]
    if kind is None:
        return xz(pts, y0, HEIGHT + 1)
    (pl, pt, pd), g = USB[kind]["plug"], USB[kind]["grip"]
    y1 = y0 + PARK_FLOOR + pd; pw = PARK_WALL
    full = xz(pts, y0, y1)
    zcs = (z0 + (z1 - z0) * 0.25, z0 + (z1 - z0) * 0.75)
    slots = [box(x0 + w / 2 - pt / 2 - g, x0 + w / 2 + pt / 2 + g, y0 + PARK_FLOOR, HEIGHT, zc - pl / 2 - g, zc + pl / 2 + g) for zc in zcs]
    scoops = []
    if kind == "a":                                                       # card slots: one beside each plug, on opposite sides
        (cl, cw, ct), cg = CARD["size"], CARD["grip"]
        for zc, xc in zip(zcs, (x0 + CARD["x"], x0 + w - CARD["x"])):
            if cards:
                scoops.append(box(xc - ct / 2, xc + ct / 2, y0 + PARK_FLOOR, y0 + PARK_FLOOR + cl, zc - cw / 2, zc + cw / 2))
                continue
            slots.append(box(xc - CARD["slot"] / 2, xc + CARD["slot"] / 2, y0 + PARK_FLOOR, HEIGHT, zc - cw / 2 - cg, zc + cw / 2 + cg))
            scoops.append(Manifold.cylinder(8.0, 3.5, 3.5, 24).rotate([0, 90, 0]).translate([xc - 4.0, y1, zc]))      # thumbnail scoop at the slot's mouth
    if cards:
        return union(scoops)
    grown = lambda b, d: (lambda q: box(q[0] - d, q[3] + d, y0, y1, q[2] - d, q[5] + d))(b.bounding_box())
    inside = prof(CrossSection([pts[::-1]]).offset(-pw, JoinType.Miter, 2.0), y0 + PARK_FLOOR, y1 + 1)
    body = (full - inside) + (union([grown(b, pw) for b in slots] + [box(x0, x0 + w, y0, y1, zc - pw / 2, zc + pw / 2) for zc in zcs]) ^ full)
    body -= union(slots + scoops)
    for zc in zcs:
        body += box(x0 - 0.25, x0 + 0.1, y0 + 2.0, y0 + 4.0, zc - 5, zc + 5) + box(x0 + w - 0.1, x0 + w + 0.25, y0 + 2.0, y0 + 4.0, zc - 5, zc + 5)   # press beads
    return body
till.__doc__ = till.__doc__ % (TILL["w"] - 2 * TILL["haunch"])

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

CABLE = dict(at=((222.0, 231.0), (222.0, 172.0)), long=8.0, bore=4.2, wall=1.6, mouth=2.4, flange=(12.0, 1.6), keeper=(GATE[0] + GATE[1]) / 2)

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

def dongle(i, slot):
    """A stand-in dongle parked in till i (for pictures and clash checks only)."""
    k = USB[TILL_KIND[i]]; (pl, pt, pd), (hl, ht, hd) = k["plug"], k["head"]
    t = TILL; z0, z1 = t["skin"], H - t["skin"]; xc = TILL_X[i] + t["w"] / 2; zc = z0 + (z1 - z0) * (0.25 + 0.5 * slot); y0 = FACE_Y + t["floor"] + PARK_FLOOR
    return box(xc - pt / 2, xc + pt / 2, y0, y0 + pd + 0.1, zc - pl / 2, zc + pl / 2) + box(xc - ht / 2, xc + ht / 2, y0 + pd, y0 + pd + hd, zc - hl / 2, zc + hl / 2)

def crest():
    """What the tray grows on its up edge: (add, cut). Shoulders beside the cassette, the land behind its face, four keys; then the
    cassette's eight nut traps and bores, the tills, and the rack and fold clearances cut again but only as far as the lid still reaches."""
    cx = lambda x: HANDLE_X + x
    notch = box(cx(-M.CAS_X) - 0.5, cx(M.CAS_X) + 0.5, FACE_Y, HEIGHT + 1, -1, H + 1)
    add = (box(0, LENGTH, FACE_Y, HEIGHT, 0, H) - notch + box(LAND_X0, LAND_X1, LAND_Y, FACE_Y, 0, Z_LID) + box(BAR_X - HEEL + 0.3, LENGTH, NOTCH_Y1, FACE_Y + 0.1, 0, H)) ^ ENVELOPE_T
    add -= yz([(FACE_Y - 0.01, H - 0.6), (FACE_Y + 0.6, H + 0.01), (FACE_Y - 0.01, H + 0.01)], -1, LENGTH + 1)      # the same bevel as the lid's edge: the joint is a drawn line
    add += union([M.cham(M.rect(x - M.KEY_W / 2, x + M.KEY_W / 2, -0.1, M.KEY_H), 0, H, 0.6).translate([HANDLE_X, FACE_Y, 0]) for x in M.KEY_X])
    cut = [RACK_CUT ^ box(LAND_X0, LAND_X1, LAND_Y - 1, NOTCH_Y1, 0, H + 1), rod(3.9, MID_X, AXIS_Z, LAND_Y - 1, MID_SEGS[-1][1] + 0.6),
           place_runner(runner(RUNNERS["runner-cross-r"][3] - RUNNERS["runner-cross-r"][2], True), RUNNERS["runner-cross-r"])]
    for x, z in zip(M.BOLT_X, M.BOLT_Z):                                  # the cassette's z = 0 face is the case's PETG underside
        zc, low = z, z < M.ZM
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
        JOINTS[side].append(joint((x, YS, BOSS_Z), (0, 1, 0), (0, 0, -1), 1.8, 1.8, 6, access=12.0) + (6, "lid seam"))   # M3x6 as on the cross seams: the cassette takes eight of the twenty M3x8
for y in TOOTH_Y:
    JOINTS["front"].append(joint((TOOTH_X, y, BOSS_Z), (0, 1, 0), (0, 0, -1), 9.0, 8.4, 20, access=12.0) + (20, "tooth pivot"))
RACK_CUT = union([rod(3.2, x, SEAT_Z + 0.2, -1, WIDTH + 1) + box(x - 3.2, x + 3.2, -1, WIDTH + 1, SEAT_Z + 0.2, H + 1) for x in NOTCHES])
GATE_CUT = box(XL0 - 2.0, XL1 + 2.0, GATE[0], GATE[1], GATE[2], H + 1)

# The player is used where it lies: FiiO M3 Pro, ports on the short edge toward the front (they open into the first cable pocket, which is
# empty once its cable is in use), buttons on the long edge toward the charger. Window positions are generous because they are NOT measured.
FIIO_USE = dict(ports=30.0, buttons=56.0, lip=1.0, dam_z=3.0)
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

def build_tray():
    body = Manifold.extrude(TRAY_PLAN, Z_LID) ^ ENVELOPE_T                 # square against the cassette; no finger well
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
    body -= union(cuts)
    for i, (y0, y1) in enumerate(FRONT_SEGS):                            # front hinge: barrels on the rail, troughs for the lid's
        if i % 2 == 0:
            body += rod(BARREL, FRONT_X, AXIS_Z, y0, y1) + box(0, RAIL, y0, y1, Z_LID - 0.1, AXIS_Z)
        else:
            body -= rod(4.6, FRONT_X, AXIS_Z, y0 - 0.4, y1 + 0.4)
    body -= rod(PIN, FRONT_X, AXIS_Z, -1, WIDTH + 1)
    grow, trap = crest(); body = body + grow - trap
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
# The laptop panel is a honeycomb: open hexagons through the full 4.2 mm, inside a solid frame. Cells are smaller than anything loose below.
HEX = dict(af=6.0, wall=1.2, edge=8.0, root=9.0, spar=8.0, spars=(22.0, WIDTH - 22.0), margin=1.8)
FOUND = dict(x=(210.0, 322.0), y=(60.0, 90.0), deep=0.6, cap=7.0)      # the "if found" plate, inside the back panel over the keyboard

def honeycomb():
    """(cells, field, relief) as plan CrossSections. Solid stays: the edges, the hinge root and the fold, a band over the spine and the seam
    screws, a spar under each outer row of pads, the tooth windows with their cheeks and pivots, the pad seats, the lid over the tracker.
    The thinned skin over the charger and the tall coil stack stays a skin: 1 mm cannot be a rib."""
    fx0, fx1, e = FRONT_X + PLATE_GAP, MID_X - PLATE_GAP, HEX
    relief = CrossSection.batch_boolean([footprint(k, 0.6 - (GRIP if k == "charger" else 0.0)).translate(POCKETS[k]["c"]) for k in ("charger", "coil_c")], OpType.Add)
    keep = [R2(0, LENGTH, -1, e["edge"]), R2(0, LENGTH, WIDTH - e["edge"], WIDTH + 1), R2(0, fx0 + e["root"], 0, WIDTH), R2(fx1 - e["root"], LENGTH, 0, WIDTH),
            R2(0, LENGTH, SP0 - 2.0, SP1 + 2.0), relief.offset(e["margin"], JoinType.Round, 2.0, 24),
            footprint("tracker", 4.0).translate(POCKETS["tracker"]["c"])]
    keep += [R2(0, LENGTH, y - e["spar"] / 2, y + e["spar"] / 2) for y in e["spars"]]
    keep += [R2(x - 6.5, x + 6.5, SP0 - 14.0, SP0) for x in LIDBOSS_X["front"]]                                        # the seam screws' access channels
    keep += [R2(TOOTH_X - 6.5, TOOTH_X + TOOTH_L + 7.5, y - 26.5, y + 14.5) for y in TOOTH_Y]
    keep += [CrossSection.circle(PAD_R + 2.6, 32).translate([x, y]) for x, y in PADS]
    field = R2(fx0, fx1, 0, WIDTH) - CrossSection.batch_boolean(keep, OpType.Add)
    pitch = e["af"] + e["wall"]; cell = CrossSection.circle(e["af"] / np.sqrt(3), 6)
    cells = []
    for i, x in enumerate(np.arange(fx0, fx1, pitch * np.sqrt(3) / 2)):
        for y in np.arange(0, WIDTH, pitch) + (pitch / 2 if i % 2 else 0.0):
            c = cell.translate([x, y])
            if (c - field).area() < 1e-6:
                cells.append(c)
    return CrossSection.batch_boolean(cells, OpType.Add), field, relief

HEX_CELLS, HEX_FIELD, HEX_RELIEF = honeycomb()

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
        cuts.append(Manifold.extrude(footprint(key, 0.6 - (GRIP if key == "charger" else 0.0)), H - SKIN - Z_LID + 1).translate([cx, cy, Z_LID - 1]))
    cuts[-1] -= box(0, fx0 + ROOT, 0, WIDTH, top_z("coil_c") + ROOT_PLAY, H)   # the hinge root keeps full section above the stack, which clears it by ROOT_PLAY
    cuts += [on_lid(pad(True), x, y) for x, y in PADS]
    cuts.append(rod(PIN, FRONT_X, AXIS_Z, -1, WIDTH + 1) + rod(PIN, MID_X, AXIS_Z, -1, WIDTH + 1))
    front -= union(cuts)
    cells = Manifold.extrude(HEX_CELLS, LID + 2).translate([0, 0, Z_LID - 1])
    assert abs((front ^ cells).volume() - HEX_CELLS.area() * LID) < 1.0, "a cell cuts something other than plain panel"
    front -= cells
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
    back -= union([cable_slot(x, y) for x, y in CABLE["at"]])
    recess, letters = found_plate()
    back = back - recess + union(letters) if letters else back - recess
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
        kx, ky = POCKETS["charger"]["c"][0] + CHX / 2, CABLE["keeper"]                                           # cable keeper: a stretch of the charger's end wall left standing in the gate
        m += box(kx, kx + TW, ky - 8.0, ky + 8.0, FLOOR, 19.0) - (cylx(CABLE["bore"] / 2 + 0.2, kx - 1, kx + TW + 1).translate([0, ky, 14.5]) + box(kx - 1, kx + TW + 1, ky - 1.3, ky + 1.3, 14.5, 30))
    tag, stencil = nest_tag(bay, keys, solid_petg)
    m = m + tag if tag is not None else m - stencil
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
for i, x0 in enumerate(TILL_X):
    add("park-%d" % (i + 1), till(x0, TILL_KIND[i]), TPU, "tray", "park-" + TILL_KIND[i])
for i, x0 in enumerate(SKID["x"]):
    add("skid-%d" % (i + 1), skid(x0), TPU, "tray", "skid")
for i, (x, y) in enumerate(CABLE["at"]):
    add("cable-%d" % (i + 1), cable_clip(x, y), TPU, "back", "cable")
CARDS = union([till(x0, "a", cards=True) for x0, k in zip(TILL_X, TILL_KIND) if k == "a"])
_petg = union([v["m"] for v in ITEMS.values() if v["mat"] == PETG] + [clip(True).translate([0, y, 0]) for y in CLIP_Y])
_petg += box(LAND_X0 - GAP, LAND_X1 + GAP, LAND_Y - GAP, FACE_Y, 0, H)       # the nests keep their play off the land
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
for _k, _n in M.facts["hardware"]["total"].items():   # the handle's own screws count against the same stock
    if _k.startswith("M3x"):
        used[int(_k[3:])] = used.get(int(_k[3:]), 0) + _n
assert all(used[k] <= STOCK[k] for k in used), "more screws than the owner has: %s" % used
DEV = []
for key, p in POCKETS.items():
    for n, z in stack(key):
        g = kit.ghost(n)
        DEV.append((n, key, (g.rotate([0, 0, 90]) if p.get("rot") else g).translate([p["c"][0], p["c"][1], z])))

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

ASSEMBLY = ["1 press the TPU into the four tray quadrants while they are apart: runners, rear clips, dongle parks",
            "2 drop the spine and cross-seam nuts into their slots, bolt the four quadrants together on a flat table (M3x8 spine, M3x6 cross seams)",
            "3 bolt the two halves of each lid panel (M3x6); press in the six pads; hang the two teeth on their M3x20 pivots with their shoes on; press the two cable clips into the back panel",
            "4 assemble the handle cassette on the bench (its own four M3x30 and two pins), press in its soles",
            "5 drop the cassette's four bottom nuts into the land from below and tape over them, turn the tray over, drop in the four top nuts, offer the cassette up on its keys and run in eight M3x8 from outside",
            "6 lay the nests in their bays, the sheet between the keyboard halves",
            "7 lid: push the 1.75 mm filament pin through the fold, then through the front hinge; slide the two skids down their rails and close the lid on them",
            "tools: the M3 hex key and a strip of tape; no step needs a third hand"]

def main():
    """Checks, STLs, facts.json and the sheet. Kept out of import so coupons.py can reuse the built parts above."""
    STOWED, OUT = handle(0.0), handle(M.SWING)
    HANDLES = {"stowed": STOWED, "out": OUT}
    solid = lambda hd, mats=(PETG, TPU, STEEL): union([v["m"] for v in hd.values() if v["mat"] in mats])
    dongle_all = union([dongle(i, s) for i in range(len(TILL_X)) for s in (0, 1)])
    BEFORE = dict(note="the merged case before the second pass, same methods", lid_front_cm3=75.2 + 70.1, lid_front_minutes=299 + 201, petg_hours=51.5, tpu_hours=18.4, tpu_cm3=119.5,
                  printed_estimated_g=994, closed_mm=[345.0, 266.6, 43.0], designs=36, pieces=58, plates=17, sideways_handle_edge_44_charger_N=9.5, sideways_far_edge_44_charger_N=9.7)

    # --- Print orientation, checks, STLs -----------------------------------------------------------------
    def bed(m, how=None):
        m = {"flip": lambda: m.rotate([180, 0, 0]), "side": lambda: m.rotate([90, 0, 0]), None: lambda: m}[how]()
        lo = m.bounding_box()[:3]
        return m.translate([-lo[0], -lo[1], -lo[2]])

    HOW = {"lid": ("flip", "outside face", "none; hinge barrels start tangent to the bed, tooth-window ledges and pad recesses are short bridges; honeycomb cells are vertical holes"),
           "tray": (None, "floor", "none; runner channels are 3.8 mm bridges; on the two right quadrants the till roofs bridge %g mm between 45 degree haunches and the nut traps %g mm" % (TILL["w"] - 2 * TILL["haunch"], M.NUT_T)),
           "tooth": ("side", "side (profile on the bed)", "none"), "shoe": ("side", "side (profile on the bed)", "none"), "nest": (None, "floor", "none; nails are 45 degree"),
           "sheet": (None, "flat", "none"), "pad": (None, "pad face", "none"), "clip": (None, "foot", "none"), "runner": (None, "pad face", "none"),
           "park": ("side", "its floor (slots open upward)", "none"), "skid": ("side", "its outer face (dovetail slots open upward)", "none"),
           "cable": ("side", "side (profile on the bed)", "none")}
    PRINT, facts_parts, grams = {}, [], {}
    for name, v in ITEMS.items():
        if v["part"] in PRINT:
            PRINT[v["part"]]["count"] += 1; continue
        how, face, supports = HOW[v["part"].split("-")[0]]
        PRINT[v["part"]] = dict(m=bed(v["m"], how), mat=v["mat"], face=face, supports=supports, count=1)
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
    pressed = lambda d: ({k: v for k, v in d.items() if "park-" not in k}, {k: v for k, v in d.items() if "park-" in k})     # (clashes, the parks' press beads)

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
    closed_pairs, beads = pressed(pairs(parts))
    clash["closed_parts_pairs_over_zero_mm3"] = closed_pairs
    clash["parks_pressed_into_tills_mm3"] = beads
    print("(b) closed parts vs each other: %d parts, worst %.2f mm3 %s (park beads pressed in: %.1f mm3 each)" % (len(parts), worst(closed_pairs), closed_pairs, worst(beads)))
    assert worst(closed_pairs) < 0.01
    clash["dongles_vs_petg_and_handle_mm3"] = round(kit.clash(dongle_all, petg_all) + kit.clash(dongle_all, solid(STOWED)) + kit.clash(dongle_all, solid(OUT)), 2)
    clash["dongles_reach_past_crest_mm"] = round(float(dongle_all.bounding_box()[4] - HEIGHT), 2)
    assert clash["dongles_vs_petg_and_handle_mm3"] < 0.01 and clash["dongles_reach_past_crest_mm"] <= 0
    clash["cards_vs_petg_dongles_handle_mm3"] = round(kit.clash(CARDS, petg_all) + kit.clash(CARDS, dongle_all) + kit.clash(CARDS, solid(STOWED)) + kit.clash(CARDS, solid(OUT)), 2)
    clash["cards_reach_past_crest_mm"] = round(float(CARDS.bounding_box()[4] - HEIGHT), 2)
    assert clash["cards_vs_petg_dongles_handle_mm3"] < 0.01 and clash["cards_reach_past_crest_mm"] <= 0
    for state, hd in HANDLES.items():
        c = clash["handle_" + state] = {"handle_vs_closed_case_pairs_over_zero_mm3": pairs(hm(hd), parts), "hardware_closed": hardware_check(parts, hw, hd)}
        print("    handle %-6s: its parts vs the closed case worst %.2f mm3; screws and nuts vs every part %s" % (state, worst(c["handle_vs_closed_case_pairs_over_zero_mm3"]), c["hardware_closed"]))
        assert worst(c["handle_vs_closed_case_pairs_over_zero_mm3"]) < 0.01 and max(c["hardware_closed"].values()) < 0.01
    clash["handle_internal"] = {k: v for k, v in M.clash.items() if k != "intended"}
    gear_all = union([g for _, _, g in DEV]) + dongle_all; fixed = union([m for k, m in parts.items() if ITEMS[k]["group"] == "tray"])
    sweep, lid_y = {s: {} for s in HANDLES}, []
    for deg in (4.0, 12.0, 30.0, 45.0, 60.0, 75.0, 90.0, 110.0, 135.0, 160.0, round(open_deg, 1)):
        p2, _ = posed("swing", deg)
        lid = union([m for k, m in p2.items() if ITEMS[k]["group"] != "tray"]); lid_y.append(lid.bounding_box()[4])
        base = kit.clash(lid, fixed) + kit.clash(lid, gear_all)
        for state, hd in HANDLES.items():
            sweep[state]["%g" % deg] = round(base + kit.clash(lid, solid(hd)), 2)
    clash["lid_swing_vs_tray_nests_gear_handle_mm3"] = sweep
    lid_clear = FACE_Y - max(lid_y); clash["lid_edge_to_handle_face_mm"] = round(lid_clear, 2)
    print("(c) lid through its swing vs tray, nests, gear and handle: stowed %s; out %s; the lid's edge stays %.2f mm from the cassette" % (sweep["stowed"], sweep["out"], lid_clear))
    assert max(max(s.values()) for s in sweep.values()) < 0.01 and lid_clear > 0.3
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
        pp, _ = pressed(pairs(parts_s)); geo["parts_pairs_over_zero_mm3"] = pp          # the foot bar lies tangent in its notch: slivers under 0.1 mm3
        stay = union([g for _, k, g in DEV if k in STAYS])
        geo["ballast_left_in_vs_stand_mm3"] = round(kit.clash(stay, union([m for k, m in parts_s.items() if not k.startswith("nest")])), 2)
        for state, hd in HANDLES.items():
            cas = solid(hd)
            geo["handle_" + state] = {"macbook_closed_vs_stand_mm3": round(kit.clash(shut, hard) + kit.clash(shut, cas), 2),
                                      "macbook_open_vs_stand_and_shoes_mm3": round(kit.clash(base, hard + shoes) + kit.clash(screen, hard + shoes) + kit.clash(base + screen, cas), 2),
                                      "handle_vs_case_pairs_over_zero_mm3": pairs(hm(hd), parts_s), "hardware": hardware_check(parts_s, hw_s, hd)}
            g2 = geo["handle_" + state]
            assert g2["macbook_closed_vs_stand_mm3"] < 0.01 and g2["macbook_open_vs_stand_and_shoes_mm3"] < 0.01 and worst(g2["handle_vs_case_pairs_over_zero_mm3"]) < 0.01 and max(g2["hardware"].values()) < 0.01
        geo["macbook_underside_above_crest_mm"] = round(float(base.bounding_box()[2] - (H + PAD)), 1)
        assert worst(pp) < 0.1 and geo["ballast_left_in_vs_stand_mm3"] < 0.01, pp
        stand_facts.append(geo)
        print("(e) stand %2.0f deg: rear edge %.0f, hinge line %.0f mm; MacBook closed/open clash, handle stowed %.2f/%.2f, out %.2f/%.2f; parts worst %.2f %s; ballast clash %.2f; laptop clears the crest by %.1f mm" % (
            tilt, geo["rear_edge_lift_mm"], geo["hinge_line_height_mm"], geo["handle_stowed"]["macbook_closed_vs_stand_mm3"], geo["handle_stowed"]["macbook_open_vs_stand_and_shoes_mm3"],
            geo["handle_out"]["macbook_closed_vs_stand_mm3"], geo["handle_out"]["macbook_open_vs_stand_and_shoes_mm3"], worst(pp), pp, geo["ballast_left_in_vs_stand_mm3"], geo["macbook_underside_above_crest_mm"]))

    # --- Where the weight is: hanging from the grip ------------------------------------------------------------
    centre = lambda m: kit.to_mesh(m).center_mass

    def case_loads(parts=None, only=None):
        """[(grams, x, y, z)]: the printed case, its hardware, and the gear in it (only: the pockets that stay in)."""
        parts = parts or {k: v["m"] for k, v in ITEMS.items()}
        out = [(ITEMS[k]["g"], *centre(m)) for k, m in parts.items()] + [(hw_case, LENGTH / 2, YS, H / 2)]
        for n, k, g in DEV:
            if only is None or k in only:
                b = g.bounding_box(); out.append((kit.DEVICES[n]["grams"], (b[0] + b[3]) / 2, (b[1] + b[4]) / 2, (b[2] + b[5]) / 2))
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
    assert abs(hang_deg) < 1.0, "the case does not hang level: move HANDLE_X toward %.1f" % com_case[0]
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
    CABLE_PULL, KEEPER_Z = 2.0, 14.5 + FOOT                               # a sideways tug on the laptop's cable, toward the handle edge; where the keeper holds it
    Y_FAR = 6.0                                                           # outermost TPU toward y = 0 (the user's right)
    Y_HANDLE = FACE_Y + M.SOLE["y"] + M.SOLE["w"] / 2                     # the cassette's TPU soles (the user's left)
    BALLAST = {"none": [], "charger": ["charger"], "charger_and_spare_cables": ["charger", "coil_a", "coil_b"], "charger_cables_and_mains_cord": list(STAYS)}
    l_stow = handle_loads(STOWED)

    def tipping(tilt, ballast):
        parts_s, _ = posed("stand", tilt); t = np.radians(tilt)
        s_cm, n_cm = S0 + MAC_Y / 2 + 20.0, BARREL + PAD + kit.size("macbook")[2] / 2      # brief: screen open puts the CoM 20 mm behind centre
        l = np.vstack([case_loads(parts_s, ballast), l_stow, [(kit.DEVICES["macbook"]["grams"], FRONT_X + s_cm * np.cos(t) - n_cm * np.sin(t), WIDTH / 2, 0)]])
        w = l[:, 0] * 9.81e-3; push_z = stand_geo(tilt)["hinge_line_height_mm"] + SCREEN        # screen taken upright: the longest lever
        far, near = (w * (l[:, 2] - Y_FAR)).sum() / push_z, (w * (Y_HANDLE - l[:, 2])).sum() / push_z
        port_z = stand_geo(tilt)["rear_edge_lift_mm"]; pull = lambda z: float(((w * (Y_HANDLE - l[:, 2])).sum() - CABLE_PULL * z) / push_z)
        return {"total_weight_N": round(float(w.sum()), 1), "push_height_mm": round(push_z, 1), "backward_push_N": round(float((w * (X_REAR - l[:, 1])).sum() / push_z), 1),
                "forward_pull_N": round(float((w * (l[:, 1] - X_FRONT)).sum() / push_z), 1), "sideways_N": round(float(min(far, near)), 1),
                "sideways_over_far_edge_N": round(float(far), 1), "sideways_over_handle_edge_N": round(float(near), 1),
                "sideways_over_handle_edge_with_2N_cable_pull_N": {"cable_free_from_the_port_at_%d_mm" % port_z: round(pull(port_z), 1), "cable_led_out_at_the_gate_at_%.0f_mm" % KEEPER_Z: round(pull(KEEPER_Z), 1)},
                "slides_at_N": {"tpu_mu_%.1f" % mu: round(float(mu * w.sum()), 1) for mu in (0.6, 0.7, 0.8)} | {"bare_petg_mu_%.2f" % MU_PETG: round(float(MU_PETG * w.sum()), 1)}}

    tip = {name: {"%d" % t: tipping(t, b) for t in TILTS} for name, b in BALLAST.items()}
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
    # 1. the honeycomb panel as a beam from the front hinge to the fold, the laptop's weight spread along it
    E_PETG, SANDWICH, t3 = 2000.0, 0.92, LID ** 3 / 12                    # MPa, assumed; a sliced 4.2 mm plate (1.2 skins, 20 % infill) against a solid one
    side = (HEX["af"] + HEX["wall"]) / np.sqrt(3)
    k_hex = min(1.0, 2.3 * (HEX["wall"] / side) ** 3)                      # in-plane modulus of a regular honeycomb over the solid's (Gibson and Ashby; thin-wall formula)
    panel2d = R2(FRONT_X + PLATE_GAP, MID_X - PLATE_GAP, 0, WIDTH) - HEX_RELIEF
    tiles = HEX_CELLS.offset(HEX["wall"] / 2, JoinType.Miter, 2.0)
    xs = np.linspace(FRONT_X, MID_X, 189); q = kit.DEVICES["macbook"]["grams"] * 9.81e-3 * np.cos(np.radians(TILT)) / L1
    def sag(after):
        d = 0.0
        for x in xs:
            strip = R2(x - 0.5, x + 0.5, -1, WIDTH + 1)
            w_all, w_hex = (panel2d ^ strip).area(), (tiles ^ strip).area()
            ei = E_PETG * t3 * ((w_all - w_hex) + k_hex * w_hex if after else SANDWICH * w_all) if w_all > 1 else 1e12      # the knuckle zones are taken as stiff
            u = x - FRONT_X; d += (q * u * (L1 - u) / 2) * (u / 2 if u < L1 / 2 else (L1 - u) / 2) / ei * (xs[1] - xs[0])
        return float(d)
    sag0, sag1 = sag(False), sag(True)
    lap = R2(FRONT_X + S0, LENGTH, -1, WIDTH + 1)                          # what the laptop covers of the panel
    lf = [f for f in facts_parts if f["part"].startswith("lid-front")]
    lf_cm3, lf_min = sum(f["volume_cm3"] for f in lf) if "volume_cm3" in lf[0] else sum(PRINT[f["part"]]["m"].volume() / 1000 for f in lf), sum(f["print_minutes_estimated_each"] for f in lf)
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
        "before": BEFORE,
        "1_honeycomb_panel": {"status": "done, with a cost in stiffness", "cell_across_flats_mm": HEX["af"], "wall_mm": HEX["wall"], "cells": int(round(HEX_CELLS.area() / (np.sqrt(3) / 2 * HEX["af"] ** 2))),
            "open_area_cm2": round(HEX_CELLS.area() / 100, 1), "open_area_under_the_laptop_cm2": round((HEX_CELLS ^ lap).area() / 100, 1),
            "stays_solid": "edges %g mm, hinge root and fold %g mm, the spine band with the seam screws, a spar %g mm wide under each outer row of pads, tooth windows with cheeks and pivots, pad seats, the lid over the tracker" % (HEX["edge"], HEX["root"], HEX["spar"]),
            "stays_skinned": "the 1 mm skin over the charger and over the tall coil stack (keyboard cables and IEMs): 1 mm cannot be a rib",
            "open_over": "both USB-C coils, the player, the mains cord, the keyboard legs; a 6 mm cell passes neither a USB-C plug (8.25 mm) nor an IEM shell",
            "midspan_sag_under_laptop_mm": {"before": round(sag0, 2), "after": round(sag1, 2)},
            "method": "simply supported beam, hinge to fold (%.0f mm), 1.55 kg x cos %g deg spread evenly, E = %g MPa (assumed); section from the plan every millimetre: solid frame at full section, honeycomb field at %.3f of solid (Gibson-Ashby in-plane modulus, wall/side %.2f), 1 mm skins ignored; before = sliced plate at %.2f of solid. Not tested; PETG also creeps under a warm laptop" % (L1, TILT, E_PETG, k_hex, HEX["wall"] / side, SANDWICH),
            "volume_cm3": {"before": BEFORE["lid_front_cm3"], "after": round(lf_cm3, 1)}, "print_minutes": {"before": BEFORE["lid_front_minutes"], "after": round(lf_min)},
            "hinge_root": "%.1f mm over the coil stack, full %.1f mm elsewhere: the stack stands %.1f mm above the lid's underside within %.1f mm of the hinge, so full section there needs the pocket moved back" % (root_skin, LID, top_z("coil_c") - Z_LID, ROOT),
            "costs": "stiffness (sag above); the lid no longer seals over five pockets, so grit and rain get in; the laptop's own intakes are on its sides, so the gain is a cooler underside, not more intake"},
        "2_skids": {"status": "done", "proud_mm": SKID["proud"], "closed_height_mm": {"before": HEIGHT, "after": ACROSS, "limit": HEIGHT_MAX}, "at_x_mm": [[x, x + SKID["w"]] for x in SKID["x"]],
            "capture": "each slides down over two PETG dovetail rails in a 0.6 mm recess of the wall with the lid open; the closed lid sits on its foot. No glue. In stand mode the rear one is held by fit alone.",
            "standing_on_edge_tip_angle": stand_edge, "thumb_notch": "there is no thumb notch on the y = 0 wall in this build; the skids stand clear of the fold and rack cuts (x 187 to 258), asserted",
            "costs": "1.8 mm of height; the wall behind each skid is 1.2 mm; the rails stand 0.6 mm proud of the wall under the skid"},
        "3_player_in_place": {"status": "done with a compromise on the buttons", "ports": "TPU end wall opened %g mm wide down to %g mm above the pocket floor; plugs lie in the first cable pocket (70 mm round), empty once its cable is in use" % (FIIO_USE["ports"], FIIO_USE["lip"]),
            "buttons": "TPU side wall opened %g mm and the PETG dam cut down to %g mm beside it; the trench to the charger is %.1f mm wide, so the buttons are pressed with a fingertip's edge or a nail, not a thumb" % (FIIO_USE["buttons"], FIIO_USE["dam_z"], CH_Y0 - (POCKETS["fiio"]["c"][1] + FY / 2)),
            "capture": "re-run: see clash_mm3.items_free_to_move_1.5mm", "to_measure": ["jack and USB-C centres from the player's corner and their height above its back", "first and last button along the long edge", "which face of the charger carries its USB ports"],
            "costs": "one of the player's two hold-down nails; 56 mm of the dam (the charger still bears on %.0f mm of it at each end)" % ((CHX + TW - FIIO_USE["buttons"]) / 2)},
        "4_tracker_and_cards": {"status": "done; four card slots, not three", "tracker": dict(TRACKER, pocket="stands on edge in a TPU slot in bay c under solid lid with a boss over it; lift the lid and pinch it out, no tool",
            radio="PETG and TPU pass Bluetooth and UWB; the nearest steel is the cassette's M3 bolts about %.0f mm away - a small unknown, test it" % (FACE_Y - POCKETS["tracker"]["c"][1])),
            "cards": {"slots": 2 * TILL_KIND.count("a"), "where": "two in each USB-A park, in the tills either side of the handle: reached from the top of the bag", "slot_mm": [CARD["slot"], CARD["size"][1] + 2 * CARD["grip"]],
                      "card_stands_proud_mm": round(CARD["size"][0] - USB["a"]["plug"][2], 2), "grip": "on the card's 11 mm edges (0.2 mm squeeze each side): a 1 mm slot will not print in Bowden TPU"},
            "costs": "no PETG touched; the spare pocket is now the tracker's"},
        "5_cable_guide": {"status": "done with a compromise: two clips, across the top of the strut, not down it", "clips": "two TPU clips pressed into T slots inside the back panel at (x, y) %s; closed, they hang in the free corners of the trackball bay" % (list(CABLE["at"]),),
            "keeper": "at the gate the charger's TPU end wall is left standing 16 mm wide with a keyhole at z = 14.5: a relief in nest a, no new part",
            "why": "below those corners the panel lies 1 to 2 mm above the keyboard and the trackball when closed: no room for a clip, and clips on the outside face would stand out of the 43 mm",
            "sideways_tip_at_44deg_with_charger_and_2N_pull_N": t44c, "costs": "two T slots 3 mm deep leave 1.2 mm of panel; one small TPU design, two pieces"},
        "6_angle_numbers": {"status": "done", "where": "sunk 0.6 mm in the spine top, one digit on each flange, hard against its own notch: behind it for 36 and 40, in front of it for 44 (the lid's seam boss is behind)",
            "numerals": "seven-bar figures %g x %g mm with 1.2 mm bars: the bold typeface only reaches a 1.2 mm stroke at 7 mm, wider than a spine flange" % ANGLE_DIGIT, "costs": "the fifth spine screw moved from x = 242 to 247 to clear the 40"},
        "7_if_found_plate": {"status": "done; blank until OWNER_LINE_1 and OWNER_LINE_2 are set", "lines": [OWNER_LINE_1, OWNER_LINE_2], "plate_mm": [FOUND["x"][1] - FOUND["x"][0], FOUND["y"][1] - FOUND["y"][0], FOUND["deep"]],
            "where": "inside the back panel over the keyboard, on the left half", "letters": "DejaVu Sans Bold, %g mm high, standing in the recess flush with the face, mirrored so they read from inside" % FOUND["cap"]},
        "8_phone_slot": {"status": "not done: no room", "why": "the laptop is %.1f mm wide on a %.1f mm case: it overhangs the crest by %.1f mm and passes %.1f mm above it, so nothing can stand on the crest beside it; behind the fold the crest is behind the screen, and the rear shoulder is %.1f mm long with two tills in it against the 80 mm asked" % (
            kit.size("macbook")[0], ACROSS, lap_over - (HEIGHT - WIDTH), min(g["macbook_underside_above_crest_mm"] for g in stand_facts), LENGTH - HANDLE_X - M.CAS_X - 0.5),
            "would_take": "giving up the two rear tills for a slot behind the screen, or a separate clip-on part"},
        "9_nest_tags": {"status": "done; nest b by stencil", "version": NEST_VERSION, "how": "A, C, D: letter and number raised 0.6 mm on a floor tab in a free corner; B: cut through the keyboard pocket's wall as a stencil, because that pocket fills its bay"}}
    # --- The print ledger: one row per plate --------------------------------------------------------------------
    rows = [("tray front left", ["tray-fl"], "medium", "largest PETG job; 190 x 155 footprint, 42 mm walls, no enclosure: corners may lift - brim, glue stick, draught shield"),
            ("tray rear left", ["tray-rl"], "medium", "as above; carries the rear skid rails on its outer wall"),
            ("tray front right", ["tray-fr"], "high", "204.8 mm long on a 210 mm bed (5 mm to spare, no room for a brim along x), with the crest, tills and nut traps: lay it square, brim on the y sides only, check the first layer at both ends"),
            ("tray rear right", ["tray-rr"], "medium", "till roofs bridge 14 mm, nut-trap roofs 2.6 mm"),
            ("laptop panel left", ["lid-front-l"], "medium", "honeycomb: the first layer is a net of loops - slow first layer (15 mm/s), no elephant-foot compensation needed inside the cells; stringing shows in the cells, dry the PETG"),
            ("laptop panel right", ["lid-front-r"], "medium", "as above"),
            ("back panel left", ["lid-back-l"], "low", "flat plate, 8.7 mm tall; the owner's lines are islands in a 0.6 mm recess on the top face"),
            ("back panel right", ["lid-back-r"], "low", "flat plate; two T slots open upward"),
            ("handle A: shells, links, leaves, cups", ["handle-shell", "handle-link", "handle-leaf-soft", "handle-leaf-standard", "handle-leaf-firm", "handle-cup"], "high", "the shells are 208 mm on a 210 mm bed: lay them along x, 3 mm skirt not brim; small springs and cups want a slow, cool layer"),
            ("handle B and teeth: grips, teeth", ["handle-grip", "tooth"], "low", "small parts"),
            ("nest a", ["nest-a"], "high", "Bowden TPU, 179 x 147, walls 1.2 mm up to 33 mm tall (held by tie bars and corners): no retraction, 20 mm/s, dry filament"),
            ("nest b", ["nest-b"], "medium", "one loop round the keyboard, 37 mm tall at the corners"), ("nest c", ["nest-c"], "high", "as nest a, 194 x 82"), ("nest d", ["nest-d"], "low", "low walls"),
            ("interleaf sheet", ["sheet"], "low", "0.6 mm perforated sheet: two layers, will string in the holes"),
            ("TPU smalls 1: runners, clips, pads, shoes, soles, skids, cable clips", [k for k in PRINT if PRINT[k]["mat"] == TPU and k.split("-")[0] in ("runner", "clip", "pad", "shoe", "skid", "cable")] + ["handle-sole"], "medium", "many islands: print in two or three sittings by kind to keep travel short; the 194 mm runner lies along x"),
            ("TPU smalls 2: dongle parks, handle skin", ["park-a", "park-c", "handle-skin"], "medium", "parks are loops and sleeves 1.2 mm thick, 8 to 13 mm tall; the skin is a long thin shell")]
    by = {f["part"]: f for f in facts_parts}; ledger_rows = []
    for name, labels, risk, why in rows:
        mat = PRINT[labels[0]]["mat"]
        hours = sum((by[k]["print_minutes_estimated_each"] * by[k]["count"] / 60) if mat == PETG else by[k]["print_hours_at_1.8mm3s"] for k in labels)
        ledger_rows.append({"plate": name, "material": mat, "parts": {k: by[k]["count"] for k in labels}, "hours": round(hours, 1), "grams": round(sum(by[k]["estimated_grams"] * by[k]["count"] for k in labels)), "risk": risk, "why": why})
    assert sorted(k for r in rows for k in r[1]) == sorted(PRINT), "a part is on no plate, or on two"
    tot = lambda mat, key: round(sum(r[key] for r in ledger_rows if r["material"] == mat), 1)
    CEILING = {"PETG": 45.0, "TPU": 16.0}
    ledger = {"rows": ledger_rows, "plates": {"before_second_pass": BEFORE["plates"], "after": len(rows), "PETG": sum(1 for r in ledger_rows if r["material"] == PETG), "TPU": sum(1 for r in ledger_rows if r["material"] == TPU)},
              "designs": {"before_second_pass": BEFORE["designs"], "after": len(PRINT)}, "pieces": {"before_second_pass": BEFORE["pieces"], "after": sum(q["count"] for q in PRINT.values())},
              "totals": {"PETG": {"hours": tot(PETG, "hours"), "grams": tot(PETG, "grams")}, "TPU": {"hours": tot(TPU, "hours"), "grams": tot(TPU, "grams")}},
              "ceiling_hours": CEILING, "within_ceiling": {m: tot(m, "hours") <= CEILING[m] for m in CEILING},
              "method": "not sliced. PETG: shell volume (1.2 mm of every surface) plus 20 % infill, at 70 % of 6 mm3/s; TPU: volume at 1.8 mm3/s. Grams as sliced are estimates (fill factors).",
              "riskiest": ["tray front right: 204.8 mm on the 210 mm bed - de-risked by keeping it under the limit with 5 mm spare, floor-down with no supports, 45 degree haunches under every roof, and by cutting its land as coupon 8 first",
                           "nests a and c in Bowden TPU - de-risked by whole-loop 1.2 mm walls, tie bars on the floor, nothing needing retraction inside a wall, and coupon 5 (two pockets) before the full nests",
                           "handle shells: 208 mm on the 210 mm bed with the detent and pivot geometry - de-risked by coupon 8, which is the handle's first print with every spring strength"],
              "rules_checked": {"supports": "none on any part", "longest_bridge_mm": TILL["w"] - 2 * TILL["haunch"], "thinnest_wall_mm": 1.2, "relief": "0.6 mm deep, strokes 1.2 mm or more (asserted per glyph)",
                                "least_moving_clearance_mm": LID_GAP, "press_fits": "TPU into PETG, line to line or 0.25 mm beads"}}
    print("second pass: honeycomb %d cells, %.0f cm2 open (%.0f under the laptop); sag %.2f -> %.2f mm; panel %.1f -> %.1f cm3, %d -> %d min" % (
        second["1_honeycomb_panel"]["cells"], HEX_CELLS.area() / 100, (HEX_CELLS ^ lap).area() / 100, sag0, sag1, BEFORE["lid_front_cm3"], lf_cm3, BEFORE["lid_front_minutes"], lf_min))
    print("             standing on the skids: %s; closed %g x %.1f x %g; 2 N cable pull at 44 deg: %s" % (stand_edge, LENGTH, ACROSS, CLOSED[2], t44c))
    print("print ledger: %d plates (%d before the second pass), %d designs, %d pieces; PETG %.1f h %d g, TPU %.1f h %d g; ceiling %s -> %s" % (
        len(rows), BEFORE["plates"], len(PRINT), ledger["pieces"]["after"], tot(PETG, "hours"), tot(PETG, "grams"), tot(TPU, "hours"), tot(TPU, "grams"), CEILING, ledger["within_ceiling"]))
    for r in ledger_rows:
        print("   %-70s %-4s %5.1f h %4d g  %s" % (r["plate"][:70], r["material"], r["hours"], r["grams"], r["risk"]))

    facts = {"name": "Compasso", "round": 3, "slug": NAME, "closed_size_mm": [LENGTH, round(ACROSS, 1), round(CLOSED[2], 1)], "bag_mm": list(kit.size("bag")),
             "envelope": {"length_and_thickness_within_bag": True, "height_mm": round(ACROSS, 1), "height_limit_mm": HEIGHT_MAX,
                          "height_limit_rests_on": "the owner's statement that a taller case is fine the way the bag closes; the measured compartment is 254 mm tall, so the crest stands %.1f mm above it" % (ACROSS - 254.0),
                          "height_stack_mm": {"skids": SKID["proud"], "lid and tray": WIDTH, "lid edge to cassette face": LID_GAP, "handle band": M.BAND}, "bar_top_when_out_mm": round(ACROSS + M.RISE, 1)},
             "height_stack_mm": {"feet_proud": FOOT, "petg": H, "laptop_pads_proud": PAD},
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
             "crest": {"shoulders_mm": [round(HANDLE_X - M.CAS_X - 0.5, 1), round(LENGTH - HANDLE_X - M.CAS_X - 0.5, 1)], "tills": {"count": len(TILL_X), "inside_mm": [TILL["w"], round(M.BAND - TILL["floor"], 1), round(H - 2 * TILL["skin"], 1)],
                       "roof_bridge_mm": TILL["w"] - 2 * TILL["haunch"]}, "parks": {"layout_front_to_rear": list(TILL_KIND), "a": "2 x USB-A plug %s" % (list(USB["a"]["plug"]),), "c": "2 x USB-C plug %s" % (list(USB["c"]["plug"]),),
                       "room_for_a_dongle_body_above_its_plug_mm": {k: round(M.BAND - TILL["floor"] - PARK_FLOOR - v["plug"][2], 1) for k, v in USB.items()}},
                       "unverified": "plug sizes typed from memory of the USB standard; dongle bodies are placeholders"},
             "second_pass": second, "print_ledger": ledger, "assembly_order": ASSEMBLY,
             "clash_mm3": clash,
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
        H_LOOK = {k: "light" for k in ("link-l", "link-r", "cups-l", "cups-r", "leaf-l", "leaf-r")}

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

        def groups(parts, hw=(), hd=STOWED, gear=(), mac=(), clip_box=None, dongles=True):
            cut = (lambda m: m ^ clip_box) if clip_box is not None else (lambda m: m)
            g = {look: [] for look in LOOK}
            for k, m in parts.items():
                g[ITEMS[k]["mat"]].append(cut(m))
            g[STEEL] += [cut(m) for _, m, _ in hw]
            for k, v in (hd or {}).items():
                g[H_LOOK.get(k, v["mat"])].append(cut(v["m"]))
            g["device"] += [cut(m) for n, _, m in gear if n != "ball"] + ([cut(dongle_all), cut(CARDS)] if dongles else [])
            g["ball"] += [cut(m) for n, _, m in gear if n == "ball"]
            g["mac"] += list(mac)
            return g

        pc, hc = posed("closed"); po, ho = posed("swing", open_deg); ps, hs = posed("stand", TILT)
        stays = [d for d in DEV if d[1] in STAYS]
        flip = np.array([[1, 0, 0, 0], [0, -1, 0, HEIGHT], [0, 0, -1, H + PAD + 0.01], [0, 0, 0, 1.0]])
        racks = {k: [] for k in LOOK}
        for tilt in TILTS:
            p, h = posed("stand", tilt)
            keep = p if tilt == TILT else {k: m for k, m in p.items() if k.startswith("lid")}
            g = groups(keep, h if tilt == TILT else [], STOWED if tilt == TILT else None, dongles=tilt == TILT)
            for k in g:
                racks[k] += g[k]
        racks["mac"] = macbook(TILT, True)
        # close-up: the T of the spine and the right cross seam (nests lifted out), and one tooth up, one down, on a piece of panel
        tray_only = {k: m for k, m in pc.items() if k.startswith("tray")}
        seam = groups(tray_only, [h for h in hc if h[2] in ("spine", "cross seam")], None, clip_box=box(150, 262, 126, 244, -1, SCREW_Z), dongles=False)          # sectioned on the screw axes
        near = box(-5, 60, TOOTH_Y[0] - 40, TOOTH_Y[0] + 40, 20, 80)
        up = {k: m for k, m in posed("stand", 0.0)[0].items() if k in ("lid-front-l", "tooth-1", "shoe-1", "pad-1")}
        dn = {k: m for k, m in pc.items() if k in ("lid-front-l", "tooth-1", "shoe-1", "pad-1")}
        pv = [h for h in posed("stand", 0.0)[1] if h[2] == "tooth pivot"]
        closeup = scene(seam, move=T.translation_matrix([-150, -126, 0]))
        closeup += scene(groups(up, pv, None, clip_box=near, dongles=False), move=T.translation_matrix([125, -TOOTH_Y[0] + 40, -20]))
        closeup += scene(groups(dn, pv, None, clip_box=near, dongles=False), move=T.translation_matrix([200, -TOOTH_Y[0] + 40, -20]))
        # the handle's story: out with four fingers in it; hanging on a plumb line; the crest opened; a dongle park
        hand = box(-44, 44, M.SILL + 3.0, M.SILL + 25.0, M.ZM - 30, M.ZM + 30).translate(PLACE)
        out_g = groups(pc, [], OUT); out_g["hand"] = [hand ^ box(-1, 400, 0, 400, -FOOT, 99)]
        hung = T.translation_matrix([0, 0, 60]) @ T.rotation_matrix(np.radians(hang_deg), [0, 1, 0], [HANDLE_X, 0, GRIP_Y]) @ T.rotation_matrix(np.pi / 2, [1, 0, 0])
        hang_g = groups(pc, [], OUT); hang_g["hand"] = [hand]
        hang_g["dark"] = [Manifold.cylinder(GRIP_Y - com_all[1] + 30, 0.7, 0.7, 12).rotate([-90, 0, 0]).translate([HANDLE_X, com_all[1] - 30, H + PAD + 1.5])]
        hang_g["ball"] = [Manifold.sphere(5.0, 32).translate([com_all[0], com_all[1], H + PAD + 1.5])]
        cutb = box(LAND_X0 - 24, HANDLE_X + M.CAS_X + 24, LAND_Y - 12, HEIGHT + 1, -1, H + 1) - box(HANDLE_X, HANDLE_X + 80, FACE_Y - 3.6, 400, -1, 99)      # right of the middle the land is cut through its nut traps
        lift = [0, 14, 62]; in_host = box(-200, 200, -20, -2.35, -5, 50).translate(PLACE)
        land_g = {PETG: [pc["tray-fr"] ^ cutb] + [v["m"].translate(lift) for k, v in STOWED.items() if v["mat"] == PETG and k not in H_LOOK], "dark": [pc["tray-rr"] ^ cutb],
                  TPU: [v["m"].translate(lift) for v in STOWED.values() if v["mat"] == TPU] + [pc[k] ^ cutb for k in pc if k.startswith("park")],
                  STEEL: [STOWED["bolts"]["m"] ^ in_host, (STOWED["bolts"]["m"] - in_host).translate(lift)] + [v["m"].translate(lift) for k, v in STOWED.items() if v["mat"] == STEEL and k != "bolts"]}
        fl = box(HANDLE_X + M.CAS_X - 30, LENGTH + 1, LAND_Y - 12, HEIGHT + 60, -1, H + 1)
        park_g = {PETG: [pc["tray-rr"] ^ fl, pc["lid-back-r"] ^ fl] + [v["m"] ^ fl for v in STOWED.values() if v["mat"] == PETG],
                  TPU: [pc["park-3"], pc["park-4"].translate([0, 34, 0]), pc["clip-2"] ^ fl] + [v["m"] ^ fl for v in STOWED.values() if v["mat"] == TPU],
                  "device": [dongle(2, 0), dongle(2, 1), dongle(3, 0).translate([0, 50, 0]), dongle(3, 1).translate([0, 50, 0])], STEEL: [v["m"] ^ fl for v in STOWED.values() if v["mat"] == STEEL]}
        # the second pass: the panel from below, the case on its skids, the player in use, the crest's small things, the cable's way down
        ball = lambda pt, r=1.9: Manifold.sphere(r, 16).translate(list(pt))
        wire = lambda pts, r=1.9: union([Manifold.batch_hull([ball(a, r), ball(b, r)]) for a, b in zip(pts[:-1], pts[1:])])
        hexp = {k: m for k, m in pc.items() if k.startswith(("lid-front", "pad", "tooth", "shoe"))}
        fxc, fyc = POCKETS["fiio"]["c"]; zf = base_z("fiio") + kit.size("fiio")[2] / 2
        use_box = box(-1, XL1 + 1, -3, SP0 + 2, -1, H + 1)
        in_use = groups({k: m for k, m in pc.items() if k in ("tray-fl", "tray-rl", "nest-a", "skid-1")}, [], None, [d for d in DEV if d[1] in ("fiio", "charger")], clip_box=use_box, dongles=False)
        in_use["dark"] = [cylx(3.2, X2 - 15, X2 - 0.4).translate([0, fyc - 9, zf]), box(X2 - 13, X2 - 0.4, fyc + 4, fyc + 14, zf - 3, zf + 3),
                          wire([(X2 - 15, fyc - 9, zf), (52, 20, 8), (30, 30, 6), (22, 50, 5), (30, 64, 5)], 1.3),
                          wire([(X2 - 13, fyc + 9, zf), (60, 48, 9), (62, 62, 16), (70, 84, 22), (X2 - 0.5, 92, 22)])]
        crest_box = box(-1, MID_X + 4, 196, HEIGHT + 30, -1, H + 1)
        crest_g = groups({k: m for k, m in pc.items() if k.startswith(("tray", "park", "nest-c"))}, [], STOWED, [d for d in DEV if d[1] in ("tracker", "legs", "coil_b")], clip_box=crest_box)
        mvs = mover("stand", TILT); pt = lambda f, q: (lambda b: [(b[0] + b[3]) / 2, (b[1] + b[4]) / 2, (b[2] + b[5]) / 2])(f(ball(q, 0.5)).bounding_box())
        port = pt(mvs["front"], (FRONT_X + S0 + MAC_Y - 14, WIDTH / 2 + kit.size("macbook")[0] / 2, H + PAD + 5))
        zc = Z_LID - CABLE["flange"][1] - CABLE["wall"] - CABLE["bore"] / 2
        c1, c2 = [pt(mvs["back"], (x, y, zc)) for x, y in CABLE["at"]]
        kx = POCKETS["charger"]["c"][0] + CHX / 2
        guide = groups(ps, hs, STOWED, stays, macbook(TILT, True))
        guide["ball"] = [wire([port, [port[0], port[1] + 12, port[2] - 6], [c1[0], c1[1] + 22, c1[2] + 6], c1, c2, [c2[0] - 4, 132, c2[2] - 30], [kx + 14, CABLE["keeper"], 26], [kx + 0.6, CABLE["keeper"], 14.5], [kx - 3, CABLE["keeper"], 14.5]])]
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
                     "Compasso, round three: hinge line %.0f mm up at %.0f deg, %g x %.1f x %g closed" % (g40["hinge_line_height_mm"], TILT, LENGTH, ACROSS, CLOSED[2]),
                     [("Closed, up edge toward you: the grip lies inlaid in the crest", scene(groups(pc)), 68, 22),
                      ("Handle out, four fingers in it (block 88 x 22)", scene(out_g), 68, 22),
                      ("Hanging from the grip: plumb line and centre of mass, %.1f deg off level" % abs(hang_deg), scene(hang_g, move=hung), -90, 4),
                      ("Open and packed, from above", scene(groups(po, ho, STOWED, DEV)), -90, 89.9),
                      ("Open and packed", scene(groups(po, ho, STOWED, DEV)), -55, 38),
                      ("Stand with the MacBook Pro 14, from the user's side", scene(groups(ps, hs, STOWED, stays, macbook(TILT, True))), -152, 18),
                      ("Stand from the side: rack at %s deg" % "/".join("%d" % t for t in TILTS), scene(racks), -90, 0),
                      ("Stand from behind: charger, cord and spare cables stay in", scene(groups(ps, hs, STOWED, stays, macbook(TILT, True))), 35, 30),
                      ("M3 seams cut open on the screw axes; the tooth, up and stowed", closeup, -70, 50),
                      ("Handle lifted off: keys, bores, nuts in their traps; rear quadrant dark", scene(land_g), 80, 24),
                      ("Rear shoulder of the crest: two tills, one TPU dongle park drawn out", scene(park_g), 100, 28),
                      ("Underside: TPU runners, clips, and the handle's four soles", scene(groups(pc), lift=0.0, move=flip), -60, 40),
                      ("Laptop panel from below: honeycomb in a solid frame", scene(groups(hexp, [h for h in hc if h[2] in ("lid seam", "tooth pivot") and h[1].bounding_box()[0] < MID_X], None, dongles=False), lift=0.0, move=flip), -60, 50),
                      ("The edge it rides on: two TPU skids on dovetail rails", scene(groups(pc)), -108, 14),
                      ("Player in use: jack and USB-C into the cable pocket, buttons by the cut dam", scene(in_use), -100, 62),
                      ("Crest opened: tracker on edge, USB-C and USB-A parks, microSD beside the plugs", scene(crest_g), 108, 50),
                      ("Cable (red) from the laptop: two clips under the strut, keeper at the gate", scene(guide), 62, 24),
                      ("Printed parts, as they lie on the bed", scene(layout, lift=0.0), -75, 52)], columns=5, pixel=0.42)
    print("done")


if __name__ == "__main__":
    main()
