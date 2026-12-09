"""Cavalletto - the trestle. Corredo concept.

Two PETG modules lock side by side into one slab for the bag. On the desk they part and each becomes a
trestle: its lid is the ramp, hinged at the front, and the rear flap (which is also the module's back wall)
folds under as the leg and drops into saddles in the side walls. A flat staple (the grappa) bolts the seam
in the bag and ties the two prows at a set spacing on the desk.

Run:  cd corredo && python3 -I concepts/cavalletto/cavalletto.py
Everything is modelled in "canonical" module coordinates: x across (0 = outer side, W = seam side),
y front to back, z up. The left module is canonical; the right module is its mirror with another layout.
"""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
import numpy as np, trimesh
import kit, render
from manifold3d import Manifold, CrossSection, OpType

NAME = "cavalletto"
FAST = "--fast" in sys.argv            # skip the sheet, for quick geometry checks

# --- Parameters (mm). Device sizes and the bag come from kit, never from here. ---------------------
WL, WR, LM, ZTOP = 196.0, 148.4, 245.0, 43.0   # left (power) and right (keyboard) module widths, length, thickness
SEAM = 0.4                             # air between the two modules in the bag
WALL, FLOOR, FIT = kit.WALL, kit.FLOOR, kit.FIT
LID_T, RAIL = 2.4, 1.0                 # lid plate; TPU rails proud of it
LID_TOP = ZTOP - RAIL
LID_UNDER = LID_TOP - LID_T            # = top of every tray wall
TOP_PLAY = 0.6                         # air between a seated device and the lid
THIN = 0.6                             # skin left under the charger, and (1.0) over it: it is taller than the room
KR = 2.8                               # hinge knuckle radius: 2.0 bore + 1.8 wall
YA, ZAX = 17.6, LID_TOP - KR           # front hinge axis (lid to base)
H = ZTOP - ZAX                         # laptop plane above the hinge axes
RAMP = 199.0                           # front axis to ridge axis; the lid print is RAMP + 2 KR long
YR = YA + RAMP                         # ridge hinge axis (lid to leg)
Y0 = YA + KR + 0.4                     # pockets start here; the prow in front carries lip, gutter and hinge
SKIRT_T, SKIRT_Z0, BACK = 1.8, 2.0, 1.2   # the leg's down-turned blade is the module's back face; thin tray wall inside it
Y1 = LM - SKIRT_T - 0.4 - BACK         # inside face of the tray's rear wall
BAND = 4.6                             # right module's seam wall, thick enough for the dovetail channels
UNDER_RIDGE = ZAX - KR - 0.6           # tallest a device may stand under the ridge knuckles
FOOT_LEAN, SADDLE_Z = 6.0, LID_UNDER - 2.2   # the leg's foot sits this far behind the ridge, at this height
GAP = 30.0                             # air between the two trestles on the desk, set by the grappa
LIP_Y, LIP_HALF = (1.2, 4.2), 60.0     # TPU front lip, in a slot behind a two-perimeter front wall
ST_T, ST_LEG, ST_SILL, ST_Z = 5.0, 12.0, 6.0, (8.0, 26.0, 37.0)   # grappa: thickness, leg, sill, z levels
ST_Y = 9.3                             # its centreline in the prow
SLOT_Y = (120.0, 186.8)                # where it sleeps in the seam
LUGS = (36.0, 112.0, 232.0)            # dovetail lug stations along the seam
LUG_LEN, LUG_Z, LUG_OUT, SLIDE = 14.0, 18.0, 2.4, 15.0
RAILS_X = (80.0, 125.0)                # under the laptop's flat belly on both modules, and on the lid's ridge knuckles
RIDGE_LID_KNUCKLES = [(x - 9.0, x + 9.0) for x in RAILS_X]
RIDGE_FLAP_KNUCKLES = [(50.0, 70.6), (89.4, 115.6), (134.4, 144.0)]
PEGS_Y = (40.0, 90.0, 140.0, 190.0)
OPEN_DEG = 105.0                       # lid thrown open for packing
MAC_CG_BACK = 20.0                     # brief: centre of mass this far behind centre with the screen open
PUSH_N, PUSH_UP = 5.0, 215.0
SEG = 48
CLOSED = (WL + SEAM + WR, LM, ZTOP)
assert all(c <= b + 1e-6 for c, b in zip(CLOSED, kit.size("bag"))), "closed case %s does not fit the bag %s" % (CLOSED, kit.size("bag"))


def front_knuckles(w):
    return [(w * f - 11.0, w * f + 11.0) for f in (0.22, 0.5, 0.78)]


# --- Small solids --------------------------------------------------------------------------------
def box(x0, x1, y0, y1, z0, z1):
    return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def union(parts):
    return Manifold.batch_boolean(list(parts), OpType.Add)


def cyl_x(x0, x1, y, z, r, seg=SEG):
    return Manifold.cylinder(x1 - x0, r, r, seg).rotate([0, 90, 0]).translate([x0, y, z])


def cyl_z(x, y, z0, z1, r, seg=SEG):
    return Manifold.cylinder(z1 - z0, r, r, seg).translate([x, y, z0])


def prism_yz(points, x0, x1):
    """Polygon in (y, z) extruded along x."""
    return Manifold.extrude(CrossSection([points]), x1 - x0).transform([[0, 0, 1, x0], [1, 0, 0, 0], [0, 1, 0, 0]])


def prism_xz(points, y0, y1):
    """Polygon in (x, z) extruded along y."""
    flipped = [(z, x) for x, z in points][::-1]
    return Manifold.extrude(CrossSection([flipped]), y1 - y0).transform([[0, 1, 0, 0], [0, 0, 1, y0], [1, 0, 0, 0]])


def turn_x(solid, degrees, y, z):
    """Rotate about a line parallel to x through (y, z). Positive lifts the +y side."""
    return solid.translate([0, -y, -z]).rotate([degrees, 0, 0]).translate([0, y, z])


def mirrored(solid, w=WR):
    return solid.mirror([1, 0, 0]).translate([w, 0, 0])


def rect2(x0, x1, y0, y1):
    return CrossSection.square([x1 - x0, y1 - y0]).translate([x0, y0])


# --- Stand geometry: a triangle of ramp, leg and tray ------------------------------------------------
FOOT_CLOSED = np.array([LM - SKIRT_T / 2, SKIRT_Z0])                 # middle of the leg's bottom edge
LEG = float(np.linalg.norm(FOOT_CLOSED - [YR, ZAX]))                 # ridge axis to foot
DROP = float(np.sqrt(LEG ** 2 - FOOT_LEAN ** 2))
THETA = float(np.degrees(np.arcsin((SADDLE_Z + DROP - ZAX) / RAMP)))  # ramp angle
SD = np.array([np.cos(np.radians(THETA)), np.sin(np.radians(THETA))])  # up the ramp, in (y, z)
ND = np.array([-SD[1], SD[0]])                                        # out of the ramp
RIDGE_UP = np.array([YA, ZAX]) + RAMP * SD
FOOT_UP = RIDGE_UP + [FOOT_LEAN, -DROP]
FOLD = float(np.degrees(np.arctan2(-DROP, FOOT_LEAN) - np.arctan2(*(FOOT_CLOSED - [YR, ZAX])[::-1]))) - THETA
T_LIP = (LIP_Y[1] - YA + H * SD[1]) / SD[0]                           # along the ramp from the axis to the lip face
P_LIP = np.array([YA, ZAX]) + H * ND + T_LIP * SD                     # where the laptop's front edge rests


def lid_pose(solid, degrees):
    return turn_x(solid, degrees, YA, ZAX)


def flap_pose(solid, degrees, fold):
    return lid_pose(turn_x(solid, fold, YR, ZAX), degrees)


def ramp_box(s0, s1, n0, n1, x0=-1.0, x1=WL + 1.0):
    """A box given along (s) and out of (n) the laptop plane, measured from the lip point."""
    return turn_x(box(x0, x1, s0, s1, n0, n1), THETA, 0, 0).translate([0, P_LIP[0], P_LIP[1]])


# --- Pockets ---------------------------------------------------------------------------------------
def footprint(name, rot=False):
    x, y, _ = kit.size(name)
    d = kit.DEVICES[name]
    if d.get("shape") in ("disc", "sphere"):
        return CrossSection.circle(x / 2 + FIT, 96), x + 2 * FIT, x + 2 * FIT
    if rot:
        x, y = y, x
    return kit.rounded_rect(x + 2 * FIT, y + 2 * FIT, d.get("corner_radius", 2.0) + FIT), x + 2 * FIT, y + 2 * FIT


def P(items, x0, y0, rot=False, limit=None, seat=None, scoop=None, holes=((0, 0),), spots=((0, 0),), over=None, window=None):
    """A pocket whose footprint starts at (x0, y0). items stack bottom to top (a number is a TPU interleaf).
    spots: several such stacks side by side in one pocket. over: a wider device resting on ledges above the stack."""
    core, dx, dy = footprint(items[0], rot)
    round_ = kit.DEVICES[items[0]].get("shape") in ("disc", "sphere")
    shape = core
    if len(spots) > 1:
        dx = dx + spots[-1][0] - spots[0][0]
        shape = core = kit.rounded_rect(dx, dy, dy / 2 - 0.01, 96)
    tall = sum(i if isinstance(i, (int, float)) else kit.size(i)[2] for i in items)
    ledge = tall
    if over:
        top, ox, oy = footprint(over)
        shape, dx, dy, tall = core + top, max(dx, ox), max(dy, oy), tall + kit.size(over)[2]
    if seat is None:
        seat = (limit or LID_UNDER - TOP_PLAY) - tall
        seat = FLOOR if seat < FLOOR + 0.6 else seat
    c = [x0 + dx / 2, y0 + dy / 2]
    return dict(items=items, cx=c[0], cy=c[1], dx=dx, dy=dy, rot=rot, round=round_, seat=seat, spots=spots, over=over, ledge=seat + ledge,
                shape=shape.translate(c), core=core.translate(c), scoop=scoop, holes=holes, window=window)


CH, TB, AC, FI, VO = footprint("charger"), footprint("trackball", True), footprint("ac_cord"), footprint("fiio"), footprint("voyager_half")
COIL, BALL_D = kit.size("usbc_cable")[0] + 2 * FIT, kit.size("ball")[0] + 2 * FIT
ROW_B = Y0 + max(CH[2], TB[2]) + WALL                                 # left module, second row
JOINT_L = ROW_B + COIL + WALL                                         # where the left tray is two prints
ROW_C = JOINT_L + WALL
JOINT_R = Y0 + VO[2] + WALL
ROW_R = JOINT_R + WALL
LEFT = dict(w=WL, joint=JOINT_L, seam_wall=WALL, pockets=[
    P(["charger"], WALL, Y0, seat=THIN, scoop=(0, 1, 0), holes=(), window=(60.0, 50.0)),
    P(["trackball"], WALL + CH[1] + WALL, Y0, rot=True, scoop=(0, 1, 0)),
    P(["iem", "voyager_legs"], WALL, ROW_B),
    P(["keyboard_cables"], WALL + COIL + WALL, ROW_B, over="fiio"),
    P(["ac_cord"], 8.8, ROW_C, limit=UNDER_RIDGE, scoop=(1, 0, 0)),
    P(["ball"], 150.0, ROW_C, scoop=(-1, 0, 0)),
])
RIGHT = dict(w=WR, joint=JOINT_R, seam_wall=BAND, pockets=[
    P(["voyager_half", 1.2, "voyager_half"], WALL, Y0, scoop=(0, 1, 0), holes=((-35, 0), (35, 0))),
    P(["usbc_cable", "usbc_cable"], WALL, ROW_R, limit=UNDER_RIDGE, spots=((-COIL / 2 + 0.5, 0), (COIL / 2 - 0.5, 0)), holes=((-35, 0), (35, 0))),
])
BALL_RING = 10.2
BALL_Z = LID_UNDER - TOP_PLAY - kit.size("ball")[2]
BALL_RING_Z = BALL_Z + (kit.size("ball")[0] / 2 - np.sqrt((kit.size("ball")[0] / 2) ** 2 - BALL_RING ** 2)) - 0.05


def ribs(p):
    """Thin PETG ribs that lift a low device to the lid, so it cannot rattle and can be pinched out."""
    bars = []
    if p["seat"] > FLOOR:
        if p["round"]:
            row = [box(p["cx"] - p["dx"], p["cx"] + p["dx"], p["cy"] + o - WALL / 2, p["cy"] + o + WALL / 2, FLOOR - 0.1, p["seat"]) for o in (-21, 0, 21)]
        elif p["dx"] >= p["dy"]:
            n = max(2, int(np.ceil(p["dx"] / 26)))
            row = [box(p["cx"] + o - WALL / 2, p["cx"] + o + WALL / 2, p["cy"] - p["dy"], p["cy"] + p["dy"], FLOOR - 0.1, p["seat"]) for o in np.linspace(-p["dx"] / 2 + 9, p["dx"] / 2 - 9, n)]
        else:
            n = max(2, int(np.ceil(p["dy"] / 26)))
            row = [box(p["cx"] - p["dx"], p["cx"] + p["dx"], p["cy"] + o - WALL / 2, p["cy"] + o + WALL / 2, FLOOR - 0.1, p["seat"]) for o in np.linspace(-p["dy"] / 2 + 9, p["dy"] / 2 - 9, n)]
        bars.append(union(row) ^ Manifold.extrude(p["core"].offset(0.2), 60))
    if p["over"]:                                                      # ledges for the wide device, outside the round well
        ears = [box(p["cx"] + sgn * o - WALL / 2, p["cx"] + sgn * o + WALL / 2, p["cy"] - p["dy"], p["cy"] + p["dy"], FLOOR - 0.1, p["ledge"]) for sgn in (-1, 1) for o in (p["dx"] / 2 - 3.5, p["dx"] / 2 - 9.5)]
        bars.append(union(ears) ^ Manifold.extrude(p["shape"].offset(0.2) - p["core"].offset(0.4), 60))
    return union(bars) if bars else None


def ghosts(layout):
    """The devices where they travel: list of (solid, is_ball, name)."""
    out = []
    for p in layout["pockets"]:
        for ox, oy in p["spots"]:
            z = BALL_Z if p["items"] == ["ball"] else p["seat"]
            for item in p["items"] + ([p["over"]] if p["over"] else []):
                if isinstance(item, (int, float)):
                    z += item
                    continue
                g = kit.ghost(item)
                out.append((g.rotate([0, 0, 90 if p["rot"] else 0]).translate([p["cx"] + ox, p["cy"] + oy, z]), item == "ball", item))
                z += kit.size(item)[2]
    return out


# --- The tray: prow, pockets, seam, saddles -----------------------------------------------------------
def knuckle_gaps(ranges, lo, hi):
    edges = [lo] + [v for a, b in ranges for v in (a - 0.4, b + 0.4)] + [hi]
    return list(zip(edges[::2], edges[1::2]))


def tray(layout, lugs):
    W, seam_wall = layout["w"], layout["seam_wall"]
    y_end = LM - SKIRT_T - 0.4
    plan = (kit.rounded_rect(W, y_end, 5.0).translate([W / 2, y_end / 2]) + rect2(W / 2, W, 0, y_end) + rect2(0, W, y_end / 2, y_end))
    inside = rect2(WALL, W - seam_wall, Y0, Y1)
    collars = CrossSection.batch_boolean([p["shape"].offset(WALL) for p in layout["pockets"]], OpType.Add) ^ inside
    j = layout["joint"]
    body = union([Manifold.extrude(plan, FLOOR), Manifold.extrude(plan - inside, LID_UNDER), Manifold.extrude(collars, LID_UNDER),
                  box(WALL, W - seam_wall, j - WALL, j + WALL, 0, LID_UNDER),                        # the glued double wall
                  box(0, 7, FOOT_UP[0] - 7, FOOT_UP[0] + 7, 0, LID_UNDER), box(W - 7, W, FOOT_UP[0] - 7, FOOT_UP[0] + 7, 0, LID_UNDER)])
    if lugs:                                                                                           # left: seam wall thickened round the grappa slot
        body += box(W - 4.5, W, SLOT_Y[0] - 3.5, SLOT_Y[1] + 2, 0, LID_UNDER)
    for p in layout["pockets"]:
        body -= Manifold.extrude(p["shape"], 60).translate([0, 0, min(FLOOR, p["seat"])])
    for p in layout["pockets"]:
        r = ribs(p)
        if r is not None:
            body += r
        if p["items"] == ["ball"]:
            body += cyl_z(p["cx"], p["cy"], FLOOR - 0.1, BALL_RING_Z, BALL_RING + WALL) - cyl_z(p["cx"], p["cy"], 0, 10, BALL_RING)
        if p["window"]:                                                                                # the charger shows through the floor
            body -= Manifold.extrude(kit.rounded_rect(*p["window"], 6.0), 10).translate([p["cx"], p["cy"], -1])
        for hx, hy in p["holes"]:                                                                      # push-through holes
            body -= cyl_z(p["cx"] + hx, p["cy"] + hy, -1, max(p["seat"], FLOOR) + 0.01, 7.0 if p["items"] != ["ball"] else BALL_RING)
        if p["scoop"]:                                                                                 # thumb scoops, shared with the neighbour
            ux, uy, off = p["scoop"]
            sx, sy = p["cx"] + ux * p["dx"] / 2 - uy * off, p["cy"] + uy * p["dy"] / 2 + ux * off
            body -= cyl_z(sx, sy, max(FLOOR, p["seat"] - 6, LID_UNDER - 26), 60, 10.0)
    # Prow: lip slot, the gutter the laptop's front edge lies in, the grappa's desk seat, the hinge comb.
    body -= box(W / 2 - LIP_HALF, W / 2 + LIP_HALF, LIP_Y[0], LIP_Y[1], 28, 60)
    body -= prism_yz([(2.4, -1), (Y0 - 2.4, -1), (Y0 - 2.4, 14), (Y0 / 2, 14 + Y0 / 2 - 2.4), (2.4, 14)], 8, W - 26)   # hollow keel, roofed at 45 deg
    body -= ramp_box(-30, T_LIP * -1 - KR - 0.4, -0.8, 40)
    body -= box(W - ST_SILL - ST_LEG - 0.4, W + 1, ST_Y - ST_T / 2 - 0.3, ST_Y + ST_T / 2 + 0.3, ST_Z[1] - 0.4, 60)
    body -= box(W - ST_SILL - ST_LEG - 0.4, W - ST_SILL + 0.4, ST_Y - ST_T / 2 - 0.3, ST_Y + ST_T / 2 + 0.3, ST_Z[0] - 0.4, 60)
    for a, b in knuckle_gaps(front_knuckles(W), 0, W):
        body += cyl_x(a, b, YA, ZAX, KR) + box(a, b, YA - KR, YA + KR, 32, ZAX)
    for a, b in front_knuckles(W):
        body -= cyl_x(a - 0.4, b + 0.4, YA, ZAX, KR + 0.4)
    body -= cyl_x(3, W + 1, YA, ZAX, 0.95, 16)                                                         # the filament pin grips here
    # Under the ridge knuckles the walls step down; the leg's foot gets its saddles.
    body -= box(RIDGE_FLAP_KNUCKLES[0][0] - 0.4, RIDGE_FLAP_KNUCKLES[-1][1] + 0.4, YR - KR - 0.4, YR + KR + 0.4, ZAX - KR - 0.4, 60)
    body -= flap_pose(box(-1, W + 1, LM - SKIRT_T - 0.4, LM + 0.4, SKIRT_Z0 - 0.4, 24), THETA, FOLD)
    body += prism_yz([(y_end - 0.1, 5.0), (y_end + 0.8, 6.0), (y_end - 0.1, 7.0)], 20, W - 20)          # snap bead for the leg
    # Seam: dovetail lugs on the left, channels on the right, and the slot the grappa sleeps in.
    for c in LUGS:
        if lugs:
            body += prism_xz([(W - 0.5, LUG_Z - 2), (W + LUG_OUT, LUG_Z - 4.5), (W + LUG_OUT, LUG_Z + 4.5), (W - 0.5, LUG_Z + 2)], c - LUG_LEN / 2, c + LUG_LEN / 2)
        else:
            body -= prism_xz([(W + 0.1, LUG_Z - 3.0), (W - 2.8, LUG_Z - 5.91), (W - 2.8, LUG_Z + 5.91), (W + 0.1, LUG_Z + 3.0)][::-1], c - LUG_LEN / 2 - 0.6, c + LUG_LEN / 2 + 0.4)
            body -= prism_xz([(W + 0.1, LUG_Z - 5.91), (W - 2.8, LUG_Z - 5.91), (W - 2.8, LUG_Z + 5.91), (W + 0.1, LUG_Z + 8.8)][::-1], c - LUG_LEN / 2 - SLIDE - 0.4, c - LUG_LEN / 2 - 0.5)
    body -= box(W - ST_T / 2 - 0.2, W + 1, SLOT_Y[0], SLOT_Y[1], ST_Z[0] - 0.4, 60)
    if lugs:
        body -= cyl_z(W, sum(SLOT_Y) / 2 + 14, ST_Z[1], 60, 9.0)                                           # finger notch over the sleeping grappa
    # Two prints, glued: through-dovetails of the rear part in the front part's wall.
    tabs = [Manifold.extrude(CrossSection([[(x - 5, j), (x - 7, j - WALL), (x + 7, j - WALL), (x + 5, j)]]), 60).translate([0, 0, -1]) for x in (W * 0.17, W * 0.39, W * 0.61, W * 0.83)]
    grown = [Manifold.extrude(CrossSection([[(x - 5.15, j + 0.01), (x - 7.2, j - WALL - 0.01), (x + 7.2, j - WALL - 0.01), (x + 5.15, j + 0.01)]]), 60).translate([0, 0, -1]) for x in (W * 0.17, W * 0.39, W * 0.61, W * 0.83)]
    front_zone = box(-10, W + 10, -10, j, -1, 60)
    whole = lambda part: union([piece for piece in part.decompose() if piece.volume() > 50])      # drop slivers the saddle cut leaves
    return whole(body ^ (front_zone - union(grown))), whole(body ^ (box(-10, W + 10, j, LM + 10, -1, 60) + union(tabs)))


def lid(W, relief=None):
    plate = box(0, W, Y0, YR - KR - 0.4, LID_UNDER, LID_TOP)
    for a, b in front_knuckles(W):
        plate += cyl_x(a, b, YA, ZAX, KR) + box(a, b, YA, Y0 + 0.1, LID_UNDER, LID_TOP)
    for a, b in RIDGE_LID_KNUCKLES:
        plate += cyl_x(a, b, YR, ZAX, KR) + box(a, b, YR - KR - 0.5, YR, LID_UNDER, LID_TOP)
    plate -= cyl_x(-1, W + 1, YA, ZAX, 1.1, 16) + cyl_x(-1, W + 1, YR, ZAX, 1.1, 16)
    for x in RAILS_X:
        for y in PEGS_Y:
            plate -= cyl_z(x, y, 0, 60, 2.5, 24)
    if relief:                                                         # the charger nests into the lid, leaving a 1.0 skin
        top = relief["seat"] + kit.size("charger")[2] + 0.2
        plate -= Manifold.extrude(relief["shape"].offset(1.5), top - LID_UNDER + 0.1).translate([0, 0, LID_UNDER - 0.1])
    return plate


def flap(W):
    outline = kit.rounded_rect(W, 40, SKIRT_T).translate([W / 2, LM - 20]) + rect2(0, W, YR, LM - 10)
    leg = (box(0, W, YR + KR + 0.4, LM, LID_UNDER, LID_TOP) + box(0, W, LM - SKIRT_T, LM, SKIRT_Z0, LID_TOP)) ^ Manifold.extrude(outline, 60)
    for a, b in RIDGE_FLAP_KNUCKLES:
        leg += cyl_x(a, b, YR, ZAX, KR) + box(a, b, YR, YR + KR + 0.5, LID_UNDER, LID_TOP)
    leg -= cyl_x(-1, W + 1, YR, ZAX, 0.95, 16)
    leg -= prism_yz([(LM - SKIRT_T - 0.1, 4.6), (LM - SKIRT_T + 0.7, 6.0), (LM - SKIRT_T - 0.1, 7.4)], 19, W - 19)   # takes the tray's bead
    leg -= Manifold.cylinder(20, 13, 13, SEG).rotate([90, 0, 0]).translate([W / 2, LM + 5, SKIRT_Z0 - 4])            # thumb notch to unsnap
    return leg


def rail(x):
    strip = Manifold.extrude(kit.rounded_rect(9, YR + 2 - YA - 4.5, 2).translate([x, (YR + 2 + YA + 4.5) / 2]), RAIL).translate([0, 0, LID_TOP])
    return strip + union([cyl_z(x, y, LID_TOP - 1.0, LID_TOP + 0.1, 2.5, 24) for y in PEGS_Y])


def lip(W):
    return box(W / 2 - LIP_HALF, W / 2 + LIP_HALF, LIP_Y[0], LIP_Y[1], 28, ZTOP) - ramp_box(0, 60, -0.5, 60)


def grappa():
    """The staple, drawn across the gap: x centred, standing in the prows."""
    half = GAP / 2 + ST_SILL + ST_LEG
    bar = box(-half, half, -ST_T / 2, ST_T / 2, ST_Z[1], ST_Z[2])
    return bar + box(-half, -half + ST_LEG, -ST_T / 2, ST_T / 2, ST_Z[0], ST_Z[1] + 0.1) + box(half - ST_LEG, half, -ST_T / 2, ST_T / 2, ST_Z[0], ST_Z[1] + 0.1)


# --- Build the printed parts, closed pose, canonical coordinates --------------------------------------
L_FRONT, L_REAR = tray(LEFT, lugs=True)
R_FRONT, R_REAR = (mirrored(t) for t in tray(RIGHT, lugs=False))
LID_L, LID_R, LEG_L, LEG_R = lid(WL, LEFT["pockets"][0]), lid(WR), flap(WL), flap(WR)
RAIL_A, RAIL_B, LIP_L, LIP_R, STAPLE = rail(RAILS_X[0]), rail(RAILS_X[1]), lip(WL), lip(WR), grappa()
INTERLEAF = kit.slab(*kit.size("voyager_half")[:2], 1.2, kit.DEVICES["voyager_half"]["corner_radius"])
vp = RIGHT["pockets"][0]
INTERLEAF_PLACED = mirrored(INTERLEAF.translate([vp["cx"], vp["cy"], vp["seat"] + kit.size("voyager_half")[2]]))


def on_bed(solid, flip=None):
    if flip == "over":
        solid = solid.rotate([0, 180, 0])
    elif flip == "face":
        solid = solid.rotate([90, 0, 0])
    lo = solid.bounding_box()
    return solid.translate([-lo[0], -lo[1], -lo[2]])


PRINTS = [  # label, solid in print orientation, material, count, bed face, note
    ("tray-left-front", on_bed(L_FRONT), "PETG", 1, "floor", "none"),
    ("tray-left-rear", on_bed(L_REAR), "PETG", 1, "floor", "none"),
    ("tray-right-front", on_bed(R_FRONT), "PETG", 1, "floor", "none"),
    ("tray-right-rear", on_bed(R_REAR), "PETG", 1, "floor", "none"),
    ("lid-left", on_bed(LID_L, "over"), "PETG", 1, "top face", "none"),
    ("lid-right", on_bed(LID_R, "over"), "PETG", 1, "top face", "none"),
    ("leg-left", on_bed(LEG_L, "over"), "PETG", 1, "top face", "none"),
    ("leg-right", on_bed(LEG_R, "over"), "PETG", 1, "top face", "none"),
    ("grappa", on_bed(STAPLE, "face"), "PETG", 1, "one flat side", "none"),
    ("rail", on_bed(RAIL_A, "over"), "TPU", 4, "running face", "none"),
    ("lip", on_bed(LIP_L, "face"), "TPU", 2, "front face", "none"),
    ("interleaf", on_bed(INTERLEAF), "TPU", 1, "either face", "none"),
]
print("%s: ramp %.2f deg, leg folds %.1f deg, foot at y %.1f" % (NAME, THETA, FOLD, FOOT_UP[0]))
facts_parts = []
for label, solid, material, count, face, supports in PRINTS:
    f = kit.check_part(label, solid, material)
    f.update(count=count, bed_face=face, supports=supports)
    facts_parts.append(f)
    kit.to_mesh(solid).export(os.path.join(HERE, "%s-%s.stl" % (NAME, label)))


# --- Poses ---------------------------------------------------------------------------------------------
def module(side, gap, lid_deg=0.0, fold=0.0):
    """One whole module in the world: list of (label, solid, material). Left sits at x 0..WL, right beyond the gap."""
    place = (lambda s: s) if side == "L" else (lambda s: mirrored(s).translate([WL + gap, 0, 0]))
    trays = [("tray", L_FRONT, "PETG"), ("tray", L_REAR, "PETG")] if side == "L" else \
            [("tray", R_FRONT.translate([WL + gap, 0, 0]), "PETG"), ("tray", R_REAR.translate([WL + gap, 0, 0]), "PETG")]
    lid_part, leg_part, lip_part = (LID_L, LEG_L, LIP_L) if side == "L" else (LID_R, LEG_R, LIP_R)
    out = trays + [("lid", place(lid_pose(lid_part, lid_deg)), "PETG"), ("leg", place(flap_pose(leg_part, lid_deg, fold)), "PETG"),
                   ("rail", place(lid_pose(RAIL_A, lid_deg)), "TPU"), ("rail", place(lid_pose(RAIL_B, lid_deg)), "TPU"), ("lip", place(lip_part), "TPU")]
    if side == "R":
        out.append(("interleaf", INTERLEAF_PLACED.translate([WL + gap, 0, 0]), "TPU"))
    return out


def gear(gap):
    return ghosts(LEFT) + [(mirrored(g).translate([WL + gap, 0, 0]), ball, name) for g, ball, name in ghosts(RIGHT)]


STAPLE_ASLEEP = STAPLE.rotate([0, 0, 90]).translate([WL + SEAM / 2, sum(SLOT_Y) / 2, 0])
STAPLE_ON_DESK = STAPLE.translate([WL + GAP / 2, ST_Y, 0])
closed_L, closed_R = module("L", SEAM), module("R", SEAM)
open_L, open_R = module("L", SEAM, OPEN_DEG), module("R", SEAM, OPEN_DEG)
stand_L, stand_R = module("L", GAP, THETA, FOLD), module("R", GAP, THETA, FOLD)
mx, my, mz = kit.size("macbook")
MAC = kit.ghost("macbook").translate([0, my / 2, 0]).rotate([THETA, 0, 0]).translate([(WL + GAP + WR) / 2, *(P_LIP + 0.3 * SD + 0.05 * ND)])

# --- Clash proofs, mm3 ------------------------------------------------------------------------------------
solid_of = lambda parts: union([s for _, s, _ in parts])
case_closed = solid_of(closed_L + closed_R) + STAPLE_ASLEEP
clash_devices = {}
for g, _, name in gear(SEAM):
    clash_devices[name] = round(clash_devices.get(name, 0) + kit.clash(g, case_closed), 2)
hard_L, hard_R = solid_of([p for p in closed_L if p[2] == "PETG"]), solid_of([p for p in closed_R if p[2] == "PETG"])
clash = {
    "devices_vs_closed_case_mm3": round(sum(clash_devices.values()), 2),
    "left_module_vs_right_module_closed_mm3": round(kit.clash(solid_of(closed_L), solid_of(closed_R)), 2),
    "grappa_asleep_vs_both_modules_mm3": round(kit.clash(STAPLE_ASLEEP, solid_of(closed_L + closed_R)), 2),
    "left_lid_and_leg_vs_its_tray_closed_mm3": round(kit.clash(solid_of(closed_L[2:4]), solid_of(closed_L[:2])), 2),
    "right_lid_and_leg_vs_its_tray_closed_mm3": round(kit.clash(solid_of(closed_R[2:4]), solid_of(closed_R[:2])), 2),
    "stand_vs_macbook_mm3": round(kit.clash(MAC, solid_of(stand_L + stand_R) + STAPLE_ON_DESK), 2),
    "stand_lid_and_leg_vs_tray_left_mm3": round(kit.clash(solid_of(stand_L[2:4]), solid_of(stand_L[:2])), 2),
    "stand_lid_and_leg_vs_tray_right_mm3": round(kit.clash(solid_of(stand_R[2:4]), solid_of(stand_R[:2])), 2),
    "stand_lid_vs_leg_mm3": round(kit.clash(stand_L[2][1], stand_L[3][1]), 2),
    "grappa_on_desk_vs_trays_mm3": round(kit.clash(STAPLE_ON_DESK, solid_of(stand_L[:2] + stand_R[:2])), 2),
    "open_lid_and_leg_vs_tray_left_mm3": round(kit.clash(solid_of(open_L[2:4]), solid_of(open_L[:2] + [open_L[6]])), 2),
}
controls = {   # the same test on things that must collide, to show the zeros above are real
    "control_macbook_dropped_2mm_mm3": round(kit.clash(MAC.translate([0, 0, -2]), solid_of(stand_L + stand_R)), 1),
    "control_charger_vs_lid_without_relief_mm3": round(kit.clash(gear(SEAM)[0][0], lid(WL)), 1),
    "control_right_module_slid_out_of_lock_mm3": round(kit.clash(solid_of(closed_L[:2]), solid_of(closed_R[:2]).translate([0, 0, 6])), 1),
}
clash.update(controls)
assert all(v > 1 for v in controls.values()) and all(abs(v) < 1 for k, v in clash.items() if k not in controls), "clash check failed"
for k, v in clash.items():
    print("clash %-44s %10.2f" % (k, v))
print("clash per device:", clash_devices)

# --- Stand numbers --------------------------------------------------------------------------------------------
s_cg = my / 2 + MAC_CG_BACK + 0.3
cg = P_LIP + s_cg * SD + (mz / 2) * ND                                 # laptop centre of mass, screen open, (y, z)
hinge = P_LIP + (my + 0.3) * SD + mz * ND                              # the laptop's hinge line
rear_edge = P_LIP + (my + 0.3) * SD
push = hinge + [0, PUSH_UP]
support_end = np.array([YA, ZAX]) + H * ND + (RAMP + 2.0) * SD        # last point of the rails, on the ridge knuckles
weight = kit.DEVICES["macbook"]["grams"] / 1000 * 9.81
case_kg = sum(f["solid_grams"] * f["count"] for f in facts_parts) / 1000
tip_laptop = weight * (support_end[0] - cg[0]) / (push[1] - support_end[1])          # laptop rocks back over the ridge
tip_stand = (weight * (LM - cg[0]) + case_kg * 9.81 * (LM - LM / 2)) / push[1]        # everything rolls over the trays' rear edge
closed_size = [round(c, 1) for c in CLOSED]
prow_cm3 = sum(kit.clash(t, box(-10, 500, -10, Y0, -1, 60)) for t in (L_FRONT, R_FRONT)) / 1000
stand = {
    "tilt_deg": round(THETA, 2), "front_edge_height_mm": round(float(P_LIP[1]), 1), "rear_edge_lift_mm": round(float(rear_edge[1]), 1),
    "hinge_line_height_mm": round(float(hinge[1]), 1), "lip_height_mm": round(float(ZTOP - P_LIP[1]), 1),
    "gap_between_trestles_mm": GAP, "footprint_mm": [round(WL + GAP + WR, 1), LM],
    "cg_inside_footprint_front_mm": round(float(cg[0]), 1), "cg_inside_footprint_rear_mm": round(float(LM - cg[0]), 1),
    "cg_ahead_of_last_support_mm": round(float(support_end[0] - cg[0]), 1),
    "tipping_margin_mm": round(float(min(cg[0], LM - cg[0], support_end[0] - cg[0])), 1),
    "push_to_rock_laptop_over_ridge_N": round(float(tip_laptop), 2), "push_to_roll_whole_stand_N": round(float(tip_stand), 2),
    "push_5N_verdict": "holds" if min(tip_laptop, tip_stand) > PUSH_N else "TIPS",
    "sliding": "laptop pushes %.1f N down the ramp against TPU rails and the %.1f mm TPU lip" % (weight * SD[1], ZTOP - P_LIP[1]),
}
for k, v in stand.items():
    print("stand %-36s %s" % (k, v))
payload = {k: kit.DEVICES[k]["grams"] * kit.DEVICES[k].get("count", 1) for k in kit.DEVICES if k not in ("macbook", "bag")}
facts = {
    "name": "Cavalletto", "idea": "Two half-cases that part into a pair of trestles: each lid is a ramp and its back wall folds under as the leg.",
    "closed_size_mm": closed_size, "bag_limit_mm": list(kit.size("bag")), "fits_bag": bool(all(a <= b for a, b in zip(closed_size, kit.size("bag")))),
    "inside_clear_height_mm": round(LID_UNDER - FLOOR, 1),
    "charger": "sits on a %.1f mm floor skin with a %d x %d window, and nests %.1f mm into a lid relief that leaves a 1.0 mm skin" % (THIN, *LEFT["pockets"][0]["window"], THIN + kit.size("charger")[2] + 0.2 - LID_UNDER),
    "printed_grams_solid_upper_bound": round(case_kg * 1000), "printed_grams_estimate": round(case_kg * 1000 - prow_cm3 * 0.6 * kit.DENSITY["PETG"]),
    "estimate_note": "estimate = solid volume with the two prows at 40 percent (walls plus sparse infill)",
    "gear_grams": sum(payload.values()), "parts": facts_parts, "bought": "4 offcuts of 1.75 mm filament as hinge pins; glue for the two tray seams",
    "stand": stand, "clash_mm3": clash, "clash_per_device_mm3": clash_devices,
    "all_parts_fit_bed": bool(all(f["fits_bed"] for f in facts_parts)),
}
json.dump(facts, open(os.path.join(HERE, "facts.json"), "w"), indent=1)
print("closed %s  solid %.0f g  estimate %.0f g  all fit bed: %s" % (closed_size, case_kg * 1000, facts["printed_grams_estimate"], facts["all_parts_fit_bed"]))

# --- Sheet --------------------------------------------------------------------------------------------------------
if not FAST:
    COLOUR = {"PETG": (render.PETG, 0.35), "TPU": (render.TPU, 0.15)}

    def scene(parts, devices=(), extra=()):
        out = [(kit.to_mesh(s), *COLOUR[m]) for _, s, m in parts]
        dev = [kit.to_mesh(g) for g, ball, _ in devices if not ball]
        if dev:
            out.append((trimesh.util.concatenate(dev), render.DEVICE, 0.25))
        out += [(kit.to_mesh(g), render.ACCENT, 0.6) for g, ball, _ in devices if ball]
        return out + list(extra)

    centre = lambda sc: [(m.copy().apply_translation([-CLOSED[0] / 2, -LM / 2, 0]), c, g) for m, c, g in sc]
    grappa_asleep, grappa_desk = ("grappa", STAPLE_ASLEEP, "PETG"), ("grappa", STAPLE_ON_DESK, "PETG")
    mac = (kit.to_mesh(MAC), render.ALUMINIUM, 0.5)
    laid, x, y, row = [], 0.0, 0.0, 0.0
    for label, solid, material, count, _, _ in PRINTS:
        for _ in range(count):
            ex = solid.bounding_box()
            if x + ex[3] > 760:
                x, y, row = 0.0, y + row + 14, 0.0
            laid.append((label, solid.translate([x, y, 0]), material))
            x, row = x + ex[3] + 14, max(row, ex[4])
    on_desk = [p for p in stand_L + stand_R if p[0] != "interleaf"] + [grappa_desk]   # keyboard and its interleaf are out
    packed = closed_L[:2] + closed_R[:2] + open_L[2:] + open_R[2:] + [grappa_asleep]
    render.sheet(os.path.join(HERE, NAME + ".png"), "Cavalletto - two half-cases that part into a pair of trestles", [
        ("closed, as it goes in the bag  %.0f x %.0f x %.0f" % tuple(closed_size), centre(scene(closed_L + closed_R + [grappa_asleep])), -58, 28),
        ("open and packed, from above", centre(scene(packed, gear(SEAM))), -90, 89.9),
        ("open and packed", centre(scene(packed, gear(SEAM))), 118, 38),
        ("stand: %.0f deg, rear edge %.0f mm, hinge line %.0f mm" % (THETA, rear_edge[1], hinge[1]), centre(scene(on_desk, extra=[mac])), 142, 24),
        ("stand from the side", centre(scene(on_desk, extra=[mac])), 180, 3),
        ("every printed part, as it lies on the bed", scene(laid), -70, 50),
    ], pixel=0.5)
    print("wrote", NAME + ".png")
