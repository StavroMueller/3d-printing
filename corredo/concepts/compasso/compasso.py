"""Compasso (the compass) - Corredo concept "Torre".

One idea: the lid is a compass. It is two panels on a filament-pin hinge; lift the fold and the lid stands
up as an A-frame whose foot bar drops into a rack of notches along the top of the case, and the case
itself stays flat on the desk as the foot. Run:  cd corredo && python3 -I concepts/compasso/compasso.py
Frame: x along the case (front hinge at x = 0, the user sits at -x), y across, z up.
"""
import os, sys, json, itertools
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
import kit, render
from kit import WALL, FLOOR, FIT
from manifold3d import Manifold, CrossSection, OpType, JoinType

# --- Parameters (everything about the gear and the bag comes from kit) ---------------------------
NAME = "compasso"
LENGTH, WIDTH, HEIGHT = 345.0, 245.0, 43.0     # closed case: the whole bag envelope, so tray and lid are in quadrants
assert all(c <= b for c, b in zip((LENGTH, WIDTH, HEIGHT), kit.size("bag"))), "closed case does not fit the bag"
CORNER = 8.0
LID = 4.2                                      # lid panel thickness (printed as a sandwich: skins + infill)
Z_LID = HEIGHT - LID                           # underside of the lid, top of the tray lands = 38.8
RELIEF = LID - FLOOR                           # thinned lid over the charger and the earphone well: 1.2 skin left
BARREL, PIN = 3.0, 1.1                         # hinge barrel radius, bore radius for 1.75 mm filament
AXIS_Z = HEIGHT - BARREL                       # every hinge axis: barrels flush with the lid's outside
FRONT_X = 3.0                                  # tray-to-lid hinge axis
MID_X = 193.0                                  # lid fold: front panel 190 long, strut 148 long
BAR_X = 341.0                                  # the strut's foot bar, which is also the closing latch
PLATE_GAP = 3.6                                # lid plate stops this far from a hinge axis
RAIL, REAR = 6.0, 7.0                          # tray front rail (hinge) and rear rail (bar channel, clips)
COMB = 4.2                                     # depth of the dovetail comb at every seam
LID_SEAM = WIDTH / 2
TILTS = (36.0, 40.0, 44.0)                     # rack positions, degrees
TILT = 40.0                                    # the one drawn
SEAT_Z = Z_LID - 0.5                           # foot bar centre when it sits in a notch
HOOK_S, HOOK_T, HOOK_Y = 14.0, 6.0, (WIDTH / 2 - 85, WIDTH / 2 + 85)   # quarter-turn hooks
SLOT = (8.0, 16.4)                             # hook slot in the panel, along slope x across
RECESS = 1.0                                   # hook body nests this deep in the panel
CLIP_Y, CLIP_R, CLIP_W = (62.0, 131.0), 4.0, 12.0
PAD_GAP = 0.5                                  # lid hold-down pads stop this far above each device
HINGE_UP = 11.0                                # ASSUMED: MacBook hinge line above its underside (not in devices.json)
SCREEN = 215.0                                 # push point above the hinge (brief)
SEG = 64

def box(x0, x1, y0, y1, z0, z1):
    return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])

def rod(r, x, z, y0=0.0, y1=WIDTH):
    return Manifold.cylinder(y1 - y0, r, r, SEG).rotate([-90, 0, 0]).translate([x, y0, z])

def rod_x(r, y, z, x0=0.0, x1=LENGTH):
    return Manifold.cylinder(x1 - x0, r, r, SEG).rotate([0, 90, 0]).translate([x0, y, z])

def tube(r, x, y, z0, z1):
    return Manifold.cylinder(z1 - z0, r, r, SEG).translate([x, y, z0])

def union_2d(items):
    return CrossSection.batch_boolean(list(items), OpType.Add)

def union(items):
    return Manifold.batch_boolean(list(items), OpType.Add)

def swing(m, deg, x, z):
    """Rotate about the Y-parallel line through (x, z); positive lifts the +X side."""
    return m.translate([-x, 0, -z]).rotate([0, -deg, 0]).translate([x, 0, z])

def split(body, axis, seam, centres, z0):
    """Cut a solid at x (axis 0) or y (axis 1) = seam. The high side keeps dovetail tails COMB deep that drop
    into the low side's comb from above; below z0 the low side runs on under them."""
    pts = [(seam + 0.01, -5.0), (seam + 0.01, 5.0), (seam - COMB, 7.0), (seam - COMB, -7.0)]
    def prism(c, grow):
        p = [(x, y + c) for x, y in pts] if axis == 0 else [(y + c, x) for x, y in reversed(pts)]
        cs = CrossSection([p])
        cs = cs.offset(grow, JoinType.Miter, 2.0) if grow else cs
        return Manifold.extrude(cs, HEIGHT + 4 - z0 + grow).translate([0, 0, z0 - grow])
    big = 1000.0
    half = lambda lo, hi: box(lo, hi, -big, big, -big, big) if axis == 0 else box(-big, big, lo, hi, -big, big)
    high = body ^ (half(seam, big) + union([prism(c, 0) for c in centres]))
    low = (body ^ half(-big, seam - 0.2)) - union([prism(c, 0.2) for c in centres])
    return low, high

def outline(name, rot, fit=FIT):
    x, y, _ = kit.size(name); d = kit.DEVICES[name]
    if d.get("shape") in ("disc", "sphere"):
        return CrossSection.circle(x / 2 + fit, 96)
    cs = kit.rounded_rect(x + 2 * fit, y + 2 * fit, d.get("corner_radius", 2.0) + fit)
    return cs.rotate(90) if rot else cs

OUTLINE = kit.rounded_rect(LENGTH, WIDTH, CORNER).translate([LENGTH / 2, WIDTH / 2])
EDGE = 1.2                                        # 45 degree chamfer round the bottom and the top edge: nothing sharp against leather
_inset = Manifold.extrude(OUTLINE.offset(-EDGE, JoinType.Round, 2.0, 48), 0.01)
ENVELOPE = Manifold.batch_hull([_inset, Manifold.extrude(OUTLINE, HEIGHT - 2 * EDGE).translate([0, 0, EDGE]), _inset.translate([0, 0, HEIGHT - 0.01])])

# --- Where everything lives. Two bands across the width, cut by the seams into four quadrants --------
pk = lambda n: [v + 2 * FIT for v in kit.size(n)[:2]]
(VY, VX), (TBX, TBY), (CHX, CHY), (CDX, CDY), (FX, FY) = pk("voyager_half"), pk("trackball"), pk("charger"), pk("ac_cord"), pk("fiio")
DISC = pk("usbc_cable")[0]
BALL = kit.size("ball")[0]
LEGS = kit.size("voyager_legs")                    # the leg bundle stands on its long edge
SEAM_X = RAIL + VX + COMB                          # tray seam across the length: front quadrants / rear quadrants
SEAM_Y = WALL + VY + COMB                          # tray seam along the length
B0, YB = SEAM_X + WALL, SEAM_Y + WALL              # first millimetre behind / beside the seams
XR = LENGTH - REAR                                 # last millimetre of pocket in front of the rear rail
assert YB + CHY <= WIDTH - WALL + 1e-6 and B0 + DISC + WALL + CHX <= XR + 1e-6, "charger band does not fit"
assert YB + CDY + WALL + FY <= WIDTH - WALL + 1e-6, "cord and player do not fit side by side"
POCKETS = {  # key: (cx, cy, turned 90, [what is stacked in it, bottom first])
    "voyager":   (RAIL + VX / 2, WALL + VY / 2, True, ["voyager_half", "voyager_half"]),
    "cord":      (SEAM_X - COMB - CDX / 2, YB + CDY / 2, False, ["ac_cord"]),
    "fiio":      (SEAM_X - COMB - FX / 2, YB + CDY + WALL + FY / 2, False, ["fiio"]),
    "legs":      (RAIL + 11.6, YB + 1 + (LEGS[0] + 1) / 2, False, ["voyager_legs"]),
    "trackball": (B0 + TBX / 2, WALL + TBY / 2, False, ["trackball"]),
    "ball":      (B0 + BALL / 2 + FIT, WALL + TBY + WALL + 28.0, False, ["ball"]),
    "cables_a":  (XR - DISC / 2, WALL + DISC / 2, False, ["keyboard_cables", "iem"]),
    "cables_b":  (XR - DISC / 2 - 20.0, SEAM_Y - COMB - DISC / 2, False, ["usbc_cable", "usbc_cable"]),
    "cables_c":  (B0 + DISC / 2, YB + DISC / 2, False, ["usbc_cable", "usbc_cable"]),
    "charger":   (B0 + DISC + WALL + CHX / 2, YB + CHY / 2, False, ["charger"]),
}
INTERLEAF = 1.0                                   # TPU sheet between the two keyboard halves, keycaps to keycaps
SHELF = {"fiio"}                                  # the thin player lies on a ledge just under the lid, over an open well
LEDGE = 5.0
VOID_MIN = 3.0                                    # lightening cells narrower than this are left solid
RELIEVED = {"charger", "cables_a"}                # taller than the tray: they stand up into a relief in the lid
BALL_SEAT = 6.0                                   # the ball sits in a 12 mm hole in the floor, 1 mm down

def item_height(n):
    return LEGS[1] if n == "voyager_legs" else kit.size(n)[2]

def stack_height(key):
    return sum(item_height(n) for n in POCKETS[key][3]) + (INTERLEAF + 0.2 if key == "voyager" else 0.0)

def pocket_floor(key):
    if key == "ball":
        return FLOOR - (BALL / 2 - np.sqrt((BALL / 2) ** 2 - BALL_SEAT ** 2))
    return Z_LID - stack_height(key) - 1.5 if key in SHELF or key == "legs" else FLOOR   # the legs stand on a solid step

def pocket_outline(key):
    cx, cy, rot, names = POCKETS[key]
    if key == "legs":
        return kit.rounded_rect(LEGS[2] + 2 * FIT, LEGS[0] + 2 * FIT, 0.3)
    return outline(names[0], rot)

for key in POCKETS:
    top = pocket_floor(key) + stack_height(key)
    assert top <= (HEIGHT - FLOOR - 0.3 if key in RELIEVED else Z_LID - 0.3), "%s does not fit under the lid (%.1f)" % (key, top)

# --- The geometry of the compass --------------------------------------------------------------
L1, L2 = MID_X - FRONT_X, BAR_X - MID_X

def lectern(tilt):
    """Apex (the fold) and foot-bar seat for a tilt; the strut's angle; the rack notch position."""
    t = np.radians(tilt)
    apex = np.array([FRONT_X + L1 * np.cos(t), AXIS_Z + L1 * np.sin(t)])
    drop = apex[1] - SEAT_Z
    assert drop < L2, "strut too short for %g degrees" % tilt
    seat = np.array([apex[0] + np.sqrt(L2 ** 2 - drop ** 2), SEAT_Z])
    return apex, seat, np.degrees(np.arctan2(seat[1] - apex[1], seat[0] - apex[0]))

NOTCHES = [float(lectern(t)[1][0]) for t in TILTS]
segs = lambda y0, y1, n: [(y0 + i * (y1 - y0) / n + 0.2, y0 + (i + 1) * (y1 - y0) / n - 0.2) for i in range(n)]
FRONT_SEGS, MID_SEGS = segs(8.0, WIDTH - 8.0, 9), segs(4.0, WIDTH - 4.0, 9)
HOOK_STOW_Z = Z_LID - 2 * HOOK_T - 0.8
def hook_stow_xy():
    return RAIL + 11.6, WIDTH - WALL - 16.5

# --- Tray: one slab with the pockets carved out, then cut into quadrants at the dovetail combs -----
def build_tray():
    body = Manifold.extrude(OUTLINE, Z_LID) ^ ENVELOPE
    cuts = []
    for key, (cx, cy, rot, names) in POCKETS.items():
        zb = pocket_floor(key)
        if key == "ball":
            cuts += [tube(BALL / 2 + FIT, cx, cy, FLOOR, HEIGHT + 1), tube(BALL_SEAT, cx, cy, -1, FLOOR + 1)]
        else:
            cuts.append(Manifold.extrude(pocket_outline(key), HEIGHT + 1 - zb).translate([cx, cy, zb]))
            if key in SHELF:                                                                        # a well under the ledge it lies on
                cuts.append(Manifold.extrude(pocket_outline(key).offset(-LEDGE, JoinType.Round, 2.0, 24), HEIGHT).translate([cx, cy, FLOOR]))
            cuts.append(tube(5 if key == "legs" else 11, cx, cy, -1, zb + 1))                       # push-through
    sx, sy = hook_stow_xy()
    cuts += [box(sx - 8.6, sx + 8.6, sy - 14.8, sy + 14.8, HOOK_STOW_Z, HEIGHT + 1), box(sx - 5, sx + 5, sy - 11, sy + 11, FLOOR, HEIGHT), tube(4, sx, sy, -1, FLOOR + 1)]
    # lightening: every land that is not a wall, a rail or a seam is emptied down to the floor
    walls = union_2d([pocket_outline(k).offset(WALL, JoinType.Round, 2.0, 48).translate(POCKETS[k][:2]) for k in POCKETS])
    walls += CrossSection.square([17.2 + 2 * WALL, 29.6 + 2 * WALL], center=True).translate([sx, sy])
    keep = (CrossSection.square([RAIL + WALL, WIDTH]) + CrossSection.square([COMB + WALL + 0.2, WIDTH]).translate([SEAM_X - COMB - 0.2, 0])
            + CrossSection.square([LENGTH, COMB + WALL + 0.2]).translate([0, SEAM_Y - COMB - 0.2])
            + union_2d([CrossSection.square([LENGTH - BAR_X + CLIP_R + 2, CLIP_W + 4]).translate([BAR_X - CLIP_R - 2, y - CLIP_W / 2 - 2]) for y in CLIP_Y]))
    void = OUTLINE.offset(-WALL, JoinType.Round, 2.0, 48) - walls - keep
    void = void.offset(-VOID_MIN / 2, JoinType.Round, 2.0, 24).offset(VOID_MIN / 2 - 0.01, JoinType.Round, 2.0, 24)
    cuts.append(Manifold.extrude(void, HEIGHT).translate([0, 0, FLOOR]))
    # finger scoops through the webs between neighbours, and a thumb notch in the side wall for the keyboards
    P = POCKETS
    a, b, c, ch, tb, bl, v, fi = (P[k] for k in ("cables_a", "cables_b", "cables_c", "charger", "trackball", "ball", "voyager", "fiio"))
    cuts.append(box(b[0] - 10, a[0] + 10, a[1], b[1], FLOOR + 6, HEIGHT + 1))
    cuts.append(box(c[0], ch[0], c[1] - 12, c[1] + 12, FLOOR + 10, HEIGHT + 1))
    cuts.append(box(bl[0] - 9, bl[0] + 9, tb[1], bl[1], FLOOR + 22, HEIGHT + 1))
    cuts.append(box(v[0] - 16, v[0] + 16, -1, v[1], FLOOR + 14, HEIGHT + 1))
    cuts.append(box(fi[0] - FX / 2 - 14, fi[0], fi[1] - 11, fi[1] + 11, pocket_floor("fiio") + 3, HEIGHT + 1))
    # the rack: notches for the strut's foot bar, and channels where the closed lid's barrels and bar lie
    for x in NOTCHES:
        cuts += [rod(3.2, x, SEAT_Z + 0.2, -1, WIDTH + 1), box(x - 3.2, x + 3.2, -1, WIDTH + 1, SEAT_Z + 0.2, HEIGHT + 1)]
    cuts += [rod(3.9, MID_X, AXIS_Z, -1, WIDTH + 1), rod(3.3, BAR_X, AXIS_Z, -1, WIDTH + 1)]
    for y in CLIP_Y:                                                                                # sockets for the TPU clips
        cuts.append(box(BAR_X - CLIP_R - 0.1, LENGTH + 1, y - CLIP_W / 2 - 0.1, y + CLIP_W / 2 + 0.1, AXIS_Z - 12, HEIGHT + 1))
    body -= union(cuts)
    for i, (y0, y1) in enumerate(FRONT_SEGS):                            # front hinge: barrels on the rail, troughs for the lid's
        if i % 2 == 0:
            body += rod(BARREL, FRONT_X, AXIS_Z, y0, y1) + box(0, RAIL, y0, y1, Z_LID - 0.1, AXIS_Z)
        else:
            body -= rod(4.6, FRONT_X, AXIS_Z, y0 - 0.4, y1 + 0.4)
    body -= rod(PIN, FRONT_X, AXIS_Z, -1, WIDTH + 1)
    body -= rod(PIN - 0.05, SEAM_X - COMB / 2, 20.0, -1, WIDTH + 1) + rod_x(PIN - 0.05, SEAM_Y - COMB / 2, 13.0, -1, LENGTH + 1)   # lock pins
    front, rear = split(body, 0, SEAM_X, [y for y in np.arange(18.0, WIDTH - 10, 30.0) if abs(y - SEAM_Y) > 16], FLOOR)
    xs = [x for x in np.arange(24.0, LENGTH - 12, 30.0) if abs(x - SEAM_X) > 14]
    fl, fr = split(front, 1, SEAM_Y, xs, FLOOR)
    rl, rr = split(rear, 1, SEAM_Y, xs, FLOOR)
    return fl, fr, rl, rr

# --- Lid: two panels, each in two halves, printed outside-face down -------------------------------
def knuckle(axis_x, side, y0, y1):
    """Hinge barrel for a plate lying on the `side` (+1/-1) of the axis. Round below, square on the outside face."""
    a, b = sorted((axis_x - side * BARREL, axis_x + side * (PLATE_GAP + 0.05)))
    c, d = sorted((axis_x, axis_x + side * (PLATE_GAP + 0.05)))
    return rod(BARREL, axis_x, AXIS_Z, y0, y1) + box(a, b, y0, y1, AXIS_Z, HEIGHT) + box(c, d, y0, y1, Z_LID, AXIS_Z + 0.1)

def pads(x0, x1):
    out = []
    for key, (cx, cy, rot, names) in POCKETS.items():
        h = Z_LID - (pocket_floor(key) + stack_height(key)) - PAD_GAP
        spots = [(cx, cy - 35), (cx, cy + 35)] if key == "voyager" else [(cx, cy)]
        if h >= 1.0 and key not in SHELF and key != 'legs':
            out += [tube(5 if key == 'legs' else 9, px, py, Z_LID - h, Z_LID + 0.1) for px, py in spots if x0 + 10 < px < x1 - 10]
    return out

def build_lid():
    prism = ENVELOPE
    fx0, fx1, bx0 = FRONT_X + PLATE_GAP, MID_X - PLATE_GAP, MID_X + PLATE_GAP
    front = box(fx0, fx1, 0, WIDTH, Z_LID, HEIGHT) + union(pads(fx0, fx1))
    front += union([knuckle(FRONT_X, +1, *s) for i, s in enumerate(FRONT_SEGS) if i % 2 == 1])
    front += union([knuckle(MID_X, -1, *s) for i, s in enumerate(MID_SEGS) if i % 2 == 0])
    for y in HOOK_Y:                                                     # quarter-turn slots and the recess the hook nests in
        x = FRONT_X + HOOK_S
        front -= box(x - SLOT[0] / 2, x + SLOT[0] / 2, y - SLOT[1] / 2, y + SLOT[1] / 2, Z_LID - 1, HEIGHT + 1)
        front -= box(x - 7.2, x + 7.2, y - HOOK_T / 2 - 0.2, y + HOOK_T / 2 + 0.2, HEIGHT - RECESS, HEIGHT + 1)
    front -= rod(PIN, FRONT_X, AXIS_Z, -1, WIDTH + 1) + rod(PIN, MID_X, AXIS_Z, -1, WIDTH + 1)
    back = box(bx0, BAR_X, 0, WIDTH, Z_LID, HEIGHT) + union(pads(bx0, BAR_X))
    back += union([knuckle(MID_X, +1, *s) for i, s in enumerate(MID_SEGS) if i % 2 == 1])
    for key in RELIEVED:                                                 # thinned skin over the things taller than the tray
        cx, cy = POCKETS[key][:2]
        back -= Manifold.extrude(pocket_outline(key).offset(0.6, JoinType.Round, 2.0, 48), RELIEF + 1).translate([cx, cy, Z_LID - 1])
    for y in CLIP_Y:                                                     # windows where the clips reach the bare bar
        back -= box(BAR_X - CLIP_R - 0.6, BAR_X + 1, y - CLIP_W / 2 - 1, y + CLIP_W / 2 + 1, 0, HEIGHT + 1)
    back += rod(BARREL, BAR_X, AXIS_Z, 0.5, WIDTH - 0.5)
    back -= rod(PIN, MID_X, AXIS_Z, -1, WIDTH + 1)
    fl, fr = split(front ^ prism, 1, LID_SEAM, [40.0, 100.0, 160.0], -5.0)
    bl, br = split(back ^ prism, 1, LID_SEAM, [225.0, 275.0, 320.0], -5.0)
    return fl, fr, bl, br

# --- Small parts ---------------------------------------------------------------------------------
HOOK_Y0 = LID + 1.2 + 3.5                                                # print-plane y of the panel's outside face
def build_hook():
    """Quarter-turn hook, profile on the bed. x = up the panel (0 at the neck), y = out of the panel face."""
    r = lambda x0, x1, y0, y1: CrossSection.square([x1 - x0, y1 - y0]).translate([x0, y0])
    under, lap = LID + 1.2, kit.size("macbook")[2]                       # the foot clears the underside by RECESS + 0.2
    prof = (r(-8, 8, -under - 3.5, -under) + r(-2.5, 2.5, -under - 0.1, -RECESS + 0.1) + r(-7, 7, -RECESS, 0.01)
            + r(-7, 3, 0, lap + 0.8) + r(-7, 8, lap + 0.8, lap + 3.8))
    prof = prof.offset(-0.8, JoinType.Round, 2.0, 24).offset(0.8, JoinType.Round, 2.0, 24)
    return Manifold.extrude(prof, HOOK_T).translate([8, HOOK_Y0, 0])

def hook_on_lid(hook, y):
    """Place a printed hook into its slot on the CLOSED lid; the lid's pose transform then carries it."""
    return hook.translate([-8, -HOOK_Y0, -HOOK_T / 2]).rotate([90, 0, 0]).translate([FRONT_X + HOOK_S, y, HEIGHT])

def build_clip():
    """TPU C-clip, profile on the bed: x along the case, y up. Origin at the bar axis."""
    ring = CrossSection.circle(CLIP_R, 48) - CrossSection.circle(BARREL + 0.05, 48)
    ring -= CrossSection.square([4.6, 10]).translate([-2.3, 0])
    ring = ring ^ CrossSection.square([CLIP_R + LENGTH - BAR_X, 14.9]).translate([-CLIP_R, -12])
    foot = CrossSection.square([CLIP_R + LENGTH - BAR_X, 8.6]).translate([-CLIP_R, -12])
    return Manifold.extrude(ring + foot, CLIP_W).translate([CLIP_R, 12, 0])

def clip_in_tray(clip, y):
    return clip.translate([-CLIP_R, -12, -CLIP_W / 2]).rotate([90, 0, 0]).translate([BAR_X, y, AXIS_Z])

def build_sheet():
    x, y, _ = kit.size("voyager_half")
    cs = kit.rounded_rect(x, y, kit.DEVICES["voyager_half"]["corner_radius"]) - CrossSection.circle(9, 48).translate([0, -y / 2 + 16])
    return Manifold.extrude(cs, INTERLEAF)

# --- Build, check ----------------------------------------------------------------------------------
print("Compasso: closed %g x %g x %g in a %s bag; rack notches at x = %s for tilts %s" % (
    LENGTH, WIDTH, HEIGHT, list(kit.size("bag")), [round(n, 1) for n in NOTCHES], list(TILTS)))
TRAY = dict(zip(("tray-fl", "tray-fr", "tray-rl", "tray-rr"), build_tray()))
LIDS = dict(zip(("lid-front-l", "lid-front-r", "lid-back-l", "lid-back-r"), build_lid()))
hook, clip, sheet = build_hook(), build_clip(), build_sheet()

def bed(m, flip=False):
    """Put a part on the bed: lids are printed outside-face down."""
    m = m.rotate([180, 0, 0]) if flip else m
    lo = m.bounding_box()[:3]
    return m.translate([-lo[0], -lo[1], -lo[2]])

PRINT = {k: (bed(m), "PETG", "floor", 1, "none") for k, m in TRAY.items()}   # name: (solid as printed, material, bed face, count, supports)
PRINT.update({k: (bed(m, True), "PETG", "outside face", 1, "none; hinge barrels and the foot bar start tangent to the bed") for k, m in LIDS.items()})
PRINT.update({"hook": (hook, "PETG", "side (profile on the bed)", 2, "none"), "clip": (clip, "TPU", "side (profile on the bed)", 2, "none"),
              "sheet": (sheet, "TPU", "flat", 1, "none")})
facts = {"name": "Compasso", "slug": NAME, "closed_size_mm": [LENGTH, WIDTH, HEIGHT], "bag_mm": list(kit.size("bag")), "parts": []}
total_solid = total_est = 0.0
grams = {}
for label, (m, material, face, count, supports) in PRINT.items():
    f = kit.check_part(label, m, material)
    assert f["fits_bed"] and f["pieces"] == 1, label
    est = f["solid_grams"] * (0.6 if label.startswith("lid") else 1.0)     # lids are sandwich panels: skins, perimeters, 20% infill
    f.update(bed_face=face, count=count, supports=supports, estimated_grams=round(est))
    grams[label] = est
    total_solid += f["solid_grams"] * count; total_est += est * count
    facts["parts"].append(f)
    kit.to_mesh(m).export(os.path.join(HERE, "%s-%s.stl" % (NAME, label)))
facts["weight_g"] = {"solid_upper_bound": round(total_solid), "estimated_lids_as_sandwich": round(total_est)}
print("printed weight: <= %d g solid, about %d g with the lid panels printed as sandwich" % (total_solid, total_est))

# --- Poses ---------------------------------------------------------------------------------------
def centred(m, x, y, z):
    b = m.bounding_box()
    return m.translate([x - (b[0] + b[3]) / 2, y - (b[1] + b[4]) / 2, z - b[2]])

sx, sy = hook_stow_xy()
stowed = [centred(hook, sx, sy, HOOK_STOW_Z + 0.1 + i * (HOOK_T + 0.1)) for i in (0, 1)]
clips = [clip_in_tray(clip, y) for y in CLIP_Y]
v = POCKETS["voyager"]
sheet_in = sheet.rotate([0, 0, 90]).translate([v[0], v[1], FLOOR + kit.size("voyager_half")[2] + 0.15])

def devices():
    out = []
    for key, (cx, cy, rot, names) in POCKETS.items():
        z = pocket_floor(key) + 0.05
        for n in names:
            g = kit.ghost(n)
            if key == "legs":
                g = centred(g.rotate([90, 0, 0]).rotate([0, 0, 90]), 0, 0, 0)
            elif rot:
                g = g.rotate([0, 0, 90])
            out.append((n, g.translate([cx, cy, z])))
            z += item_height(n) + (INTERLEAF + 0.2 if key == "voyager" else 0.0)
    return out

DEV = devices()
small = {"hook-1": stowed[0], "hook-2": stowed[1], "clip-1": clips[0], "clip-2": clips[1], "sheet": sheet_in}
closed = {**TRAY, **LIDS, **small}

def stand_pose(tilt):
    apex, seat, strut = lectern(tilt)
    f = lambda m: swing(m, tilt, FRONT_X, AXIS_Z)
    g = lambda m: swing(m, strut, MID_X, AXIS_Z).translate([apex[0] - MID_X, 0, apex[1] - AXIS_Z])
    my = kit.size("macbook")[1]
    s0 = HOOK_S + 3.0 + 0.3                                             # laptop front edge, measured up the panel from the hinge
    mac = f(kit.ghost("macbook").rotate([0, 0, 90]).translate([FRONT_X + s0 + my / 2, WIDTH / 2, HEIGHT + 0.3]))
    parts = dict(TRAY)
    parts.update({k: (f if "front" in k else g)(m) for k, m in LIDS.items()})
    parts.update({"hook-1": f(hook_on_lid(hook, HOOK_Y[0])), "hook-2": f(hook_on_lid(hook, HOOK_Y[1])), "clip-1": clips[0], "clip-2": clips[1]})
    t = np.radians(tilt)
    rear_under = AXIS_Z + (s0 + my) * np.sin(t) + BARREL * np.cos(t)
    geo = {"tilt_deg": tilt, "rear_edge_lift_mm": round(rear_under, 1), "front_edge_lift_mm": round(AXIS_Z + s0 * np.sin(t) + BARREL * np.cos(t), 1),
           "hinge_line_height_mm": round(rear_under + HINGE_UP * np.cos(t), 1), "notch_x_mm": round(float(seat[0]), 1),
           "strut_deg_from_desk": round(-strut, 1), "laptop_overhang_past_apex_mm": round(s0 + my - L1 - BARREL, 1)}
    return parts, mac, geo, s0

open_deg = 180.0 + np.degrees(np.arcsin((AXIS_Z - BARREL) / (BAR_X + BARREL - FRONT_X)))
opened = {**TRAY, **{k: swing(m, open_deg, FRONT_X, AXIS_Z) for k, m in LIDS.items()}, **small}

# --- Clash checks ---------------------------------------------------------------------------------
def pairs(parts):
    return {"%s/%s" % (a, b): round(kit.clash(parts[a], parts[b]), 2) for a, b in itertools.combinations(parts, 2)}

case = union(closed.values())
dev_clash = {}
for n, g in DEV:
    dev_clash[n] = round(dev_clash.get(n, 0.0) + kit.clash(g, case), 2)
dev_dev = sum(kit.clash(a, b) for (_, a), (_, b) in itertools.combinations(DEV, 2))
closed_pairs, open_pairs = pairs(closed), pairs(opened)
print("(a) devices vs closed case, mm3: worst %.2f  %s" % (max(dev_clash.values()), dev_clash))
print("    devices vs each other: %.2f mm3" % dev_dev)
print("(b) closed case parts vs each other: worst %.2f mm3 over %d pairs" % (max(closed_pairs.values()), len(closed_pairs)))
print("   ", {k: v for k, v in closed_pairs.items() if v > 0.5})
print("    opened (lid swung %.1f deg) parts vs each other: worst %.2f mm3" % (open_deg, max(open_pairs.values())))
stand_facts = []
for tilt in TILTS:
    parts, mac, geo, s0 = stand_pose(tilt)
    geo["macbook_clash_mm3"] = round(sum(kit.clash(p, mac) for p in parts.values()), 2)
    pp = pairs(parts)
    geo["parts_clash_mm3"] = max(pp.values())
    stand_facts.append(geo)
    print("(c) stand %2.0f deg: rear edge %.0f mm, hinge line %.0f mm, MacBook clash %.2f mm3, parts clash %.2f mm3 %s" % (
        tilt, geo["rear_edge_lift_mm"], geo["hinge_line_height_mm"], geo["macbook_clash_mm3"], geo["parts_clash_mm3"],
        {k: v for k, v in pp.items() if v > 0.5}))

# --- Tipping. No ballast assumed: the printed parts at their ESTIMATED weight, and the laptop ----------
def tipping(tilt, ballast=()):
    parts, mac, geo, s0 = stand_pose(tilt)
    t = np.radians(tilt); my = kit.size("macbook")[1]
    s_cm = s0 + my / 2 + 20.0                                           # brief: 20 mm behind the footprint centre, screen open
    n_cm = BARREL + kit.size("macbook")[2] / 2
    loads = [(kit.DEVICES["macbook"]["grams"], FRONT_X + s_cm * np.cos(t) - n_cm * np.sin(t), WIDTH / 2)]
    for k, m in parts.items():
        label = k[:-2] if k[-1].isdigit() else k
        c = kit.to_mesh(m).center_mass
        loads.append((grams[label], c[0], c[1]))
    for key in ballast:
        loads.append((sum(kit.DEVICES[n]["grams"] for n in POCKETS[key][3]), POCKETS[key][0], POCKETS[key][1]))
    w = np.array([l[0] for l in loads]) * 9.81e-3
    x = np.array([l[1] for l in loads]); y = np.array([l[2] for l in loads])
    push_z = geo["hinge_line_height_mm"] + SCREEN                       # screen taken upright: the longest lever
    lap, arm = loads[0], (L1 + BARREL - s_cm) * np.cos(t) - n_cm * np.sin(t)
    return {"laptop_cm_xy_mm": [round(float(lap[1]), 1), round(lap[2], 1)],
            "cm_margin_mm": {"front": round(float(lap[1]), 1), "rear": round(float(LENGTH - lap[1]), 1), "left": round(lap[2], 1), "right": round(WIDTH - lap[2], 1)},
            "push_height_mm": round(push_z, 1),
            "tip_force_N": {"backward_push": round(float((w * (LENGTH - x)).sum() / push_z), 1), "forward_pull": round(float((w * x).sum() / push_z), 1),
                            "sideways": round(float(min((w * y).sum(), (w * (WIDTH - y)).sum()) / push_z), 1)},
            "laptop_alone_pitches_off_at_N": round(float(lap[0] * 9.81e-3 * arm / (SCREEN + 25)), 1),
            "hook_pull_at_8N_push_N": round(float((8.0 * (SCREEN + 25) - lap[0] * 9.81e-3 * arm) / (L1 + BARREL - s0)), 1)}

tip = {"%d" % t: tipping(t) for t in TILTS}
tip_ballast = tipping(TILT, ballast=("cord", "cables_b", "cables_c"))
for t in TILTS:
    k = tip["%d" % t]
    print("tipping %2.0f deg: CoM margins %s mm; tips at %.1f N pushed back, %.1f N pulled forward, %.1f N sideways (push at %.0f mm)" % (
        t, k["cm_margin_mm"], k["tip_force_N"]["backward_push"], k["tip_force_N"]["forward_pull"], k["tip_force_N"]["sideways"], k["push_height_mm"]))
    assert min(k["cm_margin_mm"].values()) >= 40 and k["tip_force_N"]["backward_push"] > 8.0
print("   with mains cord and four USB-C cables left in their pockets (%.0f deg): %s" % (TILT, tip_ballast["tip_force_N"]))
print("   without the hooks the laptop alone pitches off the panel at %.1f N; at an 8 N push the two hooks share %.1f N" % (
    tip["%d" % TILT]["laptop_alone_pitches_off_at_N"], tip["%d" % TILT]["hook_pull_at_8N_push_N"]))

facts.update(stand={"drawn_tilt_deg": TILT, "positions": stand_facts, "assumed_hinge_above_underside_mm": HINGE_UP},
             tipping={"no_ballast": tip, "drawn_tilt_with_cord_and_usb_cables_in_place": tip_ballast,
                      "note": "Support footprint is the tray, %g x %g mm. Printed parts counted at estimated weight (lids x 0.6). No ballast is relied on." % (LENGTH, WIDTH)},
             clash_mm3={"devices_vs_closed_case": dev_clash, "devices_vs_each_other": round(dev_dev, 2), "closed_parts_worst_pair": max(closed_pairs.values()),
                        "opened_parts_worst_pair": max(open_pairs.values()), "closed_pairs_over_zero": {k: v for k, v in closed_pairs.items() if v > 0}},
             pockets={k: {"holds": p[3], "centre": [round(p[0], 1), round(p[1], 1)], "floor_z": round(float(pocket_floor(k)), 1)} for k, p in POCKETS.items()},
             hardware="1.75 mm filament pins: front hinge and lid fold (about 240 mm each), two tray seam lock pins (245 and 345 mm)")
json.dump(facts, open(os.path.join(HERE, "facts.json"), "w"), indent=1)

# --- Sheet ------------------------------------------------------------------------------------------
if "--no-render" not in sys.argv:
    COL = {"clip-1": render.TPU, "clip-2": render.TPU, "sheet": render.TPU}
    scene = lambda parts: [(kit.to_mesh(m), COL.get(k, render.PETG), 0.25) for k, m in parts.items()]
    gear = [(kit.to_mesh(g), render.ACCENT if n == "ball" else render.DEVICE, 0.5 if n == "ball" else 0.15) for n, g in DEV]
    parts40, mac40, _, _ = stand_pose(TILT)
    stand = scene(parts40) + [(kit.to_mesh(mac40), render.ALUMINIUM, 0.35)]
    layout = []
    for row, labels in enumerate((("tray-fl", "tray-rl", "lid-front-l", "lid-back-l"), ("tray-fr", "tray-rr", "lid-front-r", "lid-back-r"),
                                  ("sheet", "hook", "hook", "clip", "clip"))):
        x = 0.0
        for label in labels:
            m, material = PRINT[label][0], PRINT[label][1]
            b = m.bounding_box()
            layout.append((kit.to_mesh(m.translate([x, -row * 165.0, 0])), render.TPU if material == "TPU" else render.PETG, 0.25))
            x += b[3] - b[0] + 14
    g = stand_facts[TILTS.index(TILT)]
    render.sheet(os.path.join(HERE, NAME + ".png"),
                 "Compasso - the lid stands up as a compass on the case: hinge line %.0f mm up at %.0f deg, %g x %g x %g closed" % (
                     g["hinge_line_height_mm"], TILT, LENGTH, WIDTH, HEIGHT),
                 [("Closed, as it goes in the bag", scene(closed), -60, 28),
                  ("Open and packed, from above", scene(opened) + gear, -90, 89.9),
                  ("Open and packed", scene(opened) + gear, -55, 38),
                  ("Stand with the MacBook Pro 14, from behind", stand, 38, 16),
                  ("Stand from the side: rack at %s deg" % "/".join("%d" % t for t in TILTS), stand, -90, 0),
                  ("Printed parts, as they lie on the bed", layout, -70, 50)], pixel=0.45)
print("done")
