"""Libro: a book of two PETG covers on a filament-pin spine, with green TPU pages.

Run:  cd corredo && python3 -I concepts/libro/libro.py

Cover A ("strumenti") lies on the desk and holds the hard instruments. Cover B ("fili") is the one you
lift; it holds the right keyboard half under a page you turn, and wires under fingered pages. The spine
edges of both covers are mitred at TILT: fold the book backwards past flat and the two mitres meet face
to face. That contact is the angle stop, and the book stands as a tent with the laptop on cover B.

Frames. Both covers are designed in "plan" coordinates: x along the spine, y from the hinge axis (y = 0)
to the free edge, z up from the cover's own outer face. Cover A's plan frame is its print frame and the
frame of the closed case. Cover B's true part is its plan model mirrored in y (`true_b`), which is what
gets printed and posed; closed, a feature at plan (x, y) of B sits over plan (x, y) of A.
"""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
import numpy as np
import kit, render
from manifold3d import Manifold, CrossSection, JoinType

NAME = "libro"
WALL, FLOOR, FIT = kit.WALL, kit.FLOOR, kit.FIT

# --- Parameters -------------------------------------------------------------------------------
TILT = 35.0            # deg: mitre of each spine edge; the bed of the stand lies at about this slope
BAG = kit.size("bag")
KNUCKLE_R, PIN_R = 3.0, 1.1    # hinge barrel; 1.75 mm filament in a 2.2 mm teardrop bore
X_LEN, Y_BODY = BAG[0], BAG[1] - KNUCKLE_R     # cover length along the spine, depth from hinge axis to free edge
PAGE = 1.2             # TPU page thickness
COIL_FIT = 0.3         # a coil of cable under a page is soft; it gets less air than a hard device
TOOTH = 2.6            # depth of the dovetail teeth that join the four quarters of a cover
SEAM = TOOTH + 2 * WALL
SEAM_PITCH, SEAM_UNDERCUT, SEAM_GAP = 16.0, 0.9, 0.10
GUSSET = 10.0          # how far down the mitre the knuckle's printable gusset runs
MOVING = 0.4           # clearance between parts that move
TOOTH_W, TOOTH_T, TOOTH_H = 24.0, 3.4, 8.0     # front lip teeth on cover B; closed, they key into cover A
TOOTH_X = (70.0, 275.0)
STRAP_X = (120.0, 300.0)       # latch straps anchored in cover A; their anchors are A's feet
FOOT_X = (20.0, 325.0)         # plain feet of cover B
STRAP_W, STRAP_T, STRAP_REACH = 14.0, 1.4, 13.5
PEG_R, PEG_LEN = 2.0, 5.0
PEG_HOLE_R = PEG_R + kit.TPU_GRIP / 2          # TPU pegs squeeze into undersize holes
STUD_R = 1.5
PLAN_CORNER = 8.0
SCOOP_R = 8.0
FASCIA_W = 12.0

vx, vy, vz = kit.size("voyager_half")
chx, chy, chz = kit.size("charger")
tbx, tby, tbz = kit.size("trackball")
cdx, cdy, cdz = kit.size("ac_cord")
fx, fy, fz = kit.size("fiio")
lgx, lgy, lgz = kit.size("voyager_legs")
coil_z, iem_z = kit.size("usbc_cable")[2], kit.size("iem")[2]
ball_r = kit.size("ball")[0] / 2
disc = kit.size("usbc_cable")[0] + 2 * FIT     # diameter of a coil pocket
TOTAL = BAG[2]
H_A = FLOOR + coil_z + COIL_FIT + PAGE         # cover A: a coil under a flush page
H_B = TOTAL - H_A
assert FLOOR + chz + 0.4 + FLOOR <= TOTAL + 1e-6, "the charger does not fit between the two skins"
assert FLOOR + iem_z + PAGE + coil_z + FLOOR <= TOTAL, "IEM coil + page + cable coil do not stack"
TAN, COS = np.tan(np.radians(TILT)), np.cos(np.radians(TILT))

# Plan grid (closed-plan coordinates). Left column: the keyboard halves, one per cover, then a round stack.
# Right block: cord and two round stacks at the spine, the player and the ball, then charger and trackball.
Y0 = (H_B - (H_B - PAGE - FIT - vz)) * TAN + WALL / COS + 0.1   # the keyboard in B sits high, so it may start this close to the spine
X0, XC = WALL, WALL + vx + 2 * FIT
XS, XR, X1 = XC + SEAM / 2, XC + SEAM, X_LEN - WALL
YL = Y0 + vy + 2 * FIT                         # left column: seam band YL .. YL + SEAM
YR = Y0 + cdx + 2 * FIT                        # right block: seam band YR .. YR + SEAM
YSL, YSR = YL + SEAM / 2, YR + SEAM / 2
Y_FRONT_L, Y_FRONT_R = YL + SEAM, YR + SEAM
RAIL_R = Y_BODY - (Y_FRONT_R + chy + 2 * FIT)  # solid front rail of the right block
assert RAIL_R >= 6.0 and Y_FRONT_L + disc + WALL <= Y_BODY, "front row does not fit the depth"
assert X_LEN - (XS - TOOTH / 2) <= kit.USABLE[0] and YSL + TOOTH / 2 + KNUCKLE_R <= kit.USABLE[1]


# --- Small geometry helpers ---------------------------------------------------------------------
def poly(points):
    p = np.asarray(points, float)
    area = 0.5 * np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1])
    return CrossSection([p if area > 0 else p[::-1]])


def rect(x0, x1, y0, y1, r=0.0):
    if r > 0:
        return kit.rounded_rect(x1 - x0, y1 - y0, r, 24).translate(((x0 + x1) / 2, (y0 + y1) / 2))
    return poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])


def circle(x, y, r, n=72):
    return CrossSection.circle(r, n).translate((x, y))


def join2(sections):
    out = sections[0]
    for s in sections[1:]:
        out = out + s
    return out


def join(solids):
    return Manifold.batch_boolean(list(solids), __import__("manifold3d").OpType.Add)


def up(section, z0, z1):
    return Manifold.extrude(section, z1 - z0).translate([0, 0, z0])


def box(x0, x1, y0, y1, z0, z1):
    return up(rect(x0, x1, y0, y1), z0, z1)


def along_x(section_yz, x0, x1):
    """Extrude a section drawn in (y, z) along x."""
    return Manifold.extrude(section_yz, x1 - x0).transform(np.array([[0, 0, 1, x0], [1, 0, 0, 0], [0, 1, 0, 0.0]]))


def along_y(section_xz, y0, y1):
    """Extrude a section drawn in (x, z) along y."""
    return Manifold.extrude(section_xz, y1 - y0).transform(np.array([[1, 0, 0, 0], [0, 0, -1, y1], [0, 1, 0, 0.0]]))


def teardrop(r):
    """Horizontal bore that prints without support: a circle with a 45 degree roof."""
    a = np.radians(np.arange(-225, 46, 15))
    return poly([(0, r * np.sqrt(2))] + [(r * np.cos(t), r * np.sin(t)) for t in a])


def outline(name, cx, cy, quarter=False, grow=FIT):
    """Plan outline of a device's pocket."""
    x, y, _ = kit.size(name); d = kit.DEVICES[name]
    if d.get("shape") in ("disc", "sphere"):
        return circle(cx, cy, x / 2 + grow, 96)
    if quarter:
        x, y = y, x
    return kit.rounded_rect(x + 2 * grow, y + 2 * grow, d.get("corner_radius", 2.0) + grow).translate((cx, cy))


def seat(name, cx, cy, z, quarter=False):
    """(pocket cutter, ghost) for a device resting at height z, centred on (cx, cy)."""
    turn = [0, 0, 90] if quarter else [0, 0, 0]
    return (kit.pocket(name).rotate(turn).translate([cx, cy, z + FIT]), kit.ghost(name).rotate(turn).translate([cx, cy, z]))


def scoop(x, y, top, r=SCOOP_R):
    return Manifold.sphere(r, 48).translate([x, y, top + 1.0])


# --- Layout (closed-plan coordinates, shared by both covers) -----------------------------------------
VOYAGER = (X0 + vx / 2 + FIT, Y0 + vy / 2 + FIT)                 # both halves, one above the other
STACK_3 = (X0 + disc / 2, Y_FRONT_L + disc / 2)                  # IEMs in A, a coil in B
LEGS = (XC - lgx / 2 - FIT - 3.0, Y_FRONT_L + 22.0)
CORD = (XR + cdy / 2 + FIT, Y0 + cdx / 2 + FIT)                  # turned a quarter, along the seam
ZONE_12 = (XR + cdy + 2 * FIT + WALL, X1, Y0, YR - (fy + 2 * FIT) - WALL)   # two round stacks under pages
zx = (ZONE_12[0] + ZONE_12[1]) / 2
STACKS_12 = [(zx - (disc + WALL) / 2, Y0 + disc / 2 + 0.4), (zx + (disc + WALL) / 2, Y0 + disc / 2 + 0.4)]
FIIO = (ZONE_12[0] + fx / 2 + FIT, YR - fy / 2 - FIT)
BALL = ((FIIO[0] + fx / 2 + FIT + WALL + X1) / 2, YR - ball_r - FIT - 3.0, FLOOR + FIT + ball_r)   # ball centre, closed case
CHARGER = (XR + chx / 2 + FIT, Y_FRONT_R + chy / 2 + FIT)
TRACKBALL = (CHARGER[0] + chx / 2 + FIT + WALL + tbx / 2 + FIT, Y_FRONT_R + tby / 2 + FIT)
ZONE_3 = (X0, X0 + disc + WALL, Y_FRONT_L, Y_FRONT_L + disc)
assert TRACKBALL[0] + tbx / 2 + FIT <= X1 and ZONE_12[1] - ZONE_12[0] >= 2 * disc + WALL and BALL[0] - ball_r - FIT >= FIIO[0] + fx / 2 + FIT + WALL
CORD_Y = (CORD[1] - cdx / 2, CORD[1] + cdx / 2)
ANCHOR_Y = (Y0 - 5.6, YSR)                                       # keyholes for the cord strap: spine beam and seam band


def interior(height):
    """Everything a pocket may occupy: behind the mitred spine face by one wall, measured square to the face."""
    w = WALL / COS
    return along_x(poly([(height * TAN + w, 0), (Y_BODY + 5, 0), (Y_BODY + 5, height + 5), (w - 5 * TAN, height + 5)]), -1, X_LEN + 1)


def cover_body(height):
    plan = kit.rounded_rect(X_LEN, 2 * Y_BODY, PLAN_CORNER).translate((X_LEN / 2, 0)) ^ rect(-1, X_LEN + 1, 0, Y_BODY + 1)
    base = Manifold.batch_hull([up(plan.offset(-0.8, JoinType.Round, 2.0, 24), 0, 0.01), up(plan, 0.8, 0.81)])   # chamfer under
    lid = Manifold.batch_hull([up(plan, height - 0.61, height - 0.6), up(plan.offset(-0.6, JoinType.Round, 2.0, 24), height - 0.01, height)])
    mitre = along_x(poly([(height * TAN, 0), (Y_BODY + 2, 0), (Y_BODY + 2, height), (0, height)]), -1, X_LEN + 1)
    return (base + up(plan, 0.8, height - 0.6) + lid) ^ mitre


# --- Spine: knuckles, their printable gussets, and the room each cover leaves for the other's ----------------
def knuckle_section():
    """Section in (y, z) about the hinge axis: barrel, plus a gusset down the mitre so it prints unsupported."""
    barrel = CrossSection.circle(KNUCKLE_R, 32)
    web = poly([(0, 0), (GUSSET * TAN, -GUSSET), (GUSSET * TAN + 2, -GUSSET), (GUSSET * TAN + 2, 0)])
    return (barrel + poly([(GUSSET * TAN, -GUSSET), (GUSSET * TAN + 2, -GUSSET), (GUSSET * TAN + 2, -GUSSET + 0.5)])).hull() + web


K = knuckle_section()
# What the other cover's knuckle sweeps, seen from this cover, from closed (0) to the stop (180 + 2 TILT).
fat = K.mirror((1, 0)).offset(MOVING, JoinType.Round, 2.0, 24)
K_SWEEP = join2([fat.rotate(phi - 180.0) for phi in np.arange(0.0, 180.0 + 2 * TILT + 0.1, 5.0)])
edges = np.concatenate([np.linspace(0, XS, 7), np.linspace(XS, X_LEN, 10)[1:]])   # A owns even zones, B odd; the seam sits on a zone edge


def spine(body, height, own):
    for i in range(len(edges) - 1):
        a, b = edges[i], edges[i + 1]
        if i % 2 == own:
            lo = a + (MOVING / 2 if i else 0); hi = b - (MOVING / 2 if i < len(edges) - 2 else 0)
            body = body + along_x(K, lo, hi).translate([0, 0, height])
        else:
            body = body - along_x(K_SWEEP, a - MOVING / 2, b + MOVING / 2).translate([0, 0, height])
    return body - along_x(teardrop(PIN_R), -1, X_LEN + 1).translate([0, 0, height])


# --- Front rail: lip teeth (B) and their sockets (A), latch straps, feet ------------------------------
def foot_slot(xc, grow=0.0):
    """Dovetail socket open to the floor and the front face, with a 45 degree roof so it prints."""
    dove = poly([(xc - 6 - grow, Y_BODY + 0.01), (xc + 6 + grow, Y_BODY + 0.01), (xc + 8 + grow, Y_BODY - 3.4 - grow), (xc - 8 - grow, Y_BODY - 3.4 - grow)])
    roof = along_x(poly([(Y_BODY - 4, -1), (Y_BODY + 1, -1), (Y_BODY + 1, 9.4 + grow), (Y_BODY - 4, 4.4 + grow)]), xc - 12, xc + 12)
    return up(dove, 0, 12) ^ roof


def foot(xc):
    return foot_slot(xc) ^ box(xc - 9, xc + 9, Y_BODY - 4, Y_BODY, 0, 12)


def lug_section(grow=0.0):
    """Hook on the strap's tip in closed-case (y, z): its lower face is undercut 45 degrees, so pulling seats it."""
    y0, z0 = Y_BODY - STRAP_T, H_A + 6.0
    s = poly([(y0 + 0.5, z0 + 0.5), (y0 - 2.2, z0 - 2.2), (y0 - 2.2, z0 + 0.8), (y0 + 0.5, z0 + 4.0)])
    return s.offset(grow, JoinType.Miter, 8.0) if grow else s


def cinturino(xc):
    """Latch strap, TPU, in closed-case coordinates: dovetail foot in A, tongue up the front, hook into B."""
    tongue = box(xc - STRAP_W / 2, xc + STRAP_W / 2, Y_BODY - STRAP_T, Y_BODY, 0.0, H_A + STRAP_REACH)
    return foot(xc) + tongue + along_x(lug_section(), xc - STRAP_W / 2, xc + STRAP_W / 2)


def strap_channel(xc, z0, z1):
    return box(xc - STRAP_W / 2 - 0.4, xc + STRAP_W / 2 + 0.4, Y_BODY - STRAP_T - 0.4, Y_BODY + 1, z0, z1)


def tooth(xc):
    section = kit.rounded_rect(TOOTH_W, 2 * TOOTH_H, 2.0, 16).translate((xc, H_B))
    return along_y(section, Y_BODY - TOOTH_T, Y_BODY)


# --- Seams: each cover is four quarters that drop into one another on dovetail teeth -------------------
def dovetails(s0, s1, sign):
    """(along, across) points of a seam with dovetail teeth between s0 and s1; flat at -sign elsewhere."""
    h, u, pts = TOOTH / 2, SEAM_UNDERCUT, []
    n = int((s1 - s0) // SEAM_PITCH)
    start = (s0 + s1 - n * SEAM_PITCH) / 2
    for k in range(n):
        s = start + k * SEAM_PITCH
        pts += [(s + 4 + u, -h * sign), (s + 4 - u, h * sign), (s + 12 + u, h * sign), (s + 12 - u, -h * sign)]
    return pts


def quarters(cover, sign):
    """Split a cover on its seams. `sign` shifts the seam in the spine beam so it never falls under one of the cover's own knuckles."""
    big, h = 600.0, TOOTH / 2 * sign
    xs = [(-big, -h)] + dovetails(Y0 + 2, YSR - 5, sign) + dovetails(YSR + 5, YSL - 5, sign) + dovetails(YSL + 5, Y_BODY - 4, sign) + [(big, -h)]
    left = poly([(-big, -big)] + [(XS + off, along) for along, off in xs] + [(-big, big)])
    below_l = poly([(-big, -big)] + [(along, YSL + off) for along, off in [(-big, -h)] + dovetails(X0 + 2, XC - 2, sign) + [(big, -h)]] + [(big, -big)])
    below_r = poly([(-big, -big)] + [(along, YSR + off) for along, off in [(-big, -h)] + dovetails(XR + 2, X1 - 2, sign) + [(big, -h)]] + [(big, -big)])
    everything = rect(-big, big, -big, big)
    right = everything - left
    regions = {"dorso-sx": left ^ below_l, "fronte-sx": left - below_l, "dorso-dx": right ^ below_r, "fronte-dx": right - below_r}
    return {k: cover ^ up(r.offset(-SEAM_GAP / 2, JoinType.Miter, 4.0), -5, 60) for k, r in regions.items()}


# --- Pages -------------------------------------------------------------------------------------
def fingers(cx, cy):
    """A page window over a coil: a hole and eight slits, leaving TPU fingers that the coil pushes through."""
    slit = rect(11.0, 31.0, -0.5, 0.5)
    return join2([circle(cx, cy, 13.0, 48)] + [slit.rotate(a).translate((cx, cy)) for a in range(0, 360, 45)])


def coil_zone(cover, height, zone, centres, pegs, seat_z, page_top):
    """Cut a pegged page zone: rebate, coil pockets, lightening voids under the page. Returns (cover, page)."""
    x0, x1, y0, y1 = zone
    top = page_top - PAGE
    pockets = join2([circle(cx, cy, disc / 2, 96) for cx, cy in centres])
    bosses = join2([circle(px, py, PEG_HOLE_R + 2.2, 24) for px, py in pegs])
    void = rect(x0, x1, y0, y1).offset(-WALL, JoinType.Miter, 2.0) - (pockets + bosses).offset(WALL, JoinType.Round, 2.0, 48)
    cover = cover - up(rect(x0, x1, y0, y1), top, height + 1) - (up(pockets + void, FLOOR, height) ^ interior(height))
    cover = cover - join([up(circle(px, py, PEG_HOLE_R, 24), top - PEG_LEN - 1, height) for px, py in pegs])
    if seat_z > FLOOR:       # three spokes lift a thin coil up to the page
        bars = join2([rect(-disc / 2, disc / 2, -WALL / 2, WALL / 2).rotate(a) for a in (0, 60, 120)])
        cover = cover + join([up(bars.translate(c) ^ circle(c[0], c[1], disc / 2, 96), FLOOR - 0.01, seat_z) for c in centres])
    sheet = rect(x0 + 0.2, x1 - 0.2, y0 + 0.2, y1 - 0.2) - join2([fingers(cx, cy) for cx, cy in centres])
    page = up(sheet, top, page_top) + join([up(circle(px, py, PEG_R, 24), top - PEG_LEN, top) for px, py in pegs])
    return cover, page


def corner_pegs(zone, inset=5.0, extra=()):
    x0, x1, y0, y1 = zone
    return [(x0 + inset, y0 + inset), (x1 - inset, y0 + inset), (x0 + inset, y1 - inset), (x1 - inset, y1 - inset)] + list(extra)


PEGS_12 = corner_pegs(ZONE_12, 5.5, [(zx, ZONE_12[2] + 5.5), (zx, ZONE_12[3] - 5.5)])
PEGS_3 = corner_pegs(ZONE_3, 4.6)
keyhole = poly([(-0.8, 1), (-0.8, -3.2), (-2.2, -5.0), (0, -7.2), (2.2, -5.0), (0.8, -3.2), (0.8, 1)])   # a slit over a diamond bore

# --- Cover A: strumenti (the cover that stays on the desk) -------------------------------------------
ghosts_a, ghosts_b = {}, {}
a = cover_body(H_A)
cuts = []
for key, name, (cx, cy), z, quarter in [
        ("voyager_half sx", "voyager_half", VOYAGER, FLOOR, False), ("charger", "charger", CHARGER, FLOOR, False),
        ("trackball", "trackball", TRACKBALL, FLOOR, False), ("ac_cord", "ac_cord", CORD, FLOOR, True),
        ("iem", "iem", STACK_3, FLOOR, False), ("fiio", "fiio", FIIO, H_A - FIT - fz, False),
        ("voyager_legs", "voyager_legs", LEGS, H_A - FIT - lgz, False)]:
    cutter, ghosts_a[key] = seat(name, cx, cy, z, quarter)
    cuts.append(cutter)
cuts.append(Manifold.sphere(ball_r + FIT, 96).translate(list(BALL)))
ghosts_a["ball"] = kit.ghost("ball").translate([BALL[0], BALL[1], BALL[2] - ball_r])
cuts.append(up(outline("fiio", FIIO[0], FIIO[1]), FLOOR, H_A))
a = a - (join(cuts) ^ interior(H_A))
a = a + join([box(FIIO[0] + dx - WALL / 2, FIIO[0] + dx + WALL / 2, FIIO[1] - fy / 2 - FIT - 0.1, YR + 0.1, FLOOR - 0.01, H_A - FIT - fz) for dx in (-32, 0, 32)])
a, page_a = coil_zone(a, H_A, ZONE_12, STACKS_12, PEGS_12, FLOOR, H_A)
for i, c in enumerate(STACKS_12):
    ghosts_a["usbc_cable %d" % (i + 1)] = kit.ghost("usbc_cable").translate([c[0], c[1], FLOOR])
push = [(VOYAGER[0] - 35, VOYAGER[1], 9), (VOYAGER[0] + 35, VOYAGER[1], 9), (CHARGER[0], CHARGER[1], 9), (TRACKBALL[0], TRACKBALL[1], 9),
        (CORD[0], CORD[1], 9), (STACK_3[0], STACK_3[1], 9), (LEGS[0], LEGS[1], 5), (FIIO[0] + 16, FIIO[1], 7), (BALL[0], BALL[1], 6)]
a = a - join([up(circle(x, y, r, 48), -1, 12) for x, y, r in push])
a = a - join([scoop(XC + 1.5, VOYAGER[1], H_A), scoop(XR - 1.5, CHARGER[1], H_A), scoop(LEGS[0], LEGS[1] + lgy / 2 + 4, H_A),
              scoop(STACK_3[0] + disc / 2 + 2.5, STACK_3[1] + 12, H_A), scoop(FIIO[0], YR + 1.0, H_A), scoop(TRACKBALL[0], TRACKBALL[1] + tby / 2 + 4, H_A)])
a = a - join([along_x(keyhole.translate((y, H_A)), CORD[0] - FASCIA_W / 2 - 0.5, CORD[0] + FASCIA_W / 2 + 0.5) for y in ANCHOR_Y])
a = a - join([box(x - TOOTH_W / 2 - 0.2, x + TOOTH_W / 2 + 0.2, Y_BODY - TOOTH_T - 0.2, Y_BODY + 1, H_A - TOOTH_H - 0.2, H_A + 1) for x in TOOTH_X])
a = a - join([strap_channel(x, -1, H_A + 1) + foot_slot(x) for x in STRAP_X])
a = spine(a, H_A, 0)

# --- Cover B: fili (the cover you lift; plan coordinates, z from its own outer face) ---------------------
b = cover_body(H_B)
front = Y_FRONT_R + chy + 2 * FIT
basins = [rect(XR, ZONE_12[0] - WALL, Y0 - 6, YR, 3.0),                     # over the cord
          rect(ZONE_12[0], X1, ZONE_12[3] + WALL, YR, 3.0),                 # over the player and the ball
          rect(XR, X1, Y_FRONT_R, front, 3.0),                              # over the charger and the trackball
          rect(ZONE_3[1] + WALL, XC, Y_FRONT_L, front, 3.0)]                # over the legs
b = b - (up(join2(basins), FLOOR, H_B + 1) ^ interior(H_B))


def rib(x, y0, y1, a_top):
    """A rib on B's floor that stops FIT above something in A whose top is at a_top (closed-case z)."""
    return box(x - WALL / 2, x + WALL / 2, y0, y1, FLOOR - 0.01, TOTAL - a_top - FIT)


ribs = [rib(FIIO[0] + dx, FIIO[1] - 16, YR + 0.1, H_A - FIT) for dx in (-30, 0, 30)]
ribs += [rib(LEGS[0] + dx, Y_FRONT_L - 0.1, LEGS[1] + 8, H_A - FIT) for dx in (-18, 18)]
ribs += [rib(TRACKBALL[0] + dx, Y_FRONT_R - 0.1, TRACKBALL[1] + 20, FLOOR + tbz) for dx in (-22, 0, 22)]
ball_b = [BALL[0], BALL[1], TOTAL - BALL[2]]
cup = up(circle(BALL[0], BALL[1], ball_r + FIT + WALL, 72), 0.01, H_B) + box(BALL[0] - WALL / 2, BALL[0] + WALL / 2, BALL[1], YR + 0.1, 0.01, H_B)
b = b + join(ribs) + cup
b = b - Manifold.sphere(ball_r + FIT, 96).translate(ball_b) - up(circle(BALL[0], BALL[1], ball_r + FIT, 96), ball_b[2], H_B + 1) - up(circle(BALL[0], BALL[1], 6, 48), -1, H_B)
coil_seat = H_B - PAGE - COIL_FIT - coil_z
b, page_b = coil_zone(b, H_B, ZONE_12, STACKS_12, PEGS_12, coil_seat, H_B)
ghosts_b["usbc_cable 3"] = kit.ghost("usbc_cable").translate([STACKS_12[0][0], STACKS_12[0][1], coil_seat])
ghosts_b["usbc_cable 4"] = kit.ghost("usbc_cable").translate([STACKS_12[1][0], STACKS_12[1][1], coil_seat])
# Third stack: the coil lies on B's skin and its page sits down in a well, just clear of the IEMs in A.
well_page_top = H_B - (FLOOR + iem_z + 0.1 - H_A)
b, page_well = coil_zone(b, H_B, ZONE_3, [STACK_3], PEGS_3, FLOOR, well_page_top)
ghosts_b["keyboard_cables"] = kit.ghost("keyboard_cables").translate([STACK_3[0], STACK_3[1], FLOOR])
# The right keyboard half, keys toward its page, on rails.
voy_seat = H_B - PAGE - FIT - vz
ghosts_b["voyager_half dx"] = kit.ghost("voyager_half").translate([VOYAGER[0], VOYAGER[1], voy_seat])
b = b - (up(outline("voyager_half", VOYAGER[0], VOYAGER[1]), FLOOR, H_B + 1) ^ interior(H_B))
b = b + (join([box(VOYAGER[0] + dx - WALL / 2, VOYAGER[0] + dx + WALL / 2, Y0 - 9, YL + 0.1, FLOOR - 0.01, voy_seat) for dx in (-52, -18, 18, 52)]) ^ interior(H_B))
b = b - up(circle(VOYAGER[0], VOYAGER[1], 9, 48), -1, 3)
# The page you turn: bound at the spine with four pegs, closed by two studs in the seam band.
turn_pegs = [(x, 11.6) for x in (22.0, 56.0, 90.0, 124.0)]
turn_studs = [(X0 + 22, YSL), (XC - 22, YSL)]
turn_plan = rect(X0 + 0.2, XC - 0.2, 9.4, YSL + 2.2) - circle(VOYAGER[0], YSL + 3.2, 9.0, 48)      # thumb notch at the free edge
b = b - up(turn_plan.offset(0.2, JoinType.Miter, 2.0), H_B - PAGE, H_B + 1)
b = b - join([up(circle(x, y, PEG_HOLE_R, 24), H_B - PAGE - PEG_LEN - 1, H_B) for x, y in turn_pegs])
b = b - join([up(circle(x, y, STUD_R + kit.TPU_GRIP / 2, 24), H_B - PAGE - PEG_LEN - 1, H_B) for x, y in turn_studs])
b = b - scoop(VOYAGER[0], YSL + 3.2, H_B - PAGE, 7.0)
page_turn = up(turn_plan, H_B - PAGE, H_B) + join([up(circle(x, y, PEG_R, 24), H_B - PAGE - PEG_LEN, H_B - PAGE) for x, y in turn_pegs] +
                                                 [up(circle(x, y, STUD_R, 24), H_B - PAGE - PEG_LEN, H_B - PAGE) for x, y in turn_studs])
b = b - join([box(CORD[0] - FASCIA_W / 2 - 1, CORD[0] + FASCIA_W / 2 + 1, y - 3.2, y + 6.0, H_B - 1.8, H_B + 1) for y in ANCHOR_Y])   # room for the cord strap's ends
b = b + join([tooth(x) for x in TOOTH_X])
b = b - join([strap_channel(x, H_B - STRAP_REACH - 0.6, H_B + 1) for x in STRAP_X])
b = b - join([along_x(lug_section(0.2), x - STRAP_W / 2 - 0.4, x + STRAP_W / 2 + 0.4).mirror([0, 0, 1]).translate([0, 0, TOTAL]) for x in STRAP_X])
b = b - join([foot_slot(x) for x in FOOT_X])
b = spine(b, H_B, 1)


# --- The cord strap ("fascia"): a TPU ribbon over the mains cord, beads snapped into two keyholes ---------
cord_top = FLOOR + cdz + 0.9
path = [(ANCHOR_Y[0], H_A - 5.0), (ANCHOR_Y[0], H_A + 0.7), (CORD_Y[0] - 1.0, H_A + 0.7), (CORD_Y[0] - 1.0, cord_top),
        (CORD_Y[1] + 1.0, cord_top), (CORD_Y[1] + 1.0, H_A + 0.7), (ANCHOR_Y[1], H_A + 0.7), (ANCHOR_Y[1], H_A - 5.0)]
fascia_length = float(sum(np.hypot(q[0] - p[0], q[1] - p[1]) for p, q in zip(path[:-1], path[1:])))
dot = CrossSection.circle(0.6, 12)
ribbon = join2([CrossSection.batch_hull([dot.translate(p), dot.translate(q)]) for p, q in zip(path[:-1], path[1:])])
ribbon = ribbon + CrossSection.circle(1.5, 16).translate(path[0]) + CrossSection.circle(1.5, 16).translate(path[-1])
fascia_worn = along_x(ribbon, CORD[0] - FASCIA_W / 2, CORD[0] + FASCIA_W / 2)      # as it sits, flexed (for poses only)
fascia_flat = box(0, fascia_length, 0, FASCIA_W, 0, PAGE) + box(0, 3, 0, FASCIA_W, 0, 3) + box(fascia_length - 3, fascia_length, 0, FASCIA_W, 0, 3)


# --- Parts in print orientation ---------------------------------------------------------------------
def true_b(m):
    return m.mirror([0, 1, 0])


def to_bed(m):
    lo = m.bounding_box()[:3]
    return m.translate([-lo[0], -lo[1], -lo[2]])


parts = {}          # name -> (print-orientation solid, material, count, bed face)
for q, solid in quarters(a, -1.0).items():
    parts["strumenti-" + q] = (to_bed(solid), "PETG", 1, "outer face")
for q, solid in quarters(b, 1.0).items():
    parts["fili-" + q] = (to_bed(true_b(solid)), "PETG", 1, "outer face")
parts["pagina-a"] = (to_bed(page_a.rotate([180, 0, 0])), "TPU", 1, "top face, pegs up")
parts["pagina-b"] = (to_bed(true_b(page_b).rotate([180, 0, 0])), "TPU", 1, "top face, pegs up")
parts["pagina-pozzo"] = (to_bed(true_b(page_well).rotate([180, 0, 0])), "TPU", 1, "top face, pegs up")
parts["pagina-tastiera"] = (to_bed(true_b(page_turn).rotate([180, 0, 0])), "TPU", 1, "top face, pegs up")
parts["cinturino"] = (to_bed(cinturino(0.0).rotate([-90, 0, 0])), "TPU", 2, "front face")
parts["piedino"] = (to_bed(foot(0.0).rotate([-90, 0, 0])), "TPU", 2, "front face")
parts["fascia"] = (fascia_flat, "TPU", 1, "flat")

closed_size = (X_LEN, Y_BODY + KNUCKLE_R, TOTAL)
assert all(c <= limit + 1e-6 for c, limit in zip(closed_size, BAG)), "closed case %s does not fit the bag %s" % (closed_size, BAG)
print("%s: closed %.1f x %.1f x %.1f mm  (A %.1f + B %.1f), bed tilt %.0f deg" % (NAME, X_LEN, Y_BODY + KNUCKLE_R, TOTAL, H_A, H_B, TILT))
facts = {"name": NAME, "parts": []}
for label, (solid, material, count, face) in parts.items():
    f = kit.check_part(label, solid, material)
    f.update(count=count, bed_face=face, supports="none")
    facts["parts"].append(f)
    kit.to_mesh(solid).export(os.path.join(HERE, "%s-%s.stl" % (NAME, label)))


# --- Poses --------------------------------------------------------------------------------------------
def about_axis(deg, axis_z):
    """4x4: rotate about the hinge axis (the x axis through y = 0, z = axis_z)."""
    c, s = np.cos(np.radians(deg)), np.sin(np.radians(deg))
    m = np.eye(4); m[1:3, 1:3] = [[c, -s], [s, c]]
    m[1:3, 3] = np.array([0, axis_z]) - m[1:3, 1:3] @ np.array([0, axis_z])
    return m


def shift(z):
    m = np.eye(4); m[2, 3] = z
    return m


MIRROR = np.diag([1.0, -1.0, 1.0, 1.0])
B_HOME = shift(H_A - H_B) @ MIRROR         # plan B -> true B with its hinge axis on A's


def pose_matrices(mode):
    """(matrix for things in A's frame, matrix for things in B's plan frame)."""
    if mode == "closed":
        return np.eye(4), about_axis(180.0, H_A) @ B_HOME
    if mode == "open":   # B flat on the desk; A, the thinner cover, rests on its free edge
        droop = np.degrees(np.arcsin((H_B - H_A) / Y_BODY))
        lift = shift(H_B - H_A)
        return lift @ about_axis(-droop, H_A), lift @ B_HOME
    ma, mb = about_axis(-TILT, H_A), about_axis(TILT, H_A) @ B_HOME        # the tent: mitres face to face
    rear, front = ma @ np.array([0, Y_BODY, 0, 1.0]), mb @ np.array([0, Y_BODY, 0, 1.0])
    level = about_axis(-np.degrees(np.arctan2(rear[2] - front[2], rear[1] - front[1])), 0.0)   # covers differ in depth: settle on both feet
    drop = shift(-(level @ rear)[2])
    return drop @ level @ ma, drop @ level @ mb


def put(solid, matrix):
    return solid.transform(matrix[:3, :])


a_parts = {"strumenti": (a, "PETG"), "pagina-a": (page_a, "TPU"), "fascia": (fascia_worn, "TPU"),
           "cinturino 1": (cinturino(STRAP_X[0]), "TPU"), "cinturino 2": (cinturino(STRAP_X[1]), "TPU")}
b_parts = {"fili": (b, "PETG"), "pagina-b": (page_b, "TPU"), "pagina-pozzo": (page_well, "TPU"), "pagina-tastiera": (page_turn, "TPU"),
           "piedino 1": (foot(FOOT_X[0]), "TPU"), "piedino 2": (foot(FOOT_X[1]), "TPU")}
MAC = kit.size("macbook")
mac_front = Y_BODY - TOOTH_T - 0.3
macbook = kit.ghost("macbook").translate([X_LEN / 2, mac_front - MAC[1] / 2, H_B])      # on B, in B's plan frame


def assembly(mode):
    ma, mb = pose_matrices(mode)
    solids = {k: (put(s, ma), mat) for k, (s, mat) in a_parts.items()}
    solids.update({k: (put(s, mb), mat) for k, (s, mat) in b_parts.items()})
    gear = {k: put(g, ma) for k, g in ghosts_a.items()}
    gear.update({k: put(g, mb) for k, g in ghosts_b.items()})
    return solids, gear, put(macbook, mb)


COLOUR = {"PETG": render.PETG, "TPU": render.TPU}


def scene(solids, gear=None, extra=()):
    out = [(kit.to_mesh(s), COLOUR[mat], 0.25 if mat == "PETG" else 0.10) for s, mat in solids.values()]
    for k, g in (gear or {}).items():
        out.append((kit.to_mesh(g), render.ACCENT if k == "ball" else render.DEVICE, 0.35 if k == "ball" else 0.12))
    return out + list(extra)


# --- Proof ----------------------------------------------------------------------------------------------
closed, closed_gear, _ = assembly("closed")
stand, stand_gear, stand_mac = assembly("stand")
case_closed = join([s for s, _ in closed.values()])
clash = {
    "devices_vs_closed_case_mm3": {k: round(kit.clash(g, case_closed), 2) for k, g in closed_gear.items()},
    "cover_a_vs_cover_b_closed_mm3": round(kit.clash(closed["strumenti"][0], closed["fili"][0]), 2),
    "cover_a_vs_cover_b_stand_mm3": round(kit.clash(stand["strumenti"][0], stand["fili"][0]), 2),
    "macbook_vs_stand_mm3": round(kit.clash(stand_mac, join([s for s, _ in stand.values()])), 2),
    "tpu_squeeze_in_sockets_closed_mm3": {k: round(kit.clash(closed[k][0], closed[h][0]), 1) for k, h in
        [("pagina-a", "strumenti"), ("cinturino 1", "strumenti"), ("cinturino 2", "strumenti"),
         ("pagina-b", "fili"), ("pagina-pozzo", "fili"), ("pagina-tastiera", "fili"), ("piedino 1", "fili"), ("piedino 2", "fili")]},
    "latch_strap_vs_cover_b_closed_mm3": round(kit.clash(closed["cinturino 1"][0] + closed["cinturino 2"][0], closed["fili"][0]), 2),
}
sweep = {int(phi): round(kit.clash(a, put(b, about_axis(phi - 180.0, H_A) @ B_HOME)), 2) for phi in range(0, int(180 + 2 * TILT) + 1, 10)}
clash["cover_a_vs_cover_b_through_the_swing_worst_mm3"] = max(sweep.values())
worst_device = max(clash["devices_vs_closed_case_mm3"].values())
print("clash  devices vs closed case: worst %.2f mm3 of %d items | A vs B closed %.2f | A vs B stand %.2f | MacBook vs stand %.2f | strap vs B %.2f" % (
    worst_device, len(closed_gear), clash["cover_a_vs_cover_b_closed_mm3"], clash["cover_a_vs_cover_b_stand_mm3"], clash["macbook_vs_stand_mm3"], clash["latch_strap_vs_cover_b_closed_mm3"]))
print("swing  A vs B every 10 deg from closed to the %d deg stop: worst %.2f mm3" % (180 + 2 * TILT, max(sweep.values())))

# Stand numbers, read off the posed geometry.
_, mb = pose_matrices("stand")
ma, _ = pose_matrices("stand")
pt = lambda m, x, y, z: (m @ np.array([x, y, z, 1.0]))[:3]
rear_bottom = pt(mb, X_LEN / 2, mac_front - MAC[1], H_B)
front_bottom = pt(mb, X_LEN / 2, mac_front, H_B)
hinge_line = pt(mb, X_LEN / 2, mac_front - MAC[1], H_B + MAC[2])
apex = pt(mb, 0, 0, H_B)
BED_TILT = float(np.degrees(np.arctan2(rear_bottom[2] - front_bottom[2], rear_bottom[1] - front_bottom[1])))
front_foot, rear_foot = pt(mb, 0, Y_BODY, 0), pt(ma, 0, Y_BODY, 0)
com = pt(mb, X_LEN / 2, mac_front - MAC[1] / 2 - 20.0, H_B + MAC[2] / 2)         # 20 mm behind centre with the screen open
G = 9.81
w_mac = kit.DEVICES["macbook"]["grams"] / 1000 * G
petg_g = sum(f["solid_grams"] * f["count"] for f in facts["parts"] if f["material"] == "PETG")
tpu_g = sum(f["solid_grams"] * f["count"] for f in facts["parts"] if f["material"] == "TPU")
# Printed weight: three perimeters and solid skins are nearly all of a thin-walled tray; thick lands get 15 % infill.
est_g = 0
for f, (solid, material, count, _) in zip(facts["parts"], parts.values()):
    v = solid.volume(); skin = min(v, 0.9 * solid.surface_area())
    f["printed_grams_estimate"] = round((skin + 0.15 * (v - skin)) / 1000 * kit.DENSITY[material])
    est_g += f["printed_grams_estimate"] * count
w_case = est_g / 1000 * G
push_z = hinge_line[2] + 215.0
PUSH = 5.0
margin = min(com[1] - front_foot[1], rear_foot[1] - com[1])
stand_facts = {
    "mitre_deg": TILT, "bed_tilt_deg": round(BED_TILT, 1), "macbook_rear_edge_lift_mm": round(float(rear_bottom[2]), 1), "macbook_front_edge_lift_mm": round(float(front_bottom[2]), 1),
    "macbook_hinge_line_height_mm": round(float(hinge_line[2]), 1), "book_spine_height_mm": round(float(apex[2]), 1),
    "footprint_depth_mm": round(float(rear_foot[1] - front_foot[1]), 1),
    "com_to_front_feet_mm": round(float(com[1] - front_foot[1]), 1), "com_to_rear_feet_mm": round(float(rear_foot[1] - com[1]), 1),
    "tipping_margin_mm": round(float(margin), 1),
    "push_5N_back_on_screen_top": {
        "stand_overturning_Nm": round(PUSH * push_z / 1000, 2),
        "stand_restoring_Nm": round((w_mac * (rear_foot[1] - com[1]) + w_case * (rear_foot[1] - apex[1])) / 1000, 2),
        "friction_needed_at_feet": round(PUSH / (w_mac + w_case), 2),
        "laptop_rocks_on_its_rear_edge_above_N": round(float(w_mac * (rear_bottom[1] - com[1]) / (push_z - rear_bottom[2])), 1)},
    "pull_forward_on_screen_top_tips_laptop_over_lip_above_N": round(float(w_mac * (com[1] - front_bottom[1]) / (push_z - front_bottom[2])), 1),
    "max_screen_lean_back_deg_if_lid_opens_135": round(135.0 - 90.0 - BED_TILT, 1),
}
print("stand  bed tilt %.1f deg | rear edge lift %.1f mm | MacBook hinge line %.1f mm | book spine %.1f mm | footprint %.0f mm deep | tipping margin %.1f mm" % (
    BED_TILT, rear_bottom[2], hinge_line[2], apex[2], rear_foot[1] - front_foot[1], margin))
print("push   5 N back at %.0f mm: stand %.2f Nm over vs %.2f Nm restoring, needs mu %.2f; laptop itself rocks back above %.1f N, tips forward above %.1f N" % (
    push_z, stand_facts["push_5N_back_on_screen_top"]["stand_overturning_Nm"], stand_facts["push_5N_back_on_screen_top"]["stand_restoring_Nm"],
    stand_facts["push_5N_back_on_screen_top"]["friction_needed_at_feet"], stand_facts["push_5N_back_on_screen_top"]["laptop_rocks_on_its_rear_edge_above_N"],
    stand_facts["pull_forward_on_screen_top_tips_laptop_over_lip_above_N"]))
print("weight PETG <= %d g solid, TPU <= %d g solid, about %d g printed; gear carried %d g" % (petg_g, tpu_g, est_g,
      sum(v["grams"] * v.get("count", 1) for k, v in kit.DEVICES.items() if k not in ("macbook", "bag"))))

facts.update({
    "idea": "A book: two mitred covers on a filament-pin spine. Folded back past flat the mitres meet and it stands as a tent.",
    "closed_size_mm": [X_LEN, Y_BODY + KNUCKLE_R, round(TOTAL, 1)], "bag_limit_mm": kit.size("bag"),
    "cover_heights_mm": {"A strumenti": round(H_A, 1), "B fili": round(H_B, 1)},
    "weight_g": {"petg_solid_upper_bound": petg_g, "tpu_solid_upper_bound": tpu_g, "printed_estimate": est_g},
    "hinge": "%d interleaved knuckles, " % (len(edges) - 1) + "1.75 mm filament pin, stop = mitre faces at %.0f deg of opening" % (180 + 2 * TILT),
    "joints": "each cover is four quarters that drop together on dovetail teeth %.1f mm deep at %.0f mm pitch, fit %.2f mm" % (TOOTH, SEAM_PITCH, SEAM_GAP),
    "fascia_flat_length_mm": round(fascia_length, 1),
    "stand": stand_facts, "clash": clash,
    "all_parts_fit_bed": all(f["fits_bed"] for f in facts["parts"]), "all_parts_one_piece": all(f["pieces"] == 1 for f in facts["parts"]),
})
json.dump(facts, open(os.path.join(HERE, "facts.json"), "w"), indent=1)

# --- Sheet -------------------------------------------------------------------------------------------------
if "--no-render" not in sys.argv:
    opened, open_gear, _ = assembly("open")
    turning = np.eye(4); turning[1, 3], turning[2, 3] = -9.4, -H_B                  # the page, half turned about its bound edge
    back = np.eye(4); back[1, 3], back[2, 3] = 9.4, H_B
    opened["pagina-tastiera"] = (put(page_turn, pose_matrices("open")[1] @ back @ about_axis(105.0, 0.0) @ turning), "TPU")
    laid, cursor_x, cursor_y, row_h = [], 0.0, 0.0, 0.0
    for label, (solid, material, count, _) in parts.items():
        for _ in range(count):
            ex = solid.bounding_box()
            w, d = ex[3] - ex[0], ex[4] - ex[1]
            if cursor_x + w > 760:
                cursor_x, cursor_y, row_h = 0.0, cursor_y - row_h - 12, 0.0
            laid.append((kit.to_mesh(solid.translate([cursor_x, cursor_y - d, 0])), COLOUR[material], 0.25 if material == "PETG" else 0.10))
            cursor_x += w + 12; row_h = max(row_h, d)
    mac_mesh = [(kit.to_mesh(stand_mac), render.ALUMINIUM, 0.45)]
    render.sheet(os.path.join(HERE, NAME + ".png"), "Libro - a book of two mitred covers; folded back it stands  (%.0f x %.0f x %.1f mm closed)" % (X_LEN, Y_BODY + KNUCKLE_R, TOTAL), [
        ("closed, as it goes in the bag", scene(closed), -58, 28),
        ("open and packed, from above (keyboard page half turned)", scene(opened, open_gear), 180, 89.9),
        ("open and packed", scene(opened, open_gear), -150, 36),
        ("stand: %.0f deg, MacBook hinge line %.0f mm up" % (BED_TILT, hinge_line[2]), scene(stand, stand_gear and {}, mac_mesh), -55, 22),
        ("stand from the side", scene(stand, {}, mac_mesh), 0, 4),
        ("printed parts, print orientation", laid, -90, 62),
    ], pixel=0.45)
    print("wrote", NAME + ".png")
