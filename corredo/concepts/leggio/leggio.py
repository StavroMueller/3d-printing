"""Leggio (the lectern) - Corredo concept "Torre".

One idea: the lid is a lectern. It is two panels on filament-pin hinges; lift the middle and it folds into
an A-frame whose foot bar drops into a rack of notches along the top of the case. The case itself stays
flat on the desk as the 355 mm deep foot. Run:  cd corredo && python3 -I concepts/leggio/leggio.py
"""
import os, sys, json, itertools
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
import kit, render
from kit import WALL, FLOOR, FIT
from manifold3d import Manifold, CrossSection

# --- Parameters (everything about the gear comes from kit) -------------------------------------
NAME = "leggio"
LENGTH, WIDTH, HEIGHT = 355.0, 210.0, 45.0     # closed case; WIDTH is one bed wide
CORNER = 8.0
LID = 4.2                                      # lid panel thickness (7 perimeters of sandwich: skins + infill)
Z_LID = HEIGHT - LID                           # underside of the lid, top of the tray lands = 40.8
CLEAR = Z_LID - FLOOR                          # inside height 39.6
BARREL, PIN = 3.0, 1.1                         # hinge barrel radius, bore radius for 1.75 mm filament
AXIS_Z = Z_LID + LID - BARREL                  # every hinge axis: barrels flush with the lid's outside
FRONT_X = 3.0                                  # tray-to-lid hinge axis
MID_X = 205.0                                  # lid fold: front panel 202 long, strut 144.5
BAR_X = 349.5                                  # the strut's foot bar, which is also the closing latch
PLATE_GAP = 3.6                                # lid plate stops this far from a hinge axis
RAIL = 6.0                                     # tray front rail that carries the hinge
JOINT_X, JOINT_DEPTH = 152.0, 4.2              # tray A / tray B dovetail comb
TILTS = (35.0, 40.0, 45.0)                     # rack positions, degrees
TILT = 40.0                                    # the one drawn
SEAT_Z = Z_LID - 0.5                           # foot bar centre when it sits in a notch
HOOK_S, HOOK_T, HOOK_Y = 14.0, 6.0, (25.0, 185.0)   # quarter-turn hooks: distance up the panel, thickness, where
SLOT = (8.0, 16.4)                             # hook slot in the panel, along slope x across
RECESS = 1.0                                   # hook body nests this deep in the panel
CLIP_Y, CLIP_R, CLIP_W = (86.0, 160.0), 4.0, 12.0
PAD_GAP = 0.5                                  # lid hold-down pads stop this far above each device
HINGE_UP = 11.0                                # ASSUMED: MacBook hinge line above its underside (not in devices.json)
SCREEN = 215.0                                 # push point above the hinge (brief)
SEG = 64

def box(x0, x1, y0, y1, z0, z1):
    return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])

def rod(r, x, z, y0=0.0, y1=WIDTH):
    return Manifold.cylinder(y1 - y0, r, r, SEG).rotate([-90, 0, 0]).translate([x, y0, z])

def tube(r, x, y, z0, z1):
    return Manifold.cylinder(z1 - z0, r, r, SEG).translate([x, y, z0])

def union(items):
    return Manifold.batch_boolean(list(items), __import__("manifold3d").OpType.Add)

def swing(m, deg, x, z):
    """Rotate about the Y-parallel line through (x, z); positive lifts the +X side."""
    return m.translate([-x, 0, -z]).rotate([0, -deg, 0]).translate([x, 0, z])

def outline(name, rot, fit=FIT):
    x, y, _ = kit.size(name); d = kit.DEVICES[name]
    if d.get("shape") in ("disc", "sphere"):
        return CrossSection.circle(x / 2 + fit, 96)
    cs = kit.rounded_rect(x + 2 * fit, y + 2 * fit, d.get("corner_radius", 2.0) + fit)
    return cs.rotate(90) if rot else cs

OUTLINE = kit.rounded_rect(LENGTH, WIDTH, CORNER).translate([LENGTH / 2, WIDTH / 2])

# --- Where everything lives: pocket = (cx, cy, turned 90, [what is stacked in it, bottom first]) --
VX, VY = kit.size("voyager_half")[1] + 2 * FIT, kit.size("voyager_half")[0] + 2 * FIT       # 146 x 141 turned
STRIP_Y0 = WALL + VY + WALL
STRIP_CY = (STRIP_Y0 + WIDTH - WALL) / 2
FX = kit.size("fiio")[0] + 2 * FIT
B0 = JOINT_X + JOINT_DEPTH + WALL                 # first millimetre of tray B's interior
TBX, TBY = kit.size("trackball")[0] + 2 * FIT, kit.size("trackball")[1] + 2 * FIT
CHX, CHY = kit.size("charger")[0] + 2 * FIT, kit.size("charger")[1] + 2 * FIT
CDX, CDY = kit.size("ac_cord")[0] + 2 * FIT, kit.size("ac_cord")[1] + 2 * FIT
DISC = kit.size("usbc_cable")[0] + 2 * FIT
BALL = kit.size("ball")[0]
Y1 = WIDTH - WALL
POCKETS = {
    "voyager":   (RAIL + VX / 2, WALL + VY / 2, True, ["voyager_half", "voyager_half"]),
    "fiio":      (RAIL + FX / 2, STRIP_CY, False, ["fiio"]),
    "legs":      (RAIL + FX + WALL + (kit.size("voyager_legs")[1] + 2 * FIT) / 2, STRIP_CY, True, ["voyager_legs"]),
    "trackball": (B0 + TBX / 2, WALL + TBY / 2, False, ["trackball"]),
    "charger":   (B0 + TBX + WALL + CHX / 2, WALL + CHY / 2, False, ["charger"]),
    "cord":      (B0 + CDX / 2, WALL + TBY + WALL + CDY / 2, False, ["ac_cord"]),
    "cables_a":  (B0 + DISC / 2, Y1 - DISC / 2, False, ["usbc_cable", "usbc_cable"]),
    "cables_b":  (B0 + DISC * 1.5 + WALL, Y1 - DISC / 2, False, ["usbc_cable", "iem"]),
    "cables_c":  (LENGTH - WALL - DISC / 2, WALL + CHY + WALL + DISC / 2, False, ["keyboard_cables", "usbc_cable"]),
    "ball":      (LENGTH - WALL - 23.2, Y1 - 21.2, False, ["ball"]),
}
INTERLEAF = 1.0                                   # TPU sheet between the two keyboard halves, keycaps to keycaps
SHELF = {"fiio", "legs"}                          # shallow things get a raised floor so they lie just under the lid

def stack_height(key):
    names = POCKETS[key][3]
    return sum(kit.size(n)[2] for n in names) + (INTERLEAF + 0.2 if key == "voyager" else 0.0)

def pocket_floor(key):
    return Z_LID - stack_height(key) - 1.5 if key in SHELF else FLOOR

# --- The geometry of the lectern --------------------------------------------------------------
L1, L2 = MID_X - FRONT_X, BAR_X - MID_X

def lectern(tilt):
    """Apex (mid hinge) and foot-bar seat for a tilt; the strut's angle; the rack notch position."""
    t = np.radians(tilt)
    apex = np.array([FRONT_X + L1 * np.cos(t), AXIS_Z + L1 * np.sin(t)])
    drop = apex[1] - SEAT_Z
    seat = np.array([apex[0] + np.sqrt(L2 ** 2 - drop ** 2), SEAT_Z])
    return apex, seat, np.degrees(np.arctan2(seat[1] - apex[1], seat[0] - apex[0]))

NOTCHES = [float(lectern(t)[1][0]) for t in TILTS]
segs = lambda y0, y1, n: [(y0 + i * (y1 - y0) / n + 0.2, y0 + (i + 1) * (y1 - y0) / n - 0.2) for i in range(n)]
FRONT_SEGS, MID_SEGS = segs(8.0, WIDTH - 8.0, 7), segs(4.0, WIDTH - 4.0, 7)

# --- Tray: one slab with the pockets carved out, then cut in two at the dovetail comb -------------
def build_tray():
    body = Manifold.extrude(OUTLINE, Z_LID)
    body += Manifold.extrude(OUTLINE, HEIGHT) ^ box(LENGTH - WALL, LENGTH, 0, WIDTH, 0, HEIGHT)      # rear bumper
    cuts = []
    for key, (cx, cy, rot, names) in POCKETS.items():
        zb = pocket_floor(key)
        if key == "ball":
            r = BALL / 2 + FIT
            cuts += [Manifold.sphere(r, 96).translate([cx, cy, zb + r]), tube(r, cx, cy, zb + r, HEIGHT + 1), tube(6, cx, cy, -1, zb + 3)]
        else:
            cuts.append(Manifold.extrude(outline(names[0], rot), HEIGHT + 1 - zb).translate([cx, cy, zb]))
            cuts.append(tube(7 if key == "legs" else 11, cx, cy, -1, zb + 1))                       # push-through
    # hook stowage: a shallow pocket in the land beside the legs
    sx, sy = hook_stow_xy()
    cuts += [box(sx - 8.6, sx + 8.6, sy - 14.8, sy + 14.8, HOOK_STOW_Z, HEIGHT + 1), tube(4, sx, sy, -1, HOOK_STOW_Z + 1)]
    # finger scoops: through webs between neighbouring wells, and a thumb notch in the side wall for the keyboards
    a, b, c, bl = POCKETS["cables_a"], POCKETS["cables_b"], POCKETS["cables_c"], POCKETS["ball"]
    cuts.append(box(a[0], b[0], a[1] - 10, a[1] + 10, FLOOR + 6, HEIGHT + 1))
    cuts.append(box(bl[0] - 9, bl[0] + 9, c[1], bl[1], FLOOR + 22, HEIGHT + 1))
    tb, ch = POCKETS["trackball"], POCKETS["charger"]
    cuts.append(box(tb[0], ch[0], tb[1] - 12, tb[1] + 12, FLOOR + 16, HEIGHT + 1))
    v = POCKETS["voyager"]
    cuts.append(box(v[0] - 16, v[0] + 16, -1, v[1], FLOOR + 14, HEIGHT + 1))
    fi = POCKETS["fiio"]
    cuts.append(box(fi[0] - 12, fi[0] + 12, fi[1], WIDTH + 1, pocket_floor("fiio") + 3, HEIGHT + 1))
    # the rack: notches for the strut's foot bar, and channels where the closed lid's barrels and bar lie
    for x in NOTCHES:
        cuts += [rod(3.2, x, SEAT_Z + 0.2, -1, WIDTH + 1), box(x - 3.2, x + 3.2, -1, WIDTH + 1, SEAT_Z + 0.2, HEIGHT + 1)]
    cuts += [rod(3.9, MID_X, AXIS_Z, -1, WIDTH + 1), box(MID_X - 3.9, MID_X + 3.9, -1, WIDTH + 1, AXIS_Z, HEIGHT + 1)]
    cuts += [rod(3.3, BAR_X, AXIS_Z, -1, WIDTH + 1), box(BAR_X - 3.3, BAR_X + 3.3, -1, WIDTH + 1, AXIS_Z, HEIGHT + 1)]
    for y in CLIP_Y:                                                                                # sockets for the TPU clips
        cuts.append(box(BAR_X - CLIP_R - 0.1, BAR_X + CLIP_R + 0.1, y - CLIP_W / 2 - 0.1, y + CLIP_W / 2 + 0.1, AXIS_Z - 12, HEIGHT + 1))
    body -= union(cuts)
    # front hinge: tray barrels on the rail, troughs where the lid's barrels turn
    for i, (y0, y1) in enumerate(FRONT_SEGS):
        if i % 2 == 0:
            body += rod(BARREL, FRONT_X, AXIS_Z, y0, y1) + box(0, RAIL, y0, y1, Z_LID - 0.1, AXIS_Z)
        else:
            body -= rod(4.6, FRONT_X, AXIS_Z, y0 - 0.4, y1 + 0.4)
    body -= rod(PIN, FRONT_X, AXIS_Z, -1, WIDTH + 1)
    body -= rod(PIN - 0.05, JOINT_X + JOINT_DEPTH / 2, 20.0, -1, WIDTH + 1)                         # joint lock pin
    # split: B carries dovetail tails that drop into A's comb from above; A's floor runs under them
    tail = CrossSection([[(JOINT_X + JOINT_DEPTH + 0.01, -5.0), (JOINT_X + JOINT_DEPTH + 0.01, 5.0), (JOINT_X, 7.0), (JOINT_X, -7.0)]])
    ys = np.arange(15.0, WIDTH - 10.0, 30.0)
    tails = union([Manifold.extrude(tail.translate([0, y]), HEIGHT + 2 - FLOOR).translate([0, 0, FLOOR]) for y in ys])
    slots = union([Manifold.extrude(tail.offset(0.2).translate([0, y]), HEIGHT + 2 - FLOOR + 0.2).translate([0, 0, FLOOR - 0.2]) for y in ys])
    seam = JOINT_X + JOINT_DEPTH
    tray_b = body ^ (box(seam, LENGTH + 1, -1, WIDTH + 1, -1, HEIGHT + 1) + tails)
    tray_a = (body ^ box(-1, seam - 0.2, -1, WIDTH + 1, -1, HEIGHT + 1)) - slots
    return tray_a, tray_b

HOOK_STOW_Z = Z_LID - 2 * HOOK_T - 0.8
def hook_stow_xy():
    lg = POCKETS["legs"]
    x0 = lg[0] + (kit.size("voyager_legs")[1] + 2 * FIT) / 2 + WALL
    return x0 + 8.6 + 0.6, STRIP_CY

# --- Lid: two panels printed outside-face down ---------------------------------------------------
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
        if h >= 1.0 and key not in SHELF:
            out += [tube(9, px, py, Z_LID - h, Z_LID + 0.1) for px, py in spots if x0 + 10 < px < x1 - 10]
    return out

def build_lid():
    prism = Manifold.extrude(OUTLINE, HEIGHT + 10)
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
    for y in CLIP_Y:                                                     # windows where the clips reach the bare bar
        back -= box(BAR_X - CLIP_R - 0.6, BAR_X + 1, y - CLIP_W / 2 - 1, y + CLIP_W / 2 + 1, 0, HEIGHT + 1)
    back += rod(BARREL, BAR_X, AXIS_Z, 0.5, WIDTH - 0.5)
    back -= rod(PIN, MID_X, AXIS_Z, -1, WIDTH + 1)
    return front ^ prism, back ^ prism

# --- Small parts ---------------------------------------------------------------------------------
def build_hook():
    """Quarter-turn hook, profile on the bed. x = along the panel (0 at the neck), y = out of the panel face."""
    r = lambda x0, x1, y0, y1: CrossSection.square([x1 - x0, y1 - y0]).translate([x0, y0])
    under = LID + 1.2                                                    # the foot clears the panel underside by RECESS + 0.2
    lap = kit.size("macbook")[2]
    prof = (r(-8, 8, -under - 3.5, -under) + r(-2.5, 2.5, -under - 0.1, -RECESS + 0.1) + r(-7, 7, -RECESS, 0.01)
            + r(-7, 3, 0, lap + 0.8) + r(-7, 8, lap + 0.8, lap + 3.8))
    prof = prof.offset(-0.8, __import__("manifold3d").JoinType.Round, 2.0, 24).offset(0.8, __import__("manifold3d").JoinType.Round, 2.0, 24)
    return Manifold.extrude(prof, HOOK_T).translate([0, LID + 1.2 + 3.5, 0])

HOOK_Y0 = LID + 1.2 + 3.5                                                # profile y of the panel face, in print coordinates
def hook_on_lid(hook, y):
    """Place a printed hook into its slot on the CLOSED lid; the lid's pose transform then carries it."""
    return hook.translate([0, -HOOK_Y0, -HOOK_T / 2]).rotate([90, 0, 0]).translate([FRONT_X + HOOK_S, y, HEIGHT])

def build_clip():
    """TPU C-clip, profile on the bed: x along the case, y up. Origin at the bar axis."""
    ring = CrossSection.circle(CLIP_R, 48) - CrossSection.circle(BARREL + 0.05, 48)
    ring -= CrossSection.square([4.6, 10]).translate([-2.3, 0])
    ring = ring ^ CrossSection.square([20, 14.9]).translate([-10, -12])
    foot = CrossSection.square([2 * CLIP_R, 8.6]).translate([-CLIP_R, -12])
    return Manifold.extrude(ring + foot, CLIP_W).translate([CLIP_R, 12, 0])

def clip_in_tray(clip, y):
    return clip.translate([-CLIP_R, -12, -CLIP_W / 2]).rotate([90, 0, 0]).translate([BAR_X, y, AXIS_Z])

def build_sheet():
    x, y, _ = kit.size("voyager_half")
    cs = kit.rounded_rect(x, y, kit.DEVICES["voyager_half"]["corner_radius"]) - CrossSection.circle(9, 48).translate([0, -y / 2 + 16])
    return Manifold.extrude(cs, INTERLEAF)

# --- Build, check ----------------------------------------------------------------------------------
print("Leggio: rack notches at x = %s for tilts %s" % ([round(n, 1) for n in NOTCHES], list(TILTS)))
tray_a, tray_b = build_tray()
lid_front, lid_back = build_lid()
hook, clip, sheet = build_hook(), build_clip(), build_sheet()

def bed(m, flip=False):
    """Put a part on the bed: lids are printed outside-face down."""
    if flip:
        m = m.rotate([180, 0, 0])
    lo = m.bounding_box()[:3]
    return m.translate([-lo[0], -lo[1], -lo[2]])

PRINT = {  # name: (solid in print orientation, material, bed face, count, supports note)
    "tray-a":    (bed(tray_a), "PETG", "floor", 1, "none"),
    "tray-b":    (bed(tray_b), "PETG", "floor", 1, "none"),
    "lid-front": (bed(lid_front, True), "PETG", "outside face", 1, "none"),
    "lid-back":  (bed(lid_back, True), "PETG", "outside face", 1, "none; the round foot bar starts tangent to the bed"),
    "hook":      (hook, "PETG", "side (profile on the bed)", 2, "none"),
    "clip":      (clip, "TPU", "side (profile on the bed)", 2, "none"),
    "sheet":     (sheet, "TPU", "flat", 1, "none"),
}
facts = {"name": "Leggio", "slug": NAME, "closed_size_mm": [LENGTH, WIDTH, HEIGHT], "parts": []}
total_solid = total_est = 0.0
grams = {}
for label, (m, material, face, count, supports) in PRINT.items():
    f = kit.check_part(label, m, material)
    shell = m.surface_area() * 1.5 / 1000                               # cm3 in perimeters and skins
    est = (min(f["solid_cm3"], shell) + 0.15 * max(f["solid_cm3"] - shell, 0)) * kit.DENSITY[material]
    f.update(bed_face=face, count=count, supports=supports, estimated_grams_15pct_infill=round(est))
    grams[label] = est
    total_solid += f["solid_grams"] * count; total_est += est * count
    facts["parts"].append(f)
    kit.to_mesh(m).export(os.path.join(HERE, "%s-%s.stl" % (NAME, label)))
facts["weight_g"] = {"solid_upper_bound": round(total_solid), "estimated_at_15pct_infill": round(total_est)}
print("printed weight: <= %d g solid, about %d g at 15%% infill" % (total_solid, total_est))

# --- Poses ---------------------------------------------------------------------------------------
sx, sy = hook_stow_xy()
stowed = [hook.translate([-0.0, 0, 0]).rotate([0, 0, 90]).translate([sx + HOOK_Y0 - 5.2 + 0.0, sy - 0.0, HOOK_STOW_Z + 0.1 + i * HOOK_T]) for i in (0, 1)]
stowed = [s.translate([sx - (s.bounding_box()[0] + s.bounding_box()[3]) / 2, sy - (s.bounding_box()[1] + s.bounding_box()[4]) / 2, 0]) for s in stowed]
clips = [clip_in_tray(clip, y) for y in CLIP_Y]
v = POCKETS["voyager"]
sheet_in = sheet.rotate([0, 0, 90]).translate([v[0], v[1], FLOOR + kit.size("voyager_half")[2] + 0.1])

def devices():
    out = []
    for key, (cx, cy, rot, names) in POCKETS.items():
        z = pocket_floor(key) + 0.05
        for i, n in enumerate(names):
            g = kit.ghost(n)
            g = g.rotate([0, 0, 90]) if rot else g
            if key == "ball":
                z = pocket_floor(key) + FIT
            out.append((n, g.translate([cx, cy, z])))
            z += kit.size(n)[2] + (INTERLEAF + 0.2 if key == "voyager" else 0.0)
    return out

DEV = devices()
closed = {"tray-a": tray_a, "tray-b": tray_b, "lid-front": lid_front, "lid-back": lid_back, "hook-1": stowed[0], "hook-2": stowed[1],
          "clip-1": clips[0], "clip-2": clips[1], "sheet": sheet_in}

def stand_pose(tilt):
    apex, seat, strut = lectern(tilt)
    f = lambda m: swing(m, tilt, FRONT_X, AXIS_Z)
    back = swing(lid_back, strut, MID_X, AXIS_Z).translate([apex[0] - MID_X, 0, apex[1] - AXIS_Z])
    hooks = [f(hook_on_lid(hook, y)) for y in HOOK_Y]
    mx, my, mz = kit.size("macbook")
    s0 = HOOK_S + 3.0 + 0.3                                             # laptop front edge, measured up the panel from the hinge
    mac = f(kit.ghost("macbook").rotate([0, 0, 0]).translate([FRONT_X + s0 + my / 2, WIDTH / 2, HEIGHT + 0.3]).translate([0, 0, 0])
            if False else kit.ghost("macbook").rotate([0, 0, 90]).translate([FRONT_X + s0 + my / 2, WIDTH / 2, HEIGHT + 0.3]))
    parts = {"tray-a": tray_a, "tray-b": tray_b, "lid-front": f(lid_front), "lid-back": back, "hook-1": hooks[0], "hook-2": hooks[1],
             "clip-1": clips[0], "clip-2": clips[1]}
    t = np.radians(tilt)
    rear_under = AXIS_Z + (s0 + my) * np.sin(t) + BARREL * np.cos(t)
    front_under = AXIS_Z + s0 * np.sin(t) + BARREL * np.cos(t)
    geo = {"tilt_deg": tilt, "rear_edge_lift_mm": round(rear_under, 1), "front_edge_lift_mm": round(front_under, 1),
           "hinge_line_height_mm": round(rear_under + HINGE_UP * np.cos(t), 1), "notch_x_mm": round(float(seat[0]), 1),
           "strut_deg_from_desk": round(-strut, 1), "laptop_overhang_past_apex_mm": round(s0 + my - L1 - BARREL, 1)}
    return parts, mac, geo, s0

open_deg = 180.0 + np.degrees(np.arcsin((AXIS_Z - BARREL) / (BAR_X + BARREL - FRONT_X)))
opened = {"tray-a": tray_a, "tray-b": tray_b, "lid-front": swing(lid_front, open_deg, FRONT_X, AXIS_Z),
          "lid-back": swing(lid_back, open_deg, FRONT_X, AXIS_Z), "hook-1": stowed[0], "hook-2": stowed[1], "clip-1": clips[0], "clip-2": clips[1], "sheet": sheet_in}

# --- Clash checks ---------------------------------------------------------------------------------
def pairs(parts):
    return {"%s/%s" % (a, b): round(kit.clash(parts[a], parts[b]), 2) for a, b in itertools.combinations(parts, 2)}

case = union(closed.values())
dev_clash = {}
for n, g in DEV:
    dev_clash[n] = round(dev_clash.get(n, 0.0) + kit.clash(g, case), 2)
dev_dev = sum(kit.clash(a, b) for (_, a), (_, b) in itertools.combinations(DEV, 2))
closed_pairs = pairs(closed)
open_pairs = pairs(opened)
print("(a) devices vs closed case, mm3: worst %.2f  %s" % (max(dev_clash.values()), dev_clash))
print("    devices vs each other: %.2f mm3" % dev_dev)
print("(b) closed case parts vs each other: worst %.2f mm3 over %d pairs" % (max(closed_pairs.values()), len(closed_pairs)))
print("    opened (lid swung %.1f deg) parts vs each other: worst %.2f mm3" % (open_deg, max(open_pairs.values())))
stand_facts = []
for tilt in TILTS:
    parts, mac, geo, s0 = stand_pose(tilt)
    geo["macbook_clash_mm3"] = round(sum(kit.clash(p, mac) for p in parts.values()), 2)
    geo["parts_clash_mm3"] = round(max(pairs(parts).values()), 2)
    stand_facts.append(geo)
    print("(c) stand %2.0f deg: rear edge %.0f mm, hinge line %.0f mm, MacBook clash %.2f mm3, parts clash %.2f mm3" % (
        tilt, geo["rear_edge_lift_mm"], geo["hinge_line_height_mm"], geo["macbook_clash_mm3"], geo["parts_clash_mm3"]))

# --- Tipping (drawn tilt), no ballast assumed: the printed parts at their ESTIMATED weight only ------
def tipping(tilt, ballast=()):
    parts, mac, geo, s0 = stand_pose(tilt)
    t = np.radians(tilt); my = kit.size("macbook")[1]
    s_cm = s0 + my / 2 + 20.0                                           # brief: 20 mm behind the footprint centre, screen open
    n_cm = BARREL + kit.size("macbook")[2] / 2
    loads = [(kit.DEVICES["macbook"]["grams"], FRONT_X + s_cm * np.cos(t) - n_cm * np.sin(t), WIDTH / 2)]
    for k, m in parts.items():
        label = k.rsplit("-", 1)[0] if k[-1].isdigit() else k
        c = kit.to_mesh(m).center_mass
        loads.append((grams[label], c[0], c[1]))
    for key in ballast:
        loads.append((sum(kit.DEVICES[n]["grams"] for n in POCKETS[key][3]), POCKETS[key][0], POCKETS[key][1]))
    w = np.array([l[0] for l in loads]) * 9.81e-3
    x = np.array([l[1] for l in loads]); y = np.array([l[2] for l in loads])
    push_z = geo["hinge_line_height_mm"] + SCREEN                       # screen taken upright: the worst lever
    lap = loads[0]
    return {"laptop_cm_xy_mm": [round(lap[1], 1), round(lap[2], 1)],
            "cm_margin_mm": {"front": round(lap[1], 1), "rear": round(LENGTH - lap[1], 1), "left": round(lap[2], 1), "right": round(WIDTH - lap[2], 1)},
            "push_height_mm": round(push_z, 1),
            "tip_force_N": {"backward_push": round(float((w * (LENGTH - x)).sum() / push_z), 1), "forward_pull": round(float((w * x).sum() / push_z), 1),
                            "sideways": round(float(min((w * y).sum(), (w * (WIDTH - y)).sum()) / push_z), 1)},
            "hook_pull_at_8N_push_N": round(float((8.0 * (SCREEN + 25) - lap[0] * 9.81e-3 * ((L1 + BARREL - s_cm) * np.cos(t) - n_cm * np.sin(t))) / (L1 + BARREL - s0)), 1),
            "laptop_alone_lifts_off_at_N": round(float(lap[0] * 9.81e-3 * ((L1 + BARREL - s_cm) * np.cos(t) - n_cm * np.sin(t)) / (SCREEN + 25)), 1)}

tip = {"%d" % t: tipping(t) for t in TILTS}
tip_ballast = tipping(TILT, ballast=("charger", "cord"))
for t in TILTS:
    k = tip["%d" % t]
    print("tipping %2.0f deg: CoM margins %s mm; tips at %.1f N pushed back, %.1f N pulled forward, %.1f N sideways (push at %.0f mm)" % (
        t, k["cm_margin_mm"], k["tip_force_N"]["backward_push"], k["tip_force_N"]["forward_pull"], k["tip_force_N"]["sideways"], k["push_height_mm"]))
print("   with charger and mains cord left in their pockets (%.0f deg): %s" % (TILT, tip_ballast["tip_force_N"]))
print("   without the hooks the laptop alone pitches off the panel at %.1f N; at 8 N the two hooks share %.1f N" % (
    tip["%d" % TILT]["laptop_alone_lifts_off_at_N"], tip["%d" % TILT]["hook_pull_at_8N_push_N"]))

facts.update(stand={"drawn_tilt_deg": TILT, "positions": stand_facts, "assumed_hinge_above_underside_mm": HINGE_UP},
             tipping={"no_ballast": tip, "drawn_tilt_with_charger_and_cord_in_place": tip_ballast,
                      "note": "Support footprint is the tray, %g x %g mm. Printed parts counted at estimated (15%% infill) weight. No ballast is relied on." % (LENGTH, WIDTH)},
             clash_mm3={"devices_vs_closed_case": dev_clash, "devices_vs_each_other": round(dev_dev, 2), "closed_parts_worst_pair": max(closed_pairs.values()),
                        "opened_parts_worst_pair": max(open_pairs.values()), "closed_pairs": {k: v for k, v in closed_pairs.items() if v > 0}},
             pockets={k: {"holds": p[3], "centre": [round(p[0], 1), round(p[1], 1)], "floor_z": round(pocket_floor(k), 1)} for k, p in POCKETS.items()},
             hardware="1.75 mm filament pins: front hinge 194 mm, lid fold 202 mm, tray joint lock 210 mm")
json.dump(facts, open(os.path.join(HERE, "facts.json"), "w"), indent=1)

# --- Sheet ------------------------------------------------------------------------------------------
if "--no-render" not in sys.argv:
    COL = {"clip-1": render.TPU, "clip-2": render.TPU, "sheet": render.TPU}
    scene = lambda parts: [(kit.to_mesh(m), COL.get(k, render.PETG), 0.25) for k, m in parts.items()]
    gear = [(kit.to_mesh(g), render.ACCENT if n == "ball" else render.DEVICE, 0.5 if n == "ball" else 0.15) for n, g in DEV]
    parts40, mac40, _, _ = stand_pose(TILT)
    stand = scene(parts40) + [(kit.to_mesh(mac40), render.ALUMINIUM, 0.35)]
    layout, x = [], 0.0
    for row, labels in enumerate((("tray-a", "tray-b"), ("lid-front", "lid-back", "sheet"), ("hook", "hook", "clip", "clip"))):
        x = 0.0
        for label in labels:
            m, material = PRINT[label][0], PRINT[label][1]
            ex = m.bounding_box()
            layout.append((kit.to_mesh(m.translate([x, -row * 225.0 if row < 2 else -2 * 225.0 + 150, 0])), render.TPU if material == "TPU" else render.PETG, 0.25))
            x += ex[3] - ex[0] + 15
    g = stand_facts[TILTS.index(TILT)]
    render.sheet(os.path.join(HERE, NAME + ".png"),
                 "Leggio - the lid folds into a lectern on the case: hinge line %.0f mm up at %.0f deg, %g x %g x %g closed" % (g["hinge_line_height_mm"], TILT, LENGTH, WIDTH, HEIGHT),
                 [("Closed, as it goes in the bag", scene(closed), -60, 28),
                  ("Open and packed, from above", scene(opened) + gear, -90, 89.9),
                  ("Open and packed", scene(opened) + gear, -55, 38),
                  ("Lectern with the MacBook Pro 14", stand, -128, 20),
                  ("Lectern from the side: rack at %s deg" % "/".join("%d" % t for t in TILTS), stand, -90, 0),
                  ("Printed parts, as they lie on the bed", layout, -70, 50)], pixel=0.45)
print("done")
