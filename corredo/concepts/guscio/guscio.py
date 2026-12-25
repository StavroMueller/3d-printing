"""Guscio (the shell): soft green TPU nests inside a chain of thin purple PETG plates.

Closed it is a walnut: floor, rear spine and lid are plates joined by TPU straps pressed into dovetail
grooves. Emptied, the lid pair folds up at its ridge seam into a tent that stands on the floor plate, its
feet butting printed wedges; the front wall is the lip the MacBook rests against.

Frame: x from the front wall (0) to the spine, y across, z up. Every part is built as it sits in the closed
case and turned into print orientation with its own matrix; poses transform the printed parts.
Run: cd corredo && python3 -I concepts/guscio/guscio.py
"""
import os, sys, json, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
import numpy as np, kit, render
from manifold3d import Manifold, CrossSection

# --- Parameters --------------------------------------------------------------------------------
L, W, H = 345.0, 241.0, 43.0           # closed case
T = kit.WALL                            # every PETG skin: 3 perimeters
CHAMFER = 1.2                           # on every outside edge of the shell
SEAM_T, SEAM_B, SEAM_Y = 204.0, 150.0, 31.25   # lid ridge seam, floor joint, lengthwise joint
LANE = 2.2                              # T2's flanges run one lane inboard so they pass T1's at the ridge
RIB_H, RIB_W, GROOVE = 2.4, 6.4, 1.8    # hinge rib and its dovetail groove
RIB_T1, RIB_T2, RIB_REAR = (195.1, 201.5), (206.5, 212.9), (333.0, 339.4)
S_RIBS = (2.5, H - 2.5 - RIB_W)         # the two ribs on the spine plate, z of their lower edges
WEB, WEB_RIDGE, WEB_REAR = 0.8, 11.4, 14.0   # TPU strap thickness and free lengths
SPINE_H = 5.6                           # sliding-dovetail rib that joins the two halves of each lid plate
STOP_H, STOP_L = 5.0, 7.0               # foot wedges on the floor
STAND_DEG, FOOT_X = 26.0, 58.0          # ramp angle and where its foot stands
LIP = (36.0, 2.4)                       # lid front lip: lowest z, thickness
SNAP_Z = 39.9
TW, NFLOOR, FOGLIO = 1.2, 0.8, 0.6      # TPU wall, nest floor, interleaf
GRIP = kit.TPU_GRIP
NEST_GAP = 0.3
PAD_GAP = 0.2                           # air between laptop and ramp in the clash test
RELIEF = 1.2                            # lid thinned over the charger
assert L <= kit.size("bag")[0] and W <= kit.size("bag")[1] and H <= kit.size("bag")[2], "closed case does not fit the bag"

YO, IN_H = W / 2, H - 2 * T             # half width, clear height between the skins
Y1, Y2 = YO - T, YO - T - LANE - 0.4    # inner faces of T1's and T2's flanges
YN = Y2 - NEST_GAP                      # nests live inside +-YN
YR = YN - 3.0                           # ribs and lip stop short of the flanges
X_T1, X_REAR = T + 0.4, L - T           # lid front edge, spine inner face


# --- Small geometry helpers -----------------------------------------------------------------------
def box(x0, x1, y0, y1, z0, z1):
    return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def xz(points, y0, y1):
    """Prism of an (x, z) polygon between y0 and y1."""
    cs = CrossSection([points])
    return Manifold.extrude(cs, y1 - y0).transform(np.array([[1, 0, 0, 0], [0, 0, -1, y1], [0, 1, 0, 0.0]]))


def yz(points, x0, x1):
    cs = CrossSection([points])
    return Manifold.extrude(cs, x1 - x0).transform(np.array([[0, 0, 1, x0], [1, 0, 0, 0], [0, 1, 0, 0.0]]))


def both(m):
    return m + m.mirror([0, 1, 0])


def union(items):
    return Manifold.batch_boolean(list(items), __import__("manifold3d").OpType.Add)


def rot_y(deg, pivot=(0, 0), to=None):
    """4x4: turn about the y axis (positive lifts the +x side), carrying (x, z) pivot to `to`."""
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    to = pivot if to is None else to
    m = np.eye(4); m[0, 0], m[0, 2], m[2, 0], m[2, 2] = c, -s, s, c
    m[0, 3] = to[0] - (c * pivot[0] - s * pivot[1]); m[2, 3] = to[1] - (s * pivot[0] + c * pivot[1])
    return m


def shift(x=0, y=0, z=0):
    m = np.eye(4); m[:3, 3] = (x, y, z); return m


def rot_z(deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    m = np.eye(4); m[0, 0], m[0, 1], m[1, 0], m[1, 1] = c, -s, s, c; return m


def apply(m, matrix):
    return m.transform(matrix[:3, :])


def point(matrix, x, z):
    v = matrix @ np.array([x, 0, z, 1.0]); return np.array([v[0], v[2]])


def dovetail_plan(x, y, length, root, tip, along="x", grow=0.0):
    """Trapezoid tooth in plan starting on the line x (or y) and widening away from it."""
    r, t, n = root / 2 + grow, tip / 2 + grow, length + grow
    pts = [(-0.01, -r), (n, -t), (n, t), (-0.01, r)]
    cs = CrossSection([pts])
    return (cs.rotate(90).translate([x, y]) if along == "y" else cs.translate([x, y]))


# --- The stand, solved before the parts so the wedges and notches land where the feet do -------------
FOOT1 = (X_T1 + 0.4, T)                              # T1 flange front bottom corner, closed
FOOT2 = (X_REAR - 0.4, T)                            # T2 flange rear bottom corner, closed
RIDGE = (SEAM_T, H - T)                              # the plates pivot on their inner edges
POSE_T1 = rot_y(STAND_DEG, FOOT1, (FOOT_X, T))
APEX = point(POSE_T1, *RIDGE)
_a, _b = FOOT2[0] - RIDGE[0], RIDGE[1] - FOOT2[1]
BACK_DEG = math.degrees(math.asin((APEX[1] - T) / math.hypot(_a, _b)) - math.atan2(_b, _a))
POSE_T2 = rot_y(-BACK_DEG, RIDGE, tuple(APEX))
FOOT2_X = point(POSE_T2, *FOOT2)[0]
MOUTH = {"T1": (sum(RIB_T1) / 2, H - T - RIB_H), "T2": (sum(RIB_T2) / 2, H - T - RIB_H), "T2r": (sum(RIB_REAR) / 2, H - T - RIB_H),
         "B2": (sum(RIB_REAR) / 2, T + RIB_H), "S0": (X_REAR - RIB_H, S_RIBS[0] + RIB_W / 2), "S1": (X_REAR - RIB_H, S_RIBS[1] + RIB_W / 2)}
# The spine plate is idle in the stand: it stands on the floor plate and leans on the lid's rear edge.
S_FOOT = (RIB_REAR[0] - 2.0, T)
_c = point(POSE_T2, X_REAR, H)
POSE_S = rot_y(math.degrees(math.atan2(S_FOOT[0] - _c[0] - 0.8, _c[1] - T)), (X_REAR, 0), S_FOOT)
REACH = max(float(np.linalg.norm(point(POSE_S, *MOUTH["S0"]) - np.array(MOUTH["B2"]))), float(np.linalg.norm(point(POSE_S, *MOUTH["S1"]) - point(POSE_T2, *MOUTH["T2r"]))))
assert REACH < WEB_REAR, "a rear strap would be stretched in the stand (%.1f)" % REACH
# Lid laid flat behind the open case, inside up.
POSE_S_OPEN = rot_y(-90, (L, 0), (L, 0))
POSE_T_OPEN = rot_y(180, (0, 0), (2 * (L + H / 2 + 0.9), H))


# --- PETG armour ----------------------------------------------------------------------------------
def shell_clip():
    c = CHAMFER
    a = yz([(-YO + c, 0), (YO - c, 0), (YO, c), (YO, H - c), (YO - c, H), (-YO + c, H), (-YO, H - c), (-YO, c)], -5, L + 5)
    b = xz([(c, 0), (L - c, 0), (L, c), (L, H - c), (L - c, H), (c, H), (0, H - c), (0, c)], -YO - 5, YO + 5)
    k = 2.5
    p = Manifold.extrude(CrossSection([[(k, -YO), (L - k, -YO), (L, -YO + k), (L, YO - k), (L - k, YO), (k, YO), (0, YO - k), (0, -YO + k)]]), H)
    return a ^ b ^ p


def rib(x0, x1, z_face, down):
    """Hinge rib across the case with a dovetail groove; `down` = hanging from the lid."""
    z0, z1 = (z_face - RIB_H, z_face) if down else (z_face, z_face + RIB_H)
    xm, zm = (x0 + x1) / 2, (z0 if down else z1)
    s = 1 if down else -1
    groove = xz([(xm - 1.0, zm - s * 0.01), (xm + 1.0, zm - s * 0.01), (xm + 2.0, zm + s * GROOVE), (xm - 2.0, zm + s * GROOVE)][::s], -YR - 1, YR + 1)
    return box(x0, x1, -YR, YR, z0, z1), groove


def stop(x, lean_deg, forward):
    """Foot wedge: its bearing face leans so the square end of the flange sits flat on it."""
    lean = STOP_H * math.tan(math.radians(lean_deg))
    return [(x - STOP_L, T), (x, T), (x - lean, T + STOP_H), (x - STOP_L, T + STOP_H)] if forward else [(x, T), (x + STOP_L, T), (x + STOP_L, T + STOP_H), (x + lean, T + STOP_H)]


def floor_whole():
    m = box(0, X_REAR, -YO, YO, 0, T) + box(0, T, -YO, YO, 0, H)                 # plate and front wall
    m -= box(-1, T + 1, -12, 12, H - 7, H + 1)                                    # thumb notch
    m += both(xz([(T, SNAP_Z - 0.9), (T + 0.9, SNAP_Z), (T, SNAP_Z + 0.9)], 40, 80))   # snap beads
    m += both(xz(stop(FOOT_X, STAND_DEG, True), Y1, YO))                          # T1 foot wedges, outer lane
    m += both(xz(stop(FOOT2_X, BACK_DEG, False), Y2, Y2 + T))                     # T2 foot wedges, inner lane
    for x in (FOOT_X + 3, 120.0, 180.0):                                          # guide posts inboard of T1's flange
        m += both(box(x, x + 8, Y2, Y2 + T, T, T + 3))
    for x in (SEAM_T + 14, FOOT2_X - 14):                                         # and outboard of T2's
        m += both(box(x, x + 8, Y1, YO, T, T + 3))
    r, g = rib(*RIB_REAR, T, False)
    return (m + r - g) ^ shell_clip()


def lid_whole(first):
    z0 = H - T
    if first:
        m = box(X_T1, SEAM_T, -YO, YO, z0, H) + both(box(FOOT1[0], SEAM_T, Y1, YO, T, z0))
        m += box(X_T1, X_T1 + LIP[1], -YR, YR, LIP[0], z0)
        m -= both(xz([(X_T1 - 0.1, SNAP_Z - 1.1), (X_T1 + 1.1, SNAP_Z), (X_T1 - 0.1, SNAP_Z + 1.1)], 38, 82))
        m -= both(box(FOOT_X - STOP_L - 0.4, FOOT_X + 0.4, Y1 - 0.1, YO + 1, T - 1, T + STOP_H + 0.4))
        m += box(6, RIB_T1[0], SEAM_Y - 6, SEAM_Y + 4, z0 - SPINE_H, z0)
        r, g = rib(*RIB_T1, z0, True)
        m = m + r - g
        m += Manifold.extrude(ridge_teeth(0.0), T).translate([0, 0, z0])
    else:
        m = box(SEAM_T, X_REAR, -YO, YO, z0, H) + both(box(SEAM_T + 0.4, FOOT2[0], Y2, Y2 + T, T, z0))
        m -= both(box(FOOT2_X - 0.4, FOOT2_X + STOP_L + 0.4, Y2 - 0.1, Y2 + T + 0.1, T - 1, T + STOP_H + 0.4))
        m += box(RIB_T2[1], RIB_REAR[0], SEAM_Y - 6, SEAM_Y + 4, z0 - SPINE_H, z0)
        for span in (RIB_T2, RIB_REAR):
            r, g = rib(*span, z0, True)
            m = m + r - g
        m -= Manifold.extrude(ridge_teeth(0.6), T + 1).translate([0, 0, z0 - 0.01])
        cx, cy = PLACE["charger"][0][:2]
        m -= Manifold.extrude(footprint("charger", 1.0), RELIEF).translate([cx, cy, z0 - 0.01])
    return m ^ shell_clip()


def ridge_teeth(grow):
    return CrossSection.batch_boolean([dovetail_plan(SEAM_T, y, 6.0, 10.0, 16.0, grow=grow) for y in (-92, -55, -18, 70, 100)], __import__("manifold3d").OpType.Add)


def spine_tail(grow):
    """Sliding dovetail between the two halves of a lid plate: tail on the b half, socket in the a half."""
    zc = H - T - 2.7
    return [(SEAM_Y + 0.1, zc - 0.6 - grow), (SEAM_Y - 1.6 - grow, zc - 2.0 - grow), (SEAM_Y - 1.6 - grow, zc + 2.0 + grow), (SEAM_Y + 0.1, zc + 0.6 + grow)]


def split_lid(whole, x0, x1):
    a = (whole ^ box(-9, L + 9, -YO - 9, SEAM_Y, -9, H + 9)) - yz(spine_tail(0.2), x0 - 1, x1 + 1)
    b = (whole ^ box(-9, L + 9, SEAM_Y + 0.2, YO + 9, -9, H + 9)) + yz(spine_tail(0.0), x0, x1)
    return a, b


def split_floor(whole):
    """Four quarters joined by flush dovetail half-laps: tongues in the lower half of the skin."""
    def tongues(grow, h):
        op = __import__("manifold3d").OpType.Add
        tx = CrossSection.batch_boolean([dovetail_plan(SEAM_B, y, 8.0, 14.0, 20.0, grow=grow) for y in (-95, -50, -5, 62, 98)], op)
        ty = CrossSection.batch_boolean([dovetail_plan(x, SEAM_Y, 8.0, 14.0, 20.0, "y", grow=grow).mirror([0, 1]).translate([0, 2 * SEAM_Y + 0.3]) for x in (30, 75, 120, 200, 250, 300)], op)
        return Manifold.extrude(tx, h), Manifold.extrude(ty, h)
    tx, ty = tongues(0.0, 0.9); rx, ry = tongues(0.4, 1.1)
    front, back = box(-9, SEAM_B, -YO - 9, YO + 9, -9, H + 9), box(SEAM_B + 0.2, L + 9, -YO - 9, YO + 9, -9, H + 9)
    a, b = box(-9, L + 9, -YO - 9, SEAM_Y, -9, H + 9), box(-9, L + 9, SEAM_Y + 0.2, YO + 9, -9, H + 9)
    out = {}
    for name, xs, ys in (("fondo-1a", front, a), ("fondo-1b", front, b), ("fondo-2a", back, a), ("fondo-2b", back, b)):
        m = whole ^ xs ^ ys
        if xs is front: m = m + (tx ^ ys)
        else: m = m - (rx ^ ys)
        if ys is b: m = m + (ty ^ (xs if xs is back else box(-9, SEAM_B - 12, -999, 999, -9, 9)))
        else: m = m - ry
        out[name] = m
    return out


def spine_plate():
    m = box(X_REAR, L, -YO, YO, 0, H)
    for z in S_RIBS:
        zm = z + RIB_W / 2
        m += box(X_REAR - RIB_H, X_REAR, -YR, YR, z, z + RIB_W)
        m -= xz([(X_REAR - RIB_H - 0.01, zm - 1.0), (X_REAR - RIB_H + GROOVE, zm - 2.0), (X_REAR - RIB_H + GROOVE, zm + 2.0), (X_REAR - RIB_H - 0.01, zm + 1.0)], -YR - 1, YR + 1)
    return m ^ shell_clip()


# --- TPU: straps, nests, interleaf ------------------------------------------------------------------
def strap(free):
    """Printed flat: web on the bed, the two dovetail beads standing up."""
    half = free / 2
    m = box(-half - 2.5, half + 2.5, -YR + 0.5, YR - 0.5, 0, WEB)
    for x in (-half, half):
        m += xz([(x - 0.9, WEB - 0.01), (x + 0.9, WEB - 0.01), (x + 1.85, WEB + GROOVE - 0.2), (x - 1.85, WEB + GROOVE - 0.2)], -YR + 0.5, YR - 0.5)
    return m


def band(p, q):
    """A strap as it looks bent between two groove mouths (for the pictures)."""
    bar = box(-0.6, 0.6, -YR + 0.5, YR - 0.5, -0.4, 0.4)
    return Manifold.batch_hull([bar.translate([p[0], 0, p[1]]), bar.translate([q[0], 0, q[1]])])


def footprint(name, grow, turned=False):
    x, y, _ = kit.size(name); d = kit.DEVICES[name]
    if d.get("shape") in ("disc", "sphere"):
        return CrossSection.circle(x / 2 + grow, 72)
    cs = kit.rounded_rect(x + 2 * grow, y + 2 * grow, max(d.get("corner_radius", 2.0) + grow, 0.6))
    return cs.rotate(90) if turned else cs


def dims(name, turned):
    x, y, z = kit.size(name)
    return (y, x, z) if turned else (x, y, z)


# Layout: three columns along x. Pocket = (device, turned, x centre, y centre, z above the floor skin, wall height, scoop side).
_g = lambda n, t=False: [v + 2 * GRIP for v in dims(n, t)[:2]]
XA = T + NEST_GAP + TW; YA = -YN + TW
vx, vy = _g("voyager_half"); tx_, ty_ = _g("trackball"); lx, ly = _g("voyager_legs", True)
cx_, cy_ = _g("ac_cord", True); fx, fy = _g("fiio", True); hx, hy = _g("charger"); dd = _g("usbc_cable")[0]; bd = _g("ball")[0]
XB = XA + vx + 2 * TW + NEST_GAP; XC = XB + max(cx_, fx) + TW; XE = RIB_REAR[0] - 0.4 - TW + 0.7
Y_SPLIT = YA + vy + TW + NEST_GAP / 2
assert XC + 2 * dd + TW <= XE + 0.01 and abs(Y_SPLIT - SEAM_Y) < 1.0, "layout no longer fits"
ROW = YA + hy + 2 * TW + NEST_GAP + dd / 2
D3 = ((XC + XE) / 2, ROW + math.sqrt((dd + TW) ** 2 - ((XE - XC - dd) / 2) ** 2))
V_Z2 = kit.size("voyager_half")[2] + FOGLIO
POCKETS = {
    "voyager":   ("voyager_half", False, XA + vx / 2, YA + vy / 2, NFLOOR, V_Z2 + 6, 90),
    "trackball": ("trackball", False, XA + tx_ / 2, Y_SPLIT + NEST_GAP / 2 + TW + ty_ / 2, NFLOOR, 20, 0),
    "legs":      ("voyager_legs", True, XA + vx - lx / 2, YN - TW - ly / 2, NFLOOR, 9, 180),
    "cord":      ("ac_cord", True, XB + cx_ / 2, YA + cy_ / 2, NFLOOR, 33, 90),
    "fiio":      ("fiio", True, XB + fx / 2, YA + cy_ + 2 * TW + NEST_GAP + fy / 2, NFLOOR, 9, 270),
    "charger":   ("charger", False, XE - hx / 2, YA + hy / 2, 0.0, 16, 180),
    "coils-1":   ("usbc_cable", False, XC + dd / 2, ROW, NFLOOR, 33, 250),
    "coils-2":   ("usbc_cable", False, XE - dd / 2, ROW, NFLOOR, 33, 290),
    "coil-iem":  ("iem", False, D3[0], D3[1], 0.0, 20, 90),
    "ball":      ("ball", False, XE - bd / 2, YN - TW - bd / 2, NFLOOR, 23, 200),
}
NESTS = {"nido-tastiera": ["voyager"], "nido-trackball": ["trackball", "legs"], "nido-carica": ["cord", "charger"], "nido-cavi": ["fiio", "coils-1", "coils-2", "coil-iem", "ball"]}
TABS = {"coils-1": (30.2, (60, 150, 330)), "coils-2": (30.2, (30, 120, 210)), "cord": (30.2, (0, 180))}
# Every device: (pocket, z above that pocket's floor, colour).
_c15 = kit.size("usbc_cable")[2]
GEAR = [("voyager_half", "voyager", 0), ("voyager_half", "voyager", V_Z2), ("trackball", "trackball", 0), ("voyager_legs", "legs", 0),
        ("ac_cord", "cord", 0), ("fiio", "fiio", 0), ("charger", "charger", 0), ("usbc_cable", "coils-1", 0), ("usbc_cable", "coils-1", _c15),
        ("usbc_cable", "coils-2", 0), ("usbc_cable", "coils-2", _c15), ("keyboard_cables", "coil-iem", 0), ("iem", "coil-iem", kit.size("keyboard_cables")[2]), ("ball", "ball", 0)]
PLACE = {n: [(p[2], p[3], T + p[4])] for n, p in POCKETS.items()}
PLACE["charger"] = PLACE["charger"]


def device(name, pocket, dz):
    p = POCKETS[pocket]
    g = kit.ghost(name)
    return (g.rotate([0, 0, 90]) if p[1] else g).translate([p[2], p[3], T + p[4] + dz])


def nest(names):
    """One tray: a 1.2 mm wall round each pocket, a floor ring under its rim, cross bars; everything else is air."""
    solids, cuts, xs, ys = [], [], [], []
    for n in names:
        dev, turned, cx, cy, zf, wall, scoop = POCKETS[n]
        sx, sy, _ = dims(dev, turned)
        outer, inner = footprint(dev, GRIP + TW, turned), footprint(dev, GRIP, turned)
        solids.append(Manifold.extrude(outer - inner, zf + wall).translate([cx, cy, T]))
        if zf > 0:
            hole = footprint(dev, -min(9.0, 0.28 * min(sx, sy)), turned)
            solids.append(Manifold.extrude(outer - hole, zf).translate([cx, cy, T]))
        cuts.append(Manifold.extrude(inner, 60).translate([cx, cy, T + zf]))
        a = math.radians(scoop)
        rx, ry = (sx / 2 + GRIP, sy / 2 + GRIP)
        reach = rx if kit.DEVICES[dev].get("shape") else (rx if abs(math.cos(a)) > 0.5 else ry)
        cuts.append(Manifold.cylinder(60, 9, 9, 40).translate([cx + reach * math.cos(a), cy + reach * math.sin(a), T + zf + min(5.0, wall * 0.4)]))
        if n in TABS:                                        # 45-degree nails that hold the top turn of cable down
            z, angles = TABS[n]
            for deg in angles:
                r = rx if kit.DEVICES[dev].get("shape") or deg in (0, 180) else ry
                nail = xz([(r + 0.3, T + zf + z - 0.6), (r - 2.8, T + zf + z + 2.5), (r + 0.3, T + zf + z + 2.5)], -4, 4)
                solids.append(nail.rotate([0, 0, deg]).translate([cx, cy, 0]))
            keep = union([box(0, 200, -9, 9, 0, 99).rotate([0, 0, deg]) for deg in angles])   # full height only behind each nail
            solids[-len(angles) - (2 if zf > 0 else 1)] -= (box(-200, 200, -200, 200, T + zf + 16, 99) - keep).translate([cx, cy, 0])
        xs += [cx - sx / 2 - TW - GRIP, cx + sx / 2 + TW + GRIP]; ys += [cy - sy / 2 - TW - GRIP, cy + sy / 2 + TW + GRIP]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    for n in names:                                           # floor bars tie the rings into one tray
        _, _, cx, cy, zf, _, _ = POCKETS[n]
        solids += [box(x0, x1, cy - 3, cy + 3, T, T + NFLOOR), box(cx - 3, cx + 3, y0, y1, T, T + NFLOOR)]
    solids.append((box(x0, x1, y0, y1, T, T + NFLOOR) - box(x0 + 4, x1 - 4, y0 + 4, y1 - 4, T - 1, T + 2)))
    m = union(solids)
    for other, p in POCKETS.items():                          # bare-floor pockets stay bare; no wall strays into a pocket
        if p[4] == 0 or other in names:
            m -= Manifold.extrude(footprint(p[0], GRIP, p[1]), 60).translate([p[2], p[3], T + p[4] - (1 if p[4] == 0 else 0)])
    for c in cuts[1::2]:
        m -= c
    m -= box(RIB_REAR[0] - 0.5, L, -YO, YO, 0, T + RIB_H + 0.5)
    return m ^ box(x0, x1, y0, y1, T, H - T - RIB_H - 0.4)


def foglio():
    """Interleaf between the two keyboard halves, keycaps to keycaps; on the desk it is the pad under the laptop."""
    cs = footprint("voyager_half", GRIP - 0.6)
    holes = CrossSection.batch_boolean([CrossSection.circle(8, 6).translate([x, y]) for x in np.arange(-56, 57, 18.67) for y in np.arange(-56, 57, 18.67)], __import__("manifold3d").OpType.Add)
    return Manifold.extrude(cs - holes, FOGLIO)


# --- Build every part in print orientation ----------------------------------------------------------
FLIP = np.diag([1.0, -1.0, -1.0, 1.0]); FLIP[2, 3] = H           # lid plates print outside face down
parts = {}                                                         # name -> (material, printed solid, print->case matrix)


def add(name, material, as_worn, to_print):
    printed = apply(as_worn, to_print)
    lo = printed.bounding_box()[:3]
    to_print = shift(-lo[0], -lo[1], -lo[2]) @ to_print
    parts[name] = (material, apply(as_worn, to_print), np.linalg.inv(to_print))


PLACE = {n: [(p[2], p[3])] for n, p in POCKETS.items()}
for name, m in split_floor(floor_whole()).items():
    add(name, "PETG", m, np.eye(4))
a, b = split_lid(lid_whole(True), 6, RIB_T1[0]); add("coperchio-1a", "PETG", a, FLIP); add("coperchio-1b", "PETG", b, FLIP)
a, b = split_lid(lid_whole(False), RIB_T2[1], RIB_REAR[0]); add("coperchio-2a", "PETG", a, FLIP); add("coperchio-2b", "PETG", b, FLIP)
add("dorso", "PETG", spine_plate(), rot_z(45) @ rot_y(-90))
for name, names in NESTS.items():
    add(name, "TPU", nest(names), np.eye(4))
p = POCKETS["voyager"]
add("foglio", "TPU", foglio().translate([p[2], p[3], T + NFLOOR + kit.size("voyager_half")[2]]), np.eye(4))
ridge_x = (MOUTH["T1"][0] + MOUTH["T2"][0]) / 2
add("cerniera-colmo", "TPU", strap(WEB_RIDGE).translate([ridge_x, 0, H - T - RIB_H - WEB]), rot_z(45))
add("cerniera-dorso", "TPU", strap(WEB_REAR), rot_z(45))          # two of these; posed only as bent bands

print("Guscio  closed %.0f x %.0f x %.0f  bag %s" % (L, W, H, kit.size("bag")))
facts = {"name": "Guscio", "closed_mm": [L, W, H], "bag_mm": list(kit.size("bag")), "parts": []}
for name, (material, printed, _) in parts.items():
    f = kit.check_part("guscio-" + name, printed, material)
    f["count"] = 2 if name == "cerniera-dorso" else 1
    f["bed_face"] = {"fondo": "outside face", "coper": "outside face", "dorso": "outside face", "nido-": "floor", "fogli": "either", "cerni": "web"}[name[:5]]
    f["supports"] = "none"
    facts["parts"].append(f)
    kit.to_mesh(printed).export(os.path.join(HERE, "guscio-%s.stl" % name))


def worn(name, pose=None):
    material, printed, to_case = parts[name]
    return apply(printed, to_case if pose is None else pose @ to_case)


FLOOR = ["fondo-1a", "fondo-1b", "fondo-2a", "fondo-2b"]
LID1, LID2 = ["coperchio-1a", "coperchio-1b"], ["coperchio-2a", "coperchio-2b"]
ARMOUR = FLOOR + LID1 + LID2 + ["dorso"]
gear = [(n, device(n, pk, dz)) for n, pk, dz in GEAR]

# --- Clash proofs -----------------------------------------------------------------------------------
closed = {n: worn(n) for n in ARMOUR}
nests = {n: worn(n) for n in NESTS}
armour_all = union(closed.values()); nests_all = union(nests.values())
clashes = {"device_vs_nest_squeeze_mm3": {}, "device_squeeze_limit_mm3": {}}
for (n, g), (_, pk, dz) in zip(gear, GEAR):
    key = "%s@%s+%.0f" % (n, pk, dz)
    x, y, z = kit.size(n)
    limit = (math.pi * x if kit.DEVICES[n].get("shape") else 2 * (x + y)) * abs(GRIP) * min(z, POCKETS[pk][5]) * 1.05
    clashes["device_vs_nest_squeeze_mm3"][key] = round(kit.clash(g, nests_all), 1); clashes["device_squeeze_limit_mm3"][key] = round(limit, 1)
    assert clashes["device_vs_nest_squeeze_mm3"][key] <= limit, key
gear_all = union([g for _, g in gear])
clashes["devices_vs_armour_mm3"] = round(kit.clash(gear_all, armour_all), 2)
clashes["devices_vs_each_other_mm3"] = round(sum(kit.clash(gear[i][1], gear[j][1]) for i in range(len(gear)) for j in range(i)), 2)
clashes["nests_vs_armour_mm3"] = round(kit.clash(nests_all, armour_all), 2)
clashes["foglio_and_ridge_strap_vs_rest_mm3"] = round(kit.clash(worn("foglio") + worn("cerniera-colmo"), armour_all + nests_all + gear_all), 2)
names = list(closed)
clashes["armour_closed_pairs_mm3"] = round(sum(kit.clash(closed[names[i]], closed[names[j]]) for i in range(len(names)) for j in range(i)), 2)
top = max(g.bounding_box()[5] for _, g in gear)
clashes["tallest_device_top_z"] = round(top, 2); clashes["lid_skin_over_charger_mm"] = round(T - RELIEF, 2)

# --- Stand -----------------------------------------------------------------------------------------
stand = {n: worn(n) for n in FLOOR}
stand.update({n: worn(n, POSE_T1) for n in LID1}); stand.update({n: worn(n, POSE_T2) for n in LID2}); stand["dorso"] = worn("dorso", POSE_S)
mx, my, mz = kit.size("macbook")
rad = math.radians(STAND_DEG); c, s = math.cos(rad), math.sin(rad)
z_bottom = H + FOGLIO + PAD_GAP                                   # laptop underside in the lid's own frame
u_front = FOOT1[0] + (T + 0.3 - FOOT_X + s * (z_bottom + mz - T)) / c   # its upper front edge rests on the wall
POSE_MAC = POSE_T1 @ shift(u_front + my / 2, 0, z_bottom) @ rot_z(90)
mac = apply(kit.ghost("macbook"), POSE_MAC)
pad = apply(foglio(), POSE_T1 @ shift(u_front + my * 0.55, 0, H))
names = list(stand)
clashes["stand_vs_macbook_mm3"] = round(kit.clash(mac, union(stand.values()) + pad), 2)
clashes["armour_stand_pairs_mm3"] = round(sum(kit.clash(stand[names[i]], stand[names[j]]) for i in range(len(names)) for j in range(i)), 2)
front_low, rear_low, rear_high = point(POSE_T1, u_front, z_bottom), point(POSE_T1, u_front + my, z_bottom), point(POSE_T1, u_front + my, z_bottom + mz)
com = point(POSE_T1, u_front + my / 2 + 20, z_bottom + mz / 2)
weight = kit.DEVICES["macbook"]["grams"] * 9.81e-3
push_z = rear_high[1] + 215.0
facts["stand"] = {
    "tilt_deg": STAND_DEG, "back_plate_deg": round(BACK_DEG, 1), "front_edge_lift_mm": round(front_low[1], 1), "rear_edge_lift_mm": round(rear_low[1], 1),
    "hinge_line_height_mm": round(rear_high[1], 1), "ridge_height_mm": round(APEX[1] + T, 1), "feet_x_mm": [FOOT_X, round(FOOT2_X, 1)],
    "laptop_overhang_front_mm": round(X_T1 - u_front, 1), "laptop_short_of_ridge_mm": round(SEAM_T - u_front - my, 1), "rear_strap_longest_chord_mm": round(REACH, 1),
    "com_x_mm": round(com[0], 1), "tipping_margin_mm": round(min(com[0] - FOOT_X, FOOT2_X - com[0], com[0], L - com[0]), 1),
    "push_5N_rearward_safety": round(weight * (FOOT2_X - com[0]) / (5.0 * (push_z - T)), 2),
    "pull_5N_forward_safety": round(weight * (com[0] - front_low[0]) / (5.0 * (push_z - front_low[1])), 2),
    "push_5N_slide_up_ramp_N": round(5.0 * c - weight * s, 2)}
facts["clash"] = clashes
facts["tpu_cm3"] = round(sum(f["solid_cm3"] * f["count"] for f in facts["parts"] if f["material"] == "TPU"), 1)
facts["tpu_hours_at_1.8mm3s"] = round(facts["tpu_cm3"] * 1000 / 1.8 / 3600, 1)
facts["petg_grams_solid"] = sum(f["solid_grams"] for f in facts["parts"] if f["material"] == "PETG")
facts["tpu_grams_solid"] = sum(f["solid_grams"] * f["count"] for f in facts["parts"] if f["material"] == "TPU")
facts["gear_grams"] = sum(kit.DEVICES[n]["grams"] for n, _, _ in GEAR)
json.dump(facts, open(os.path.join(HERE, "facts.json"), "w"), indent=1)
for k, v in list(facts["stand"].items()) + [(k, v) for k, v in clashes.items() if not isinstance(v, dict)]:
    print("  %-34s %s" % (k, v))
print("  squeeze", clashes["device_vs_nest_squeeze_mm3"])
print("  TPU %.1f cm3 (%.1f h)  PETG <= %d g  TPU <= %d g" % (facts["tpu_cm3"], facts["tpu_hours_at_1.8mm3s"], facts["petg_grams_solid"], facts["tpu_grams_solid"]))
for n, g in gear + list(nests.items()):
    for a, m in closed.items():
        if kit.clash(g, m) > 0.01: print("   CLASH closed", n, a, round(kit.clash(g, m), 1), (g ^ m).bounding_box())
for i in range(len(names)):
    for j in range(i):
        v = kit.clash(stand[names[i]], stand[names[j]])
        if v > 0.01: print("   CLASH stand", names[i], names[j], round(v, 1), (stand[names[i]] ^ stand[names[j]]).bounding_box())
for a, m in stand.items():
    if kit.clash(mac, m) > 0.01: print("   CLASH mac", a, (mac ^ m).bounding_box())
assert clashes["devices_vs_armour_mm3"] < 0.5 and clashes["armour_closed_pairs_mm3"] < 0.5 and clashes["stand_vs_macbook_mm3"] < 0.5 and clashes["armour_stand_pairs_mm3"] < 0.5
assert all(f["fits_bed"] and f["pieces"] == 1 for f in facts["parts"])

# --- Sheet -----------------------------------------------------------------------------------------
if "--no-render" not in sys.argv:
    P, U = (render.PETG, 0.35), (render.TPU, 0.15)
    import trimesh
    def look(solids, style, groups=3):
        """A few merged meshes per material keep the renderer inside its memory."""
        solids = list(solids)
        return [(trimesh.util.concatenate([kit.to_mesh(m) for m in solids[i::groups]]), style[0], style[1]) for i in range(min(groups, len(solids)))]
    def bands(pairs):
        return look([band(p, q) for p, q in pairs], U)
    ghosts = look([g for n, g in gear if n != "ball"], (render.DEVICE, 0.2)) + look([g for n, g in gear if n == "ball"], (render.ACCENT, 0.5))
    closed_scene = look(closed.values(), P) + bands([(MOUTH["B2"], MOUTH["S0"]), (MOUTH["S1"], MOUTH["T2r"])])
    lid_open = [worn(n, POSE_T_OPEN) for n in LID1 + LID2] + [worn("dorso", POSE_S_OPEN)]
    open_scene = (look([worn(n) for n in FLOOR] + lid_open, P) + look(list(nests.values()) + [worn("foglio")], U) + ghosts
                  + bands([(MOUTH["B2"], point(POSE_S_OPEN, *MOUTH["S0"])), (point(POSE_S_OPEN, *MOUTH["S1"]), point(POSE_T_OPEN, *MOUTH["T2r"])),
                           (point(POSE_T_OPEN, *MOUTH["T2"]), point(POSE_T_OPEN, *MOUTH["T1"]))]))
    side = shift(0, -YO - 150, -T)
    trays = [apply(nests[n], side) for n in ("nido-carica", "nido-cavi")]
    left = [(n, g) for (n, g), (_, pk, _) in zip(gear, GEAR) if pk in ("fiio", "coils-1", "coils-2", "coil-iem")]
    stand_scene = (look(stand.values(), P) + look([pad] + trays, U) + [(kit.to_mesh(mac), render.ALUMINIUM, 0.5)]
                   + look([apply(g, side) for _, g in left], (render.DEVICE, 0.2), 1)
                   + bands([(MOUTH["B2"], point(POSE_S, *MOUTH["S0"])), (point(POSE_S, *MOUTH["S1"]), point(POSE_T2, *MOUTH["T2r"])), (point(POSE_T2, *MOUTH["T2"]), point(POSE_T1, *MOUTH["T1"]))]))
    side_scene = look(stand.values(), P) + look([pad], U) + [(kit.to_mesh(mac), render.ALUMINIUM, 0.5)] + bands([(MOUTH["B2"], point(POSE_S, *MOUTH["S0"])), (point(POSE_S, *MOUTH["S1"]), point(POSE_T2, *MOUTH["T2r"])), (point(POSE_T2, *MOUTH["T2"]), point(POSE_T1, *MOUTH["T1"]))])
    laid_p, laid_u, x, y, row = [], [], 0.0, 0.0, 0.0
    for name, (material, printed, _) in parts.items():
        ex = printed.bounding_box()
        if x + ex[3] > 900: x, y, row = 0.0, y + row + 15, 0.0
        (laid_p if material == "PETG" else laid_u).append(printed.translate([x, y, 0]))
        x += ex[3] + 15; row = max(row, ex[4])
    render.sheet(os.path.join(HERE, "guscio.png"), "Guscio: soft nests in a hinged shell that tents into the stand  (%.0f x %.0f x %.0f)" % (L, W, H), [
        ("Closed, as it goes in the bag", closed_scene, -142, 26), ("Open and packed, from above", open_scene, -90, 89.9),
        ("Open and packed", open_scene, -125, 38), ("Stand: the lid tents on the floor plate", stand_scene, -50, 24),
        ("Stand from the side: %.0f mm rear lift at %.0f deg" % (rear_low[1], STAND_DEG), side_scene, -90, 2), ("All printed parts, as printed", look(laid_p, P) + look(laid_u, U), -70, 40)], pixel=0.5)
