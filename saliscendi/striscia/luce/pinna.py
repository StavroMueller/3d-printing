"""Pinna: the guard fin for the merged design, and what the light does between the fins. Units are mm.

Run:  python3 -I -B saliscendi/striscia/luce/pinna.py
Writes pinna-mezzo.stl, pinna-capo.stl, pinna.png and pinna-facts.json beside this file, and prints every check.

The merged design (capo/REVIEW.md): Ines Carrara's seven strips, five of them twisted (curva/curva.py), stand in
bays between six fins; the counts and positions come from ../porta.py. A fin has no groove and touches no film. It guards the film where the twist carries it outside
the frame, it closes the gaps between strips to any viewer off square, and it is the wall the film is seen against.

Axes are curva.py's: x to the right from the frame's left side as you face the door, y up from the top of its bottom rail,
z towards you from the middle of the frame's depth (the faces are at z = +19 and -19).
A plain fin segment is modelled as it prints, lying flat: print X = y along the fin, print Y = z, print Z = thickness.

For Ines's assembly, import: FIN_X, fin_positions(), fin_half_depth(y), fin_segment(k, joint=None), place_fin(i, k).
"""
import json, os, sys
import numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Polygon as Patch
from manifold3d import Manifold, OpType

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
STRISCIA = os.path.dirname(HERE)
SALISCENDI = os.path.dirname(STRISCIA)
sys.path[:0] = [STRISCIA, SALISCENDI, os.path.join(os.path.dirname(SALISCENDI), "corredo"), os.path.join(STRISCIA, "curva")]
import kit, porta
import curva                    # Ines's film geometry: strips(), ribbon(), FILM_W, FILM_E, Y_TOP, Y_BOTTOM

# --- The zone -------------------------------------------------------------------------------------
ZONE_WIDE = porta.ZONE_W       # 594 between the sides of the frame in the slab's window
ZONE_TALL = porta.ZONE_H       # 826.5 between its rails
HALF_FRAME = porta.HALF_DEEP   # 19: the frame's faces (the slab's own faces are 1.5 further in)
SIDE, RAIL_WOOD = porta.SIDE, porta.RAIL    # the frame's sides are 19 wide, its rails 38 tall
KEEP_IN = 60.0                 # within this of the top rail nothing may stand proud of the frame (BRIEF.md)

# --- The fin --------------------------------------------------------------------------------------
FIN = 5.2                      # thickness, as Persiana's fin
FIN_DEEP = 69.0                # depth where it guards: 15.5 proud of each face
FILM_MARGIN = 2.5              # the fin's edge must stand at least this far beyond the film's outermost point beside it
                               # (69 deep gives 2.8, not the review's 3: the film reaches 31.7 of 34.5)
TAPER = 40.0                   # height over which the depth eases from 69 to 38 under the top rail
NOSE = 1.6                     # 45 degree bevel on the long edges, leaving a 2 mm nose: the edge a sleeve meets

# --- Where a fin stands and how its segments join: Tobias Renko's presa/INTERFACCIA.md, sections 3 and 4 ---
FOOT = 4.0                     # the comb on the mid rail: a fin's foot is at y = 4.0
HEAD = 5.5                     # the comb under the top rail (4.0) and 1.5 of float: a fin's head is at y = 821.0
SEGS = 5                       # printed segments in a fin ("five, not four": a joint that bends needs a lap)
JOINT_PITCH = 156.25           # from one joint to the next; a segment is this plus one lap, the last 0.25 less
LAP = 36.0                     # the half-lap at both ends of segments 1 to 4 and at the low end of segment 5
LAP_T = 2.55                   # thickness kept in a lap (two make 5.1 of the 5.2)
RAIL = (9.0, 5.0, 7.4, 1.2)    # dovetail rail on the lap face: centre from the segment's end, root, top, height
GROOVE = (27.0, 5.2, 7.8, 1.3) # dovetail groove in the lap face: centre from the end, mouth, floor, depth. The note says
                               # floor 7.6; his parti.lap_cut makes 7.8 (45 degree flanks), and 7.6 would bind by 0.09 a side
HEAD_SQUARE = 14.0             # Tobias's fork needs the top 14 mm square, 5.2 thick and at least 38 deep
FIN_X = porta.fin_x()          # one fin on every line between two strips

# --- The bellied fin: a candidate for the lead to weigh, not part of the build ----------------------
BELLY_CLEAR = 7.0              # air kept between a belly and the width its two strips take up at that height
BELLY_FROM, BELLY_TO = 70.0, ZONE_TALL - 70.0   # no belly beside the cradles
BELLY_EASE = 30.0              # the belly grows in over this height

# --- Leaves: my candidate against the bellied fin; also not part of the build ----------------------
LEAF = 3.0                     # a leaf's thickness; it stands on the fin's centre line, across the gap
LEAF_STEP = 25.0               # slots in the fin every 25 mm, so one leaf shape can hang at any strip's waist
LEAF_LEAST = 4.0               # a leaf ends where it would stand less than this off the fin's face
LEAF_SLOT = (8.3, 3.2)         # a slot through the fin: along it, and across (the leaf's 3.0 plus 0.2)
LEAF_TAB = 2.4                 # a tab goes this far into the 5.2 mm fin, so tabs from the two faces do not meet

# --- Colours for the pictures only ----------------------------------------------------------------
WOOD, DARK, PALE = np.array([0.36, 0.19, 0.08]), np.array([0.20, 0.12, 0.07]), np.array([0.90, 0.86, 0.76])
AMBER, DAY = np.array([0.93, 0.56, 0.22]), np.array([1.0, 0.97, 0.86])


# --- The plain fin --------------------------------------------------------------------------------
def fin_span():
    """(bottom, top) of a fin in zone coordinates."""
    return FOOT, ZONE_TALL - HEAD


def seg_low(k):
    """Height of the low end of segment k (0 is the foot)."""
    return FOOT + k * JOINT_PITCH


def seg_long(k=0):
    """Length of segment k: 192.25, and 192.0 for the top one."""
    return min(JOINT_PITCH + LAP, fin_span()[1] - seg_low(k))


def fin_positions():
    """x of each fin's middle plane, from the left stile's inner face."""
    return list(FIN_X)


def fin_half_depth(y):
    """Half the fin's depth at height y: 34.5 where it guards, easing to 19 for the last 60 mm under the top rail."""
    t = np.clip((np.asarray(y, float) - (ZONE_TALL - KEEP_IN - TAPER)) / TAPER, 0, 1)
    return FIN_DEEP / 2 - (FIN_DEEP / 2 - HALF_FRAME) * (1 - np.cos(np.pi * t)) / 2


def lap_joint(k, end, long):
    """Tobias's joint for one end of segment k, in print axes, as (solid to add, solid to cut).
    A half-lap: the top half of the thickness is cut away over LAP, a dovetail rail is added on the lap face and a
    dovetail groove cut into it, both running across the whole depth. The top segment's high end stays square."""
    if end == "high" and k == SEGS - 1:
        return None, None
    wide = FIN_DEEP + 2
    across = lambda outline: Manifold.extrude(curva.poly(outline), wide).rotate([90, 0, 0]).translate([0, wide / 2, 0])   # outline in (X, Z), run along Y
    c, root, top, high = RAIL
    rail = across([(c - root / 2, LAP_T - 0.01), (c + root / 2, LAP_T - 0.01), (c + top / 2, LAP_T + high), (c - top / 2, LAP_T + high)])
    c, mouth, floor, deep = GROOVE
    groove = across([(c - floor / 2, LAP_T - deep), (c + floor / 2, LAP_T - deep), (c + mouth / 2, LAP_T + 0.01), (c - mouth / 2, LAP_T + 0.01)])
    cut = Manifold.cube([LAP + 1, wide, FIN]).translate([-1, -wide / 2, LAP_T]) + groove
    if end == "high":
        mirror = lambda m: m.mirror([1, 0, 0]).translate([long, 0, 0])
        rail, cut = mirror(rail), mirror(cut)
    return rail, cut


def fin_segment(k, joint=lap_joint):
    """Segment k (0 stands on the mid rail's comb) of a plain fin, lying flat as it prints.
    joint: a function joint(k, end, long) -> (add, cut), two manifolds or None, in the segment's print axes, for end
    'low' (print X = 0) and 'high' (print X = long). The default is Tobias's half-lap; joint=None gives flat ends."""
    long = seg_long(k)
    y0 = seg_low(k)
    ys = np.append(np.arange(0, long, 2.0), long)                      # stations along the segment
    half = fin_half_depth(y0 + ys)
    ring = lambda x, h: [(x, side * (h - (NOSE if z in (0, FIN) else 0)), z) for side in (-1, 1) for z in (0, NOSE, FIN - NOSE, FIN)]
    solids, a = [], 0
    while a < len(ys) - 1:
        b = a + 1
        while b < len(ys) - 1 and half[b] == half[a] and half[b + 1] == half[a]:
            b += 1                                                         # run stations of one depth together
        solids.append(Manifold.hull_points(ring(ys[a], half[a]) + ring(ys[b], half[b])))
        a = b
    solid = Manifold.batch_boolean(solids, OpType.Add)
    if joint is not None:
        for end in ("low", "high"):
            add, cut = joint(k, end, long)
            solid = solid - cut if cut is not None else solid
            if add is not None:                                            # keep an added rail inside the fin's own outline
                solid = solid + (add ^ Manifold.batch_boolean(solids, OpType.Add))
    return solid


def place_fin(i, k):
    """The 3 x 4 matrix that takes segment k of fin i from its print axes to the zone. Segments 1, 3 and 5 have their
    bed face towards -x, so the foot's lap leaves the +x half for Tobias's stub; 2 and 4 are turned over.
    A fin right of the middle is the same fin turned half round about its own upright line (parti.MIRRORED_STUBS):
    its stub is on the other half, and the two end combs of a rail are then mirror images."""
    if FIN_X[i] > ZONE_WIDE / 2:
        m = np.array(place_fin(len(FIN_X) - 1 - i, k), float)
        x_was = FIN_X[len(FIN_X) - 1 - i]
        return [list(-m[0, :3]) + [FIN_X[i] + x_was - m[0, 3]], list(m[1]), list(-m[2, :3]) + [-m[2, 3]]]
    if k % 2 == 0:
        return [[0, 0, 1, FIN_X[i] - FIN / 2], [1, 0, 0, seg_low(k)], [0, 1, 0, 0]]
    return [[0, 0, -1, FIN_X[i] + FIN / 2], [1, 0, 0, seg_low(k)], [0, -1, 0, 0]]


def fins_in_place(joint=lap_joint):
    kinds = [fin_segment(k, joint) for k in range(SEGS)]
    return [kinds[k].transform(place_fin(i, k)) for i in range(len(FIN_X)) for k in range(SEGS)]


# --- The film beside a fin, from curva.py ---------------------------------------------------------
def strips_arch():
    return curva.strips()


def twisted(s):
    return abs(s["bottom"] - s["top"]) > 90


def strips_level():
    """Ines's strips with every waist at one height: the same lead on every twisted strip."""
    out = []
    for s in curva.strips():
        if twisted(s):
            hand = np.sign(s["bottom"])
            s = {"x": s["x"], "top": hand * curva.TOP_LEAD, "bottom": hand * (curva.TWIST + curva.TOP_LEAD)}
        out.append(s)
    return out


def film_at(s, y):
    """A strip's section in plan at height(s) y: centre x, centre z, and its angle."""
    y = np.asarray(y, float)
    phi = np.radians(s["top"] + (s["bottom"] - s["top"]) * (curva.Y_TOP - y) / (curva.Y_TOP - curva.Y_BOTTOM))
    return s["x"] - curva.FILM_E * np.sin(phi), curva.FILM_E * np.cos(phi), phi


def waist_y(s):
    """Height at which a twisted strip is edge-on."""
    hand = np.sign(s["bottom"])
    return curva.Y_TOP - (hand * 90.0 - s["top"]) / (s["bottom"] - s["top"]) * (curva.Y_TOP - curva.Y_BOTTOM)


def room(s, side, y):
    """From the middle plane of the fin on this side of strip s (+1: to its right) to BELLY_CLEAR short of the width the
    strip takes up at height y. Zero beside the cradles."""
    y = np.asarray(y, float)
    cx, _, phi = film_at(s, y)
    free = side * (s["x"] + side * curva.PITCH / 2 - cx) - curva.FILM_W / 2 * np.abs(np.cos(phi)) - BELLY_CLEAR
    ease = np.clip(np.minimum(y - BELLY_FROM, BELLY_TO - y) / BELLY_EASE, 0, 1)
    return FIN / 2 + (free - FIN / 2) * ease


def belly_half(f, y, strips, cap):
    """Half thickness of a bellied fin f at height y: it fills the gap between its two strips, less BELLY_CLEAR each
    side, never thinner than the plain fin and never thicker than cap."""
    return np.clip(np.minimum(room(strips[f], 1, y), room(strips[f + 1], -1, y)), FIN / 2, max(cap / 2, FIN / 2))


def leaf_reach(u, strips):
    """The one leaf shape: how far a leaf may reach from its fin's middle plane, u mm above or below the waist of the
    strip it faces. It is the least room any twisted strip leaves on either side, with the leaf hung up to half a
    mortise step high or low, and made the same above and below the waist."""
    u = np.abs(np.asarray(u, float))
    least = np.full(u.shape, 1e9)
    for s in strips:
        if twisted(s):
            for side in (-1, 1):
                for slip in (-LEAF_STEP / 2, 0.0, LEAF_STEP / 2):
                    for way in (-1, 1):
                        least = np.minimum(least, room(s, side, waist_y(s) + way * u + slip))
    return np.where(least >= FIN / 2 + LEAF_LEAST, least, 0.0)


def leaf_mount(s):
    """Height a leaf is hung at for strip s: the mortise nearest the strip's waist."""
    return FOOT + round((waist_y(s) - FOOT) / LEAF_STEP) * LEAF_STEP


def fin_polys(f, y, strips, style=("plain",), n=16):
    """A fin's section in plan at height y, as convex polygons (x, z). style: ("plain",), ("belly", cap) or ("leaf",)."""
    h, fx = float(fin_half_depth(y)), FIN_X[f]
    plate = np.array([(fx + sx * FIN / 2, sz * h) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    if style[0] == "belly":
        b = float(belly_half(f, y, strips, style[1]))
        if b > FIN / 2 + 0.05:
            a = np.linspace(0, 2 * np.pi, n, endpoint=False)
            return [hull2(np.vstack([np.column_stack([fx + b * np.cos(a), (h - 3) * np.sin(a)]), plate]))]
    if style[0] == "leaf":
        out = [plate]
        for side, s in ((-1, strips[f]), (1, strips[f + 1])):              # the leaf on the fin's left faces strip f
            reach = float(leaf_reach(y - leaf_mount(s), strips)) if twisted(s) else 0.0
            if reach > 0:
                out.append(np.array([(fx, -LEAF / 2), (fx + side * reach, -LEAF / 2), (fx + side * reach, LEAF / 2), (fx, LEAF / 2)]))
        return out
    return [plate]


def hull2(p):
    from scipy.spatial import ConvexHull
    return p[ConvexHull(p).vertices]


def belly_segment(f, k, strips, cap, step=4.0):
    """Segment k of a bellied fin, as it would print: standing on end (print Z = y)."""
    long = JOINT_PITCH if k < SEGS - 1 else seg_long(k)                   # butt-ended: no joint is designed for a belly
    y0 = seg_low(k)
    rings = []
    for y in np.linspace(y0, y0 + long, int(long / step) + 1):
        ring = fin_polys(f, y, strips, ("belly", cap))[0] - [FIN_X[f], 0]
        rings.append(np.column_stack([ring, np.full(len(ring), y - y0)]))
    return Manifold.batch_boolean([Manifold.hull_points(np.vstack([a, b])) for a, b in zip(rings[:-1], rings[1:])], OpType.Add)


def belly_shapes(strips, cap):
    """Group the fins by belly profile (a fin turned about the vertical is the same print). Returns lists of fins."""
    ys = np.arange(BELLY_FROM, BELLY_TO, 2.0)
    groups = []
    for f in range(len(FIN_X)):
        prof = belly_half(f, ys, strips, cap)
        for g in groups:
            if np.abs(belly_half(g[0], ys, strips, cap) - prof).max() < 0.05:
                g.append(f); break
        else:
            groups.append([f])
    return groups


def leaf(strips):
    """Half a leaf (waist to tip), as it prints: lying flat. Two make a leaf; turned over, the same print serves both
    sides of a fin. Print X = u from the waist, print Y = out from the fin's face, print Z = thickness.
    Tabs go LEAF_TAB into slots in the fin."""
    u = np.arange(0.0, 400.0, 1.0)
    reach = leaf_reach(u, strips)
    u, wide = u[reach > 0], reach[reach > 0] - FIN / 2
    outline = [(0.0, 0.0)] + list(zip(u, wide)) + [(u[-1], 0.0)]
    body = kit.Manifold.extrude(curva.poly(outline), LEAF)
    tabs = [Manifold.cube([LEAF_SLOT[0] - 0.3, LEAF_TAB + 0.01, LEAF]).translate([t - (LEAF_SLOT[0] - 0.3) / 2, -LEAF_TAB, 0]) for t in np.arange(LEAF_STEP / 2, u[-1] - 6, LEAF_STEP)]
    return Manifold.batch_boolean([body] + tabs, OpType.Add), float(u[-1]), float(wide.max())


def slot_heights():
    """Every height at which a leaf's tab could want a slot."""
    return [y for y in np.arange(FOOT + LEAF_STEP / 2, ZONE_TALL, LEAF_STEP) if BELLY_FROM < y < BELLY_TO]


def slots(k, end, long):
    """A 'joint' for fin_segment: Tobias's lap, plus the row of slots a leaf's tabs go into, on the fin's centre line.
    No slot is cut in a lap or within 6 mm of one: there a leaf's tab would have to be left off."""
    add, cut = lap_joint(k, end, long)
    if end == "low":
        y0 = seg_low(k)
        here = [y for y in slot_heights() if y0 + LAP + 6 < y < y0 + long - (LAP + 6 if k < SEGS - 1 else 0)]
        cuts = [Manifold.cube([LEAF_SLOT[0], LEAF_SLOT[1], FIN + 2]).translate([y - y0 - LEAF_SLOT[0] / 2, -LEAF_SLOT[1] / 2, -1]) for y in here]
        cut = Manifold.batch_boolean(([cut] if cut is not None else []) + cuts, OpType.Add)
    return add, cut


# --- Light: where a sightline through the zone ends -----------------------------------------------
BARE, THROUGH, BACKED, WALL, STILE = 0, 1, 2, 3, 4


def cast(y, angle, strips, style=("plain",), fins=True, face=1, step=0.25):
    """Classify parallel sightlines through the zone at height y. angle: degrees off square in plan; face: +1 a viewer
    in front, -1 behind. A line is named by where it crosses the frame's middle plane, x = 0 to ZONE_WIDE.
    Returns (x, category, depth of the first thing met). Exact for the geometry as drawn: film as Ines's ideal
    twist, fins as plates (bevels ignored), bellied sections or plates with leaves."""
    tan = np.tan(np.radians(angle))
    xm = np.arange(step / 2, ZONE_WIDE, step)

    def meet(poly):
        """Nearest z (towards the viewer is larger) at which each line meets a convex polygon, or -inf."""
        px, pz = poly[:, 0], poly[:, 1] * face
        w = px - pz * tan                                  # the line through a vertex crosses the middle plane here
        near = np.full(len(xm), -np.inf)
        for i in range(len(poly)):
            j = (i + 1) % len(poly)
            if abs(w[j] - w[i]) < 1e-9:
                continue
            m = (xm >= min(w[i], w[j])) & (xm <= max(w[i], w[j]))
            near[m] = np.maximum(near[m], pz[i] + (xm[m] - w[i]) / (w[j] - w[i]) * (pz[j] - pz[i]))
        return near

    film = np.full(len(xm), -np.inf)
    if curva.Y_BOTTOM <= y <= curva.Y_TOP:
        for s in strips:
            cx, cz, phi = film_at(s, y)
            half = curva.FILM_W / 2 * np.array([np.cos(phi), np.sin(phi)])
            film = np.maximum(film, meet(np.array([[cx, cz] - half, [cx, cz] + half])))
    wall, behind = np.full(len(xm), -np.inf), np.zeros(len(xm), bool)
    if fins:
        for f in range(len(FIN_X)):
            for poly in fin_polys(f, y, strips, style):
                near = meet(poly)
                wall = np.maximum(wall, near)
                behind |= (near > -np.inf) & (near < film)                 # a wall somewhere behind the film on this line
    stile = np.full(len(xm), -np.inf)
    for x0 in (-SIDE, ZONE_WIDE):
        stile = np.maximum(stile, meet(np.array([[x0, -HALF_FRAME], [x0 + SIDE, -HALF_FRAME], [x0 + SIDE, HALF_FRAME], [x0, HALF_FRAME]])))
    behind |= (stile > -np.inf) & (stile < film)
    solid = np.maximum(wall, stile)
    cat = np.full(len(xm), BARE)
    cat[(film > -np.inf) & (film >= solid)] = THROUGH
    cat[(cat == THROUGH) & behind] = BACKED
    cat[(solid > film) & (wall >= stile)] = WALL
    cat[(solid > film) & (stile > wall)] = STILE
    return xm, cat, np.maximum(film, solid)


def shares(angle, strips, style=("plain",), fins=True, y_step=5.0):
    """Share of the zone between the spool cores in each category, averaged over both faces and both senses of the angle."""
    count = np.zeros(5)
    for face in (1, -1):
        for a in ((angle, -angle) if angle else (angle,)):
            for y in np.arange(curva.Y_BOTTOM + y_step / 2, curva.Y_TOP, y_step):
                count += np.bincount(cast(y, a, strips, style, fins, face, step=0.5)[1], minlength=5)
    return 100 * count / count.sum()


def seen_table(strips, style=("plain",), fins=True, label=""):
    rows = []
    for angle in (0, 15, 30, 45, 60):
        s = shares(angle, strips, style, fins)
        rows.append([angle] + [round(float(v), 1) for v in s])
        print("seen %-28s %2d deg: bare daylight %5.1f %%, film seen through %5.1f %%, film against a fin wall %5.1f %%, fin alone %5.1f %%, stile %4.1f %%" % (
            label, angle, s[BARE], s[THROUGH], s[BACKED], s[WALL], s[STILE]))
    return rows


def cut_off(strips, style=("plain",)):
    """The smallest whole angle off square at and beyond which no line passes the zone bare, and where the last ones pass."""
    ys = np.arange(curva.Y_BOTTOM + 2.5, curva.Y_TOP, 5.0)
    last = None
    for angle in range(0, 85):
        open_at = [y for y in ys if any((cast(y, a, strips, style, True, 1, step=0.5)[1] == BARE).any() for a in (angle, -angle))]
        if not open_at:
            return angle, last
        last = (min(open_at), max(open_at))
    return None, last


# --- Checks ---------------------------------------------------------------------------------------
def check_guard(strips):
    """Each fin against the film either side of it: how far its edge stands beyond the film, and how near film comes."""
    worst_edge, worst_near = 1e9, 1e9
    for f, fx in enumerate(FIN_X):
        edge, near = 1e9, 1e9
        for s in (strips[f], strips[f + 1]):
            g = curva.ribbon(s, across=41, step=1.0)
            y, reach = g[:, 0, 1], np.abs(g[:, :, 2]).max(axis=1)
            proud = reach > HALF_FRAME
            edge = min(edge, float((fin_half_depth(y) - reach)[proud].min()) if proud.any() else 1e9)
            inside = np.abs(g[:, :, 2]) <= fin_half_depth(y)[:, None]
            near = min(near, float((np.abs(g[:, :, 0] - fx) - FIN / 2)[inside].min()))
        print("guard: fin %d at x = %.0f: its edge stands %s beyond the proud film beside it; drawn film comes no nearer its faces than %.1f mm" % (
            f + 1, fx, "%.1f mm" % edge if edge < 1e8 else "(no film proud here)", near))
        worst_edge, worst_near = min(worst_edge, edge), min(worst_near, near)
    assert worst_edge >= FILM_MARGIN, "a fin's edge is less than FILM_MARGIN beyond the film"
    return worst_edge, worst_near


def check_clash(fins, strips):
    films = [curva.ribbon_solid(s) for s in strips]
    s, d = SIDE, HALF_FRAME
    boxes = [((-s, -RAIL_WOOD, -d), (0, ZONE_TALL + RAIL_WOOD, d)), ((ZONE_WIDE, -RAIL_WOOD, -d), (ZONE_WIDE + s, ZONE_TALL + RAIL_WOOD, d)),
             ((0, -RAIL_WOOD, -d), (ZONE_WIDE, 0, d)), ((0, ZONE_TALL, -d), (ZONE_WIDE, ZONE_TALL + RAIL_WOOD, d))]
    wood = Manifold.batch_boolean([Manifold.cube(np.subtract(hi, lo)).translate(lo) for lo, hi in boxes], OpType.Add)
    all_fins = Manifold.batch_boolean(fins, OpType.Add)
    a = max(kit.clash(f, all_fins) for f in films)
    b = kit.clash(all_fins, wood)
    held = [curva.holders(st) for st in strips]
    cradles = Manifold.batch_boolean([pair[0] for h in held for pair in h], OpType.Add)
    spools = Manifold.batch_boolean([pair[1] for h in held for pair in h], OpType.Add)
    c, e = kit.clash(all_fins, cradles), kit.clash(all_fins, spools)
    print("clash: film against the fins %.3f mm3; fins against stiles and rails %.3f mm3" % (a, b))
    print("clash: fins against Ines's cradles %.1f mm3 and spools %.1f mm3, as curva.py places them today (a cradle with its spool is %.1f mm long in a %.1f mm bay)" % (
        c, e, curva.GAP + 2 * curva.CHEEK_T + curva.FOOT_T + 0.3, curva.PITCH - FIN))
    top = max(float(fin_half_depth(y)) for y in np.arange(ZONE_TALL - KEEP_IN, ZONE_TALL, 1.0))
    print("depth: a fin is %.1f deep (%.1f proud of each face) up to y = %.1f, and %.1f deep (inside the frame) for the last %.0f mm under the top rail; nearest fin to a stile %.1f mm" % (
        FIN_DEEP, FIN_DEEP / 2 - HALF_FRAME, ZONE_TALL - KEEP_IN - TAPER, 2 * top, KEEP_IN, FIN_X[0] - FIN / 2))
    assert top <= HALF_FRAME + 1e-6
    return a, b, c, e


def export(name, solid, material="PETG"):
    b = solid.bounding_box()
    solid = solid.translate([-(b[0] + b[3]) / 2, -(b[1] + b[4]) / 2, -b[2]])
    kit.to_mesh(solid).export(os.path.join(HERE, name + ".stl"))
    return kit.check_part(name, solid, material)


# --- Pictures: shapes are computed; every brightness is an ESTIMATE --------------------------------
def face_image(strips, angle, face, lit, pale, style=("plain",), y_step=2.0, x_step=0.5):
    """The zone as a distant viewer sees it. face: +1 front, -1 rear. lit: the viewer stands in the bright room.
    pale: fins in the pale filament, else dark. Film is drawn as plain amber, not photographs."""
    fin = PALE if pale else DARK
    if lit:      # the far room is dim. Gaps let the viewer's own daylight reach the fin walls behind the film.
        colour = {BARE: DAY * 0.14, THROUGH: AMBER * 0.12 + 0.04, BACKED: AMBER * fin * 0.50 + 0.04, WALL: fin * 0.75, STILE: WOOD}
    else:        # the far room is bright. A fin's far side is in full light; its near side has only stray and coloured light.
        colour = {BARE: DAY, THROUGH: AMBER * 0.70, BACKED: AMBER * fin * 0.72, WALL: fin * (0.14 + 0.25 * AMBER), STILE: WOOD * 0.45}
    rows = []
    for y in np.arange(ZONE_TALL - y_step / 2, 0, -y_step):
        cat = cast(y, angle, strips, style, True, face, step=x_step)[1]
        row = np.array([colour[c] for c in range(5)])[cat]
        if not (curva.Y_BOTTOM <= y <= curva.Y_TOP):                       # Ines's cradles and spools stand here; drawn as a dark band
            row = np.where((cat == BARE)[:, None], DARK * (1.0 if lit else 0.3), row)
        rows.append(row)
    img = np.clip(np.array(rows), 0, 1)
    return img if face > 0 else img[:, ::-1]


def show(ax, img, angle=0.0, title=""):
    wide = ZONE_WIDE * np.cos(np.radians(angle))
    ax.imshow(img, extent=(0, wide, 0, ZONE_TALL), interpolation="bilinear")
    for y, t in ((-RAIL_WOOD, RAIL_WOOD), (ZONE_TALL, RAIL_WOOD)):
        ax.add_patch(Rectangle((-SIDE, y), wide + 2 * SIDE, t, facecolor=WOOD, edgecolor="none"))
    for x in (-SIDE, wide):
        ax.add_patch(Rectangle((x, -RAIL_WOOD), SIDE, ZONE_TALL + RAIL_WOOD + RAIL_WOOD, facecolor=WOOD, edgecolor="none"))
    ax.set_xlim(-SIDE - 4 - (ZONE_WIDE - wide) / 2, wide + SIDE + 4 + (ZONE_WIDE - wide) / 2)
    ax.set_ylim(-RAIL_WOOD - 4, ZONE_TALL + RAIL_WOOD + 4); ax.set_aspect("equal"); ax.axis("off")
    ax.set_title(title, fontsize=13)


def draw_plan(ax, y, strips, angle, style=("plain",), x0=250.0, x1=520.0):
    """Plan through three bays at height y, viewer at the bottom of the drawing, with sightlines coloured by where they end."""
    tint = {BARE: "#d8a600", THROUGH: "#1f6fb2", BACKED: "#b23a1f", WALL: "#3a8f3a", STILE: "#555555"}
    tan = np.tan(np.radians(angle))
    xm, cat, first = cast(y, angle, strips, style, True, 1, step=6.0)
    for x, c, z in zip(xm, cat, first):
        if x0 - 20 < x < x1 + 20:
            end = z if c == WALL else -58.0
            ax.plot([x + 62 * tan, x + end * tan], [62, end], color=tint[c], linewidth=1.0, alpha=0.85, zorder=2)
    for f in range(len(FIN_X)):
        for poly in fin_polys(f, y, strips, style):
            ax.add_patch(Patch(poly, closed=True, facecolor=PALE, edgecolor="k", linewidth=0.8, zorder=4))
    for s in strips:
        cx, cz, phi = film_at(s, y)
        half = curva.FILM_W / 2 * np.array([np.cos(phi), np.sin(phi)])
        ax.plot([cx - half[0], cx + half[0]], [cz - half[1], cz + half[1]], color=AMBER * 0.9, linewidth=3.5, alpha=0.8, zorder=5, solid_capstyle="butt")
    for z in (-HALF_FRAME, HALF_FRAME):
        ax.plot([x0, x1], [z, z], color="k", linewidth=0.5, linestyle=(0, (6, 4)), zorder=1)
    ax.set_xlim(x0, x1); ax.set_ylim(-62, 66); ax.set_aspect("equal"); ax.axis("off")


def draw_side(ax, strips):
    """A fin from the side with the reach of the film beside the most exposed fins: what it guards."""
    ys = np.linspace(0, ZONE_TALL, 400)
    h = fin_half_depth(ys)
    ax.add_patch(Patch(np.column_stack([np.concatenate([-h, h[::-1]]), np.concatenate([ys, ys[::-1]])]), closed=True, facecolor=PALE, edgecolor="k", linewidth=0.8))
    for k in range(1, SEGS):
        ax.add_patch(Rectangle((-FIN_DEEP / 2, seg_low(k)), FIN_DEEP, LAP, facecolor="none", edgecolor="k", linewidth=0.5, hatch="///"))
    for i, colour in ((1, "#b23a1f"), (4, "#1f6fb2")):
        g = curva.ribbon(strips[i], across=41, step=2.0)
        reach = np.abs(g[:, :, 2]).max(axis=1)
        for sgn in (-1, 1):
            ax.plot(sgn * reach, g[:, 0, 1], color=colour, linewidth=1.6)
    for z in (-HALF_FRAME, HALF_FRAME):
        ax.plot([z, z], [0, ZONE_TALL], color="k", linewidth=0.5, linestyle=(0, (6, 4)))
    for y, t in ((-RAIL_WOOD, RAIL_WOOD), (ZONE_TALL, RAIL_WOOD)):
        ax.add_patch(Rectangle((-HALF_FRAME, y), 2 * HALF_FRAME, t, facecolor=WOOD, edgecolor="k", linewidth=0.6))
    ax.set_xlim(-60, 60); ax.set_ylim(-RAIL_WOOD - 4, ZONE_TALL + RAIL_WOOD + 4); ax.set_aspect("equal"); ax.axis("off")


def picture(path, tables, trade):
    arch = strips_arch()
    fig = plt.figure(figsize=(38, 23))
    grid = fig.add_gridspec(3, 7, width_ratios=[1, 1, 1, 1, 0.34, 1, 1], height_ratios=[1, 1, 0.62], left=0.01, right=0.99, top=0.92, bottom=0.01, wspace=0.05, hspace=0.12)
    states = (("FRONT, from the dim room\nPALE fins", 1, False, True), ("FRONT, from the dim room\nDARK fins", 1, False, False),
              ("REAR, same moment, from the bright room\nPALE fins", -1, True, True), ("REAR, same moment, from the bright room\nDARK fins", -1, True, False))
    for r, angle in enumerate((0, 30)):
        for c, (text, face, lit, pale) in enumerate(states):
            show(fig.add_subplot(grid[r, c]), face_image(arch, angle, face, lit, pale), angle, "%s, %s" % (text, "square on" if angle == 0 else "30 degrees off square"))
    ax = fig.add_subplot(grid[0:2, 4])
    draw_side(ax, arch)
    ax.set_title("a fin from the side\nred, blue: how far the film\nof strips 2 and 5 reaches\ndashed: the frame's faces", fontsize=12)
    rows = (("BELLIED fins (the review's candidate): %d fin shapes, %d STLs" % (trade["belly"]["shapes"], trade["belly"]["stls"]), ("belly", 200.0), tables["belly"][0][1]),
            ("LEAVES slotted into plain fins (mine): %d STLs" % trade["leaf"]["stls"], ("leaf",), tables["leaf"][0][1]))
    for r, (text, style, bare) in enumerate(rows):
        for c, pale in enumerate((True, False)):
            show(fig.add_subplot(grid[r, 5 + c]), face_image(arch, 0, 1, False, pale, style), 0,
                 "%s\nFRONT, from the dim room, %s, square on\nbare daylight %.1f %% (plain fins %.1f %%)" % (text, "PALE" if pale else "DARK", bare, tables["plain"][0][1]))
    lower = grid[2, 0:4].subgridspec(1, 4, wspace=0.03)
    plans = ((390.0, 0, ("plain",), "plan at y = 390, square on"), (390.0, 30, ("plain",), "the same, 30 degrees off square"),
             (390.0, 0, ("belly", 200.0), "y = 390 with bellied fins, square on"), (390.0, 0, ("leaf",), "y = 390 with leaves, square on"))
    for c, (y, angle, style, text) in enumerate(plans):
        ax = fig.add_subplot(lower[0, c])
        draw_plan(ax, y, arch, angle, style)
        ax.set_title(text + "\nviewer below; lines: yellow bare, blue through film,\nred film against a fin, green fin alone", fontsize=11.5)
    ax = fig.add_subplot(grid[2, 4:7]); ax.axis("off")
    head = "off square   bare   film through   film on fin wall   fin alone   stile\n"
    block = lambda rows: "".join("%6d deg  %5.1f %%   %7.1f %%   %11.1f %%   %7.1f %%  %5.1f %%\n" % tuple(r) for r in rows)
    ax.text(0.0, 1.0, "Share of the zone between the spool cores (computed; both faces, both senses of the angle)\n\nNo fins (Tortile as it was)\n" + head + block(tables["none"]) +
            "\nPlain guard fins, 5.2 x 69: bare lines pass up to %d degrees off square\n" % (trade["cut_off"] - 1) + head + block(tables["plain"]) +
            "\nLeaves on plain fins\n" + head + block(tables["leaf"]), fontsize=11.5, va="top", family="DejaVu Sans Mono")
    fig.suptitle("Pinna: the guard fin between Ines's twisted strips. Shapes are computed from curva.py's film, which is drawn as an ideal twist nobody has tried. "
                 "EVERY BRIGHTNESS IS ESTIMATED. Film is plain amber, not photographs.", fontsize=19, y=0.975)
    fig.savefig(path, dpi=60, facecolor="white"); plt.close(fig)


def main():
    arch, level = strips_arch(), strips_level()
    facts = {}
    print("--- the plain fin ---")
    kinds = [fin_segment(k) for k in range(SEGS)]
    same = max((kinds[0] - kinds[k]).volume() + (kinds[k] - kinds[0]).volume() for k in (1, 2, 3))
    turned = kinds[0].mirror([0, 1, 0])
    print("segments: %d per fin, joints %.2f mm apart with a %.0f mm half-lap; segments 1 to 4 are %.2f mm long and differ by %.4f mm3 (one STL), and turned over differ by %.4f mm3; segment 5 is %.2f mm long and carries the taper" % (
        SEGS, JOINT_PITCH, LAP, seg_long(0), same, (kinds[0] - turned).volume() + (turned - kinds[0]).volume(), seg_long(4)))
    facts["parts"] = [dict(export("pinna-mezzo", kinds[0]), count=len(FIN_X) * (SEGS - 1)), dict(export("pinna-capo", kinds[4]), count=len(FIN_X))]
    total = sum(p["solid_cm3"] * p["count"] for p in facts["parts"])
    print("printed: %d pieces from 2 STLs, %.0f cm3 solid in all (one fin, laps counted once: %.1f cm3); a segment is %.2f x %.1f mm on the bed: inside the usable 210 and inside the brief's 'about 200'" % (
        len(FIN_X) * SEGS, total, sum(m.volume() for m in fins_in_place()[:SEGS]) / 1000, seg_long(0), FIN_DEEP))
    head = [float(2 * fin_half_depth(y)) for y in np.arange(fin_span()[1] - HEAD_SQUARE, fin_span()[1] + 0.01, 1.0)]
    print("head: over its top %.0f mm the fin is %.1f to %.1f deep and %.1f thick, square (Tobias's fork wants 38 or more; the %.1f bevel on the long edges is still there: say if the fork needs it gone)" % (
        HEAD_SQUARE, min(head), max(head), FIN, NOSE))
    pair = fins_in_place()
    print("joints: neighbouring segments of one fin share %.3f mm3; each lap leaves %.2f mm of the %.1f thickness as play" % (
        max(kit.clash(pair[k], pair[k + 1]) for k in range(SEGS - 1)), FIN - 2 * LAP_T, FIN))
    try:
        sys.path.insert(0, os.path.join(STRISCIA, "presa"))
        import parti
        mine = lap_joint(0, "low", seg_long(0))
        print("joint: against presa/parti.py: his lap_cut(%.0f) is %.1f mm3, mine clipped to the same depth %.1f mm3; his lap_rail %.1f mm3, mine %.1f mm3" % (
            FIN_DEEP, parti.lap_cut(FIN_DEEP).volume(), (mine[1] ^ Manifold.cube([200, FIN_DEEP, 20]).translate([-100, -FIN_DEEP / 2, -10])).volume(),
            parti.lap_rail(FIN_DEEP).volume(), (mine[0] ^ Manifold.cube([200, FIN_DEEP, 20]).translate([-100, -FIN_DEEP / 2, -10])).volume()))
    except Exception as err:
        print("joint: built here from the numbers in presa/INTERFACCIA.md sections 3 and 4; presa/parti.py could not be compared (%s: %s)" % (type(err).__name__, err))
    facts["guard"] = check_guard(arch)
    facts["clash"] = check_clash(pair, arch)

    print("--- the light: where a sightline ends ---")
    tables = {"none": seen_table(arch, fins=False, label="no fins"), "plain": seen_table(arch, label="plain fins 5.2 x 69")}
    flat = shares(0, arch, fins=False)
    print("square on with no fins: bare daylight %.1f %%, film %.1f %%" % (flat[BARE], flat[THROUGH] + flat[BACKED]))
    trade = {}
    trade["cut_off"], where = cut_off(arch)
    print("plain fins: no line passes bare at %d degrees off square or beyond; the last bare lines, at %d degrees, are at y = %.0f to %.0f" % (trade["cut_off"], trade["cut_off"] - 1, where[0], where[1]))

    print("--- the trade, square on. Candidates only: nothing below is exported ---")
    for name, strips in (("arch", arch), ("level", level)):
        for cap in (20.0, 40.0, 200.0):
            s = shares(0, strips, ("belly", cap))
            groups = belly_shapes(strips, cap)
            thick = max(float(2 * belly_half(f, np.arange(BELLY_FROM, BELLY_TO, 2.0), strips, cap).max()) for f in range(len(FIN_X)))
            volume = sum(belly_segment(f, k, strips, cap).volume() for f in range(len(FIN_X)) for k in range(SEGS)) / 1000
            print("bellied fins, waists %-8s up to %4.1f mm thick: bare daylight %5.1f %% (plain %.1f), fin shapes %d %s = %d STLs of 5 segments, solid %4.0f cm3 (plain %.0f)" % (
                "in arch," if name == "arch" else "level,", thick, s[BARE], tables["plain"][0][1], len(groups), [[f + 1 for f in g] for g in groups], SEGS * len(groups), volume, total))
            if cap == 200.0:
                trade["belly" if name == "arch" else "belly_level"] = {"bare": round(float(s[BARE]), 1), "shapes": len(groups), "stls": SEGS * len(groups), "cm3": round(float(volume))}
    half, long, wide = leaf(arch)
    wings = sum(1 for s in arch if twisted(s)) * 2
    for name, strips in (("arch", arch), ("level", level)):
        s = shares(0, strips, ("leaf",))
        print("leaves on plain fins, waists %-8s bare daylight %5.1f %% (plain %.1f): 1 leaf STL (%d half-leaves, two to a leaf, %d leaves) + the 2 fin STLs with slots; leaves add %.0f cm3" % (
            "in arch," if name == "arch" else "level,", s[BARE], tables["plain"][0][1], 2 * wings, wings, 2 * wings * half.volume() / 1000))
    trade["leaf"] = {"stls": 3, "pieces": 2 * wings, "cm3": round(2 * wings * half.volume() / 1000)}
    tables["belly"] = seen_table(arch, ("belly", 200.0), label="bellied fins, arch")
    tables["leaf"] = seen_table(arch, ("leaf",), label="leaves on plain fins, arch")
    print("--- the candidates as prints ---")
    kit.check_part("foglia (half a leaf)", half)
    print("half a leaf is %.0f mm long and stands up to %.1f mm off the fin's face, 3 mm thick; mounts every %.0f mm: leaves hang at y = %s for the twisted strips" % (
        long, wide, LEAF_STEP, [round(float(leaf_mount(s))) for s in arch if twisted(s)]))
    for k, name in ((0, "mezzo"), (4, "capo")):
        kit.check_part("pinna-%s with slots" % name, fin_segment(k, slots))
    cut = [y for y in slot_heights() if any(seg_low(k) + LAP + 6 < y < seg_low(k) + seg_long(k) - (LAP + 6 if k < SEGS - 1 else 0) for k in range(SEGS))]
    print("slots: of %d slot heights, %d fall in or beside a lap joint and are not cut; a leaf loses the tabs that land there (not designed further)" % (len(slot_heights()), len(slot_heights()) - len(cut)))
    for g in belly_shapes(arch, 200.0):
        for k in range(SEGS):
            solid = belly_segment(g[0], k, arch, 200.0)
            kit.check_part("pancia-%d-%d" % (g[0] + 1, k + 1), solid.translate([0, 0, -solid.bounding_box()[2]]))
    films = [curva.ribbon_solid(s) for s in arch]
    place = lambda f, k: [[1, 0, 0, FIN_X[f]], [0, 0, 1, seg_low(k)], [0, -1, 0, 0]]
    bellies = Manifold.batch_boolean([belly_segment(f, k, arch, 200.0).transform(place(f, k)) for f in range(len(FIN_X)) for k in range(SEGS)], OpType.Add)
    print("clash: film against the bellied fins %.3f mm3" % max(kit.clash(f, bellies) for f in films))
    near = min(float((room(s, side, np.arange(BELLY_FROM, BELLY_TO, 1.0)) - np.array([float(leaf_reach(y - leaf_mount(s), arch)) for y in np.arange(BELLY_FROM, BELLY_TO, 1.0)])).min()) for s in arch if twisted(s) for side in (-1, 1))
    print("leaves: a leaf's tip comes no nearer the width its strip takes up than %.1f mm (BELLY_CLEAR %.1f plus %.1f)" % (BELLY_CLEAR + near, BELLY_CLEAR, near))
    facts.update({"tables": tables, "trade": trade, "fin_x": FIN_X, "segment_mm": [seg_long(0), FIN_DEEP, FIN]})
    json.dump(facts, open(os.path.join(HERE, "pinna-facts.json"), "w"), indent=1, default=float)
    picture(os.path.join(HERE, "pinna.png"), tables, trade)


if __name__ == "__main__":
    main()
