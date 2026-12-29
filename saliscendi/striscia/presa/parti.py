"""Presa, second round: the parts and the mechanics I supply to the merged design. Units are mm, N, s.

Presa as a door top is stopped (see NOTES.md). What is here, each as an importable function:
  comb(...)          a rail segment that sets the pitch: fin holds (stub or fork) and cradle seats with printed angle stops
  fin_segment(...)   a reference fin segment carrying the joint (the outline is Amara's; the joint is this file's)
  grip_body(...)     the film-carrying length of Ines's spool with a roller-wedge leader grip; roller() is its loose pin
  fin_stance(...)    sideways movement of a jointed fin under a 1 N touch
  hanging(...)       a strip between a fixed upper core and a floating lower spool: tension, belly, swing, curl
Datums are stated in INTERFACCIA.md. Zone coordinates: x across from the left stile, y up from the mid rail,
z through the door (0 at mid depth, + to the front).

Run: python3 -I -B parti.py      (writes the presa-pezzo-*.stl files and parti.png, prints the checks)
"""
import os, sys
sys.dont_write_bytecode = True
import numpy as np
from manifold3d import Manifold, CrossSection, OpType

HERE = os.path.dirname(os.path.abspath(__file__))
SALISCENDI = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [os.path.dirname(HERE), SALISCENDI, os.path.join(os.path.dirname(SALISCENDI), "corredo")]
import kit, porta

ZONE_W, ZONE_H = porta.ZONE_W, porta.ZONE_H      # 594 x 826.5: the opening inside the frame in the slab's window
HALF_DEEP = porta.HALF_DEEP                      # 19: the frame's faces
PERSIANA_W = 762.0                               # the old built door's zone; only the 63 mm Persiana comb still uses it

# --- The comb -----------------------------------------------------------------------------------
COMB_T = 4.0                     # plate thickness: everything on a rail now stands this much off it
COMB_DEEP = 38.0                 # the plate covers the rail's whole depth
SCREW_HOLE, SCREW_HEAD = 4.2, 8.4   # a #6 countersunk wood screw (assumed, as Ines assumed #6)
PIVOT_HOLE = 4.2                 # the cradle's own screw passes through the comb here
PEG, PEG_H = 4.0, 3.0            # stop pegs: across, tall (the cradle's base is 4.0 thick)
PEG_ALONG, BASE_W, PEG_FIT = 27.0, 14.0, 0.15   # pegs this far along the cradle; the base they bear on; clearance
PEG_OFF = BASE_W / 2 + PEG_FIT + PEG / 2        # 9.15 off the cradle's centre line
SEAT_SCREW = 21.0                # the comb's own screws sit this far from a strip's centre

# --- The fin and its joint ------------------------------------------------------------------------
FIN_T = 5.2                      # fin thickness (Amara's)
FIN_DEEP = 69.0                  # full depth where film stands outside the frame (the lead's figure)
TOP_PLAY = 1.5                   # the fin's head stops this far below the top comb
FIN_LEN = ZONE_H - 2 * COMB_T - TOP_PLAY        # 817.0, comb to head
SEGMENTS = 5                     # four with laps would be over 230 mm each
LAP = 36.0                       # length of every half-lap
LAP_T = 2.55                     # thickness kept in a lap: half the fin less 0.05
JOINT_PITCH = 156.25             # joint to joint: segments 0 to 3 are 192.25 long, segment 4 is 192.0
RAIL_AT, GROOVE_AT = 9.0, 27.0   # dovetail rail and groove, from the segment's own end
RAIL_ROOT, RAIL_H = 5.0, 1.2     # the rail's width at the lap face and its height; flanks at 45 degrees
JOINT_FIT = 0.1                  # clearance on each flank and 0.1 more under the rail's top
STUB_DEEP = 38.0                 # the stub on the bottom comb: as deep as the rail
FORK_Z = (16.0, 19.0)            # the top fork's cheeks stand only here (and mirrored): clear of a turned cradle
FORK_T, FORK_H, FORK_SLOT = 2.4, 12.0, 5.5      # cheek thickness, height, and the slot the fin's head stands in

# --- The grip ---------------------------------------------------------------------------------------
ANVIL_R = 7.0                    # the core the film bears on: Ines's 7.0, and the smallest radius the film meets
CORE_LEN = 62.4                  # Ines's: film width plus 0.7
HOOD_ARC = 95.0                  # degrees of core under the hood
LIP_GAP, BACK_GAP = 0.7, 3.6     # the channel under the hood: at its lip and at its back
HOOD_T = 1.8                     # hood wall at its back, where it is thinnest: three 0.6 mm lines
HOOD_R = ANVIL_R + BACK_GAP + HOOD_T   # 12.4: the hood's outer face is one arc about the axis, so film can wind over it
NOSE_R = ANVIL_R                 # 7.0: the rounding where wound film climbs from the ramp onto the hood, at its back
LIP_KEEP = 12.0                  # degrees: wound film must end this far short of the hood's lip, whose outer corner is square
ROLLER = 2.6                     # the loose printed pin
FLANGE_T = 1.6                   # the flange the spool stands on, and the same length of plain section at the other end
FLANGE_R = 11.5                  # the lower flange is a disc: a wide foot on the bed, and the floor of the channel

# --- Film and plastic, as assumed --------------------------------------------------------------------
FILM_W, FILM_T = 61.7, 0.13      # widest strip; base plus emulsion (Ines's figure)
FILM_E = 4000.0                  # N/mm2, textbook figure for acetate or polyester base, not measured
FILM_DENSITY = 1.3e-6            # kg/mm3 (acetate about 1.3, polyester 1.39)
PRINT_E = 3000.0                 # N/mm2 for PLA along its lines; wood-fill is lower, see the 2500 case
FRICTION = 0.2                   # film on printed plastic, a guess at the low end
G = 9.81


# --- Small geometry helpers ---------------------------------------------------------------------------
def outline(points):
    p = np.asarray(points, float)
    x, y = p[:, 0], p[:, 1]
    return CrossSection([p if np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)) > 0 else p[::-1]])


def union(solids):
    return Manifold.batch_boolean(list(solids), OpType.Add)


def block(x0, x1, y0, y1, z0, z1):
    return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def upright(x, z, radius, y0, y1, taper=None):
    """A cylinder (or cone) standing along y at (x, z)."""
    return Manifold.cylinder(y1 - y0, radius, radius if taper is None else taper, 40).rotate([-90, 0, 0]).translate([x, y0, z])


# --- The fin joint: a half-lap with a dovetail rail and a dovetail groove ------------------------------
def _across(profile_st, depth):
    """An (s, t) profile run across the fin's depth, centred on mid depth."""
    return outline(profile_st).extrude(depth).rotate([90, 0, 0]).translate([0, depth / 2, 0])


def lap_rail(depth):
    """To ADD to a lap whose end is at s = 0: the dovetail rail on the lap face."""
    c, r, h = RAIL_AT, RAIL_ROOT / 2, RAIL_H
    return _across([(c - r, LAP_T - 0.01), (c + r, LAP_T - 0.01), (c + r + h, LAP_T + h), (c - r - h, LAP_T + h)], depth)


def lap_cut(depth):
    """To SUBTRACT at an end at s = 0: the upper half of the thickness over the lap, and the dovetail groove."""
    c, r, h, f = GROOVE_AT, RAIL_ROOT / 2 + JOINT_FIT, RAIL_H + JOINT_FIT, 0.01
    groove = _across([(c - r, LAP_T + f), (c + r, LAP_T + f), (c + r + h, LAP_T - h), (c - r - h, LAP_T - h)], depth + 1)
    return block(-f, LAP, -depth / 2 - 0.5, depth / 2 + 0.5, LAP_T, FIN_T + f) + groove


def fin_segment(depth=FIN_DEEP, top=False, length=None):
    """A plain rectangular fin segment in its print frame (s along, d across, t up), joints on. top: the head segment,
    whose upper end is left square for the fork."""
    length = length or (FIN_LEN - (SEGMENTS - 1) * JOINT_PITCH if top else JOINT_PITCH + LAP)
    body = block(0, length, -depth / 2, depth / 2, 0, FIN_T) - lap_cut(depth) + lap_rail(depth)
    if not top:
        far = lambda m: m.mirror([1, 0, 0]).translate([length, 0, 0])
        body = body - far(lap_cut(depth)) + far(lap_rail(depth))
    return body


def turned_over(solid):
    """A fin piece turned over about its long axis, as every second segment is."""
    return solid.rotate([180, 0, 0]).translate([0, 0, FIN_T])


MIRRORED_STUBS = True            # fins right of the middle are turned half round, so the two end combs of a rail are mirror images


def fin_side(x_fin):
    """Which half of a fin's thickness its stub takes: +1 the +x half (INTERFACCIA.md, and how Amara places her fins).
    With MIRRORED_STUBS the right-hand fins take the other half, so the two ends of the door are mirror images."""
    return 1 if (x_fin < ZONE_W / 2 or not MIRRORED_STUBS) else -1


def fin_in_door(x_fin, depth=FIN_DEEP):
    """The five reference segments of one fin, placed: list of solids in zone coordinates."""
    to_door = [[0, 0, 1, x_fin - FIN_T / 2], [1, 0, 0, COMB_T], [0, 1, 0, 0]]
    out = []
    for k in range(SEGMENTS):
        seg = fin_segment(depth, top=(k == SEGMENTS - 1))
        seg = turned_over(seg) if (k % 2) == (fin_side(x_fin) > 0) else seg
        out.append(seg.translate([k * JOINT_PITCH, 0, 0]).transform(to_door))
    return out


def stub(x_fin):
    """The half-lap that stands on the bottom comb: the mate of a fin's foot. Zone coordinates, comb plate at y 0 to 4."""
    tongue = block(0, LAP, -STUB_DEEP / 2, STUB_DEEP / 2, 0, FIN_T) - lap_cut(STUB_DEEP) + lap_rail(STUB_DEEP)   # end at s = 0
    piece = turned_over(tongue.mirror([1, 0, 0]).translate([LAP, 0, 0]))                                       # end up, on the far half
    placed = piece.transform([[0, 0, 1, -FIN_T / 2], [1, 0, 0, COMB_T], [0, 1, 0, 0]])
    return (placed if fin_side(x_fin) > 0 else placed.mirror([1, 0, 0])).translate([x_fin, 0, 0])


def fork(x_fin):
    """Four short cheeks that hold a fin's square head sideways and leave it free to rise and fall."""
    cheeks = []
    for side in (-1, 1):
        for face in (-1, 1):
            x0 = x_fin + side * FORK_SLOT / 2
            z0, z1 = sorted((face * FORK_Z[0], face * FORK_Z[1]))
            cheeks.append(block(min(x0, x0 + side * FORK_T), max(x0, x0 + side * FORK_T), COMB_T - 0.01, COMB_T + FORK_H, z0, z1))
    return union(cheeks)


# --- The comb ---------------------------------------------------------------------------------------
def seat(x, angle):
    """(add, cut) for one cradle seat at a strip centre: four stop pegs at the design angle, and the pivot hole."""
    c, s = np.cos(np.radians(angle)), np.sin(np.radians(angle))
    pegs = []
    for a in (-PEG_ALONG, PEG_ALONG):
        for b in (-PEG_OFF, PEG_OFF):
            pegs.append(upright(x + a * c - b * s, a * s + b * c, PEG / 2, COMB_T - 0.01, COMB_T + PEG_H))   # as curva.spin: + brings the right edge forward
    return union(pegs), upright(x, 0, PIVOT_HOLE / 2, -1, COMB_T + 1)


def comb(x0, x1, sockets=(), cradle_seats=(), hold="stub", screws=()):
    """One comb segment as it lies on the mid rail, in zone coordinates (y = 0 on the rail).
    sockets: x of each fin line in the segment.  cradle_seats: (x, angle) per strip.  hold: 'stub' or 'fork'.
    screws: x of the segment's own screws."""
    plate = block(x0, x1, 0, COMB_T, -COMB_DEEP / 2, COMB_DEEP / 2)
    add, cut = [], []
    for x in sockets:
        add.append(stub(x) if hold == "stub" else fork(x))
    for x, angle in cradle_seats:
        pegs, hole = seat(x, angle)
        add.append(pegs); cut.append(hole)
    for x in screws:
        cut.append(upright(x, 0, SCREW_HOLE / 2, -1, COMB_T + 1))
        cut.append(upright(x, 0, SCREW_HOLE / 2, COMB_T - (SCREW_HEAD - SCREW_HOLE) / 2, COMB_T + 0.01, taper=SCREW_HEAD / 2))
    solid = (plate + union(add)) ^ block(x0, x1, -1, 100, -HALF_DEEP, HALF_DEEP) if add else plate      # a seat that spans a cut leaves each segment its own pegs
    return solid - union(cut) if cut else solid


def under_top_rail(bottom_style):
    """A comb built as if for the mid rail, turned to hang under the top rail."""
    return bottom_style.rotate([180, 0, 0]).translate([0, ZONE_H, 0])


def layout_84():
    """The merged design in the slab's window: strips and fins from porta.py, and where each rail's comb is cut.
    Three segments of 198 mm a rail. The cuts fall under the third and fifth cradles, between a cradle's screw and its
    outer pegs, so those two cradles bridge a joint and line the segments up."""
    third = ZONE_W / 3
    return {"pitch": porta.PITCH, "fins": porta.fin_x(), "strips": porta.strip_x(), "width": ZONE_W,
            "cuts": [0.0, third, 2 * third, ZONE_W], "names": ["capo", "centro", "capo"]}


def layout_63():
    """Persiana, the fallback: thirteen fins and no cradles. BUILT FOR THE OLD 762 mm ZONE, not for the slab's window."""
    pitch = (PERSIANA_W - FIN_T) / 12
    fins = [FIN_T / 2 + pitch * i for i in range(13)]
    mid = lambda i: fins[i] + pitch / 2
    return {"pitch": pitch, "fins": fins, "strips": [], "width": PERSIANA_W,
            "cuts": [0.0, mid(1), mid(4), mid(7), mid(10), PERSIANA_W], "names": ["capo", "mezzo", "mezzo", "mezzo", "capo"]}


def cradle_angles():
    """The angles the assembly uses, strip 1 first: (top rail, mid rail). They are Ines's, from curva/curva.py."""
    sys.path.insert(0, os.path.join(os.path.dirname(HERE), "curva"))
    import curva
    return curva.comb_angles()


def rail_combs(layout, hold, angles=None, top=False):
    """The segments for one rail, as bottom-style solids (use under_top_rail to place the top ones).
    A top comb is built with its angles reversed, because it is turned over to hang."""
    out = []
    reach = PEG_ALONG + PEG                                   # a cradle's pegs stand within this of its centre
    for a, b in zip(layout["cuts"][:-1], layout["cuts"][1:]):
        inside = lambda x: a < x < b
        fins = [x for x in layout["fins"] if inside(x)]
        seats = [(x, (-1 if top else 1) * angles[i]) for i, x in enumerate(layout["strips"]) if a - reach < x < b + reach] if angles else []
        if seats:
            screws = [x + side * SEAT_SCREW for x, _ in seats for side in (-1, 1)]
        else:
            screws = [fins[0] + layout["pitch"] / 2 if fins[0] + layout["pitch"] / 2 < b - 8 else fins[0] - layout["pitch"] / 2, fins[-1] - layout["pitch"] / 2]
        screws = sorted(set(round(x, 2) for x in screws if a + 6 < x < b - 6))
        out.append(comb(a, b, fins, seats, hold, [screws[0], screws[-1]]))
    return out


def as_printed(comb_solid):
    """Plate on the bed, holds and pegs up."""
    s = comb_solid.rotate([90, 0, 0]); b = s.bounding_box()
    return s.translate([-(b[0] + b[3]) / 2, -(b[1] + b[4]) / 2, -b[2]])


def same_shape(a, b):
    """True if two printed solids are one STL: the same, or the same after turning half round on the bed."""
    for turn in (0, 180):
        c = as_printed(b).rotate([0, 0, turn])
        if (as_printed(a) - c).volume() + (c - as_printed(a)).volume() < 0.5:
            return True
    return False


def is_mirror(a, b):
    return same_shape(a, b.mirror([1, 0, 0]))


# --- The grip ------------------------------------------------------------------------------------------
def channel_gap(phi):
    return LIP_GAP + (BACK_GAP - LIP_GAP) * phi / HOOD_ARC


def _polar(r, phi):
    a = np.radians(np.asarray(phi, float))
    return np.column_stack([np.asarray(r) * np.cos(a), np.asarray(r) * np.sin(a)])


def _sector(r_inner, r_outer, phi0, phi1):
    phi = np.linspace(phi0, phi1, max(8, int(abs(phi1 - phi0)) + 1))
    return outline(np.vstack([_polar(r_outer(phi), phi), _polar(r_inner(phi[::-1]), phi[::-1])]))


def _half_plane(phi):
    """Everything from the direction phi round to phi + 180."""
    return CrossSection.square([80.0, 40.0]).translate([-40.0, 0.0]).rotate(phi)


def _stadium(phi):
    """The core and a NOSE_R circle that touches the hood's arc from inside at phi, with the two flats that join them.
    Film leaving the core along a flat climbs onto the circle and from it onto the hood's arc without meeting an edge."""
    centre = _polar(HOOD_R - NOSE_R, phi)[0]
    return CrossSection.batch_hull([CrossSection.circle(ANVIL_R, 180), CrossSection.circle(NOSE_R, 180).translate(tuple(centre))])


def channel_section():
    """The channel under the hood, lip (0 degrees) to back (HOOD_ARC): where the leader and the roller go."""
    return _sector(lambda phi: ANVIL_R + 0 * phi, lambda phi: ANVIL_R + channel_gap(phi), 0.0, HOOD_ARC)


def hood_section():
    """The hood: its inner face makes the narrowing channel, its outer face is one arc of HOOD_R about the axis.
    Behind it a ramp fills the back down to the core: the hood stands on that along its whole length."""
    inner, outer = (lambda phi: ANVIL_R + channel_gap(phi)), (lambda phi: HOOD_R + 0 * phi)
    ramp = (_stadium(HOOD_ARC) ^ _half_plane(HOOD_ARC)) - CrossSection.circle(ANVIL_R - 0.5, 96)
    return _sector(inner, outer, 0.0, HOOD_ARC + 0.01) + ramp


def grip_section():
    """What to extrude for the film-carrying length: the round core, the hood standing off it, and the ramp behind."""
    return CrossSection.circle(ANVIL_R, 180) + hood_section()


def flange_section():
    """The lower flange: a disc, with the hood and ramp where they reach beyond it."""
    return CrossSection.circle(FLANGE_R, 180) + hood_section()


def wound_capacity():
    """Film a spool can wind on, measured from the lip, before each change of surface: (on the bare core, to the top of
    the ramp, to the end of the rounding, to LIP_KEEP short of the lip on the hood's arc)."""
    core = np.radians(360 - HOOD_ARC - 90) * (ANVIL_R + FILM_T / 2)
    ramp = core + HOOD_R - NOSE_R
    nose = ramp + np.pi / 2 * NOSE_R
    return core, ramp, nose, nose + np.radians(HOOD_ARC - LIP_KEEP) * HOOD_R


def wound_outline(step=0.25, chord=8):
    """The line a strip follows when it is wound on: from the lip round the core, up the ramp, over the rounding and
    along the hood's arc to LIP_KEEP short of the lip. Returns (points, tightest bend on it). The radius is measured
    through points `chord` steps apart, so a sharp edge anywhere on the line would show as a small figure."""
    ring = np.asarray(max(CrossSection.batch_hull([grip_section()]).to_polygons(), key=len))
    closed = np.vstack([ring, ring[:1]])
    along = np.r_[0, np.cumsum(np.linalg.norm(np.diff(closed, axis=0), axis=1))]
    at = np.arange(0, along[-1], step)
    pts = np.column_stack([np.interp(at, along, closed[:, 0]), np.interp(at, along, closed[:, 1])])
    a, b, c = np.roll(pts, chord, axis=0), pts, np.roll(pts, -chord, axis=0)
    twice_area = np.abs((b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0]))
    sides = np.linalg.norm(b - a, axis=1) * np.linalg.norm(c - b, axis=1) * np.linalg.norm(c - a, axis=1)
    radius = sides / np.maximum(2 * twice_area, 1e-9)
    phi = np.degrees(np.arctan2(pts[:, 1], pts[:, 0]))
    used = ~((phi > -90) & (phi < LIP_KEEP) & (np.linalg.norm(pts, axis=1) > ANVIL_R + 0.3))      # not the lip's corner, nor the straight line from it to the core
    return pts[used], float(radius[used].min())


def roller_seat():
    """(phi, radius from the axis) of the roller's centre when it has rolled home on a film FILM_T thick."""
    phi = (ROLLER + FILM_T - LIP_GAP) / (BACK_GAP - LIP_GAP) * HOOD_ARC
    return phi, ANVIL_R + FILM_T + ROLLER / 2


def grip_body(length=CORE_LEN):
    """Stands on its flange, as the spool prints; axis along z. Above the flange the section is the same all the way
    up, so nothing is printed over air: the flange is the channel's floor, and the channel is open at the top, where
    the roller is dropped in."""
    return flange_section().extrude(FLANGE_T) + grip_section().extrude(length + FLANGE_T + 0.01).translate([0, 0, FLANGE_T - 0.01])


def roller(length=CORE_LEN - 0.8):
    """The loose pin, lying as it prints, with a 1 mm flat to lie on."""
    r = ROLLER / 2
    return (Manifold.cylinder(length, r, r, 32).rotate([0, 90, 0]).translate([-length / 2, 0, r - 0.1]) ^ block(-length, length, -r, r, 0, ROLLER)).translate([0, 0, 0])


def grip_numbers(pull=(0.15, 0.5)):
    """The film's path through the grip and what holds it."""
    seat_phi, _ = roller_seat()
    wedge = np.degrees(np.arctan((BACK_GAP - LIP_GAP) / (np.radians(HOOD_ARC) * (ANVIL_R + (LIP_GAP + BACK_GAP) / 2))))
    need = np.tan(np.radians(wedge / 2))                      # the roller locks if both its contacts have at least this friction
    inside = np.radians(seat_phi) * (ANVIL_R + FILM_T / 2)    # leader between the lip and the roller
    capstan = np.exp(FRICTION * np.radians(seat_phi))
    # the hood as a beam across layer lines between the flanges, pessimistically flat: 10 N/mm2 allowed
    width = np.radians(HOOD_ARC - seat_phi + 20) * (ANVIL_R + BACK_GAP)
    hood_can_take = 10.0 * (width * HOOD_T ** 2 / 6) * 12 / CORE_LEN           # N of roller force, fixed-ended, evenly spread
    pull_out = hood_can_take * (need + FRICTION) * capstan
    return {"smallest_radius": ANVIL_R, "wedge_deg": wedge, "friction_needed": need, "leader_inside": inside, "seat_phi": seat_phi,
            "roller_force_per_N": 1 / ((need + FRICTION) * capstan), "pull_out_N": pull_out, "free_turn": (360 - HOOD_ARC - 90) / 360,      # on the bare core, to where the ramp starts
            "envelope_r": HOOD_R}


# --- Beam elements, used for the fin and for the hanging strip ---------------------------------------------
def _hermite(length):
    """Bending, tension and mass matrices of one beam element of unit stiffness, unit tension, unit mass per length."""
    L = length
    kb = np.array([[12, 6 * L, -12, 6 * L], [6 * L, 4 * L * L, -6 * L, 2 * L * L], [-12, -6 * L, 12, -6 * L], [6 * L, 2 * L * L, -6 * L, 4 * L * L]]) / L ** 3
    kg = np.array([[36, 3 * L, -36, 3 * L], [3 * L, 4 * L * L, -3 * L, -L * L], [-36, -3 * L, 36, -3 * L], [3 * L, -L * L, -3 * L, 4 * L * L]]) / (30 * L)
    m = np.array([[156, 22 * L, 54, -13 * L], [22 * L, 4 * L * L, 13 * L, -3 * L * L], [54, 13 * L, 156, -13 * L], [-13 * L, -3 * L * L, -13 * L, 4 * L * L]]) * L / 420
    return kb, kg, m


def fin_stance(print_e=PRINT_E, composite=False, play=0.0, glued_inner=False, foot="stub", depth=None, load_at=None):
    """Sideways movement (mm) of one fin under 1 N at mid-height, joints counted.
    composite: the two halves of a lap act as one section (glued, or dovetails with no slip); otherwise as two.
    play: mm of looseness at each dovetail, which lets a joint kink by 2 x play / 18 before it carries.
    foot: 'stub' (held upright by the half-lap on the comb) or 'pin' (free to lean, as in a fork)."""
    n = 817
    s = np.linspace(0, FIN_LEN, n + 1); mid = (s[:-1] + s[1:]) / 2
    deep = np.full(n, FIN_DEEP) if depth is None else depth(mid)
    inertia = deep * FIN_T ** 3 / 12
    joints = [k * JOINT_PITCH for k in range(SEGMENTS)]                       # each lap runs from here for LAP; the first is the stub
    for k, j in enumerate(joints):
        in_lap = (mid > j) & (mid < j + LAP)
        solid = composite or (glued_inner and k > 0)
        lap_deep = np.minimum(deep, STUB_DEEP) if k == 0 else deep
        inertia = np.where(in_lap, (lap_deep * FIN_T ** 3 / 12) if solid else 2 * lap_deep * LAP_T ** 3 / 12, inertia)
    K = np.zeros((2 * n + 2, 2 * n + 2)); kb = _hermite(s[1] - s[0])[0]
    for e in range(n):
        K[2 * e:2 * e + 4, 2 * e:2 * e + 4] += print_e * inertia[e] * kb
    load_node = int(round((load_at if load_at is not None else ZONE_H / 2 - COMB_T) / (s[1] - s[0])))
    f = np.zeros(2 * n + 2); f[2 * load_node] = 1.0
    top_node = int(round((FIN_LEN - FORK_H / 2 + TOP_PLAY / 2) / (s[1] - s[0])))
    fixed = [0, 2 * top_node] + ([1] if foot == "stub" else [])
    free = [i for i in range(2 * n + 2) if i not in fixed]
    u = np.zeros(2 * n + 2); u[free] = np.linalg.solve(K[np.ix_(free, free)], f[free])
    curvature = np.array([(kb @ u[2 * e:2 * e + 4])[1] - (kb @ u[2 * e:2 * e + 4])[3] for e in range(n)])       # element end moments / EI
    moment = np.array([print_e * inertia[e] * ((kb @ u[2 * e:2 * e + 4])[3] - (kb @ u[2 * e:2 * e + 4])[1]) / 2 for e in range(n)])
    kink = 2 * play / (GROOVE_AT - RAIL_AT)
    loose = [j + LAP / 2 for k, j in enumerate(joints) if not (glued_inner and k > 0)] if play else []
    slack = sum(abs(moment[min(n - 1, int(j / (s[1] - s[0])))]) * kink for j in loose)      # virtual work: a kink moves the load point by the moment there per unit load
    return {"elastic": float(u[2 * load_node]), "slack": float(slack), "total": float(u[2 * load_node] + slack), "s": s, "u": u[0::2],
            "foot_moment": float(abs(moment[0])), "stub_stress": float(abs(moment[0]) * (LAP_T / 2) / (STUB_DEEP * LAP_T ** 3 / 12))}


def tapered_depth(s):
    """The lead's fin: 69 deep, tapering to 38 between 84.5 and 60 mm below the top rail."""
    y = np.asarray(s) + COMB_T
    return np.interp(y, [0, ZONE_H - 84.5, ZONE_H - 60.0, ZONE_H], [FIN_DEEP, FIN_DEEP, 38.0, 38.0])


# --- The hanging strip ------------------------------------------------------------------------------------
SPAN = ZONE_H - 2 * COMB_T - 2 * 30.5          # between the spool axes with Ines's AXIS of 30.5 on the combs: 757.5
FILM_EI_FLAT = FILM_E * FILM_W * FILM_T ** 3 / 12         # bending the easy way: 45 N mm2
FILM_EI_EDGE = FILM_E * FILM_T * FILM_W ** 3 / 12         # bending in its own plane: 10 million N mm2, if it does not wrinkle
FILM_MASS = FILM_DENSITY * FILM_W * FILM_T                # kg per mm
DOOR_SECONDS, DOOR_ANGLE = 1.0, np.pi / 2                 # "opened briskly": a quarter turn in one second, smoothly (my assumption)
HINGE_TO_ZONE = porta.HINGE_TO_ZONE                       # from the slab's hinge edge to the zone: 109.5


def door_motion():
    """Peak angular speed and acceleration of a smooth (minimum-jerk) quarter turn, and the history for the swing."""
    t = np.linspace(0, DOOR_SECONDS, 2001); q = t / DOOR_SECONDS
    speed = DOOR_ANGLE * (30 * q ** 2 - 60 * q ** 3 + 30 * q ** 4) / DOOR_SECONDS
    accel = DOOR_ANGLE * (60 * q - 180 * q ** 2 + 120 * q ** 3) / DOOR_SECONDS ** 2
    return t, speed, accel


def hanging(weight, twist=np.pi, lean=0.0, curl_radius=None, edge_stiff=True, load=(0.0, 0.0), n=240):
    """A strip between a fixed upper core and a floating lower spool of this weight (N), both ends held in direction.
    twist: turn of the film's face from top to bottom (pi for the half-twist, 0 for a flat strip); lean: its angle at the top.
    curl_radius: a lengthwise curl the film keeps.  edge_stiff: count the film's stiffness in its own plane (an upper
    bound; it wrinkles before it carries much) or not (a string in that direction).  load: (x, z) N per mm, sideways.
    Returns sideways movement of the centre line (x towards the fins, z through the door) and the first swing."""
    h = SPAN / n
    kb, kg, m = _hermite(h)
    size = 4 * (n + 1)                                         # per node: x, x', z, z'
    K = np.zeros((size, size)); M = np.zeros((size, size)); f = np.zeros(size)
    ix = lambda e: np.array([4 * e, 4 * e + 1, 4 * e + 4, 4 * e + 5]); iz = lambda e: ix(e) + 2
    for e in range(n):
        y = (e + 0.5) * h                                     # measured up from the lower spool
        phi = lean + twist * (1 - y / SPAN)
        normal = np.array([-np.sin(phi), np.cos(phi)]); across = np.array([np.cos(phi), np.sin(phi)])
        B = FILM_EI_FLAT * np.outer(normal, normal) + (FILM_EI_EDGE if edge_stiff else FILM_EI_FLAT) * np.outer(across, across)
        tension = weight + FILM_MASS * G * y
        for a, ia in enumerate((ix(e), iz(e))):
            for b, ib in enumerate((ix(e), iz(e))):
                K[np.ix_(ia, ib)] += B[a, b] * kb + (tension * kg if a == b else 0)
            M[np.ix_(ia, ia)] += FILM_MASS * m
            f[ia] += load[a] * h * np.array([0.5, h / 12, 0.5, -h / 12])
            if curl_radius:                                   # the curl is a curvature the film has before any moment: an equal and opposite end couple on each element
                f[ia] += FILM_EI_FLAT / curl_radius * normal[a] * np.array([0, -1, 0, 1])
    fixed = [0, 1, 2, 3, size - 4, size - 3, size - 2, size - 1]
    free = [i for i in range(size) if i not in fixed]
    u = np.zeros(size); u[free] = np.linalg.solve(K[np.ix_(free, free)], f[free])
    values = np.linalg.eigvals(np.linalg.solve(M[np.ix_(free, free)], K[np.ix_(free, free)])).real
    hz = float(np.sqrt(values[values > 1e-12].min() * 1e3) / (2 * np.pi))     # N/mm per kg is 1000 /s2
    x, z = u[0::4], u[2::4]
    return {"x": x, "z": z, "y": np.linspace(0, SPAN, n + 1), "x_max": float(np.abs(x).max()), "z_max": float(np.abs(z).max()), "hz": hz}


def overshoot(hz, history, t, damping=0.02):
    """How much more than the steady belly a strip swings when the load follows this history (one mode, light damping)."""
    w = 2 * np.pi * hz; dt = t[1] - t[0]
    tt = np.arange(0, t[-1] + 3 / hz, dt); a = np.interp(tt, t, history, right=0.0)
    q = v = 0.0; peak = 0.0
    for ai in a:
        v += dt * (w * w * ai - 2 * damping * w * v - w * w * q); q += dt * v
        peak = max(peak, abs(q))
    return peak / np.abs(history).max()


# --- Checks ---------------------------------------------------------------------------------------------------
def checks():
    lines = []
    say = lambda text: (lines.append(text), print(text))
    made = {}

    say("== comb, 84 mm pitch (merged design) ==")
    L = layout_84()
    top_angles, bottom_angles = cradle_angles()
    say("cradle angles from curva.comb_angles(): top rail %s; mid rail %s" % (" ".join("%+.1f" % a for a in top_angles), " ".join("%+.1f" % a for a in bottom_angles)))
    bottom = rail_combs(L, "stub", bottom_angles); top = rail_combs(L, "fork", top_angles, top=True)
    for rail, row, hold in (("piede", bottom, "stub"), ("testa", top, "fork")):
        distinct = []
        for name, solid in zip(L["names"], row):
            match = next((d for d in distinct if same_shape(d[1], solid) or is_mirror(d[1], solid)), None)
            if match is None:
                label = "presa-pettine84-%s-%s" % (rail, name)
                distinct.append((label + ("-b" if any(d[0] == label for d in distinct) else ""), solid))   # -b: the right-hand one, when it is not a mirror
        for name, solid in distinct:
            made[name] = as_printed(solid); kit.check_part(name, made[name])
        say("%s rail (%s holds): %d segments %s mm long, %d distinct STLs (mirrors made in the slicer), %d comb screws plus %d cradle screws through it" % (
            "mid" if rail == "piede" else "top", hold, len(row), [round(b - a, 1) for a, b in zip(L["cuts"][:-1], L["cuts"][1:])], len(distinct), 2 * len(row), len(L["strips"])))
    say("== comb, 63.07 mm pitch (Persiana, fin holds only): BUILT FOR THE OLD 762 mm ZONE, not for the slab's window ==")
    P = layout_63()
    for hold in ("fork",):
        row = rail_combs(P, hold)
        distinct = []
        for name, solid in zip(P["names"], row):
            if not any(same_shape(d[1], solid) or is_mirror(d[1], solid) for d in distinct):
                distinct.append(("presa-pettine63-%s-%s" % (hold, name), solid))
        for name, solid in distinct:
            made[name] = as_printed(solid); kit.check_part(name, made[name])
        say("pitch %.3f, %s holds: segments %s mm, %d distinct STLs, 10 screws a rail" % (P["pitch"], hold, [round(b - a, 1) for a, b in zip(P["cuts"][:-1], P["cuts"][1:])], len(distinct)))

    say("== fin joint and holds ==")
    for name, solid in (("presa-lama-prova", fin_segment()), ("presa-lama-prova-testa", fin_segment(top=True))):
        made[name] = solid; kit.check_part(name, solid)
    fin = fin_in_door(L["fins"][0])
    foot, head = stub(L["fins"][0]), under_top_rail(fork(L["fins"][0]))
    pairs = [(fin[k] ^ fin[k + 1]).volume() for k in range(SEGMENTS - 1)]
    say("segments of one fin against each other at the four joints: shared volume %s mm3" % ", ".join("%.4f" % v for v in pairs))
    say("fin foot against the stub: %.4f mm3; fin head against the fork: %.4f mm3; fin top at y %.1f, top comb at y %.1f" % (
        (fin[0] ^ foot).volume(), (fin[-1] ^ head).volume(), union(fin).bounding_box()[4], ZONE_H - COMB_T))
    pulled = fin[1].translate([0, 0.5, 0]); opened = fin[1].translate([0.5, 0, 0]); slid = fin[1].translate([0, 0, 5.0])
    say("joint moved 0.5 along the fin: %.2f mm3 in the way; opened 0.5 sideways: %.2f mm3; slid 5 across the depth: %.4f mm3 (the way it goes together)" % (
        (fin[0] ^ pulled).volume(), (fin[0] ^ opened).volume(), (fin[0] ^ slid).volume()))
    say("segment lengths %.2f x 4 and %.2f; thinnest wall at a joint %.2f (under the groove)" % (JOINT_PITCH + LAP, FIN_LEN - 4 * JOINT_PITCH, LAP_T - RAIL_H - JOINT_FIT))

    say("== fin stance: sideways movement at mid-height under 1 N (5.2 x 69 fin, taper at the top, five segments) ==")
    cases = [("one piece, both ends free to lean (reference)", dict(composite=True, foot="pin")),
             ("as designed, dry, joints tight", dict()),
             ("as designed, dry, every dovetail 0.1 loose", dict(play=0.1)),
             ("four inner joints glued, stub dry and tight", dict(glued_inner=True)),
             ("four inner joints glued, stub 0.1 loose", dict(glued_inner=True, play=0.1)),
             ("glued, wood-fill at E 2500", dict(glued_inner=True, print_e=2500.0)),
             ("glued, but the stub snapped off (foot free to lean)", dict(glued_inner=True, foot="pin"))]
    stance = {}
    for label, kw in cases:
        r = fin_stance(depth=tapered_depth, **kw); stance[label] = r
        say("  %-52s elastic %5.2f + slack %5.2f = %5.2f mm" % (label, r["elastic"], r["slack"], r["total"]))
    r = stance["four inner joints glued, stub dry and tight"]
    say("  moment at the foot %.0f N mm per N of touch: %.1f N/mm2 at the stub's root, across its layer lines" % (r["foot_moment"], r["stub_stress"]))

    say("== grip ==")
    made["presa-presa"] = grip_body(); kit.check_part("presa-presa", made["presa-presa"])
    made["presa-rullo"] = roller(); kit.check_part("presa-rullo", made["presa-rullo"])
    g = grip_numbers()
    say("smallest radius the film meets: %.1f mm (the core itself; the film never leaves it inside the grip)" % g["smallest_radius"])
    say("wedge between hood and core %.1f deg: the roller locks if friction on both its contacts is at least %.3f (assumed %.2f)" % (g["wedge_deg"], g["friction_needed"], FRICTION))
    say("leader inside, lip to roller: %.1f mm (roller home at %.0f deg); thinnest wall %.1f mm; envelope radius %.1f" % (g["leader_inside"], g["seat_phi"], HOOD_T, g["envelope_r"]))
    say("roller presses %.1f N per N of pull; the hood, taken as a flat beam across its layers at 10 N/mm2, gives way at a pull of about %.1f N" % (g["roller_force_per_N"], g["pull_out_N"]))
    say("spare film a spool winds on the bare core before it starts up the ramp behind the hood: %.2f turn = %.0f mm; after that up the ramp and over the hood, %.0f mm in all" % (g["free_turn"], wound_capacity()[0], wound_capacity()[3]))
    say("tightest bend anywhere on the line a strip follows as it winds on: %.2f mm radius" % wound_outline()[1])
    section = grip_section().extrude(1.0)
    seat_phi, seat_r = roller_seat()
    pin = Manifold.cylinder(1.0, ROLLER / 2, ROLLER / 2, 48).translate(list(_polar(seat_r, seat_phi)[0]) + [0])
    say("roller at home against the section: shared %.4f mm3; gap left to the hood %.3f mm" % ((section ^ pin).volume(), channel_gap(seat_phi) - ROLLER - FILM_T))

    say("== hanging strip: fixed upper core, floating lower spool; film E %.0f, %.2f thick, %.1f wide, span %.1f ==" % (FILM_E, FILM_T, FILM_W, SPAN))
    t, speed, accel = door_motion()
    far = HINGE_TO_ZONE + L["strips"][-1]
    say("door: quarter turn in %.1f s, smooth: peak %.2f rad/s and %.2f rad/s2; the far strip is %.0f mm from the hinge: %.1f m/s2 through the door, %.1f m/s2 along it" % (
        DOOR_SECONDS, speed.max(), np.abs(accel).max(), far, np.abs(accel).max() * far / 1000, speed.max() ** 2 * far / 1000))
    qz = FILM_MASS * np.abs(accel).max() * far / 1000; qx = FILM_MASS * speed.max() ** 2 * far / 1000   # N per mm of strip
    say("film weighs %.3f N; its easy bending stiffness is %.0f N mm2, so a curl or a kink is ironed out within about %.0f mm of an end at 0.15 N" % (
        FILM_MASS * G * SPAN, FILM_EI_FLAT, np.sqrt(FILM_EI_FLAT / 0.15)))
    table = {}
    for weight in (0.13, 0.25, 0.5, 1.0):
        row = {}
        for label, twist, lean in (("twisted", np.pi, 0.0), ("flat", 0.0, np.radians(17))):
            lo = hanging(weight, twist, lean, load=(qx, qz)); hi = hanging(weight, twist, lean, load=(qx, qz), edge_stiff=False)
            amp = overshoot(hi["hz"], accel, t)
            row[label] = (lo, hi, amp)
            say("  spool %.2f N, %-7s: steady belly towards a fin %4.1f to %4.1f mm, through the door %4.1f to %4.1f mm; first swing %.1f to %.1f Hz; swing adds x%.2f through the door" % (
                weight, label, lo["x_max"], hi["x_max"], lo["z_max"], hi["z_max"], hi["hz"], lo["hz"], amp))
        table[weight] = row
    say("  (each pair: film stiff in its own plane, then film as a string. Peaks through and along the door do not coincide.)")
    say("  air is not in these figures: face-on in open air at the far strip's peak speed %.1f m/s, drag would be about %.2f N/m against %.3f N/m of inertia; the fins shelter it by an amount I cannot compute" % (
        speed.max() * far / 1000, 0.5 * 1.2 * (speed.max() * far / 1000) ** 2 * 1.2 * FILM_W / 1000, qz * 1000))
    curl = {}
    for radius in (30.0, 60.0, 120.0):
        for weight in (0.13, 0.5, 1.0):
            tw = hanging(weight, np.pi, 0.0, curl_radius=radius); fl = hanging(weight, 0.0, 0.0, curl_radius=radius)
            curl[(radius, weight)] = tw
            say("  curl of %3.0f mm radius, spool %.2f N: twisted strip stands %4.2f mm towards a fin and %4.2f mm through the door off its line; flat strip %.2f mm; couple on each spool %.2f N mm, side force %.4f N; if the spool hung free sideways instead of in a slot the waist would stand off by EI/(R x weight) = %4.1f mm" % (
                radius, weight, tw["x_max"], tw["z_max"], max(fl["x_max"], fl["z_max"]), FILM_EI_FLAT / radius, FILM_EI_FLAT / radius * np.pi / SPAN, FILM_EI_FLAT / radius / weight))
    say("  twist without wrinkling needs a pull of about E h W (pi W / L)^2 / 24 = %.0f N (from memory of the twisted-ribbon papers); no spool weight here comes within a factor of 50" % (
        FILM_E * FILM_T * FILM_W * (np.pi * FILM_W / SPAN) ** 2 / 24))

    say("== against the others' parts ==")
    try:
        sys.path.insert(0, os.path.join(os.path.dirname(HERE), "curva"))
        import curva
        lift = lambda m, dy: m.translate([0, dy, 0])
        cradles = []
        for s in curva.strips():
            (ct, st), (cb, sb) = curva.holders(s)
            cradles += [lift(ct, ZONE_H - curva.ZONE_H - COMB_T), lift(cb, COMB_T)]
        cradles = union(cradles)
        combs = union(bottom + [under_top_rail(c) for c in top])
        fins = union(sum([fin_in_door(x) for x in L["fins"]], []))
        say("curva.py imported (cradles moved %.1f off each rail onto the combs): combs against %d cradles %.4f mm3; reference fins against cradles %.4f mm3" % (
            COMB_T, 2 * len(L["strips"]), (combs ^ cradles).volume(), (fins ^ cradles).volume()))
        say("fins against combs %.4f mm3" % (fins ^ combs).volume())
        spools = union([sp.translate([0, dy, 0]) for s in curva.strips() for (c, sp), dy in zip(curva.holders(s), (ZONE_H - curva.ZONE_H - COMB_T, COMB_T))])
        say("reference fins against Ines's %d spools as curva.py seats them: %.1f mm3 (a cradle is %.1f long in a %.1f bay)" % (
            2 * len(L["strips"]), (fins ^ spools).volume(), curva.CRADLE_LEN, L["pitch"] - FIN_T))
        sys.path.insert(0, os.path.join(os.path.dirname(HERE), "luce"))
        import pinna
        hers = union(pinna.fins_in_place())
        box = hers.bounding_box()
        say("luce/pinna.py imported: Amara's %d fin segments against my combs %.4f mm3; her fins run y %.1f to %.1f (mine %.1f to %.1f); hers against my reference fins differ by %.0f mm3 of %.0f" % (
            len(pinna.fins_in_place()), (hers ^ combs).volume(), box[1], box[4], COMB_T, COMB_T + FIN_LEN, (hers - fins).volume() + (fins - hers).volume(), fins.volume()))
    except Exception as error:                                # Ines is revising curva.py while this runs
        say("curva.py would not import or build (%s: %s): comb against cradles NOT checked" % (type(error).__name__, error))
    return lines, made, {"stance": stance, "hang": table, "curl": curl, "door": (t, speed, accel), "loads": (qx, qz)}


def export(made):
    for stale in os.listdir(HERE):                            # comb STLs from an earlier layout or with earlier angles
        if stale.startswith("presa-pettine84-") and stale[:-4] not in made:
            os.remove(os.path.join(HERE, stale))
    for name, solid in made.items():
        b = solid.bounding_box()
        kit.to_mesh(solid.translate([-(b[0] + b[3]) / 2, -(b[1] + b[4]) / 2, -b[2]])).export(os.path.join(HERE, name + ".stl"))


if __name__ == "__main__":
    lines, made, results = checks()
    export(made)
    sys.path.insert(0, HERE)
    import disegno_parti
    disegno_parti.sheet(os.path.join(HERE, "parti.png"), made, results)
