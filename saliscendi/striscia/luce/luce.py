"""Luce ("Persiana"): the door top as a louvre of twelve whole strips of 120 film. Units are mm.
THE FALLBACK. The design going forward is the merged one (luce/pinna.py, curva/, presa/); this is kept in case the
half-twist test fails. Revised after capo/REVIEW.md, item 6.

Run:  python3 -I -B saliscendi/striscia/luce/luce.py
Writes luce-*.stl, luce.png and luce-facts.json beside this file, and prints every check.

The idea. Thirteen pale fins stand on edge between combs on the mid rail and under the top rail (Tobias Renko's,
presa/parti.py), like the blades of a shutter. Each strip of film runs up one bay, its two clear edges in a 1.3 mm
groove in the fins either side, the way film sits in the spiral of a developing reel. The groove is a slow wave
through the depth of the frame, and neighbouring strips wave in opposite phase. Square on, the fins are edge-on and no
bar crosses a strip below the header blocks. Behind the header blocks stand the film's U-turn and one dowel. From the
side, every sightline ends on a fin wall: a lit wall is a light box behind the film, and a fin hides the deep half-waves.

Axes: x across the door (right-handed, so x runs to the LEFT as seen from the front), y up from the top of the comb on
the mid rail (4 mm above the rail), z from the front face (0) to the rear face (38). A fin is modelled as it prints:
lying on its left face, with print X = y, print Y = z, print Z = x.
"""
import json, os, sys
import numpy as np, trimesh, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Polygon as Patch, FancyArrowPatch
from scipy import ndimage
from shapely.geometry import LineString, Point, Polygon, box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
from manifold3d import Manifold, CrossSection, OpType

HERE = os.path.dirname(os.path.abspath(__file__))
SALISCENDI = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [SALISCENDI, os.path.join(os.path.dirname(SALISCENDI), "corredo")]
import door, kit, render

# --- The film (from BRIEF.md) ---------------------------------------------------------------------
FILM_LONG = (790.0, 850.0)     # shortest and longest strip to design for
FILM_WIDE = (60.7, 61.7)       # narrowest and widest strip
FILM_THICK = 0.15              # base plus emulsion, with margin (the brief says about 0.1)
FRAME = 56.0                   # a 6x6 picture, used only to draw pictures on the ribbons

# --- The zone (from door.py and BRIEF.md) ---------------------------------------------------------
ZONE_WIDE = door.CANVAS[0]     # 762 between the stiles
RAIL_GAP = 826.5               # mid rail to top rail, as the Specchio door: the door stays 800 x 2096.5
COMB = 4.0                     # Tobias's comb plate on each rail (presa/INTERFACCIA.md): everything stands on it
ZONE_TALL = RAIL_GAP - 2 * COMB             # 818.5 from comb to comb; y = 0 is the top of the lower comb
DEEP = door.FRAME_DEEP         # 38: nothing in this design stands proud of it
MID = DEEP / 2

# --- The fins -------------------------------------------------------------------------------------
BAYS = 12                      # strips of film; thirteen fins
FIN = 5.2                      # fin thickness
PITCH = (ZONE_WIDE - FIN) / BAYS            # 63.07 from fin to fin
CLEAR = PITCH - FIN            # 57.87 of open width per bay: the 56 mm picture shows whole
BOTTOMS = FILM_WIDE[1] + 0.5   # groove bottom to groove bottom across a bay: the widest film plus 0.5 of play
GROOVE_DEEP = (BOTTOMS - CLEAR) / 2         # 2.17 into each fin
GROOVE_WIDE = 1.3              # the slot the film's edge runs in
SEG = 204.25                   # a fin is four segments this tall; also half the wave's period
SEGS = 4
FIN_TALL = SEG * SEGS          # 817: 1.5 mm short of the top comb, as Tobias's fin
BEVEL = 1.2                    # 45 degree bevel on a fin's four long edges
TONGUE = (8.0, 1.5, 3.2)       # key between stacked segments: along z, up, and thick (from the bed face)
KEY_Z = (9.0, 29.0)            # the two keys on a joint face, each one a tongue on one side and a pocket on the other
ROD_HOLE = 6.9                 # clearance for a 1/4 in dowel, as the Specchio tile
FACE_KEEP = 4.0                # the review's rule for this revision: film stays this far inside each face

# --- The track (offsets from the mid plane, for a bay of type A; type B is the mirror image) -------
AMP = MID - FACE_KEEP          # 15: the wave runs from 4 mm to 34 mm behind the front face
CREST = 3.5 * SEG              # 714.9: the last crest, where the track goes straight up to the turn
GROOVES_APART = 5.0            # on the two faces of one fin, a bay's return groove and its neighbour's rising groove
                               # must not lie back to back (0.87 mm of web): keep their centre lines this far apart
TURN_R = AMP - GROOVES_APART / 2            # 12.5: the U-turn's radius. Depth alone would allow 15 (see NOTES.md)
TURN_Y = 776.5                 # centre of the U-turn: set so the shortest strip (790) just enters it
RETURN = 88.0                  # blind groove down the other side of the turn: room for the surplus and the overshoot
BRANCH_Y = 55.0                # where the loading branch leaves the track
BRANCH_R = 45.0                # the branch curves out to the face of the door at this radius

# --- The header block and the spacers -------------------------------------------------------------
HEAD_FROM = TURN_Y             # a block closes the top of each bay from here to the top rail
HEAD_TO = ZONE_TALL - 0.3
HEAD_CLEAR = 2.0               # air between the film in the turn and the block's arch
HEAD_ROD_Y = 811.0             # the one dowel left: it carries the blocks, behind them and above the U-turn
HEAD_SLACK = 0.4               # a block is this much shorter than its bay: the combs set the pitch, not the blocks
HEAD_LONG = CLEAR - HEAD_SLACK
FORK = (12.4, 3.4)             # rabbet along a block's two top edges, for the cheeks of Tobias's fork: tall, deep
ROD_Y = [HEAD_ROD_Y]           # the three lower dowels and their 36 spacer tubes are gone
ROD, ROD_INTO_STILE = 6.35, door.ROD_INTO_STILE

# --- Colours for the pictures only ----------------------------------------------------------------
WOOD = np.array([0.36, 0.19, 0.08])
DARK = np.array([0.20, 0.12, 0.07])       # dark wood-fill PLA: header blocks and combs
PALE = np.array([0.90, 0.86, 0.76])       # the fins, in the pale filament the owner allowed for light-catching parts
AMBER = np.array([0.93, 0.56, 0.22])      # light through clear negative base
SIDEWAYS = 0.15                           # ASSUMED, not measured: share of the light on one face of a pale fin that glows out of the other
CANVAS = np.array([0.90, 0.87, 0.79])


# --- The track as curves in a bay's section: (y, offset from the mid plane) -----------------------
def wave(y):
    return AMP * np.sin(np.pi * y / SEG)


def main_path(step=0.25):
    """Rail to the blind end: the wave, the straight, the U-turn, the return leg. Points 0.25 mm apart."""
    ys = np.arange(0, CREST, step)
    rise = np.column_stack([ys, wave(ys)])
    straight = np.column_stack([np.arange(CREST, TURN_Y, step), np.full(len(np.arange(CREST, TURN_Y, step)), -AMP)])
    a = np.linspace(0, np.pi, int(np.pi * TURN_R / step) + 1)
    turn = np.column_stack([TURN_Y + TURN_R * np.sin(a), -AMP + TURN_R - TURN_R * np.cos(a)])
    down = np.arange(TURN_Y, TURN_Y - RETURN - step / 2, -step)[1:]
    back = np.column_stack([down, np.full(len(down), -AMP + 2 * TURN_R)])
    return np.vstack([rise, straight, turn, back]), len(rise) + len(straight)


def branch_path(step=0.25, beyond=2.5, outside=0.0):
    """From the junction on the track down and out through the fin's edge. `outside` adds a straight run in the air."""
    slope = AMP * np.pi / SEG * np.cos(np.pi * BRANCH_Y / SEG)
    t = -np.array([1.0, slope]) / np.hypot(1.0, slope)          # heading down the track
    n = np.array([t[1], -t[0]])                                 # towards the rear face
    start = np.array([BRANCH_Y, wave(BRANCH_Y)])
    a = np.arange(0, 1.2, step / BRANCH_R)
    pts = start + BRANCH_R * (np.outer(1 - np.cos(a), n) + np.outer(np.sin(a), t))
    pts = pts[: int(np.argmax(pts[:, 1] > MID + beyond)) + 1]
    if outside:
        heading = (pts[-1] - pts[-2]) / np.linalg.norm(pts[-1] - pts[-2])
        pts = np.vstack([pts, pts[-1] + np.outer(np.arange(step, outside, step), heading)])
    return pts


def arc(points):
    """Running length along a polyline."""
    return np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))])


def piece(points, s0, s1):
    """The part of a polyline between two running lengths."""
    s = arc(points)
    keep = (s > s0) & (s < s1)
    ends = [[np.interp(v, s, points[:, 0]), np.interp(v, s, points[:, 1])] for v in (max(s0, 0), min(s1, s[-1]))]
    return np.vstack([ends[0], points[keep], ends[1]])


def smallest_radius(points):
    """Smallest radius of curvature along a polyline (three-point circles, 2 mm apart)."""
    p = points[::8]
    a, b, c = p[:-2], p[1:-1], p[2:]
    cross = np.abs((b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0]))
    sides = np.linalg.norm(b - a, axis=1) * np.linalg.norm(c - b, axis=1) * np.linalg.norm(c - a, axis=1)
    return float((sides / np.maximum(2 * cross, 1e-9)).min())


(MAIN, UP), BRANCH = main_path(), branch_path()       # UP: how many of MAIN's points lie below the turn
MAIN_S = arc(MAIN)
TO_TURN = float(MAIN_S[UP])                           # rail to the start of the turn, along the track
TURN_ARC = np.pi * TURN_R


def s_at(y):
    """Running length along the track at height y, below the turn."""
    return float(np.interp(y, MAIN[:UP, 0], MAIN_S[:UP]))


JUNCTION_S = s_at(BRANCH_Y)                           # rail to the junction, along the track


def in_door(points, sign):
    """(y, offset) for a type A bay -> (y, z) for a bay of this sign (+1: A, -1: B)."""
    return np.column_stack([points[:, 0], MID + sign * points[:, 1]])


def bay_sign(j):
    return 1 if j % 2 == 0 else -1


# --- Film poses -----------------------------------------------------------------------------------
def settled(length):
    """A strip standing on the lower comb: it fills the track from the comb upward."""
    return [piece(MAIN, 0.05, length)]                                    # its square-cut end touches the comb at one corner


def overshot(length):
    """The moment the tail passes the junction while loading: the strip is one junction-length too far up."""
    return [piece(MAIN, JUNCTION_S, JUNCTION_S + length)]


def loading(pushed, outside=80.0):
    """Part-way in: `pushed` mm of film beyond the junction, the rest coming in through the branch from outside."""
    return [branch_path(outside=outside)[::-1], piece(MAIN, JUNCTION_S, JUNCTION_S + pushed)]


# --- Solids ---------------------------------------------------------------------------------------
def section(shape):
    """A shapely polygon (or several) as a manifold cross-section."""
    polys = list(shape.geoms) if hasattr(shape, "geoms") else [shape]
    rings = []
    for p in polys:
        p = orient(p, 1.0)
        rings += [np.asarray(p.exterior.coords)[:-1]] + [np.asarray(r.coords)[:-1] for r in p.interiors]
    return CrossSection(rings)


def flare(points, wide0, wide1):
    """A funnel along a short polyline: the slot grows from wide0 to wide1."""
    f = np.linspace(0, 1, len(points))
    return unary_union([Point(p).buffer((wide0 + (wide1 - wide0) * t) / 2, 8) for p, t in zip(points, f)]).convex_hull


def track_region(sign, y0=0.0):
    """Everything cut for one bay's film in a fin face, as a shape in (y - y0, z)."""
    main = np.vstack([[-1.0, 0.0], MAIN])                                  # run out through the fin's foot
    slot = LineString(in_door(main, sign)).buffer(GROOVE_WIDE / 2)
    b = in_door(BRANCH, sign)
    leave = LineString(b).buffer(GROOVE_WIDE / 2)
    frog = unary_union([slot, leave]).buffer(0.9).buffer(-0.9)             # no feather of plastic where the two slots part
    mouth = flare(b[-28:], GROOVE_WIDE, 3.0)                               # a bell where the branch meets the fin's edge
    joints = []
    for k in range(1, SEGS):                                               # lead-ins either side of every joint
        near = in_door(piece(MAIN, s_at(k * SEG - 4), s_at(k * SEG + 4)), sign)
        half = len(near) // 2
        joints += [flare(near[: half + 1], GROOVE_WIDE, 2.4), flare(near[half:][::-1], GROOVE_WIDE, 2.4)]
    shape = unary_union([frog, mouth] + joints)
    return section(shape).translate([-y0, 0])


def block(x0, x1, y0, y1, z0, z1):
    """A box given in a fin's print axes: along the fin, across its depth, through its thickness."""
    return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def fin_segment(k, kind):
    """Segment k (0 at the rail) of a fin of kind +1 ('a': type A bay on its right) or -1 ('b'). Print axes."""
    b = BEVEL
    ring = [(z, x) for z, x in ((b, 0), (0, b), (0, FIN - b), (b, FIN), (DEEP - b, FIN), (DEEP, FIN - b), (DEEP, b), (DEEP - b, 0))]
    body = Manifold.hull_points([(a, z, x) for a in (0, SEG) for z, x in ring])
    wide, up, thick = TONGUE
    fit = 0.1
    add, cut = [], []
    if k < SEGS - 1:                                                       # top face: tongue at the rear key, pocket at the front key
        add.append(block(SEG, SEG + up, KEY_Z[1] - wide / 2, KEY_Z[1] + wide / 2, 0, thick))
        cut.append(block(SEG - up - 0.5, SEG + 1, KEY_Z[0] - wide / 2 - fit, KEY_Z[0] + wide / 2 + fit, -1, thick + 0.2))
    if k > 0:                                                              # bottom face: the other way round
        add.append(block(-up, 0, KEY_Z[0] - wide / 2, KEY_Z[0] + wide / 2, 0, thick))
        cut.append(block(-1, up + 0.5, KEY_Z[1] - wide / 2 - fit, KEY_Z[1] + wide / 2 + fit, -1, thick + 0.2))
    y0 = k * SEG
    cut.append(track_region(-kind, y0).extrude(GROOVE_DEEP + 1).translate([0, 0, -1]))            # left face, on the bed
    cut.append(track_region(kind, y0).extrude(GROOVE_DEEP + 1).translate([0, 0, FIN - GROOVE_DEEP]))
    if k == SEGS - 1:                                                      # only the top segment has a dowel through it now
        cut.append(Manifold.cylinder(FIN + 2, ROD_HOLE / 2, ROD_HOLE / 2, 48).translate([HEAD_ROD_Y - y0, MID, -1]))
    solid = Manifold.batch_boolean([body] + add, OpType.Add) - Manifold.batch_boolean(cut, OpType.Add)
    return solid ^ block(-up, SEG + up, 0, DEEP, 0, FIN)


def head_outline(with_holes=True):
    """The header block's section in (z, y - HEAD_FROM), for a type A bay: an arch over the film's U-turn."""
    tall = HEAD_TO - HEAD_FROM
    shape = box(0, 0, DEEP, tall).difference(Point(MID - AMP + TURN_R, 0).buffer(TURN_R + HEAD_CLEAR, 48))
    if with_holes:
        rod = Point(MID, HEAD_ROD_Y - HEAD_FROM).buffer(ROD_HOLE / 2, 24)
        void = box(5, TURN_R + HEAD_CLEAR + 3, DEEP - 5, HEAD_ROD_Y - HEAD_FROM - ROD_HOLE / 2 - 3).buffer(-1.5).buffer(1.5)   # a lightening shaft
        cheeks = [box(z0, tall - FORK[0], z1, tall + 1) for z0, z1 in ((-1, FORK[1]), (DEEP - FORK[1], DEEP + 1))]            # room for the comb's fork
        shape = shape.difference(unary_union([rod, void] + cheeks))
    return shape


def header():
    """Prints standing on end: the section above, HEAD_LONG tall."""
    return section(head_outline()).extrude(HEAD_LONG)


def combs():
    """Tobias's combs for thirteen fins at 63.07 mm, top and bottom, in this file's axes, and where they came from.
    His fork (four cheeks round a fin's square end) is used at both rails: a Persiana fin has grooves on both faces
    of its foot, so it cannot take the half-lap his stub needs."""
    try:
        sys.path.insert(0, os.path.join(os.path.dirname(HERE), "presa"))
        import parti
        low = parti.rail_combs(parti.layout_63(), "fork")
        to_here = [[-1, 0, 0, ZONE_WIDE], [0, 1, 0, -COMB], [0, 0, -1, MID]]          # his x runs right and his z towards the viewer
        return [c.transform(to_here) for c in low + [parti.under_top_rail(c) for c in low]], "presa/parti.py: 5 segments a rail, fork holds"
    except Exception as err:
        plates = [Manifold.cube([ZONE_WIDE, COMB, DEEP]).translate([0, y, 0]) for y in (-COMB, ZONE_TALL)]
        return plates, "plain %.0f mm plates, because presa/parti.py would not import (%s)" % (COMB, type(err).__name__)


FIN_TO_DOOR = lambda x, y: [[0, 0, 1, x], [1, 0, 0, y], [0, 1, 0, 0]]     # print (along, depth, thickness) -> door (x, y, z)


def fin_x(i):
    return i * PITCH


def fin_kind(i):
    return bay_sign(i)                    # fin i has bay i on its right


def place_header(j):
    """Header block j in the door: turned about the vertical for a type B bay."""
    x0 = fin_x(j) + FIN + (CLEAR - HEAD_LONG) / 2
    if bay_sign(j) > 0:
        return header().transform([[0, 0, -1, x0 + HEAD_LONG], [0, 1, 0, HEAD_FROM], [1, 0, 0, 0]])
    return header().transform([[0, 0, 1, x0], [0, 1, 0, HEAD_FROM], [-1, 0, 0, DEEP]])


def film_solid(j, poses, wide=FILM_WIDE[1], shift=0.0, thick=FILM_THICK):
    """A strip in bay j as a thin solid. poses: polylines in (y, offset) for a type A bay."""
    x0 = fin_x(j) + FIN + CLEAR / 2 - wide / 2 + shift
    out = []
    for pts in poses:
        ribbon = LineString(in_door(pts, bay_sign(j))).buffer(thick / 2, cap_style=2)
        out.append(section(ribbon).extrude(wide).transform(FIN_TO_DOOR(x0, 0)))
    return Manifold.batch_boolean(out, OpType.Add)


def frame_solids():
    s, top, mid = door.STILE, door.TOP_RAIL, door.MID_RAIL
    return [Manifold.cube([s, RAIL_GAP + top + mid, DEEP]).translate([x, -mid - COMB, 0]) for x in (-s, ZONE_WIDE)] + \
           [Manifold.cube([ZONE_WIDE, t, DEEP]).translate([0, y, 0]) for y, t in ((-mid - COMB, mid), (ZONE_TALL + COMB, top))]


def assemble():
    """Every printed part and dowel in its place in the door."""
    kinds = {(k, kind): fin_segment(k, kind) for k in range(SEGS) for kind in (1, -1)}
    fins = [kinds[k, fin_kind(i)].transform(FIN_TO_DOOR(fin_x(i), k * SEG)) for i in range(BAYS + 1) for k in range(SEGS)]
    heads = [place_header(j) for j in range(BAYS)]
    plates, source = combs()
    print("combs:", source)
    rods = [Manifold.cylinder(ZONE_WIDE + 2 * ROD_INTO_STILE, ROD / 2, ROD / 2, 32).rotate([0, 90, 0]).translate([-ROD_INTO_STILE, y, MID]) for y in ROD_Y]
    return kinds, fins, heads, plates, rods


# --- Checks ---------------------------------------------------------------------------------------
def check_lengths():
    cap = MAIN_S[-1]
    out = {"rail_to_turn_mm": round(TO_TURN, 1), "turn_arc_mm": round(TURN_ARC, 1), "return_leg_mm": RETURN, "track_mm": round(float(cap), 1),
           "junction_above_rail_along_track_mm": round(JUNCTION_S, 1), "branch_mm_inside_fin": round(float(arc(BRANCH)[np.argmax(BRANCH[:, 1] > MID)]), 1),
           "smallest_radius_wave_mm": round(smallest_radius(piece(MAIN, 0, TO_TURN)), 1), "smallest_radius_track_mm": round(smallest_radius(MAIN), 1),
           "smallest_radius_branch_mm": round(smallest_radius(BRANCH), 1)}
    print("lengths", out)
    for length in (FILM_LONG[0], 820.0, FILM_LONG[1]):
        past = length - TO_TURN
        spare = cap - (JUNCTION_S + length)
        print("film %.0f: fills comb to turn (%.1f) and runs %.1f mm on: %.1f mm in the turn, out of sight behind the header block, then %.1f mm down the return leg, where that much of the strip is seen two layers deep; while loading its head stops %.1f mm short of the blind end" % (
            length, TO_TURN, past, min(past, TURN_ARC), max(0, past - TURN_ARC), spare))
        assert past > 0, "a strip this short leaves bare track below the turn"
        assert spare > 0, "a strip this long hits the blind end before its tail clears the junction"
    engaged = FILM_WIDE[0] - CLEAR - GROOVE_DEEP
    print("edges: groove %.2f deep; widest film has %.2f mm of play; narrowest film pushed hard to one side keeps %.2f mm in the other groove; web where two grooves cross %.2f mm" % (
        GROOVE_DEEP, BOTTOMS - FILM_WIDE[1], engaged, FIN - 2 * GROOVE_DEEP))
    assert engaged > 0.5
    for off in (0.3, -0.3):                                                # the combs fix the pitch, so a fin's error is the bay's
        print("edges, fins %.1f mm %s (%.1f): widest film has %.2f mm of play; narrowest film hard to one side keeps %.2f mm in the other groove" % (
            abs(off), "thick" if off > 0 else "thin", FIN + off, BOTTOMS - off - FILM_WIDE[1], engaged + off))
    print("edges: on top of that a fin has 0.3 mm of play in the comb's 5.5 mm fork, and nothing holds it between the combs: thin fins and that play together leave %.2f mm" % (engaged - 0.3 - 0.3))
    print("turn: radius %.1f. The depth alone allows %.1f (film %.0f mm inside each face); but the wave must then also swing %.1f, and a bay's return groove would lie back to back with its neighbour's rising groove through a %.2f mm web for %.0f mm. Keeping them %.0f mm apart gives %.1f" % (
        TURN_R, MID - FACE_KEEP, FACE_KEEP, MID - FACE_KEEP, FIN - 2 * GROOVE_DEEP, RETURN, GROOVES_APART, TURN_R))
    return out


def check_clashes(fins, heads, plates, rods):
    """Volume shared by film and everything else, for a type A and a type B bay, in every pose."""
    printed = Manifold.batch_boolean(fins + heads + plates, OpType.Add)
    other = Manifold.batch_boolean(rods + frame_solids(), OpType.Add)
    worst = 0.0
    poses = {"settled 790": settled(790), "settled 850": settled(850), "tail at the junction, 850": overshot(850), "half loaded": loading(400)}
    for j in (4, 5):
        for name, pose in poses.items():
            for wide, shift in ((FILM_WIDE[1], 0.0), (FILM_WIDE[0], (BOTTOMS - FILM_WIDE[0]) / 2), (FILM_WIDE[0], -(BOTTOMS - FILM_WIDE[0]) / 2)):
                film = film_solid(j, pose, wide, shift)
                a, b = kit.clash(film, printed), kit.clash(film, other)
                worst = max(worst, a, b)
                if wide == FILM_WIDE[1]:
                    print("clash bay %d (%s) %-26s film %.1f wide: printed parts %.4f mm3, dowels and frame %.4f mm3" % (j, "A" if bay_sign(j) > 0 else "B", name, wide, a, b))
    print("clash: worst of %d cases (two bays, four poses, widest centred and narrowest hard left and right): %.4f mm3 %s" % (2 * len(poses) * 3, worst, "OK" if worst < 0.01 else "CLASH"))
    print("clash: printed parts against the dowel and frame: %.3f mm3" % kit.clash(printed, other))
    comb = Manifold.batch_boolean(plates, OpType.Add)
    print("clash: fins against header blocks (fins 4 and 5) %.3f mm3; all fins against the combs %.3f mm3; all header blocks against the combs %.3f mm3" % (
        sum(kit.clash(fins[i], h) for i in range(16, 24) for h in heads[3:6]), kit.clash(Manifold.batch_boolean(fins, OpType.Add), comb), kit.clash(Manifold.batch_boolean(heads, OpType.Add), comb)))
    return worst


def check_no_bars(heads, plates, rods):
    """Square on, what stands in front of or behind a strip below the header blocks, other than the fins' edges?"""
    stuff = Manifold.batch_boolean(heads + plates + rods, OpType.Add)
    x0 = fin_x(4) + FIN
    bay = stuff ^ Manifold.cube([CLEAR, HEAD_FROM, 200]).translate([x0, 0, -80])
    middle = stuff ^ Manifold.cube([CLEAR - 8, HEAD_FROM, 200]).translate([x0 + 4, 0, -80])
    shadow = bay.project().area() if bay.volume() > 0 else 0.0
    half = bay ^ Manifold.cube([CLEAR / 2, HEAD_FROM, 200]).translate([x0, 0, -80])      # the cheeks on one side of the bay
    b = half.bounding_box() if half.volume() > 0 else [x0] * 6
    print("bars: between the lower comb and the header blocks (y 0 to %.1f), parts that cross the middle %.1f mm of a strip square on: %.1f mm3 (the round 1 design had three bars, 33 mm of each strip)" % (
        HEAD_FROM, CLEAR - 8, middle.volume()))
    print("bars: at a strip's two edges the comb's fork cheeks stand in front and behind: %.1f mm2 seen square on, within %.2f mm of the fins and below y = %.1f" % (
        shadow, b[3] - x0, b[4]))
    print("bars: behind each header block, from y = %.1f up: the film's U-turn and the dowel at y = %.1f" % (HEAD_FROM, HEAD_ROD_Y))
    assert middle.volume() < 1e-6
    return shadow


def turning(points):
    """Total angle a polyline turns through, radians."""
    d = np.diff(points[::4], axis=0)
    return float(np.abs(np.diff(np.unwrap(np.arctan2(d[:, 1], d[:, 0])))).sum())


def push_estimate():
    """The lead's estimate of the push (capo/REVIEW.md) beside the same sums for this revision. Neither is a test."""
    stiff, mu, weight, buckle = 4000.0 * FILM_WIDE[0] * 0.13 ** 3 / 12, 0.3, 0.087, 0.57      # her E, thickness, friction, strip weight, buckling load
    turn_in = lambda r: stiff / (2 * r * r)                               # force to feed a flat strip into a bend: its bending energy per mm
    angle = turning(np.vstack([BRANCH[::-1], piece(MAIN, JUNCTION_S, TO_TURN)]))
    print("push, the lead's estimate for round 1: strip weighs %.3f N; the grooves' turning multiplies the push by about 2.1; the head needs about 0.25 N to enter the R 9.5 turn, times 2.6 for friction round it; the film panel buckles at about %.2f N" % (weight, buckle))
    print("push, the same sums here: mouth to turn the track turns through %.2f rad, so friction %.1f multiplies the push by %.2f; the head needs %.2f N to enter the R %.1f turn (R 9.5: %.2f N), times %.2f round the half turn" % (
        angle, mu, np.exp(mu * angle), turn_in(TURN_R), TURN_R, turn_in(9.5), np.exp(mu * np.pi)))
    print("push: (%.3f + %.2f x %.2f) x %.2f = %.2f N at the mouth for a strip long enough to go right round, against %.2f N to buckle it. ESTIMATED, by her method; NOT TESTED. A developing reel is ratcheted, not pushed" % (
        weight, turn_in(TURN_R), np.exp(mu * np.pi), np.exp(mu * angle), (weight + turn_in(TURN_R) * np.exp(mu * np.pi)) * np.exp(mu * angle), buckle))


def check_no_bare_light():
    """Every straight line through a bay, at any slope, must meet film, the header block, or a rail.
    The film spans a bay from fin to fin, so the test is two-dimensional: lines in the bay's section."""
    film = LineString(in_door(settled(FILM_LONG[0])[0], 1))               # the shortest strip is the worst case
    head = Polygon([(z, y + HEAD_FROM) for z, y in np.asarray(head_outline(False).exterior.coords)])
    film_zy = LineString([(z, y) for y, z in film.coords])
    stops = unary_union([film_zy.buffer(0.01), head])
    bare, tried = [], 0
    for slope in np.tan(np.radians(np.arange(-70, 70.1, 2.5))):           # rise per mm of depth
        for y0 in np.arange(-40, ZONE_TALL + 40, 0.5):
            y1 = y0 + slope * DEEP
            if (y0 <= 0 and y1 <= 0) or (y0 >= ZONE_TALL and y1 >= ZONE_TALL):
                continue                                                   # the whole line is inside a rail
            line = LineString([(0, y0), (DEEP, y1)])
            inside = line.intersection(box(0, 0, DEEP, ZONE_TALL))         # the part between the rails
            if inside.is_empty or inside.length < 1e-6:
                continue
            tried += 1
            through = min(y0, y1) > 0 and max(y0, y1) < ZONE_TALL          # enters and leaves through the faces, not a rail
            if through and not line.intersects(stops):
                bare.append((round(float(np.degrees(np.arctan(slope))), 1), round(float(y0), 1)))
    heights = sorted({b[1] for b in bare})
    print("bare light: %d lines through a bay's section tried (slopes -70 to 70 degrees, every 0.5 mm of height); %d pass without meeting film or header%s" % (
        tried, len(bare), "" if not bare else "; entry heights %.1f to %.1f" % (heights[0], heights[-1])))
    return bare


def check_flip(kinds):
    """A middle segment turned end for end and front to back must be the middle segment of the other kind of fin."""
    turned = kinds[1, 1].transform([[-1, 0, 0, SEG], [0, -1, 0, DEEP], [0, 0, 1, 0]])
    for other in ((1, -1), (2, 1)):
        differ = (turned - kinds[other]).volume() + (kinds[other] - turned).volume()
        print("one middle STL: segment 1 of an 'a' fin, turned over, against segment %d of a%s fin: %.4f mm3 differ" % (other[0], " 'b'" if other[1] < 0 else "n 'a'", differ))
        assert differ < 0.01


# --- What the eye meets: a picture built from the geometry, with ESTIMATED brightness -------------
def film_texture(j, seed=7):
    """A made-up strip: twelve frames with random gaps, clear leader and tail. Values are how much light passes."""
    rng = np.random.default_rng(seed + j)
    long = int(rng.choice([790, 805, 820, 835, 850]))
    tex = np.ones((long, 62))
    at = rng.uniform(18, long - 12 * FRAME - 11 * 6 - 18)
    for _ in range(12):
        blobs = ndimage.gaussian_filter(rng.random((int(FRAME), 62)), 5)
        blobs = (blobs - blobs.min()) / (blobs.max() - blobs.min())
        y0 = int(at)
        tex[y0:y0 + int(FRAME), 3:59] = (0.28 + 0.7 * blobs * rng.uniform(0.6, 1.0))[:, 3:59]
        at += FRAME + rng.uniform(3, 8)
    return tex, long



def face_image(viewer, bright, angle, xs, ys):
    """What a distant viewer sees of the zone, as an image (rows from the top). viewer, bright: +1 front room, -1 rear.
    angle: degrees off square, in plan. Each sightline enters a bay at x0 on the viewer's face and runs to larger x.
    It ends on the fin wall in front of the film (a), passes the film and ends on the wall behind it (b), or passes the
    film and leaves through the other face (c). That split is exact geometry. The brightness of each case is an estimate."""
    tan = np.tan(np.radians(angle))
    X, Y = np.meshgrid(xs, ys[::-1])
    i = np.clip(np.floor(X / PITCH).astype(int), 0, BAYS)
    local = X - i * PITCH
    in_fin = (local < FIN) | (i >= BAYS)
    j = np.clip(i, 0, BAYS - 1)
    sign = np.where(j % 2 == 0, 1, -1) * viewer
    y_track = np.clip(Y, 0, CREST)
    offset = np.where(Y < CREST, AMP * np.sin(np.pi * y_track / SEG), -AMP)
    depth = MID + sign * offset                                           # film behind the viewer's face, in this bay
    depth_next = np.where(j < BAYS - 1, MID - sign * offset, 0.0)         # and in the bay beyond the far fin
    slope = np.where(Y < CREST, AMP * np.pi / SEG * np.cos(np.pi * y_track / SEG), 0) * sign
    to_wall = (j + 1) * PITCH - X                                         # across the bay to the far fin
    hit = to_wall / max(tan, 1e-6)                                        # how deep the sightline meets that fin
    case_a = hit < depth
    case_b = ~case_a & (hit < DEEP)
    lit = viewer == bright                                                # the viewer stands in the bright room
    s_of_y = np.interp(Y, MAIN[:UP, 0], MAIN_S[:UP])
    pass_light = np.ones(X.shape)
    doubled = np.zeros(X.shape, bool)
    for b in range(BAYS):
        tex, long = film_texture(b)
        m = (j == b) & ~in_fin
        across = np.clip((X + depth * tan - b * PITCH - FIN + 2.0)[m], 0, 61).astype(int)
        pass_light[m] = tex[np.clip(s_of_y[m].astype(int), 0, long - 1), across]
        ret = long - TO_TURN - TURN_ARC                                   # how far this strip reaches down the return leg
        doubled |= m & (Y < TURN_Y) & (Y > TURN_Y - ret)
    film = AMBER[None, None, :] * pass_light[..., None]
    film = np.where(doubled[..., None], film * AMBER * 0.9, film)
    wash = AMBER * 0.5                                                    # average colour of light that has come through a strip
    if lit:
        gloss = (0.035 + 0.10 * (np.abs(slope - np.tan(np.radians(8))) < 0.012))[..., None]   # a window 16 degrees above eye level
        through = film * 0.10 + gloss                                     # the dim room, seen through film
        glow = (hit < depth_next)[..., None]                              # the fin's other face is in the open on the viewer's side
        backed = film * PALE * (0.42 * wash + 0.72 * SIDEWAYS * glow) + gloss        # wall lit through film, plus light piped through the fin
        wall = np.broadcast_to(PALE * 0.72, film.shape)
        edge = PALE * 0.85
    else:
        through = film * 0.70                                             # the bright room, seen through film
        backed = film * (PALE * 0.72)                                     # a wall in full light behind the film: a light box
        glow = (hit > depth_next)[..., None]                              # the fin's other face is in full light
        wall = PALE * (0.08 + 0.30 * wash + 0.72 * SIDEWAYS * glow)       # wall lit through film, plus light piped through the fin
        edge = PALE * 0.12
    img = np.where(case_a[..., None], wall, np.where(case_b[..., None], backed, through))
    img[in_fin] = edge
    img[(Y > HEAD_FROM) & ~in_fin] = DARK * (1.0 if lit else 0.3)
    return np.clip(img, 0, 1)


def draw_door(ax, viewer, bright, thumb=False):
    """The whole door, square on. The front is drawn mirrored, because x runs to the left as seen from the front."""
    s, low = door.STILE, door.BOTTOM_RAIL
    zone_from = low + door.CANVAS[1] + door.MID_RAIL + COMB
    tall = zone_from + ZONE_TALL + COMB + door.TOP_RAIL
    step = 3.0 if thumb else 1.0
    img = face_image(viewer, bright, 0.0, np.arange(step / 2, ZONE_WIDE, step), np.arange(step / 2, ZONE_TALL, step))
    if viewer > 0:
        img = img[:, ::-1]
    ax.imshow(img, extent=(s, s + ZONE_WIDE, zone_from, zone_from + ZONE_TALL), zorder=1, interpolation="bilinear")
    for x in (0, s + ZONE_WIDE):
        ax.add_patch(Rectangle((x, 0), s, tall, facecolor=WOOD, edgecolor="k", linewidth=0.4, zorder=3))
    for y, t in ((0, low), (low + door.CANVAS[1], door.MID_RAIL), (tall - door.TOP_RAIL, door.TOP_RAIL)):
        ax.add_patch(Rectangle((s, y), ZONE_WIDE, t, facecolor=WOOD, edgecolor="k", linewidth=0.4, zorder=3))
    for y in (zone_from - COMB, zone_from + ZONE_TALL):
        ax.add_patch(Rectangle((s, y), ZONE_WIDE, COMB, facecolor=DARK, edgecolor="none", zorder=3))
    ax.add_patch(Rectangle((s, low), ZONE_WIDE, door.CANVAS[1], facecolor=CANVAS, edgecolor="none", zorder=1))
    ax.set_xlim(-25, 2 * s + ZONE_WIDE + 25); ax.set_ylim(-25, tall + 25); ax.set_aspect("equal"); ax.axis("off")
    return [2 * s + ZONE_WIDE, tall]


def draw_patch(ax, viewer, bright, angle, bays=(3, 8), ys=(232.0, 700.0)):
    """The same patch of the door from a given angle, drawn foreshortened as it would look from far away."""
    x0, x1 = bays[0] * PITCH - 6, bays[1] * PITCH + FIN + 6
    img = face_image(viewer, bright, angle, np.arange(x0, x1, 0.5), np.arange(ys[0], ys[1], 0.5))
    wide = (x1 - x0) * np.cos(np.radians(angle))
    ax.imshow(img, extent=(0, wide, ys[0], ys[1]), interpolation="bilinear")
    ax.set_xlim(-(x1 - x0 - wide) / 2, wide + (x1 - x0 - wide) / 2); ax.set_aspect("equal"); ax.axis("off")


def seen_table():
    """Share of a strip's width hidden by the near fin, and share seen against the far fin's wall, by angle and depth."""
    rows = []
    for angle in (0, 30, 45, 60):
        t = np.tan(np.radians(angle))
        for name, d in (("near crest", MID - AMP), ("mid plane", MID), ("far crest", MID + AMP)):
            hidden = min(CLEAR, d * t)
            backed = min(CLEAR, DEEP * t) - hidden
            rows.append((angle, name, round(100 * hidden / CLEAR), round(100 * backed / CLEAR), round(100 * (CLEAR - hidden - backed) / CLEAR)))
    for r in rows:
        print("seen at %2d degrees, film at its %-10s: %3d%% of the width hidden by the near fin, %3d%% seen against the far fin wall, %3d%% seen straight through" % r)
    print("seen: no line passes through the door beyond %.1f degrees off square" % np.degrees(np.arctan(CLEAR / DEEP)))
    return rows



def draw_plan(ax, bright, y=280.0):
    """Plan through three bays, viewer in the front room 45 degrees off square. bright: -1 daylight from the rear room,
    +1 from the viewer's own room. Sightlines are the same in both; what lights their ends is not."""
    bays = (4, 5, 6)
    x0 = bays[0] * PITCH
    for i in range(bays[0], bays[-1] + 2):
        ax.add_patch(Rectangle((i * PITCH - x0, 0), FIN, DEEP, facecolor=PALE, edgecolor="k", linewidth=0.8, zorder=4))
    depth = {}
    for j in bays:
        depth[j] = MID + bay_sign(j) * wave(y)
        ax.plot([j * PITCH + FIN - GROOVE_DEEP + 0.25 - x0, (j + 1) * PITCH + GROOVE_DEEP - 0.25 - x0], [depth[j]] * 2, color=AMBER * 0.9, linewidth=5, alpha=0.75, zorder=5, solid_capstyle="butt")
    for j in bays[:2]:                                                    # sightlines at 45 degrees: tan = 1
        right = (j + 1) * PITCH - x0
        left = right - CLEAR
        for name, start, colour in (("c", (left + right - DEEP) / 2, "#1f6fb2"), ("b", right - (depth[j] + DEEP) / 2, "#b23a1f"), ("a", right - depth[j] / 2, "#3a8f3a")):
            end_z = DEEP + 16 if name == "c" else right - start
            ax.plot([start - 22, start, start + end_z], [-22, 0, end_z], color=colour, linewidth=1.8, zorder=6)
            ax.plot([start + end_z], [end_z], marker="^" if name == "c" else "o", color=colour, markersize=7, zorder=7)
            ax.text(start - 24, -24, name, color=colour, fontsize=15, ha="center", va="top", fontweight="bold")
    sun = dict(arrowstyle="-|>", mutation_scale=13, color="#d8a600", linewidth=1.5, zorder=3)
    k = 0.36                                                              # daylight 20 degrees off square
    for j in bays:
        left = j * PITCH + FIN - x0
        for frac in (0.3, 0.6, 0.9):
            xa = left + CLEAR * frac
            if bright < 0:                                                # from the rear: through the film, then onto the near wall
                ax.add_patch(FancyArrowPatch((xa + k * (DEEP + 18 - depth[j]), DEEP + 18), (xa, depth[j]), **sun))
                end = max(0.0, depth[j] - (xa - left) / k)
                ax.plot([xa, xa - k * (depth[j] - end)], [depth[j], end], color=AMBER, linewidth=1.5, linestyle=(0, (4, 2)), zorder=3)
            else:                                                         # from the front: onto a bare wall, or through the film
                reach = min(depth[j], (left + CLEAR - xa) / k)            # where it lands: the film, or the far wall before it
                ax.add_patch(FancyArrowPatch((xa - k * 18, -18), (xa + k * reach, reach), **sun))
                if reach < depth[j] and j + 1 in depth:                   # it lit the wall: the fin glows on its other face
                    ax.add_patch(FancyArrowPatch((left + CLEAR + 0.5, reach), (left + CLEAR + FIN + 5, reach), arrowstyle="-|>", mutation_scale=11, color="#e07a00", linewidth=2.2, zorder=8))
    ax.text(-10, -40, "FRONT ROOM: the viewer, 45 degrees off square" + (" (dim)" if bright < 0 else " (bright)"), fontsize=12.5, ha="left")
    ax.text(-10, DEEP + 24, "REAR ROOM" + (" (bright): daylight comes through the film" if bright < 0 else " (dim)"), fontsize=12.5, ha="left", color="#8a6a00" if bright < 0 else "k")
    ax.set_xlim(-45, 3 * PITCH + 22); ax.set_ylim(-48, DEEP + 32); ax.set_aspect("equal"); ax.axis("off")


def draw_section(ax, lo, hi, sign=1, stretch=1.0, load=False, labels=True):
    """A bay cut down the middle, looking along x: the far fin's face with its grooves, the film, block and dowels."""
    ax.add_patch(Rectangle((0, max(lo, 0)), DEEP, min(hi, FIN_TALL) - max(lo, 0), facecolor=PALE, edgecolor="k", linewidth=0.7, zorder=1))
    for k in range(1, SEGS):
        ax.plot([0, DEEP], [k * SEG] * 2, color="k", linewidth=0.5, zorder=2)
    for ring in track_region(sign).to_polygons():
        ring = np.asarray(ring)
        ax.add_patch(Patch(np.column_stack([ring[:, 1], ring[:, 0]]), closed=True, facecolor="#8d8672", edgecolor="none", zorder=2))
    other = in_door(piece(MAIN, 0, TO_TURN), -sign)
    ax.plot(other[:, 1], other[:, 0], color="#8d8672", linewidth=0.8, linestyle=(0, (5, 3)), zorder=2)
    head = np.asarray(head_outline(False).exterior.coords)
    ax.add_patch(Patch(np.column_stack([head[:, 0] if sign > 0 else DEEP - head[:, 0], head[:, 1] + HEAD_FROM]), closed=True, facecolor=DARK, edgecolor="k", linewidth=0.5, alpha=0.88, zorder=6))
    for y in ROD_Y:
        ax.add_patch(plt.Circle((MID, y), ROD / 2, facecolor=WOOD * 1.5, edgecolor="k", linewidth=0.5, zorder=7))
    for y0, t in ((-door.MID_RAIL - COMB, door.MID_RAIL), (ZONE_TALL + COMB, door.TOP_RAIL)):
        ax.add_patch(Rectangle((0, y0), DEEP, t, facecolor=WOOD, edgecolor="k", linewidth=0.7, zorder=1))
    for y0 in (-COMB, ZONE_TALL):
        ax.add_patch(Rectangle((0, y0), DEEP, COMB, facecolor=DARK, edgecolor="k", linewidth=0.5, zorder=1))
    for length, style, width in ((FILM_LONG[1], (0, (2, 1.5)), 2.0), (FILM_LONG[0], "solid", 2.8)):
        pts = in_door(settled(length)[0], sign)
        ax.plot(pts[:, 1], pts[:, 0], color=AMBER * 0.85, linewidth=width, linestyle=style, alpha=0.8, zorder=5)
    if load:
        for pts in loading(60, outside=70):
            p = in_door(pts, sign)
            ax.plot(p[:, 1], p[:, 0], color="#c0301c", linewidth=2.0, alpha=0.9, zorder=8)
    ax.set_xlim(-28 / stretch - 6, DEEP + 28 / stretch + 6); ax.set_ylim(lo, hi); ax.set_aspect(1 / stretch); ax.axis("off")
    if labels:
        ax.text(-3, lo + (hi - lo) * 0.5, "front", rotation=90, ha="right", va="center", fontsize=10)
        ax.text(DEEP + 3, lo + (hi - lo) * 0.5, "rear", rotation=90, ha="left", va="center", fontsize=10)



def close_view(fins, heads, plates, rods, top):
    """A rendered corner of the door with film in it: the foot with a strip going in, or the head with the U-turn.
    Film is rendered twice, with and without, and blended, so it reads as a transparent ribbon."""
    lo, hi = (HEAD_FROM - 150, ZONE_TALL + COMB + door.TOP_RAIL) if top else (-75, 170)
    x0, x1 = fin_x(4) - 1, fin_x(7) + FIN + 1
    slab = Manifold.cube([x1 - x0, hi - lo, 400]).translate([x0, lo, -200])
    cut = lambda solids: [s ^ slab for s in solids]
    canvas = Manifold.cube([ZONE_WIDE, 300, DEEP - 6]).translate([0, -COMB - door.MID_RAIL - 300, 3])
    pale = cut(fins[16:32])
    wood = cut(rods + frame_solids())
    if top:
        films = [film_solid(4, settled(FILM_LONG[1]), thick=0.4), film_solid(5, settled(820), thick=0.4), film_solid(6, settled(FILM_LONG[0]), thick=0.4)]
        dark = cut(heads[5:7] + plates)                                   # bay 4's block is left off, to show the turn
    else:
        films = [film_solid(4, settled(820), thick=0.4), film_solid(5, loading(70, outside=62), thick=0.4), film_solid(6, settled(820), thick=0.4)]
        dark = cut(heads[4:7] + plates)
    films = cut(films)
    turn = lambda m: m.transform([[-1, 0, 0, x1], [0, 0, 1, 0], [0, 1, 0, -lo + 1]])            # door -> the renderer's desk: y up, front face to the camera
    mesh = lambda solids: trimesh.util.concatenate([kit.to_mesh(turn(s)) for s in solids if s.volume() > 0])
    reach = -50 if not top else -3                                        # the strip going in stands out in front of the door
    corners = Manifold.batch_boolean([Manifold.cube([0.4, 0.4, 0.4]).translate([x, y, z]) for x in (x0 - 3, x1 + 3) for y in (lo, hi) for z in (reach, DEEP + 3)], OpType.Add)
    base = [(mesh(pale), PALE, 0.15), (mesh(dark), DARK * 1.25, 0.25), (mesh(wood), WOOD * 1.3, 0.3), (mesh([corners]), np.array([0.8, 0.8, 0.78]), 0.0)]
    if not top:
        base.append((mesh(cut([canvas])), CANVAS, 0.05))
    with_film = render.render(base + [(mesh(films), AMBER, 0.5)], -64, 22, 0.3)
    without = render.render(base, -64, 22, 0.3)
    h, w = min(with_film.shape[0], without.shape[0]), min(with_film.shape[1], without.shape[1])
    return 0.68 * with_film[:h, :w] + 0.32 * without[:h, :w]



def picture(path, fins, heads, plates, rods, seen, lengths):
    fig = plt.figure(figsize=(36, 21))
    outer = fig.add_gridspec(1, 5, width_ratios=[2.55, 0.42, 0.56, 2.3, 1.3], wspace=0.04, left=0.01, right=0.99, top=0.90, bottom=0.02)
    title = lambda ax, text, size=15: ax.set_title(text, fontsize=size)

    doors = outer[0].subgridspec(1, 2, wspace=0.03)
    for col, viewer, text in ((0, 1, "FRONT face, from the DIM room"), (1, -1, "REAR face, at the same moment,\nfrom the BRIGHT room")):
        ax = fig.add_subplot(doors[0, col])
        draw_door(ax, viewer, -1)
        title(ax, text + ("\n" if col == 0 else "") + "\nsquare on (brightness estimated)")

    ax = fig.add_subplot(outer[1])
    draw_section(ax, -40, ZONE_TALL + 40, stretch=4.0, load=True)
    title(ax, "one bay in section\nDEPTH DRAWN x4")
    ax.text(MID, -46, "grey: the groove in the fin\ndashed: the next bay's groove\namber: film, 790 mm (solid)\nand 850 mm (dotted)\nred: a strip going in\nround: the one dowel\ndark bands: the combs", fontsize=11, ha="center", va="top")

    insets = outer[2].subgridspec(2, 1, hspace=0.1)
    ax = fig.add_subplot(insets[0, 0])
    draw_section(ax, 640, ZONE_TALL + 40)
    title(ax, "head, true scale\nthe U-turn (R %.1f) takes the surplus:\n790 film ends %.0f mm into it;\n850 film has %.0f mm hidden in it\nand %.0f mm down the far side.\nPicture goes into the turn when\nthe strip's upper blank is short." % (
        TURN_R, 790 - lengths["rail_to_turn_mm"], TURN_ARC, 850 - lengths["rail_to_turn_mm"] - TURN_ARC), 11)
    ax = fig.add_subplot(insets[1, 0])
    draw_section(ax, -40, 186, load=True)
    title(ax, "foot, true scale\nin through the branch (red), up;\nthen the tail drops on the comb", 12)

    middle = outer[3].subgridspec(4, 1, height_ratios=[9.0, 3.0, 3.0, 3.4], hspace=0.12)
    sub = middle[0].subgridspec(2, 3, hspace=0.13, wspace=0.02)
    rows = ((-1, "from the DIM room (the far room is bright)"), (1, "from the BRIGHT room (the far room is dim)"))
    for r, (bright, when) in enumerate(rows):
        for c, angle in enumerate((0, 35, 55)):
            ax = fig.add_subplot(sub[r, c])
            draw_patch(ax, 1, bright, angle)
            title(ax, "%s\n%d degrees off square" % (when if c == 1 else "", angle), 14)
    fig.text(0.665, 0.935, "The same five strips, 468 mm of their height, from three angles and at two times of day. Shapes are exact geometry.\nBRIGHTNESS IS ESTIMATED, and assumes pale fins that pass %d%% of their light sideways (not measured)." % (100 * SIDEWAYS), fontsize=14.5, ha="center")

    lower = middle[3].subgridspec(1, 2, width_ratios=[5.2, 1.0], wspace=0.02)
    for c, bright in enumerate((-1, 1)):
        ax = fig.add_subplot(middle[1 + c])
        draw_plan(ax, bright)
        title(ax, "plan at y = 280, true scale: " + ("daylight from the far room" if bright < 0 else "daylight from the viewer's own room"), 13.5)
    ax = fig.add_subplot(lower[0, 0]); ax.axis("off")
    ax.text(0.0, 1.0, "Where a sightline ends (viewer in the front room, lines coloured as in the plans):\n"
            "a  on the fin wall in front of the film: no picture, a pale or amber-washed wall\n"
            "b  through the film onto the wall behind it. Far room bright: that wall stands in full light,\n"
            "    so the film is on a light box. Own room bright: the wall has only light that came through\n"
            "    film, plus what the fin pipes across from its lit face in the next bay (orange arrows)\n"
            "c  through the film and out of the far face: the other room, as through any window\n\n"
            "Share of a strip's width in each case (computed):\n" +
            "\n".join("%2d degrees   near crest  a %2d%%  b %2d%%  c %3d%%     far crest  a %2d%%  b %2d%%  c %3d%%" % (
                n[0], n[2], n[3], n[4], f[2], f[3], f[4]) for n, f in zip(seen[0::3], seen[2::3])) +
            "\nBeyond %.1f degrees no line passes through the door at all." % np.degrees(np.arctan(CLEAR / DEEP)), fontsize=10.5, va="top", family="DejaVu Sans Mono")
    thumbs = lower[0, 1].subgridspec(2, 2, height_ratios=[1.0, 1.1])
    for c, (viewer, text) in enumerate(((1, "dim side"), (-1, "bright side"))):
        ax = fig.add_subplot(thumbs[0, c])
        draw_door(ax, viewer, -1, thumb=True)
        title(ax, "thumbnail\n" + text, 10.5)

    shots = outer[4].subgridspec(2, 1, hspace=0.12)
    ax = fig.add_subplot(shots[0, 0]); ax.axis("off")
    ax.imshow(close_view(fins, heads, plates, rods, top=True))
    title(ax, "head, front face: strips of 790, 820 and 850 mm (left to right)\nin their grooves. The right bay's header block is left off to show\nthe U-turn. Film drawn 0.4 mm thick.", 13.5)
    ax = fig.add_subplot(shots[1, 0]); ax.axis("off")
    ax.imshow(close_view(fins, heads, plates, rods, top=False))
    title(ax, "foot, front face: the middle strip is being pushed in through its\nmouth and up the grooves, as film goes into a developing reel.\nIts neighbours stand on the comb; their mouths are on the rear face.", 13.5)

    fig.suptitle("Luce (Persiana), THE FALLBACK: twelve whole strips of 120 film between thirteen fins on combs. No bar crosses a strip; the U-turn and one dowel stand behind the header blocks.", fontsize=21, y=0.985)
    fig.savefig(path, dpi=75, facecolor="white"); plt.close(fig)


def export(name, solid):
    """Write a part's STL in its print orientation, centred on the bed, and print its line of facts."""
    b = solid.bounding_box()
    solid = solid.translate([-(b[0] + b[3]) / 2, -(b[1] + b[4]) / 2, -b[2]])
    kit.to_mesh(solid).export(os.path.join(HERE, name + ".stl"))
    return kit.check_part(name, solid, "PETG")


def main():
    kinds, fins, heads, plates, rods = assemble()
    parts = {"luce-lama-piede-a": (kinds[0, 1], 7), "luce-lama-piede-b": (kinds[0, -1], 6), "luce-lama-mezzo": (kinds[1, 1], 26),
             "luce-lama-testa-a": (kinds[3, 1], 7), "luce-lama-testa-b": (kinds[3, -1], 6), "luce-testata": (header(), 12)}
    facts = {"parts": []}
    for name, (solid, count) in parts.items():
        f = export(name, solid); f["count"] = count; facts["parts"].append(f)
    total = sum(f["solid_cm3"] * f["count"] for f in facts["parts"])
    for k, kind, name in ((0, 1, "piede"), (1, 1, "mezzo"), (3, 1, "testa")):          # what check_part's overhang figure is made of
        roof = (track_region(-kind, k * SEG) ^ CrossSection.square([SEG, DEEP])).area()
        pockets = (2 if 0 < k < SEGS - 1 else 1) * (TONGUE[0] + 0.2) * (TONGUE[1] + 0.5)
        print("bed face of luce-lama-%s: groove roofs %.0f mm2 (bridges %.1f mm wide, wider at the lead-ins, frog and mouth) + key pocket roofs %.0f mm2" % (name, roof, GROOVE_WIDE, pockets))
    print("printed here: %d pieces from %d STLs, %.0f cm3 solid in all; the ten comb segments are Tobias's (presa/)" % (sum(f["count"] for f in facts["parts"]), len(parts), total))
    print("bed: the longest piece is %.2f mm (usable bed 210): inside the bed, over the brief's 'about 200'" % (SEG + 2 * TONGUE[1]))
    print("joints: with the three dowels gone a fin is four segments keyed by %.1f mm tongues and held only at its two ends: the three joints of each fin must be GLUED (39 glue joints). Not drawn, not tested" % TONGUE[1])
    check_flip(kinds)
    facts["lengths"] = check_lengths()
    facts["worst_film_clash_mm3"] = check_clashes(fins, heads, plates, rods)
    facts["edge_shadow_mm2"] = check_no_bars(heads, plates, rods)
    push_estimate()
    facts["bare_lines"] = len(check_no_bare_light())
    facts["seen"] = seen_table()
    zone_from = door.BOTTOM_RAIL + door.CANVAS[1] + door.MID_RAIL + COMB
    facts["door_mm"] = [ZONE_WIDE + 2 * door.STILE, zone_from + ZONE_TALL + COMB + door.TOP_RAIL]
    facts["rod_holes_from_door_bottom_mm"] = [round(zone_from + y, 1) for y in ROD_Y]
    print("door", facts["door_mm"], "mm; strips", BAYS, "; pitch %.2f, clear %.2f; one pair of dowel holes (7 mm, %.0f deep, mid-depth) at" % (PITCH, CLEAR, ROD_INTO_STILE), facts["rod_holes_from_door_bottom_mm"], "from the door's bottom; dowel %.0f long" % (ZONE_WIDE + 2 * ROD_INTO_STILE))
    json.dump(facts, open(os.path.join(HERE, "luce-facts.json"), "w"), indent=1)
    picture(os.path.join(HERE, "luce.png"), fins, heads, plates, rods, facts["seen"], facts["lengths"])


if __name__ == "__main__":
    main()
