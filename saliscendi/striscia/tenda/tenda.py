"""Tenda: the film strip's end holder, redesigned. Units are mm, N. NOTHING HERE IS PRINTED OR TRIED.

A strip hangs like a curtain on two pegs at each end, through four holes punched in its blank leader and tail.
The pegs stand on a bar that is carried by two printed leaf springs: the holder is one flat print, the same at
both ends, and its own springs make the pull. No weight, no roller, no clamp. A punching jig that clips together
puts the two pairs of holes a fixed distance apart, so a strip's length (790 to 850) is no longer the holder's
business: the spare film lies beyond the pegs.

Run:  python3 -I -B saliscendi/striscia/tenda/tenda.py
Writes the STLs and tenda.png beside this file and prints the checks.

Read, not changed: ../porta.py (door, zone, strips), ../curva/curva.py (strip angles, floating_islands),
../presa/parti.py (fin stubs and forks on the comb, the swing), ../luce/pinna.py (the fins).

Zone coordinates as in porta.py: x to the right, y up from the bottom rail, z towards you.
Holder coordinates: u across the film, s away from the rail, n off the holder's face (the film lies on n = 0).
The holder prints with u, s, n as X, Y, Z and its back on the bed.
"""
import os, sys
sys.dont_write_bytecode = True
from functools import lru_cache
import numpy as np
from manifold3d import Manifold, CrossSection, OpType

HERE = os.path.dirname(os.path.abspath(__file__))
STRISCIA = os.path.dirname(HERE)
SALISCENDI = os.path.dirname(STRISCIA)
sys.path[:0] = [STRISCIA, SALISCENDI, os.path.join(os.path.dirname(SALISCENDI), "corredo"),
                os.path.join(STRISCIA, "curva"), os.path.join(STRISCIA, "presa"), os.path.join(STRISCIA, "luce"), HERE]
import kit, porta, curva, parti, pinna

ZONE_W, ZONE_H, HALF_DEEP = porta.ZONE_W, porta.ZONE_H, porta.HALF_DEEP

# --- The film and the punch (assumed: the owner has not said which punch) ---------------------------------
FILM_W, FILM_T = 61.7, 0.13
FILM_SHORT, FILM_LONG = 790.0, 850.0
PICTURES = (694.0, 760.0)        # twelve 56 mm frames and eleven gaps of 2 to 8 mm (BRIEF.md)
HUMIDITY = 2.3                   # the film's length comes and goes by this much either way (the coordinator's figure)
PUNCH = 6.35                     # an ordinary 1/4 in. round hand punch. confirmed by the owner 2026-12-29
HOLE_APART = 40.0                # two holes at each end, this far apart across the film
HOLES_D = 771.0                  # from one pair of holes to the other, along the strip: set by the clip-together jig
PUNCH_ERROR = 2.0                # a hole this far off along the strip must still leave the pull in band
FILM_STRENGTH = 80.0             # N/mm2, low figure for acetate base in tension (textbook, not measured)

# --- The comb and the pocket a holder stands in --------------------------------------------------------------
COMB_T = parti.COMB_T            # 4.0, as before: Amara's fins stand on it unchanged
POCKET = 2.5                     # depth of a holder's pocket in the comb; 1.5 of floor is left
FLOOR = COMB_T - POCKET          # a holder's foot is this far off the rail
POCKET_FIT = 0.25                # clearance all round a foot in its pocket
SCREW, SCREW_HEAD = 4.2, 8.4     # one #6 countersunk wood screw per holder (assumed size, as the others assumed)

# --- The holder ----------------------------------------------------------------------------------------------
WIDE = 74.0                      # across the bay: 78.8 between fins, less room to stand turned 11 degrees
PLATE = 9.0                      # thickness of the flat print (n from -9 to 0)
SWEEP = 7.5                      # the concave sweep that turns a long tail out along the comb: its radius
TOE_T = 3.2                      # thickness of the toe that takes the screw; it stands 0.7 above the comb
BASE_H = TOE_T + SWEEP           # 10.7: top of the foot
TOE_HALF, TOE_N = 9.0, 14.6      # the toe: half width, and how far it reaches in front of the face
SCREW_N = 10.2                   # the screw's centre in front of the face: a screwdriver passes clear of the bar
POST = 3.0                       # the two posts the springs run between
BEAM_LONG = WIDE - 2 * POST      # 68: a spring leaf
BEAM_ROOT, BEAM_WAIST = 1.1, 0.7 # a leaf's thickness at its ends and in its middle (it bends as an S: no moment in the middle)
BEAM_Z = PLATE - 0.6             # the leaves stop 0.6 short of the face, so a tail lying on the face does not rub them
BEAM_AT = (12.25, 14.95)         # centre line of each leaf, from the foot's underside
BAR = (17.05, 23.05)             # the bar that carries the pegs, at rest
NOSE_LONG, NOSE_R = 2.4, 7.0     # the bar's edge towards the pictures is rounded off over this length, at this radius
PEG, PEG_H, PEG_LEAN = 5.0, 4.0, 25.0     # a peg: across, tall, and how far it leans back towards the rail (degrees)
PEG_S = (BAR[0] + BAR[1]) / 2    # 20.05: the pegs' line at rest
PRINT_E = 3000.0                 # N/mm2, PLA along its lines (wood-fill is lower: forces scale with it, strains do not)
PRINT_DENSITY = 1.24e-3

# --- The punching template --------------------------------------------------------------------------------------
END_TO_HOLE = 9.5                # least distance from a cut end to a hole's centre: 6.3 of film left beyond the hole
MARK = 2.0                       # a pen hole at each hole's centre: dot, then punch on the dot
GUIDE_T, FENCE_H, GUIDE_LONG = 2.4, 3.0, 34.0


# --- Small helpers -------------------------------------------------------------------------------------------------
def ring(points):
    p = np.asarray(points, float)
    area = np.dot(p[:, 0], np.roll(p[:, 1], -1)) - np.dot(p[:, 1], np.roll(p[:, 0], -1))
    return CrossSection([p if area > 0 else p[::-1]])


def box(u0, u1, s0, s1, z0, z1):
    return Manifold.cube([u1 - u0, s1 - s0, z1 - z0]).translate([u0, s0, z0])


def along_u(points_sz, u0, u1):
    """A profile drawn in (s, z), run across the holder from u0 to u1."""
    return ring(points_sz).extrude(u1 - u0).transform([[0, 0, 1, u0], [1, 0, 0, 0], [0, 1, 0, 0]])


def union(solids):
    return Manifold.batch_boolean(list(solids), OpType.Add)


# --- The spring: two leaves, each built in at both ends, the bar moving square to them -------------------------------
def leaf_thickness(u):
    """Thick at the ends where the bending is, thin in the middle where there is none: the same strain all along."""
    return np.maximum(BEAM_WAIST, BEAM_ROOT * np.sqrt(np.abs(u) / (BEAM_LONG / 2)))


def spring(print_e=PRINT_E):
    """(N per mm of the bar's travel for the two leaves together, peak strain per mm of travel).
    Each half of a leaf is a cantilever from its middle, where the moment is zero; plain beam theory, summed in steps."""
    a = BEAM_LONG / 2
    x = (np.arange(4000) + 0.5) * a / 4000
    t = leaf_thickness(x)
    inertia = BEAM_Z * t ** 3 / 12
    half_travel_per_N = np.sum(x * x / (print_e * inertia)) * a / 4000
    rate_one = 1 / (2 * half_travel_per_N)
    strain_per_N = (x * t / (2 * print_e * inertia)).max()
    return 2 * rate_one, strain_per_N * rate_one


def pegs_apart_at_rest():
    """Between the two holders' peg lines with nothing hung."""
    return ZONE_H - 2 * (FLOOR + PEG_S)


def pull(holes_apart, relaxed=1.0):
    """(pull on the film, travel of each bar) when holes this far apart hang on the pegs. The two holders share
    the stretch equally. relaxed: the share of its force a spring still gives (1 new, 0.5 relaxed by half)."""
    rate, _ = spring()
    travel = max(0.0, (pegs_apart_at_rest() - holes_apart) / 2)
    return rate * travel * relaxed, travel


# --- The holder ---------------------------------------------------------------------------------------------------
def leaf(centre):
    u = np.linspace(-BEAM_LONG / 2 - 0.01, BEAM_LONG / 2 + 0.01, 137)
    t = leaf_thickness(u)
    return ring(np.vstack([np.column_stack([u, centre - t / 2]), np.column_stack([u[::-1], centre + t[::-1] / 2])])).extrude(BEAM_Z)


def sweep_profile():
    """The foot's front in (s, n): the face runs down into a concave sweep and out onto the toe."""
    a = np.radians(np.linspace(-90, -180, 31))
    arc = np.column_stack([TOE_T + SWEEP + SWEEP * np.cos(a), SWEEP + SWEEP * np.sin(a)])
    return np.vstack([[0, 0], arc, [0, SWEEP]])


def bar_profile():
    """The bar in (s, z): flat on top, its edge towards the pictures rounded at NOSE_R."""
    a = np.linspace(0, np.arcsin(NOSE_LONG / NOSE_R), 9)
    nose = np.column_stack([BAR[1] - NOSE_LONG + NOSE_R * np.sin(a), PLATE - NOSE_R * (1 - np.cos(a))])
    return np.vstack([[BAR[0], 0], [BAR[1], 0], nose[::-1], [BAR[0], PLATE]])


def peg(u):
    """A round peg leaning back towards the rail, so a hole's edge slides down to the face under the pull; domed on top."""
    lean = PEG_H * np.tan(np.radians(PEG_LEAN))
    disc = lambda z, s, r: Manifold.cylinder(0.02, r, r, 48).translate([u, s, z])
    return Manifold.batch_hull([disc(PLATE - 0.02, PEG_S, PEG / 2), disc(PLATE + PEG_H - 1.0, PEG_S - lean * (1 - 1.0 / PEG_H), PEG / 2),
                                disc(PLATE + PEG_H - 0.02, PEG_S - lean, PEG / 2 - 1.0)])


@lru_cache(None)
def holder():
    """One print, used at both ends. From the rail outwards: a foot that stands in the comb's pocket and takes one
    screw through its toe; two leaf springs between a post on the left and a post on the right; the bar with two pegs."""
    half = WIDE / 2
    foot = box(-half, half, 0, BASE_H, 0, PLATE) + along_u(sweep_profile() + [0, PLATE - 0.01], -half, half)
    toe = box(-TOE_HALF, TOE_HALF, 0, TOE_T, PLATE + SWEEP - 0.01, PLATE + TOE_N)
    z = PLATE + SCREW_N
    hole = (Manifold.cylinder(TOE_T + 2, SCREW / 2, SCREW / 2, 32).rotate([-90, 0, 0]).translate([0, -1, z])
            + Manifold.cylinder((SCREW_HEAD - SCREW) / 2, SCREW / 2, SCREW_HEAD / 2, 32).rotate([-90, 0, 0]).translate([0, TOE_T - (SCREW_HEAD - SCREW) / 2 + 0.01, z])
            + Manifold.cylinder(BASE_H, SCREW_HEAD / 2, SCREW_HEAD / 2, 32).rotate([-90, 0, 0]).translate([0, TOE_T, z]))   # room for the head and the driver
    fixed_post = box(-half, -half + POST, BASE_H - 0.01, BEAM_AT[1] + BEAM_ROOT / 2, 0, PLATE)
    moving_post = box(half - POST, half, BEAM_AT[0] - BEAM_ROOT / 2, BAR[0] + 0.01, 0, PLATE)
    bar = along_u(bar_profile(), -half, half)
    return union([foot, toe, fixed_post, moving_post, bar, leaf(BEAM_AT[0]), leaf(BEAM_AT[1]), peg(-HOLE_APART / 2), peg(HOLE_APART / 2)]) - hole


def holder_moved(travel):
    """The holder with its bar pulled out by `travel`, drawn by shearing the leaves; for pictures and clash checks only."""
    half = WIDE / 2
    whole = holder()
    fixed = whole ^ box(-half - 1, half + 1, -1, BASE_H + 0.2, -1, 40) + (whole ^ box(-half - 1, -half + POST, 0, BEAM_AT[1] + BEAM_ROOT / 2 + 0.005, -1, 40))
    moving = (whole ^ box(-half - 1, half + 1, BAR[0], BAR[1] + 10, -1, 40)) + (whole ^ box(half - POST, half + 1, BASE_H + 0.3, BAR[0] + 0.1, -1, 40))
    leaves = []
    for centre in BEAM_AT:
        blade = leaf(centre)
        def bent(v):
            q = np.clip((v[:, 0] + BEAM_LONG / 2) / BEAM_LONG, 0, 1)
            return np.column_stack([v[:, 0], v[:, 1] + travel * (3 * q ** 2 - 2 * q ** 3), v[:, 2]])
        leaves.append(blade.warp_batch(bent))
    return fixed + moving.translate([0, travel, 0]) + union(leaves)


def outline(travel=0.0):
    """The holder's plan as polygons in (u, s), for the drawings: foot, posts, bar, and the two leaves bent by `travel`."""
    half = WIDE / 2
    rect = lambda u0, u1, s0, s1: np.array([[u0, s0], [u1, s0], [u1, s1], [u0, s1]])
    u = np.linspace(-BEAM_LONG / 2, BEAM_LONG / 2, 81); q = (u + BEAM_LONG / 2) / BEAM_LONG
    bend = travel * (3 * q ** 2 - 2 * q ** 3)
    leaves = [np.vstack([np.column_stack([u, c + bend - leaf_thickness(u) / 2]), np.column_stack([u[::-1], c + bend[::-1] + leaf_thickness(u[::-1]) / 2])]) for c in BEAM_AT]
    return {"foot": rect(-half, half, 0, BASE_H), "fixed post": rect(-half, -half + POST, BASE_H, BEAM_AT[1] + BEAM_ROOT / 2),
            "moving post": rect(half - POST, half, BEAM_AT[0] - BEAM_ROOT / 2 + travel, BAR[0] + travel),
            "bar": rect(-half, half, BAR[0] + travel, BAR[1] + travel), "leaves": leaves,
            "pegs": [(side * HOLE_APART / 2, PEG_S + travel) for side in (-1, 1)]}


# --- The punching template: two of them on a lath, HOLES_D apart --------------------------------------------------------
JIG_T = 3.2                      # plate and link thickness: the film lies flat along the whole jig
JIG_OUT, JIG_IN = 45.0, 40.0     # an end piece reaches this far beyond its holes (the longest tail is 39.5) and this far inboard
LINK_W, LINKS = 24.0, 4          # four link bars between the two end pieces
LINK = (HOLES_D - 2 * JIG_IN) / LINKS   # 172.75
JOINT_FIT = 0.15                 # clearance all round a tab in its socket: four joints, so about 0.6 mm on 771 at worst


def joint(grow=0.0):
    """A jigsaw tab drawn in plan, growing in +y from y = 0: a 7 mm neck and a 12 mm round head. Pressed in from
    above, it cannot pull apart along the jig. `grow` makes the socket."""
    neck = CrossSection.square([7.0, 8.0]).translate([-3.5, -1.0])
    head = CrossSection.circle(6.0, 48).translate([0, 8.0])
    shape = neck + head
    return (shape.offset(grow) if grow else shape).extrude(JIG_T)


@lru_cache(None)
def template(tab=False):
    """An end of the punching jig: a plate the film's end lies on between two fences, with a pen hole at each
    hole's centre (y = 0) and a ring the punch's size round it. Its inboard edge (y = JIG_IN) has a socket, or a
    tab if `tab`. No screws: the ends and four link bars clip together. Prints flat, fences up."""
    half = FILM_W / 2 + 0.3
    plate = box(-half - 3, half + 3, -JIG_OUT, JIG_IN, 0, JIG_T)
    fences = box(-half - 3, -half, -JIG_OUT, JIG_IN, 0, JIG_T + FENCE_H) + box(half, half + 3, -JIG_OUT, JIG_IN, 0, JIG_T + FENCE_H)
    marks = union([Manifold.cylinder(JIG_T + 2, MARK / 2, MARK / 2, 24).translate([side * HOLE_APART / 2, 0, -1]) for side in (-1, 1)])
    sight = union([Manifold.cylinder(2, PUNCH / 2, PUNCH / 2, 48).translate([side * HOLE_APART / 2, 0, JIG_T - 0.6]) for side in (-1, 1)])
    body = plate + fences - marks - sight
    if tab:
        return body + joint().translate([0, JIG_IN, 0])
    return body - joint(JOINT_FIT).scale([1, 1, 2]).rotate([0, 0, 180]).translate([0, JIG_IN, -1])


@lru_cache(None)
def link():
    """A link bar of the jig: socket at y = 0, tab at y = LINK."""
    bar = box(-LINK_W / 2, LINK_W / 2, 0, LINK, 0, JIG_T)
    socket = joint(JOINT_FIT).scale([1, 1, 2]).translate([0, 0, -1])
    return bar - socket + joint().translate([0, LINK, 0])


def jig():
    """The jig clipped together, hole pairs at y = 0 and y = HOLES_D: end with socket, four links, end with tab."""
    parts = [template()]                                                    # socket end, as drawn: inboard is +y
    for i in range(LINKS):
        parts.append(link().rotate([0, 0, 180]).translate([0, JIG_IN + (i + 1) * LINK, 0]))
    parts.append(template(tab=True).rotate([0, 0, 180]).translate([0, HOLES_D, 0]))
    return parts


# --- On the door ---------------------------------------------------------------------------------------------------------
def spin(x, degrees):
    c, s = np.cos(np.radians(degrees)), np.sin(np.radians(degrees))
    return np.array([[c, 0, -s, x], [0, 1, 0, 0], [s, 0, c, 0], [0, 0, 0, 1.0]])


def seat(x, angle, top):
    """Print axes of a holder -> the door. The film lies on the holder's face, and the face passes through the strip's line."""
    if top:
        local = np.array([[-1, 0, 0, 0], [0, -1, 0, ZONE_H - FLOOR], [0, 0, 1, -PLATE], [0, 0, 0, 1.0]])   # turned half round about its own face
    else:
        local = np.array([[1, 0, 0, 0], [0, 1, 0, FLOOR], [0, 0, 1, -PLATE], [0, 0, 0, 1.0]])
    return (spin(x, angle) @ local)[:3]


def strips(flat=False):
    """Ines's composition: x, and the film's angle at the top and at the bottom of each strip. The inner five turn half
    a turn; the outer two lean. The bottom holder stands at the bottom angle as it is (180 and more for a twisted strip:
    its face then looks out of the other side of the door), so the half-twist is set by the comb's pockets."""
    return curva.strips_flat() if flat else curva.strips()


def foot_plan(grow=0.0):
    """The foot's footprint in (u, n) for the comb's pocket: the plate and sweep, and the toe."""
    g, half = grow, WIDE / 2
    return [[(-half - g, -PLATE - g), (half + g, -PLATE - g), (half + g, SWEEP + g), (-half - g, SWEEP + g)],
            [(-TOE_HALF - g, SWEEP - 1), (TOE_HALF + g, SWEEP - 1), (TOE_HALF + g, TOE_N + g), (-TOE_HALF - g, TOE_N + g)]]


def pocket(x, angle, top):
    """What to cut from a comb for one holder: its footprint, POCKET deep, and the screw's hole through the floor."""
    m = np.vstack([seat(x, angle, top), [0, 0, 0, 1]])
    cut = union([ring(p).extrude(POCKET + 1.0).translate([0, 0, -1.0]) for p in foot_plan(POCKET_FIT)])        # (u, n, s) with s from -1 to POCKET
    cut = cut.transform([[1, 0, 0, 0], [0, 0, 1, 0], [0, 1, 0, PLATE]])                                      # -> print axes (u, s, z = n + PLATE)
    hole = Manifold.cylinder(COMB_T + 2, SCREW / 2, SCREW / 2, 32).rotate([-90, 0, 0]).translate([0, -COMB_T, PLATE + SCREW_N])
    box_s = box(-100, 100, 0, POCKET + 0.01, -100, 100)
    return ((cut ^ box_s) + hole).transform(m[:3])


def fin_stub(x):
    """Tobias's stub for a fin's foot (parti.stub), with two slivers taken off so that it prints: as drawn there, the
    dovetail rail's lower flank and the lip over the groove both start in mid-air (floating_islands finds them; they
    are in the comb being printed today). Here the rail's underside and the groove's roof slope the other way, at
    45 degrees, so each grows out of plastic already laid. Nothing is added, so Amara's fin still fits; the rail and
    the groove each keep their upper dovetail flank."""
    side = parti.fin_side(x)
    top = COMB_T + parti.LAP
    low = top - parti.RAIL_AT - parti.RAIL_ROOT / 2                 # the rail's root, lower corner, on the lap's face
    out = parti.RAIL_H + 0.1                                        # how far the rail stands off the lap's face
    roof = top - parti.GROOVE_AT + parti.RAIL_ROOT / 2 + parti.RAIL_H + 2 * parti.JOINT_FIT     # the groove's floor, upper corner
    deep = parti.RAIL_H + parti.JOINT_FIT + 0.01                    # the groove's depth into the stub
    prism = lambda pts: ring([(x + side * a, y) for a, y in pts]).extrude(2 * HALF_DEEP + 2).translate([0, 0, -HALF_DEEP - 1])
    under_rail = prism([(0.06, low - 2.5), (0.06, low), (-out, low + out), (-out, low - 2.5)])
    over_groove = prism([(-0.06, roof - 2.0), (-0.06, roof + deep), (deep, roof), (deep, roof - 2.0)])
    return parti.stub(x) - under_rail - over_groove


def comb_cuts():
    third = ZONE_W / 3
    return [0.0, third, 2 * third, ZONE_W]


@lru_cache(None)
def combs(flat=False):
    """Both rails' combs, in place: ([top segments], [bottom segments]). A 4 mm plate on each rail, three segments of
    198 mm; Tobias's old stubs under the fins' feet and forks round their heads are kept as they were (parti.stub,
    parti.fork); the cradle pegs are gone and each strip has a pocket, turned to the strip's angle, that a holder's
    foot stands in. The comb has no screws of its own: each holder's screw passes through it."""
    out = []
    for top in (True, False):
        row = []
        for a, b in zip(comb_cuts()[:-1], comb_cuts()[1:]):
            plate = parti.block(a, b, 0, COMB_T, -HALF_DEEP, HALF_DEEP)
            holds = [parti.fork(x) if top else fin_stub(x) for x in porta.fin_x() if a < x < b]
            seg = (plate + union(holds)) ^ parti.block(a, b, -1, 100, -HALF_DEEP, HALF_DEEP)
            seg = parti.under_top_rail(seg) if top else seg
            row.append(seg - union([pocket(s["x"], s["top"] if top else s["bottom"], top) for s in strips()]))
        out.append(row)
    return out[0], out[1]


def comb_as_printed(segment, top):
    s = segment.rotate([-90 if top else 90, 0, 0]); b = s.bounding_box()
    return s.translate([-(b[0] + b[3]) / 2, -(b[1] + b[4]) / 2, -b[2]])


def comb_prints():
    """The distinct comb prints: [(name, solid as printed, count)]; a mirror image made in the slicer counts as the same."""
    def same(a, b):
        return any((a - c).volume() + (c - a).volume() < 1.0 for c in (b, b.rotate([0, 0, 180])))
    top, bottom = combs()
    out = []
    for rail, row, is_top in (("piede", bottom, False), ("testa", top, True)):
        kinds = []
        for name, seg in zip(("capo", "centro", "capo"), row):
            p = comb_as_printed(seg, is_top)
            match = next((k for k in kinds if same(k[1], p) or same(k[1], p.mirror([1, 0, 0]))), None)
            if match:
                match[2] += 1
            else:
                kinds.append(["tenda-pettine-%s-%s" % (rail, name), p, 1])
        out += [tuple(k) for k in kinds]
    return out


@lru_cache(None)
def trial_seat():
    """For the test plate: one pocket in a small plate, to screw to a board. The holder's screw goes through it."""
    plate = box(-45, 45, -HALF_DEEP, HALF_DEEP, 0, COMB_T)
    cut = union([ring(p).extrude(POCKET + 1).translate([0, 0, FLOOR]) for p in foot_plan(POCKET_FIT)])
    cut += Manifold.cylinder(COMB_T + 2, SCREW / 2, SCREW / 2, 32).translate([0, SCREW_N, -1])
    return plate - cut


def holders_in_place(travel=0.0, flat=False):
    """Every holder on the door: [(top, bottom)] per strip."""
    body = holder_moved(travel) if travel else holder()
    return [(body.transform(seat(s["x"], s["top"], True)), body.transform(seat(s["x"], s["bottom"], False))) for s in strips(flat)]


def film_grid(s, travel, across=9, step=6.0, margin=0.0):
    """The strip between its two peg lines as points [along, across, xyz]: an even twist from the top angle to the
    bottom one, on the strip's own line. The ideal shape, drawn; real film will not take it exactly."""
    y0, y1 = FLOOR + PEG_S + travel - margin, ZONE_H - FLOOR - PEG_S - travel + margin
    ys = np.linspace(y0, y1, max(2, int((y1 - y0) / step) + 1))
    phi = np.radians(s["bottom"] + (s["top"] - s["bottom"]) * (ys - y0) / (y1 - y0))[:, None]
    u = np.linspace(-FILM_W / 2, FILM_W / 2, across)[None, :]
    return np.stack([s["x"] + u * np.cos(phi), ys[:, None] + 0 * u, u * np.sin(phi) + 0 * phi], axis=2)


def film_solid(s, travel, margin=0.0):
    g = film_grid(s, travel, across=2, step=3.0, margin=margin)
    n = np.cross(g[:, 1] - g[:, 0], np.gradient(g[:, 0], axis=0)); n /= np.linalg.norm(n, axis=1)[:, None]
    g = g + n[:, None] * (FILM_T / 2 + 0.02)                                # the film lies on the face, not in it
    corners = np.concatenate([g + n[:, None] * FILM_T / 2, g - n[:, None] * FILM_T / 2], axis=1)
    return union([Manifold.hull_points(np.vstack([corners[i], corners[i + 1]])) for i in range(len(corners) - 1)])


def film_to_fin(s, travel):
    """Least distance from the drawn film to the face of a fin beside it, where the fin is deep enough to be met."""
    g = film_grid(s, travel, across=41, step=1.0)
    low, high = pinna.fin_span()
    beside = (np.abs(g[:, :, 2]) <= pinna.fin_half_depth(g[:, :, 1])) & (g[:, :, 1] >= low) & (g[:, :, 1] <= high)
    return min(float((np.abs(g[:, :, 0] - fx) - pinna.FIN / 2)[beside].min()) for fx in pinna.fin_positions() if abs(fx - s["x"]) < porta.PITCH)


def tail_room(travel, out_to=HALF_DEEP):
    """How much film beyond the pegs' line an end can take: down the face, round the sweep, and out along the comb
    to the frame's face (or, with out_to, as far as the trim's face)."""
    return (PEG_S + travel - BASE_H) + np.pi / 2 * SWEEP + (out_to - SWEEP)


# --- Checks ---------------------------------------------------------------------------------------------------------------
def island_line(name, solid):
    for layer in (0.2, 0.3):
        found = curva.floating_islands(solid, layer)
        print("%s at %.1f mm layers: %d floating island%s%s" % (name, layer, len(found), "" if len(found) == 1 else "s",
              "".join("; z %.2f, %.1f mm2" % (z, area) for z, area, _ in found)))


def checks():
    print("=== UNTRIED: nothing here has been printed, no film has been punched or hung. Every figure is computed from drawn shapes. ===")
    prints = [("tenda-reggi", holder(), 14), ("tenda-dima-capo-a", template(), 1), ("tenda-dima-capo-b", template(tab=True), 1), ("tenda-dima-asta", link(), LINKS)] + comb_prints()
    print("--- kit.check_part, parts as they print (grams are for PETG density) ---")
    for name, solid, _ in prints:
        kit.check_part(name, solid)
    kit.check_part("tenda-sede", trial_seat())
    print("--- layer by layer: islands with no plastic under them (curva.floating_islands) ---")
    for name, solid, _ in prints:
        island_line(name, solid)
    island_line("tenda-sede", trial_seat())

    rate, strain = spring()
    t_nom, travel = pull(HOLES_D)
    print("--- the spring ---")
    print("two leaves %.0f long, %.1f at the ends and %.1f in the middle, %.1f tall on the bed: %.3f N per mm of a bar's travel at E %.0f; the two holders in series give %.3f N per mm of film" % (
        BEAM_LONG, BEAM_ROOT, BEAM_WAIST, BEAM_Z, rate, PRINT_E, rate / 2))
    print("pegs %.1f apart with nothing hung; holes %.0f apart: each bar travels %.2f mm" % (pegs_apart_at_rest(), HOLES_D, travel))
    for label, change in (("holes as punched, film at its longest (damp)", HUMIDITY), ("holes as punched", 0.0), ("holes as punched, film at its shortest (dry)", -HUMIDITY),
                          ("holes %.0f mm too far apart, and damp" % PUNCH_ERROR, HUMIDITY + PUNCH_ERROR), ("holes %.0f mm too close, and dry" % PUNCH_ERROR, -HUMIDITY - PUNCH_ERROR)):
        t, d = pull(HOLES_D + change)
        print("  %-46s pull %.2f N, each bar out %.2f mm, peak strain in a leaf %.3f %% (%.1f N/mm2); film %.3f N/mm2" % (
            label, t, d, 100 * strain * d, PRINT_E * strain * d, t / (FILM_W * FILM_T)))
    print("  stated band: %.2f to %.2f N for humidity alone, %.2f to %.2f N with a hole %.0f mm off as well" % (
        pull(HOLES_D + HUMIDITY)[0], pull(HOLES_D - HUMIDITY)[0], pull(HOLES_D + HUMIDITY + PUNCH_ERROR)[0], pull(HOLES_D - HUMIDITY - PUNCH_ERROR)[0], PUNCH_ERROR))
    print("  if the springs relax by half: %.2f N as punched (%.2f to %.2f over humidity). If they relax altogether: no pull; the strip still hangs on its top pegs, straight under its own %.3f N, and its tail rests on the bottom pegs" % (
        pull(HOLES_D, 0.5)[0], pull(HOLES_D + HUMIDITY, 0.5)[0], pull(HOLES_D - HUMIDITY, 0.5)[0], parti.FILM_MASS * parti.G * HOLES_D))
    hook = travel + PEG_H * np.tan(np.radians(PEG_LEAN)) / 2
    print("  hooking the second end on: the film is pulled past the peg's lean, so both bars go out to %.1f mm for a moment: %.2f %%. A bar stops against the foot %.1f mm the other way" % (
        hook, 100 * strain * hook, BEAM_AT[0] - BEAM_ROOT / 2 - BASE_H))
    wood = spring(2500.0)[0]
    print("  wood-fill at E 2500: %.2f N as punched instead of %.2f; the strains are the same" % (wood * travel, t_nom))
    bar_g = (BAR[1] - BAR[0]) * WIDE * PLATE * PRINT_DENSITY
    print("  the bar and its pegs weigh about %.0f g: on its leaves it rings at about %.0f Hz, far above a door's swing" % (bar_g, np.sqrt(rate * 1000 / (bar_g / 1000)) / (2 * np.pi)))

    print("--- the holes (punch: one round hole of %.2f mm, confirmed by the owner 2026-12-29) ---" % PUNCH)
    t_max = pull(HOLES_D - HUMIDITY - PUNCH_ERROR)[0]
    per_hole = t_max / 2
    bearing = per_hole / (PEG * FILM_T)
    left = END_TO_HOLE - PUNCH / 2
    shear_out = 2 * left * FILM_T * FILM_STRENGTH / 2
    net = t_max / ((FILM_W - 2 * PUNCH) * FILM_T)
    print("two holes at each end, %.0f apart, centres at least %.1f from the cut end (%.1f of film beyond a hole) and %.2f from each edge" % (HOLE_APART, END_TO_HOLE, left, (FILM_W - HOLE_APART) / 2))
    print("at the highest pull, %.2f N: %.2f N on a peg; bearing on a %.1f peg %.2f N/mm2 against about %.0f (%.0f times under); the film between the holes carries %.3f N/mm2" % (
        t_max, per_hole, PEG, bearing, FILM_STRENGTH, FILM_STRENGTH / bearing, net))
    print("to pull a peg out through the %.1f mm of film to the cut end takes about %.0f N (two shear lines at half of %.0f N/mm2): %.0f times the load. A nick left by a blunt punch is not in that sum" % (
        left, shear_out, FILM_STRENGTH, shear_out / per_hole))
    print("a hole's edge bears on a round peg of %.1f mm radius, leaning %.0f degrees so the edge slides down onto the face; play of a %.2f hole on a %.1f peg: %.2f mm either way" % (
        PEG / 2, PEG_LEAN, PUNCH, PEG, (PUNCH - PEG) / 2))
    print("misplacement taken: along the strip, +-%.0f mm between the pairs keeps the pull in the band above; +-%.0f mm lets it fall to %.2f or rise to %.2f N" % (
        PUNCH_ERROR, 4.0, pull(HOLES_D + HUMIDITY + 4)[0], pull(HOLES_D - HUMIDITY - 4)[0]))
    print("  across the strip: a pair may sit anywhere within %.1f mm of the middle (the film's edge then reaches the holder's edge, %.1f from a fin); the two holes of a pair must be %.0f +-%.1f apart, which the template sets" % (
        (WIDE - FILM_W) / 2, (porta.PITCH - pinna.FIN - WIDE) / 2, HOLE_APART, PUNCH - PEG))
    print("  a pair out of square by 1 degree is %.2f mm along the strip between its holes: one hole takes the load first, then the other as the film gives" % (HOLE_APART * np.radians(1)))

    print("--- lengths: where the pictures and the spare film go ---")
    clear = HOLES_D - PUNCH
    print("between the holes' inner edges: %.1f mm, for pictures that take %.0f to %.0f mm: nothing but pegs and bar touches the film, and those only within %.1f mm of the holes" % (
        clear, PICTURES[0], PICTURES[1], BAR[1] - PEG_S))
    for length in (FILM_SHORT, 820.0, FILM_LONG):
        spare = length - HOLES_D
        room, trim = tail_room(travel), tail_room(travel, HALF_DEEP + porta.LATTICE_T)
        print("a %.0f mm strip: %.0f mm of film beyond the two pairs of holes. Punched centred, %.1f beyond each; an end takes %.1f to the frame's face and %.1f to the trim's face, so the pictures can be slid %.1f mm either way from centred%s" % (
            length, spare, spare / 2, room, trim, max(0.0, min(trim, spare - END_TO_HOLE) - spare / 2),
            "" if spare / 2 <= room else "; centred, each tail ends %.1f mm outside the frame's face, inside the trim" % (spare / 2 - room)))
    print("  (a tail lies down the holder's face, turns out round the %.1f mm sweep and runs along the comb; it is blank film, behind the trim's line)" % SWEEP)
    worst_blank = (FILM_SHORT - PICTURES[1]) / 2
    print("least blank a hole needs at an end: %.1f mm (%.1f to the hole's centre, half the hole, and nothing to spare). A 790 strip with 760 of pictures, centred, has %.1f at each end: it fits with %.1f to spare" % (
        END_TO_HOLE + PUNCH / 2, END_TO_HOLE, worst_blank, worst_blank - END_TO_HOLE - PUNCH / 2))
    print("  if the pictures run closer than %.1f mm to one end, that end's holes cut into the last picture's margin: no holder can change that; a clamp would need %.0f mm there" % (END_TO_HOLE + PUNCH / 2, 11))
    print("smallest radius the film meets: %.1f mm (the bar's rounded edge; the sweep is %.1f, concave). The pegs' %.1f mm radius is met by the holes' edges only, in the film's own plane: nothing is bent round it" % (NOSE_R, SWEEP, PEG / 2))

    print("--- in the door (seven strips) ---")
    twisted = strips()
    held = holders_in_place(travel)
    all_holders = union([h for pair in held for h in pair])
    top_combs, bottom_combs = combs()
    comb_all, fin_all = union(top_combs + bottom_combs), union(pinna.fins_in_place())
    wood_all = union([Manifold.cube(np.subtract(hi, lo)).translate(lo) for lo, hi, _ in porta.boxes()])
    films = [film_solid(s, travel, -(BAR[1] - PEG_S) - 0.1) for s in twisted]         # from the bars' edges: the holes are not modelled
    print("clashes, mm3 shared (0 is clear): holders against fins %.3f; against door, frame and trim %.3f; against the combs %.3f; one holder against the next %.3f" % (
        kit.clash(all_holders, fin_all), kit.clash(all_holders, wood_all), kit.clash(all_holders, comb_all),
        max(kit.clash(a, b) for row in zip(*held) for a, b in zip(row, row[1:]))))
    print("  combs against fins %.3f; combs against door, frame and trim %.3f; comb segments against each other %.3f" % (
        kit.clash(comb_all, fin_all), kit.clash(comb_all, wood_all), max(kit.clash(a, b) for row in (top_combs, bottom_combs) for a, b in zip(row, row[1:]))))
    print("  film (between the two bars) against holders %.3f; fins %.3f; combs %.3f; door, frame and trim %.3f; the next strip %.3f" % (
        max(kit.clash(f, all_holders) for f in films), max(kit.clash(f, fin_all) for f in films), max(kit.clash(f, comb_all) for f in films),
        max(kit.clash(f, wood_all) for f in films), max(kit.clash(a, b) for a, b in zip(films, films[1:]))))
    near = [film_to_fin(s, travel) for s in twisted]
    flat_near = [film_to_fin(s, travel) for s in strips(True)]
    print("film to fin face, half-twist, strips 1 to %d: %s mm; least %.1f. Hung flat on the same holders: least %.1f" % (len(near), " ".join("%.1f" % v for v in near), min(near), min(flat_near)))
    b = all_holders.bounding_box()
    side = min(min(h.bounding_box()[0] - 0 for pair in held for h in pair), min(ZONE_W - h.bounding_box()[3] for pair in held for h in pair))
    gaps = []
    for (ht, hb), s in zip(held, twisted):
        for h in (ht, hb):
            for fx in pinna.fin_positions():
                if abs(fx - s["x"]) < porta.PITCH:
                    gaps.append(min(abs(h.bounding_box()[0] - fx), abs(h.bounding_box()[3] - fx)) - pinna.FIN / 2)
    print("holders reach z = %.2f to %.2f; the frame's faces are at +-%.1f. Least gap from a holder to a fin's face %.2f mm, to the frame's side %.2f mm" % (b[2], b[5], HALF_DEEP, min(gaps), side))

    print("--- the swing (parti.hanging, the strip furthest from the hinge, door a quarter turn in 1 s and in 2 s) ---")
    t, speed, accel = parti.door_motion()
    far = parti.HINGE_TO_ZONE + twisted[-1]["x"]
    for label, tension in (("lowest pull in band", pull(HOLES_D + HUMIDITY + PUNCH_ERROR)[0]), ("as punched", t_nom), ("springs relaxed by half", pull(HOLES_D, 0.5)[0])):
        for seconds in (1.0, 2.0):
            qz = parti.FILM_MASS * np.abs(accel).max() / seconds ** 2 * far / 1000; qx = parti.FILM_MASS * (speed.max() / seconds) ** 2 * far / 1000
            lo = parti.hanging(tension, np.pi, 0.0, load=(qx, qz)); hi = parti.hanging(tension, np.pi, 0.0, load=(qx, qz), edge_stiff=False)
            print("  %-24s %.2f N, %.0f s: belly towards a fin %.1f to %.1f mm against %.1f mm of clearance" % (label, tension, seconds, lo["x_max"], hi["x_max"], min(near)))
    print("  (each pair: film stiff in its own plane, then film as limp as string. Tobias's model has a weight where this has a spring; the pull is what counts.)")

    print("--- count for seven strips ---")
    comb_kinds = comb_prints()
    print("printed: 14 holders from 1 STL; %d comb segments from %d STLs (%s); a punching jig of 2 end pieces and 4 link bars from 3 STLs, clipped together with no screws. The fins are as they were (30 segments, 2 STLs)" % (
        sum(k[2] for k in comb_kinds), len(comb_kinds), ", ".join("%s x%d" % (k[0], k[2]) for k in comb_kinds)))
    print("bought: 14 wood screws (one a holder, through the comb into the rail), none for the punching jig. No bolts, no weights, no rollers. Glue for the fins as before")
    print("gone from the old holder: 14 cradles, 14 spools, 14 rollers, 14 steel bolts, 12 comb screws, 28 ties to snip")
    print("loading a strip: 2 moves (hang the top holes on the top pegs; pull the tail down by its blank end and hook the bottom holes on). Out: 2 moves. Before that, once per strip: 4 dots and 4 punched holes")
    return prints


def proof_plate():
    """To hang ONE strip between two boards: two holders, two seats, the jig's two end pieces. The four links are a second plate."""
    placed = []
    for x, column in ((0.0, [trial_seat(), trial_seat(), holder(), holder()]), (88.0, [template(), template(tab=True)])):
        y = 0.0
        for p in column:
            b = p.bounding_box()
            placed.append(p.translate([x - (b[0] + b[3]) / 2, y - b[1], -b[2]]))
            y += b[4] - b[1] + 6.0
    return union(placed)


def links_plate():
    """The jig's four link bars side by side: the second plate."""
    return union([link().translate([i * (LINK_W + 6.0), 0, 0]) for i in range(LINKS)])


def export(prints):
    for name, solid, _ in prints:
        kit.to_mesh(solid).export(os.path.join(HERE, name + ".stl"))
    kit.to_mesh(trial_seat()).export(os.path.join(HERE, "tenda-sede.stl"))
    plate = proof_plate()
    kit.to_mesh(plate).export(os.path.join(HERE, "tenda-proof.stl"))
    bars = links_plate()
    kit.to_mesh(bars).export(os.path.join(HERE, "tenda-dima-aste.stl"))
    print("--- the test plate ---")
    kit.check_part("tenda-proof", plate)
    island_line("tenda-proof", plate)
    kit.check_part("tenda-dima-aste", bars)
    island_line("tenda-dima-aste", bars)
    parts = jig()
    shared = sum((parts[i] ^ parts[j]).volume() for i in range(len(parts)) for j in range(i + 1, len(parts)))
    box_ = union(parts).bounding_box()
    print("the jig clipped together: %d pieces, %.0f x %.0f mm, shared volume %.3f mm3; %.2f mm of play per joint, %.1f mm on %.0f at worst" % (
        len(parts), box_[3] - box_[0], box_[4] - box_[1], shared, JOINT_FIT, JOINT_FIT * (LINKS + 1), HOLES_D))
    print("tenda-proof: 2 holders, 2 seats, the jig's 2 end pieces; tenda-dima-aste: its 4 link bars. Boards %.1f mm (%.2f in.) apart, face to face, for holes %.0f apart" % (
        ZONE_H, ZONE_H / 25.4, HOLES_D))


if __name__ == "__main__":
    made = checks()
    export(made)
    import tenda_disegno
    tenda_disegno.sheet(os.path.join(HERE, "tenda.png"))
    print("wrote tenda.png")
