"""Tortile in a persiana: seven whole strips of 120 film between printed spools, the inner five given a half-twist,
standing in bays between guard fins, in a wood frame set in a window cut through a hollow-core door.
UNTRIED: nobody has twisted a strip of film or printed any of this.

Run:  python3 -I -B saliscendi/striscia/curva/curva.py
Writes curva-culla.stl, curva-rocchetto.stl, curva-proof.stl and curva.png beside this file, and prints the checks.

This file owns the film's shape, the cradle and the spool, and assembles the whole top. It imports, and does not copy:
  ../porta.py        the door, the window, the frame, the zone, the strip count and pitch
  ../presa/parti.py  (Tobias Renko): the combs on the rails, the leader grip on the spool, the hanging-strip mechanics
  ../luce/pinna.py   (Amara Okafor-Lindqvist): the guard fins and the light shares
The last two import this file for the film, so they are imported here inside functions, not at the top.

Zone coordinates, as you face the door: x to the right from the inner face of the frame's left side, y up from the top
of the frame's bottom rail, z towards you from the middle of the door's thickness (the frame's faces are at +19 and -19).
Parts are modelled as they print: X along the film's width, Y the frame's depth, Z up from the bed.
"""
import os, sys
sys.dont_write_bytecode = True
from functools import lru_cache
import numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from matplotlib.patches import Polygon, Rectangle
from manifold3d import Manifold, CrossSection, OpType

HERE = os.path.dirname(os.path.abspath(__file__))
STRISCIA = os.path.dirname(HERE)
SALISCENDI = os.path.dirname(STRISCIA)
sys.path[:0] = [STRISCIA, SALISCENDI, os.path.join(os.path.dirname(SALISCENDI), "corredo"), os.path.join(STRISCIA, "presa"), os.path.join(STRISCIA, "luce"), HERE]
import kit, porta
from saliscendi import poly


def partners():
    """Tobias's and Amara's modules. Imported late because each imports this one."""
    import parti, pinna
    return parti, pinna


# --- The film (BRIEF.md) --------------------------------------------------------------------------
FILM_W = 61.7                  # widest strip
FILM_SHORT, FILM_LONG = 790.0, 850.0
FILM_T = 0.13                  # base plus emulsion; used to draw the film and for the strain estimate
FRAMES = 12                    # 6x6 pictures on a roll

# --- The zone (../porta.py) -----------------------------------------------------------------------
ZONE_W, ZONE_H = porta.ZONE_W, porta.ZONE_H     # 594 x 826.5 inside the frame
HALF_DEEP = porta.HALF_DEEP                # 19: the frame's faces; the door's own faces are 1.5 further in
COMB_T = 4.0                   # Tobias's comb is a plate this thick on each rail; everything of mine stands on it

# --- The composition ------------------------------------------------------------------------------
STRIPS, PITCH = porta.STRIPS, porta.PITCH       # seven strips, 84 apart; a fin stands on every line between
DIAL = 11.0                    # the most a cradle is turned: spool, hood and cheeks then stay inside the frame's depth
TOP_LEAD = DIAL                # (round 1 had a separate, smaller limit at the top; one figure now serves both rails)
TWIST = 180.0                  # the half-twist of the inner strips

# --- The weight: one steel bolt down the middle of every spool ------------------------------------
BOLT_D, BOLT_LEN = 9.525, 63.5       # a 3/8 in.-16 x 2-1/2 in. hex bolt
HEAD_AF, HEAD_H = 14.29, 5.95        # its head: 9/16 in. across the flats, 15/64 in. high
STEEL = 7.85e-3                      # g per mm3
PRINT_DENSITY = 1.24e-3              # g per mm3, PLA; the print is a fifth of the spool's weight, so the filament hardly matters
BORE, BORE_GRIP, GRIP_LEN = 9.9, 8.9, 12.0   # clearance bore; the last GRIP_LEN is tighter and the bolt cuts its own thread there

# --- The spool (rocchetto): Tobias's grip body, my journal and bore -------------------------------
HEX = HEAD_AF                  # the printed journal is a hexagon the size of the bolt's head
HEX_R = HEX / np.sqrt(3)       # its corner radius: 8.25, the same as the head's
JOURNAL = 4.1                  # journal length: in the thin cheek
FILM_E = 7.25                  # the film leaves a core tangentially, this far from its axis (core 7.0, plus wound leader)
FILM_E_HOOD = 12.65            # and this far when a long strip's last turn lies over the hood (12.4, plus wound leader)

# --- The cradle (culla) ---------------------------------------------------------------------------
CRADLE_LEN = 76.6              # round 1's length; Tobias's limit, there is under 0.5 mm beside a fin when it is turned
CHEEK_A, CHEEK_B = 6.3, 4.2    # cheek that takes the bolt's head, cheek that takes the printed journal
GAP = CRADLE_LEN - CHEEK_A - CHEEK_B     # between the cheeks: 66.1, the 65.6 grip body plus 0.5
C_OFF = (CHEEK_A - CHEEK_B) / 2          # so the film's centre line is 1.05 off the cradle's pivot, towards the thin cheek
CHEEK_T, FOOT_T = (CHEEK_A + CHEEK_B) / 2, 0.0   # names the other two modules read: mean cheek, and no foot disc any more
CHEEK_HALF = 11.5              # half a cheek's extent in the frame's depth
ARRIS = (0.8, 4.5)             # the cheeks' outer upright corners are cut back: along the cradle, across it
BASE_T, BASE_W = 4.0, 14.0     # the bar on the comb; Tobias's four pegs bear on its 14 mm width
SCREW = 4.2                    # the one screw: through the bar and the comb into the rail
FLOAT_LO, TRAVEL = 20.0, 9.5   # journal centre above the comb at the bottom of its float, and the float: 5 + 3.8 + 0.7
KEEP = 4.5                     # the mouth is this far above the top of the float (and below the hanging seat)
MOUTH_Z = FLOAT_LO + TRAVEL + KEEP       # 34: height of the entry channel's centre line
HANG_Z = MOUTH_Z + KEEP        # 38.5: where a journal hangs in the hook when the cradle is under the top rail
FLOAT_MID = FLOAT_LO + TRAVEL / 2
MOUTH = HEX_R + 0.4            # half height of the entry channel: head or hexagon passes at any turn
SLOT_A, SLOT_B = HEX_R + 0.2, HEX / 2 + 0.2   # half width of the slot: the head may sit at any turn; the hexagon cannot turn

Y_TOP = ZONE_H - COMB_T - HANG_Z         # where the film leaves the upper core: 784.0
Y_BOTTOM = COMB_T + FLOAT_MID            # and the lower one in the middle of its float: 28.75
SPAN = Y_TOP - Y_BOTTOM                  # 755.25

WOOD, PRINT, FILM, CANVAS, LIGHT = [np.array(c) for c in ((0.36, 0.19, 0.08), (0.20, 0.12, 0.07), (0.86, 0.48, 0.12), (0.90, 0.87, 0.79), (1.0, 0.97, 0.86))]   # the colours rami/comune.py uses
PALE, STEELY = np.array([0.90, 0.86, 0.76]), np.array([0.62, 0.64, 0.67])
VENEER, PINE, TRIM = np.array([0.70, 0.52, 0.33]), np.array([0.86, 0.74, 0.54]), np.array([0.78, 0.63, 0.42])   # unfinished slab, frame lumber, lattice


# --- Printed parts --------------------------------------------------------------------------------
def hexagon(angle=0.0):
    """The journal's section; angle is the direction one flat faces."""
    return CrossSection.circle(HEX_R, 6).rotate(30 + angle)


@lru_cache(None)
def spool():
    """Prints standing on the flange the bolt's head will bear on: Tobias's grip (flange, core, hood and ramp), then
    the hexagonal journal. The bolt goes up a bore from below and is the other journal, the axle and the weight.
    Nothing is printed over air: the channel under the hood is open at the top, and the journal grows out of the round
    core at 45 degrees, over the channel too. A flat of the journal faces the channel's back, where the roller is
    dropped in; a corner stands over the roller's seat, so a roller that has rolled home cannot fall out of the top."""
    parti, _ = partners()
    top = spool_facts()["body_len"]
    journal = hexagon(parti.HOOD_ARC).extrude(JOURNAL + 0.01) ^ Manifold.cylinder(JOURNAL + 0.01, parti.ANVIL_R, parti.ANVIL_R + JOURNAL, 180)
    free = BOLT_LEN - GRIP_LEN
    bore = (Manifold.cylinder(free + 1, BORE / 2, BORE / 2, 48).translate([0, 0, -1])
            + Manifold.cylinder(0.51, BORE / 2, BORE_GRIP / 2, 48).translate([0, 0, free - 0.01])
            + Manifold.cylinder(GRIP_LEN, BORE_GRIP / 2, BORE_GRIP / 2, 48).translate([0, 0, free + 0.49])
            + Manifold.cylinder(BORE_GRIP / 2, BORE_GRIP / 2, 0.01, 48).translate([0, 0, BOLT_LEN + 0.49]))  # a 45 degree roof prints without support
    return parti.grip_body(parti.CORE_LEN) + journal.translate([0, 0, top - 0.01]) - bore


def spool_facts():
    parti, _ = partners()
    return {"body_len": parti.CORE_LEN + 2 * parti.FLANGE_T, "roll_step": (-parti.HOOD_ARC - 180) % 60}


@lru_cache(None)
def bolt(round_head=False):
    """The steel bolt in the spool's print axes. round_head: the head as the cylinder it sweeps at any turn."""
    head = Manifold.cylinder(HEAD_H, HEX_R, HEX_R, 48) if round_head else hexagon().extrude(HEAD_H)
    return head.translate([0, 0, -HEAD_H]) + Manifold.cylinder(BOLT_LEN, BOLT_D / 2, BOLT_D / 2, 32)


def slot_outline(half, round_head):
    """The slot in a cheek as (Y, Z) from the comb: a long pocket where a journal floats, a channel in from the front
    above it, and a pointed hook above that where a journal hangs when the cradle is upside down under the top rail."""
    reach = HEX_R * np.sqrt(2) if round_head else HEX / 2 + HEX_R / 2      # a round head or a hexagon, corner up, under a 45 degree roof
    peak = HANG_Z + reach + 0.1
    floor = FLOAT_LO - HEX_R - 0.1
    front = CHEEK_HALF + 0.01
    tip_y = (peak - (MOUTH_Z + MOUTH) + half) / 2                         # where the hook's roof meets the channel's roof
    return [(front, MOUTH_Z - MOUTH), (half, MOUTH_Z - MOUTH), (half, floor), (-half, floor), (-half, peak - half), (0, peak),
            (tip_y, peak - tip_y), (front, peak - tip_y + front - tip_y)]


CRADLE_H = HANG_Z + HEX_R * np.sqrt(2) + 0.1 + 3.5       # top of the cheeks: 3.5 over the higher hook


@lru_cache(None)
def cradle():
    """Prints bar down. Tobias's four pegs set its angle on the comb; one screw holds it there."""
    def cheek(x0, thick, half, round_head):
        profile = poly([(-CHEEK_HALF, 0), (CHEEK_HALF, 0), (CHEEK_HALF, CRADLE_H), (-CHEEK_HALF, CRADLE_H)]) - poly(slot_outline(half, round_head))
        return profile.extrude(thick).transform([[0, 0, 1, x0], [1, 0, 0, 0], [0, 1, 0, 0]])   # (Y, Z, along) -> (X, Y, Z)
    end, (ax, ay) = CRADLE_LEN / 2, ARRIS
    plan = poly([(-end, -CHEEK_HALF + ay), (-end + ax, -CHEEK_HALF), (end - ax, -CHEEK_HALF), (end, -CHEEK_HALF + ay),
                 (end, CHEEK_HALF - ay), (end - ax, CHEEK_HALF), (-end + ax, CHEEK_HALF), (-end, CHEEK_HALF - ay)]).extrude(CRADLE_H)
    cheeks = (cheek(-end, CHEEK_A, SLOT_A, True) + cheek(end - CHEEK_B, CHEEK_B, SLOT_B, False)) ^ plan
    return kit.slab(CRADLE_LEN, BASE_W, BASE_T) + cheeks - Manifold.cylinder(BASE_T + 2, SCREW / 2, SCREW / 2, 32).translate([0, 0, -1])


TIE_FOOT, TIE_NECK = 2.4, 0.8  # a tie under each hook's nose: this long on the mouth's floor, this thick where it meets the nose


@lru_cache(None)
def ties():
    """The lip between a hook and the mouth hangs down from the top of the cheek, so on the bed its first layer would be
    laid in mid-air. Whichever way up the cradle prints, one of its two lips (hook or float) points down: it is what the
    journal has to be lifted over. So each lip is printed on a thin tie standing on the mouth's floor, as wide as its
    cheek, to be snipped out with flush cutters before the cradle is used. The cradle that the checks seat a spool in
    is cradle(), without the ties; the STL is cradle_print(), with them."""
    out = Manifold()
    for x0, thick, half, round_head in ((-CRADLE_LEN / 2, CHEEK_A, SLOT_A, True), (CRADLE_LEN / 2 - CHEEK_B, CHEEK_B, SLOT_B, False)):
        tip_y, tip_z = slot_outline(half, round_head)[6]
        top = tip_z + TIE_NECK / 2                       # the nose is TIE_NECK wide here: its sides are at 45 degrees
        foot = poly([(half, MOUTH_Z - MOUTH - 0.01), (half + TIE_FOOT, MOUTH_Z - MOUTH - 0.01), (half + TIE_FOOT, MOUTH_Z - MOUTH + 0.01), (half, MOUTH_Z - MOUTH + 0.01)])
        neck = poly([(tip_y - TIE_NECK / 2, top - 0.01), (tip_y + TIE_NECK / 2, top - 0.01), (tip_y + TIE_NECK / 2, top), (tip_y - TIE_NECK / 2, top)])
        out += CrossSection.batch_hull([foot, neck]).extrude(thick).transform([[0, 0, 1, x0], [1, 0, 0, 0], [0, 1, 0, 0]])
    plan = kit.slab(CRADLE_LEN - 2 * ARRIS[0], 2 * CHEEK_HALF, CRADLE_H)      # keep the ties inside the cut-back corners
    return out ^ plan


@lru_cache(None)
def cradle_print():
    return cradle() + ties()


def floating_islands(solid, layer, first=None):
    """Slice a part as the printer will and return [(z, area, bounds)] for every island of a layer that has no plastic
    under it: none of the layer below, grown by one layer height, touches it. check_part cannot see these."""
    from shapely.geometry import Polygon as Ring
    from shapely.ops import unary_union
    def islands(z):
        rings = [Ring(r) for r in solid.slice(z).to_polygons() if len(r) > 2]
        shape = unary_union([r for r in rings if r.exterior.is_ccw]).difference(unary_union([r for r in rings if not r.exterior.is_ccw]))
        return [g for g in getattr(shape, "geoms", [shape]) if g.area > 1e-6]
    lo, hi = solid.bounding_box()[2], solid.bounding_box()[5]
    found, below = [], None
    for z in np.arange(lo + (layer / 2 if first is None else first), hi, layer):
        here = islands(z)
        if below is not None:
            under = unary_union(below).buffer(layer)
            found += [(round(float(z - lo), 3), g.area, g.bounds) for g in here if not g.intersects(under)]
        below = here
    return found


def roll_for(wrap_steps):
    """Turn of the spool about its own axis when it is seated with this many 60 degree steps of leader wound on."""
    return 180.0 + spool_facts()["roll_step"] + 60.0 * wrap_steps


WRAP_DRAWN = 2                 # steps of wrap in the pictures and clash checks: 2 is 157 degrees, about an 815 mm strip


def in_cradle(solid, z, y=0.0, wrap_steps=WRAP_DRAWN):
    """A spool-frame solid (spool, bolt, roller) lying in a cradle, in the cradle's print coordinates, journals at (y, z)."""
    return solid.rotate([0, 0, roll_for(wrap_steps)]).transform([[0, 0, 1, -CRADLE_LEN / 2 + CHEEK_A + 0.25], [1, 0, 0, y], [0, 1, 0, z]])


@lru_cache(None)
def roller_home():
    """Tobias's loose roller, standing where it bites, in the spool's print axes (for pictures and clashes)."""
    parti, _ = partners()
    phi, r = parti.roller_seat()
    a = np.radians(phi)
    return Manifold.cylinder(parti.CORE_LEN - 0.8, parti.ROLLER / 2, parti.ROLLER / 2, 24).translate([r * np.cos(a), r * np.sin(a), parti.FLANGE_T + 0.4])


# --- Placing things on the door -------------------------------------------------------------------
def spin(x, degrees):
    """Turn about the vertical line at x. Positive brings the right-hand edge towards you."""
    c, s = np.cos(np.radians(degrees)), np.sin(np.radians(degrees))
    return np.array([[c, 0, -s, x], [0, 1, 0, 0], [s, 0, c, 0], [0, 0, 0, 1]])


def hang(off):
    """Print coordinates -> hanging `off` below the top rail, mouth to the front."""
    return np.array([[1, 0, 0, 0], [0, 0, -1, ZONE_H - off], [0, 1, 0, 0], [0, 0, 0, 1.0]])


def stand(off):
    """Print coordinates -> standing `off` above the mid rail."""
    return np.array([[1, 0, 0, 0], [0, 0, 1, off], [0, -1, 0, 0], [0, 0, 0, 1.0]])


def front_mouth(angle):
    """The turn of a standing cradle whose film is at this angle, chosen so its mouth faces the front like the top one's."""
    return angle if np.cos(np.radians(angle)) < 0 else angle + 180


def strips():
    """Each strip: x, the film's angle at the top and bottom, and the turn of its two cradles (which the combs print).
    The outer two only lean: no fin stands between them and the frame's sides, so they must stay inside the frame.
    The inner ones make a half-twist, mirrored about the middle, and their cradles' angles move the edge-on 'waist'
    up towards the middle of the door: an arch of light. Every angle left of the middle is minus its partner's on the
    right, so the left-hand comb of a rail is the right-hand one mirrored."""
    out = []
    for i in range(STRIPS):
        x, k = porta.strip_x()[i], i - STRIPS // 2
        hand = 1.0 if k >= 0 else -1.0
        if abs(k) == STRIPS // 2:
            top, bottom = -hand * DIAL, hand * DIAL
        else:
            lead = DIAL * np.cos(np.pi * k / 3)
            top, bottom = hand * lead, hand * (TWIST + lead)
        out.append({"x": x, "top": top, "bottom": bottom, "seat_top": top, "seat_bottom": front_mouth(bottom)})
    return out


def strips_flat():
    """The same door, same combs and cradles, with no strip given its half turn: what the owner has if the twist fails."""
    return [dict(s, bottom=(s["seat_bottom"] + 90) % 180 - 90) for s in strips()]


def seats(s, on_comb=True, float_at=FLOAT_MID):
    """The two cradle placements of a strip: (matrix, journal height in the cradle), top then bottom."""
    off = COMB_T if on_comb else 0.0
    return [(spin(s["x"], s.get("seat_top", s["top"])) @ hang(off), HANG_Z), (spin(s["x"], s.get("seat_bottom", front_mouth(s["bottom"]))) @ stand(off), float_at)]


def placed(s, on_comb=True, float_at=FLOAT_MID):
    """Cradle, spool, bolt and roller at the top and at the bottom of one strip, on the door: a list of two dicts."""
    out = []
    for m, z in seats(s, on_comb, float_at):
        put = lambda solid: solid.transform(m[:3])
        out.append({"cradle": put(cradle()), "spool": put(in_cradle(spool(), z)), "bolt": put(in_cradle(bolt(), z)), "roller": put(in_cradle(roller_home(), z))})
    return out


def holders(s):
    """Round 1's name and datum, kept for presa/parti.py and luce/pinna.py: (cradle, spool) top and bottom, standing on
    the bare rails. Tobias's check lifts them onto his combs itself. The merged door uses placed()."""
    return [(p["cradle"], p["spool"]) for p in placed(s, on_comb=False)]


def film_ends(s, float_at=FLOAT_MID, leave=(FILM_E, FILM_E)):
    """Where the film leaves each spool: (y, angle in degrees, offset along the film's width, offset off its face).
    leave: how far from each spool's axis it leaves, top then bottom (FILM_E off the core, FILM_E_HOOD off the hood)."""
    ends = []
    for (m, z), angle, e in zip(seats(s, True, float_at), (s["top"], s["bottom"]), leave):
        p = (m @ np.array([C_OFF, -e, z, 1.0]))[:3] - np.array([s["x"], 0, 0])           # the tangent point, at the film's middle
        a = np.radians(angle)
        ends.append((p[1], angle, p[0] * np.cos(a) + p[2] * np.sin(a), -p[0] * np.sin(a) + p[2] * np.cos(a)))
    return ends


def ribbon(s, y0=None, y1=None, across=9, step=6.0, width=FILM_W, float_at=FLOAT_MID, leave=(FILM_E, FILM_E)):
    """Points on the film as a grid [along, across, xyz]: a uniform twist between the two cores. This is the ideal
    shape, drawn; real film will not take it exactly (see the notes)."""
    (yt, at, ct, et), (yb, ab, cb, eb) = film_ends(s, float_at, leave)
    y0, y1 = yb if y0 is None else max(y0, yb), yt if y1 is None else min(y1, yt)
    ys = np.linspace(y0, y1, max(2, int((y1 - y0) / step) + 1))
    t = ((yt - ys) / (yt - yb))[:, None]
    phi, c, e = np.radians(at + (ab - at) * t), ct + (cb - ct) * t, et + (eb - et) * t
    u = np.linspace(-width / 2, width / 2, across)[None, :] + c
    return np.stack([s["x"] + u * np.cos(phi) - e * np.sin(phi), ys[:, None] + 0 * u, u * np.sin(phi) + e * np.cos(phi)], axis=2)


def ribbon_solid(s, float_at=FLOAT_MID, leave=(FILM_E, FILM_E)):
    """The film as a thin solid, for the clash checks."""
    g = ribbon(s, across=2, step=3.0, float_at=float_at, leave=leave)
    n = np.cross(g[:, 1] - g[:, 0], np.gradient(g[:, 0], axis=0)); n /= np.linalg.norm(n, axis=1)[:, None]
    ring = np.concatenate([g + n[:, None] * FILM_T / 2, g - n[:, None] * FILM_T / 2], axis=1)           # four corners per station
    return Manifold.batch_boolean([Manifold.hull_points(np.vstack([ring[i], ring[i + 1]])) for i in range(len(ring) - 1)], OpType.Add)


def comb_angles():
    """The cradle angles the combs must print, strip 1 first: (top rail, mid rail). A bar looks the same turned half round."""
    fold = lambda a: (a + 90) % 180 - 90
    return [fold(s["seat_top"]) for s in strips()], [fold(s["seat_bottom"]) for s in strips()]


@lru_cache(None)
def combs():
    """Tobias's comb segments, built from his module with this file's angles and placed: (top rail's, bottom rail's)."""
    parti, _ = partners()
    top, bottom = comb_angles()
    layout = parti.layout_84()
    return ([parti.under_top_rail(c) for c in parti.rail_combs(layout, "fork", top, top=True)], parti.rail_combs(layout, "stub", bottom))


@lru_cache(None)
def fins():
    """Amara's fin segments, in place."""
    return partners()[1].fins_in_place()


def frame_boxes():
    """The door in zone coordinates, from porta.py: (lo, hi, colour, kind)."""
    colour = {"slab": VENEER, "frame": PINE, "trim": TRIM}
    return [(lo, hi, colour[kind], kind) for lo, hi, kind in porta.boxes()]


def union(solids):
    return Manifold.batch_boolean(list(solids), OpType.Add)


# --- Checks ---------------------------------------------------------------------------------------
def nearest_to_fins(s, float_at=FLOAT_MID, leave=(FILM_E, FILM_E)):
    """How near the drawn film of one strip comes to the face of a fin beside it, where the fin is deep enough to be met."""
    _, pinna = partners()
    g = ribbon(s, across=41, step=1.0, float_at=float_at, leave=leave)
    reach = pinna.fin_half_depth(g[:, :, 1])
    low, high = pinna.fin_span()
    beside = (np.abs(g[:, :, 2]) <= reach) & (g[:, :, 1] >= low) & (g[:, :, 1] <= high)
    return min(float((np.abs(g[:, :, 0] - fx) - pinna.FIN / 2)[beside].min()) for fx in pinna.fin_positions() if abs(fx - s["x"]) < PITCH)


def spool_weight():
    """(newtons, grams of steel, grams of print): the bolt, the spool and its roller."""
    parti, _ = partners()
    steel = (0.93 * np.pi * (BOLT_D / 2) ** 2 * BOLT_LEN + np.sqrt(3) / 2 * HEAD_AF ** 2 * HEAD_H) * STEEL       # 7 % off the shank for its thread
    printed = (spool().volume() + parti.roller().volume()) * PRINT_DENSITY
    return (steel + printed) * 9.81e-3, steel, printed


def wound_on(length):
    """Film each spool must wind on for a strip of this length, and what the last of it lies on."""
    parti, _ = partners()
    core, ramp, nose, hood = parti.wound_capacity()
    need = (length - SPAN) / 2 - parti.grip_numbers()["leader_inside"]
    where = "the bare core" if need <= core else "the ramp behind the hood" if need <= ramp else "the rounding at the hood's back" if need <= nose else "the hood's arc" if need <= hood else "MORE THAN THE SPOOL TAKES"
    return need, where


def comb_shapes():
    """Tobias's segments as the assembly builds them, grouped into distinct prints: [(name, solid as printed, count)]."""
    parti, _ = partners()
    top, bottom = comb_angles()
    layout, out = parti.layout_84(), []
    for rail, row in (("piede", parti.rail_combs(layout, "stub", bottom)), ("testa", parti.rail_combs(layout, "fork", top, top=True))):
        kinds = []
        for name, solid in zip(layout["names"], row):
            match = next((k for k in kinds if parti.same_shape(k[1], solid) or parti.is_mirror(k[1], solid)), None)
            if match:
                match[2] += 1
            else:
                kinds.append(["presa-pettine84-%s-%s.stl" % (rail, name), solid, 1])
        out += kinds
    return out


def checks(parts):
    parti, pinna = partners()
    print("=== UNTRIED: no film has been twisted and nothing here has been printed. Every figure below is computed from drawn shapes. ===")
    print("--- kit.check_part, the test parts in print orientation (grams are for PETG density) ---")
    for name, solid in parts.items():
        kit.check_part("curva-" + name, solid)
    kit.check_part("presa-rullo", parti.roller())
    print("  (the roller's figure is the underside of a 2.6 mm pin lying on its 1 mm flat, as it always was)")
    print("--- layer by layer: islands with no plastic under them (the layer below, grown by one layer height) ---")
    for name, solid in (("curva-culla", parts["culla"]), ("curva-culla without its two ties", cradle()), ("curva-rocchetto", parts["rocchetto"]), ("presa-rullo", parti.roller())):
        for layer in (0.2, 0.3):
            found = floating_islands(solid, layer)
            print("%s at %.1f mm layers: %d floating island%s%s" % (name, layer, len(found), "" if len(found) == 1 else "s", "".join(
                "; z %.2f, %.1f mm2, x %.1f..%.1f, y %.1f..%.1f" % ((z, area) + (b[0], b[2], b[1], b[3])) for z, area, b in found)))
    tie = ties()
    print("the two ties: %.2f cm3 together, each %.1f mm tall, %.1f x cheek on the mouth's floor and %.1f x cheek under the nose; with them in, a spool cannot be seated (%.0f mm3 shared on the way in)" % (
        tie.volume() / 1000, slot_outline(SLOT_A, True)[6][1] - (MOUTH_Z - MOUTH), TIE_FOOT, TIE_NECK,
        kit.clash(tie, in_cradle(spool(), MOUTH_Z, SLOT_A + 1.0) + in_cradle(bolt(True), MOUTH_Z, SLOT_A + 1.0))))

    print("--- the door (porta.py) ---")
    (wx0, wy0, wx1, wy1), (sx0, sy0, sx1, sy1) = porta.window(), porta.slab()
    latch, middle = porta.latch_room()
    print("slab %.0f x %.0f x %.0f; window %.0f x %.0f, %.1f from each side edge, %.0f below the top edge, %.0f above the bottom edge (least allowed from an edge: %.0f)" % (
        porta.SLAB_W, porta.SLAB_H, porta.SLAB_T, porta.WINDOW_W, porta.WINDOW_H, porta.BESIDE, porta.WINDOW_TOP, wy0 - sy0, porta.KEEP_FROM_EDGE))
    print("frame %.0f x %.1f outside, %.0f deep in a %.0f door: %.1f proud of each face; zone inside it %.0f x %.1f; %d strips at %.0f pitch, %d fins" % (
        porta.FRAME_W, porta.FRAME_H, porta.FRAME_DEEP, porta.SLAB_T, porta.PROUD, ZONE_W, ZONE_H, STRIPS, PITCH, len(porta.fin_x())))
    print("window top %.0f below the slab's top, not 300: a knob's bore reaches %.1f mm in from the edge and the window starts at %.1f, so a knob must sit below the trim." % (
        porta.WINDOW_TOP, porta.BACKSET + porta.BORE / 2, porta.BESIDE))
    print("  here a knob's centre can be up to %.0f mm above the door's bottom edge (at 300 it would be %.0f); the middle of the film is %.0f above that edge (at 300: %.0f). MEASURE the strike hole before cutting." % (
        latch, latch - (300 - porta.WINDOW_TOP), middle, middle - (300 - porta.WINDOW_TOP)))
    print("the trim sits on the frame, which is %.1f proud, so it stands %.1f off the door's skin: until that gap is packed (felt, a bead of caulk) the frame can move %.1f mm through the door" % (porta.PROUD, porta.PROUD, porta.PROUD))

    print("--- span ---")
    print("combs %.1f on each rail; film leaves the upper core at y = %.2f and the lower at %.2f in mid float: %.2f between the cores" % (COMB_T, Y_TOP, Y_BOTTOM, SPAN))
    print("  (the upper spool hangs %.1f below its comb because one cradle print has both the hook and the float; the lower floats %.1f to %.1f above its comb)" % (HANG_Z, FLOAT_LO, FLOAT_LO + TRAVEL))

    twisted, flat = strips(), strips_flat()
    sets = (("half-twist", twisted), ("hung flat", flat))
    held = [end for s in twisted for end in placed(s)]
    mine = union([end[k] for end in held for k in ("cradle", "spool", "roller")])
    steel = union([end["bolt"] for end in held])
    top_combs, bottom_combs = combs()
    comb_all, fin_all = union(top_combs + bottom_combs), union(fins())
    wood = union([Manifold.cube(np.subtract(hi, lo)).translate(lo) for lo, hi, _, _ in frame_boxes()])
    over_hood = (FILM_E_HOOD, FILM_E_HOOD)
    print("--- clashes in the whole top (mm3 shared; 0 means clear) ---")
    for label, group in sets:
        for how, leave in (("off the cores", (FILM_E, FILM_E)), ("off the hoods (a long strip)", over_hood)):
            films = [ribbon_solid(s, leave=leave) for s in group]
            print("film, %-10s, leaving %-28s: against cradles, spools, rollers and bolts %.3f; fins %.3f; combs %.3f; door, frame and trim %.3f; the next strip %.3f" % (
                label, how, max(kit.clash(f, mine + steel) for f in films), max(kit.clash(f, fin_all) for f in films), max(kit.clash(f, comb_all) for f in films),
                max(kit.clash(f, wood) for f in films), max(kit.clash(a, b) for a, b in zip(films, films[1:]))))
    print("my cradles, spools and rollers: against the fins %.3f; against the combs %.3f; against door, frame and trim %.3f; bolts against all of those %.3f" % (
        kit.clash(mine, fin_all), kit.clash(mine, comb_all), kit.clash(mine, wood), kit.clash(steel, fin_all + comb_all + wood)))
    print("Tobias's combs against Amara's fins %.3f; combs and fins against door, frame and trim %.3f; comb segments against each other %.3f" % (
        kit.clash(comb_all, fin_all), kit.clash(comb_all + fin_all, wood), max(kit.clash(a, b) for row in (top_combs, bottom_combs) for a, b in zip(row, row[1:]))))
    middle_strip = twisted[STRIPS // 2]
    turned = cradle().rotate([0, 0, 3.0]).transform((spin(middle_strip["x"], middle_strip["seat_bottom"]) @ stand(COMB_T))[:3])
    print("a cradle turned 3 degrees off its printed angle shares %.1f mm3 with the comb's pegs: the pegs set the angle" % kit.clash(turned, comb_all))
    for label, group in sets:
        near = [nearest_to_fins(s) for s in group]
        print("film to fin face, %-10s, strips 1 to %d: %s mm; least %.1f" % (label, STRIPS, " ".join("%.1f" % v for v in near), min(near)))
    clearance = min(min(nearest_to_fins(s), nearest_to_fins(s, leave=over_hood)) for s in twisted)
    print("the same with the film leaving the hoods: least %.1f" % min(nearest_to_fins(s, leave=over_hood) for s in twisted))
    for label, at in (("bottom", FLOAT_LO), ("top", FLOAT_LO + TRAVEL)):
        print("lower spools at the %s of their float: film against fins %.3f mm3, least distance %.1f mm" % (
            label, max(kit.clash(ribbon_solid(s, at), fin_all) for s in twisted), min(nearest_to_fins(s, at) for s in twisted)))

    print("--- the spool in its cradle ---")
    loose = lambda z, y=0.0, w=WRAP_DRAWN: in_cradle(spool(), z, y, w) + in_cradle(bolt(True), z, y, w) + in_cradle(roller_home(), z, y, w)
    floats = np.linspace(FLOAT_LO, FLOAT_LO + TRAVEL, 5)
    print("floating, anywhere in %.1f mm of travel, at each of the six ways it can be seated: worst clash with the cradle %.3f mm3" % (
        TRAVEL, max(kit.clash(cradle(), loose(z, 0.0, w)) for z in floats for w in range(6))))
    print("hanging in the hook, each of the six ways: %.3f mm3" % max(kit.clash(cradle(), loose(HANG_Z, 0.0, w)) for w in range(6)))
    way = lambda a, b: [tuple(np.add(a, np.subtract(b, a) * t)) for t in np.linspace(0, 1, 12)]
    for label, seat in (("hook", HANG_Z), ("float", FLOAT_LO)):
        worst = max(kit.clash(cradle(), loose(z, y, w)) for w in range(6) for y, z in way((0, seat), (0, MOUTH_Z)) + way((0, MOUTH_Z), (CHEEK_HALF + HEX_R + 2, MOUTH_Z)))
        print("out of the %s: %.1f mm to the mouth's height, then out through the front, each of the six ways: worst clash %.3f mm3" % (label, abs(seat - MOUTH_Z), worst))
    print("pushed straight out of the float without lifting: shares %.1f mm3 with the cheeks after 2 mm; out of the hook: %.1f mm3" % (
        min(kit.clash(cradle(), loose(z, 2.0)) for z in floats), kit.clash(cradle(), loose(HANG_Z, 2.0))))
    print("travel %.1f mm = 5.0 (the lead's) + 3.8 (half a 60 degree seating step on the core) + %.1f; sideways play of the journals in their slots %.1f mm (hexagon) and %.1f mm (bolt head)" % (
        TRAVEL, TRAVEL - 8.8, 2 * (SLOT_B - HEX / 2), 2 * (SLOT_A - HEX / 2)))

    print("--- depth ---")
    b = (mine + steel).bounding_box()
    worst = 0.0
    for w in range(6):
        for s in twisted:
            for m, z in seats(s):
                box = in_cradle(spool(), z, 0.0, w).transform(m[:3]).bounding_box()
                worst = max(worst, abs(box[2]), abs(box[5]))
    door_face = porta.SLAB_T / 2
    print("my printed parts and bolts reach z = %.2f to %.2f as drawn, and %.2f at the worst of the six seatings; the frame's faces are at +-%.1f, the door's at +-%.1f" % (b[2], b[5], worst, HALF_DEEP, door_face))
    print("a fin is %.1f deep: %.1f proud of the frame, %.1f proud of the door's face; the trim is %.2f proud of the door's face" % (
        pinna.FIN_DEEP, pinna.FIN_DEEP / 2 - HALF_DEEP, pinna.FIN_DEEP / 2 - door_face, porta.PROUD + porta.LATTICE_T))
    for i, s in enumerate(twisted):
        g = ribbon(s, step=1.0)
        reach = np.abs(g[:, :, 2]).max(axis=1)
        proud = reach > HALF_DEEP
        if proud.any():
            ys = g[proud, 0, 1]
            print("strip %d: film stands %.1f mm proud of the frame (%.1f of the door's face) between y = %.0f and %.0f; the fins beside it stand %.1f mm further out than the film at their closest" % (
                i + 1, reach.max() - HALF_DEEP, reach.max() - door_face, ys.min(), ys.max(), float((pinna.fin_half_depth(g[:, 0, 1]) - reach)[proud].min())))
        else:
            print("strip %d: film stays inside the frame (reaches %.1f of %.1f); nearest side of the frame %.1f mm" % (i + 1, reach.max(), HALF_DEEP, min(g[:, :, 0].min(), ZONE_W - g[:, :, 0].max())))

    print("--- lengths and radii ---")
    grip = parti.grip_numbers()
    inside = grip["leader_inside"]
    core, ramp, nose, hood = parti.wound_capacity()
    newtons, steel_g, print_g = spool_weight()
    for length in (FILM_SHORT, 820.0, FILM_LONG):
        need, where = wound_on(length)
        print("a %d mm strip: %.1f between the cores, %.1f under each hood, %.1f wound on each spool: its last turn lies on %s" % (length, SPAN, inside, need, where))
    print("a spool winds %.1f mm on its bare core, %.1f to the top of the ramp, %.1f round the rounding, %.1f on the hood's arc to %.0f degrees short of the lip: strips from %.0f to %.0f mm" % (
        core, ramp, nose, hood, parti.LIP_KEEP, SPAN + 2 * inside, SPAN + 2 * inside + 2 * hood))
    print("tightest bend on the whole of that line, measured on the printed section: %.2f mm radius (core %.1f, rounding %.1f, hood %.1f; the ramp is flat). Leader only; the pictures are wrapped on nothing." % (
        parti.wound_outline()[1], parti.ANVIL_R, parti.NOSE_R, parti.HOOD_R))
    print("seating steps: every 60 degrees = %.1f mm of film on the core or the rounding, %.1f on the hood's arc (only strips over %.0f mm get that far); the float takes up the rest" % (
        np.pi / 3 * FILM_E, np.pi / 3 * FILM_E_HOOD, SPAN + 2 * inside + 2 * nose))
    rate = np.radians(TWIST) / SPAN
    g = ribbon(twisted[STRIPS // 2], step=0.5)
    run = lambda line: float(np.linalg.norm(np.diff(line, axis=0), axis=1).sum())
    print("half-twist drawn as a helicoid: centre line %.2f mm, edges %.2f and %.2f mm (up to %.2f %% longer). Film does not stretch like that." % (run(g[:, 4]), run(g[:, 0]), run(g[:, -1]), 100 * (max(run(g[:, 0]), run(g[:, -1])) / run(g[:, 4]) - 1)))
    print("  held as a helicoid with no pull: edge strain +%.2f %%, centre -%.2f %%, cores %.1f mm closer. It will wrinkle or facet; the owner judges their film will not crease or keep the twist. Not tested." % (
        100 * rate ** 2 * FILM_W ** 2 / 12, 100 * rate ** 2 * FILM_W ** 2 / 24, rate ** 2 * FILM_W ** 2 / 24 * SPAN))
    for i in range(1, STRIPS - 1):
        s = twisted[i]
        t = np.linspace(0, 1, 2001)
        narrow = np.abs(np.cos(np.radians(s["top"] + (s["bottom"] - s["top"]) * t))) < 0.5
        frames = sorted(set(int(f) + 1 for f in np.floor(t[narrow] * FRAMES) if np.mean(narrow[(t >= np.floor(f) / FRAMES) & (t < (np.floor(f) + 1) / FRAMES)]) > 0.5))
        print("strip %d: under half width square on over %.0f %% of its length, y = %.0f to %.0f: frames %s of %d counted from the top, if the frames were evenly spaced (they are not)" % (
            i + 1, 100 * narrow.mean(), Y_TOP - t[narrow].max() * SPAN, Y_TOP - t[narrow].min() * SPAN, ", ".join(map(str, frames)), FRAMES))

    print("--- the weight and the swing (Tobias's parti.hanging: film E %.0f, his span %.1f; the strip furthest from the hinge) ---" % (parti.FILM_E, parti.SPAN))
    print("lower spool: bolt %.0f g (3/8 in.-16 x 2-1/2 in. hex bolt, computed from its size; weigh one) + print %.0f g = %.2f N on the film; %.3f N/mm2 in the film; Tobias's grip pulls out at about %.1f N by his sum" % (
        steel_g, print_g, newtons, newtons / (FILM_W * FILM_T), grip["pull_out_N"]))
    t, speed, accel = parti.door_motion()
    far = parti.HINGE_TO_ZONE + twisted[-1]["x"]
    print("the far strip is %.0f mm from the hinge edge of the slab" % far)
    for seconds in (1.0, 2.0):
        qz = parti.FILM_MASS * np.abs(accel).max() / seconds ** 2 * far / 1000; qx = parti.FILM_MASS * (speed.max() / seconds) ** 2 * far / 1000
        for label, twist, lean in (("half-twist", np.pi, 0.0), ("hung flat", 0.0, np.radians(DIAL))):
            lo = parti.hanging(newtons, twist, lean, load=(qx, qz)); hi = parti.hanging(newtons, twist, lean, load=(qx, qz), edge_stiff=False)
            print("door a quarter turn in %.0f s, %-10s: belly towards a fin %.1f to %.1f mm against %.1f mm of clearance (%s); through the door %.1f to %.1f mm" % (
                seconds, label, lo["x_max"], hi["x_max"], clearance, "inside" if hi["x_max"] < clearance else "inside only if the film keeps some stiffness in its own plane", lo["z_max"], hi["z_max"]))
    print("  (each pair: film stiff in its own plane, then film as a string. The float changes the film's length, not its pull, so the belly is the same at the top and bottom of the travel.)")

    print("--- light: share of the zone between the cores (Amara's pinna.shares, both faces, both senses) ---")
    T, B = pinna.THROUGH, pinna.BACKED
    for label, group, style, do_fins, angles in (("half-twist, no fins", twisted, ("plain",), False, (0,)), ("half-twist, plain fins", twisted, ("plain",), True, (0, 15, 30, 45)),
                                                 ("hung flat, plain fins", flat, ("plain",), True, (0, 15, 30, 45)), ("OPTION, not built: half-twist with Amara's leaves", twisted, ("leaf",), True, (0,))):
        for angle in angles:
            sh = pinna.shares(angle, group, style, do_fins)
            print("%-50s %2d degrees off square: film %5.1f %% (%.1f of it against a fin wall), bare daylight %5.1f %%, fin or frame %5.1f %%" % (
                label, angle, sh[T] + sh[B], sh[B], sh[pinna.BARE], sh[pinna.WALL] + sh[pinna.STILE]))

    print("--- strength across layer lines ---")
    hole = np.pi * max(0.0, BOLT_LEN + 0.49 + BORE_GRIP / 2 - spool_facts()["body_len"]) ** 2
    journal = np.pi * parti.ANVIL_R ** 2 - hole
    core_wall = np.pi * (parti.ANVIL_R ** 2 - (BORE / 2) ** 2)
    moment = newtons * (spool_facts()["body_len"] / 2 + JOURNAL)
    print("spool: printed journal %.0f mm2 at its root (the round core it grows from); core round the bolt %.0f mm2 (wall %.2f mm). Lifted by the printed journal alone, with its bolt: %.0f N mm, %.2f N/mm2 across the layers" % (
        journal, core_wall, parti.ANVIL_R - BORE / 2, moment, moment / (np.pi / 32 * (2 * parti.ANVIL_R) ** 3)))
    print("spool: the hood stands on the ramp along its whole length; from the roller's seat to the ramp is %.1f mm of hood %.1f to %.1f mm thick" % (
        np.radians(parti.HOOD_ARC - grip["seat_phi"]) * (parti.ANVIL_R + parti.BACK_GAP), parti.HOOD_R - parti.ANVIL_R - parti.channel_gap(grip["seat_phi"]), parti.HOOD_T))
    print("cradle: thin cheek %.0f mm2 at its root (%.1f x %.1f), hook walls %.1f and %.1f mm; a journal hanging in the hooks loads them with the film's pull, about %.1f N" % (
        2 * CHEEK_HALF * CHEEK_B, 2 * CHEEK_HALF, CHEEK_B, CHEEK_HALF - SLOT_A, CHEEK_HALF - SLOT_B, 2 * newtons))

    print("--- what the top is made of ---")
    top_a, bottom_a = comb_angles()
    print("cradle angles the combs print (curva.comb_angles): top rail %s; bottom rail %s" % (" ".join("%+.1f" % a for a in top_a), " ".join("%+.1f" % a for a in bottom_a)))
    n_fins = len(pinna.FIN_X)
    rows = [("curva-culla.stl (cradle, same print top and bottom)", "Ines", 2 * STRIPS), ("curva-rocchetto.stl (spool)", "Ines", 2 * STRIPS), ("presa-rullo.stl (grip roller)", "Tobias", 2 * STRIPS)]
    rows += [("%s (comb, %s; %s)" % (name, "bottom rail" if "piede" in name else "top rail", "one as printed, one mirrored in the slicer" if count == 2 else "as printed"), "Tobias", count) for name, _, count in comb_shapes()]
    rows += [("pinna-mezzo.stl (fin segment)", "Amara", n_fins * (pinna.SEGS - 1)), ("pinna-capo.stl (fin head segment)", "Amara", n_fins)]
    for name, who, count in rows:
        print("  %3d  %-88s %s" % (count, name, who))
    print("  %3d  printed pieces in all, from %d STLs" % (sum(r[2] for r in rows), len(rows)))
    segments = len(top_combs) + len(bottom_combs)
    trim_screws = sum(count * int(np.ceil(length / 200.0)) for _, stock, count, length in porta.wood() if "lattice" in stock)
    print("screws: %d through the combs + %d, one through each cradle and its comb = %d small wood screws into the rails; %d long ones for the frame's four corners; about %d through the trim into the frame (one every 200 mm or so)" % (
        2 * segments, 2 * STRIPS, 2 * segments + 2 * STRIPS, 8, trim_screws))
    print("bolts: %d, 3/8 in.-16 x 2-1/2 in. hex, one in each spool. Glue joints: %d (the four inner laps of each of %d fins); a fin's foot and head are dry" % (2 * STRIPS, n_fins * (pinna.SEGS - 1), n_fins))
    print("wood, crosscuts only:")
    for what, stock, count, length in porta.wood():
        print("  %d x %7.1f mm (%s in.)  %-24s %s" % (count, length, ("%.2f" % (length / 25.4)).rstrip("0").rstrip("."), stock, what))
    lattice = sum(count * length for _, stock, count, length in porta.wood() if "lattice" in stock)
    print("  that is one 8 ft 1x2, one 8 ft 2x2 and %d 8 ft lengths of lattice (%.0f mm of it: two lengths each give two sides and one top or bottom, the third the other two)" % (int(np.ceil(lattice / 2438.0)), lattice))
    print("fitting, once: cut the window; screw the frame together; trim on one face; %d comb segments screwed on; %d cradles dropped between their pegs, one screw each; %d bolts turned into %d spools; %d fins glued up and stood on their stubs under their forks; frame into the window; trim on the other face" % (
        segments, 2 * STRIPS, 2 * STRIPS, 2 * STRIPS, n_fins))
    print("loading, per strip, 7 operations (%d for the door): leader under the hood of a spool and a roller dropped in behind it; wind the spare on; hang it in the top cradle; tail under the hood of a second spool, roller in; wind on until it reaches the lower cradle; half a turn about the strip; in through the mouth and let it down" % (7 * STRIPS))


# --- Pictures -------------------------------------------------------------------------------------
def tris_of(solid):
    m = kit.to_mesh(solid)
    return m.vertices[m.faces]


def grid_tris(g):
    a, b, c, d = g[:-1, :-1], g[1:, :-1], g[1:, 1:], g[:-1, 1:]
    return np.concatenate([np.stack([a, b, c], axis=2).reshape(-1, 3, 3), np.stack([a, c, d], axis=2).reshape(-1, 3, 3)])


def box_tris(lo, hi, cell=45.0):
    """A box as small triangles, so a painter's sort does not trip on its big faces."""
    lo, hi, out = np.array(lo, float), np.array(hi, float), []
    for axis in range(3):
        a, b = [i for i in range(3) if i != axis]
        ua, ub = [np.linspace(lo[i], hi[i], max(2, int((hi[i] - lo[i]) / cell) + 2)) for i in (a, b)]
        for level in (lo[axis], hi[axis]):
            p = np.zeros((len(ua), len(ub), 3)); p[:, :, a], p[:, :, b], p[:, :, axis] = ua[:, None], ub[None, :], level
            out.append(grid_tris(p))
    return np.vstack(out)


def raster(flat, colours, box, pixel, backdrop=None, ground=(1, 1, 1)):
    """Triangles, already sorted far to near, as an image. box: (x0, x1, y0, y1) in mm."""
    fig = plt.figure(figsize=((box[1] - box[0]) / pixel / 100, (box[3] - box[2]) / pixel / 100), dpi=100)
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(box[0], box[1]); ax.set_ylim(box[2], box[3]); ax.axis("off")
    fig.patch.set_facecolor(ground)
    if backdrop is not None:
        ax.add_patch(Rectangle(backdrop[0], backdrop[1], backdrop[2], facecolor=LIGHT, edgecolor="none"))
    ax.add_collection(PolyCollection(flat, facecolors=colours, edgecolors=colours, linewidths=0.3))
    fig.canvas.draw()
    image = np.asarray(fig.canvas.buffer_rgba())[:, :, :3] / 255.0
    plt.close(fig)
    return image


def paint(ax, items, azimuth, elevation, pixel=1.0, backdrop=None):
    """Orthographic picture. items: (triangles, colour, kind). Solids are painted far to near. Each film (kind 'film')
    is then laid over the picture as a glossy, see-through sheet, far strips first: it lets 38 % of the light through
    face-on and less at a slant, where the light crosses more dye. azimuth 0 is the front face, 180 the rear."""
    a, e = np.radians(azimuth), np.radians(elevation)
    f = np.array([np.sin(a) * np.cos(e), np.sin(e), np.cos(a) * np.cos(e)])
    r = np.cross([0, 1.0, 0], f); r /= np.linalg.norm(r); u = np.cross(f, r)
    lamp = 0.55 * f + 0.65 * u - 0.5 * r; lamp /= np.linalg.norm(lamp)
    half = lamp + f; half /= np.linalg.norm(half)
    solid, films = [[], [], []], []
    for tri, colour, kind in items:
        n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]); area = np.linalg.norm(n, axis=1)
        keep = area > 1e-9
        tri, n = tri[keep], n[keep] / area[keep][:, None]
        facing = n @ f
        flat, depth = np.stack([tri @ r, tri @ u], axis=2), (tri @ f).mean(axis=1)
        if kind == "film":
            n = n * np.sign(facing + 1e-9)[:, None]
            gloss = 0.35 * np.clip(n @ half, 0, 1) ** 60
            alpha = np.clip(1 - 0.38 ** (1 / np.clip(np.abs(facing), 0.12, 1)) + gloss, 0, 1)
            films.append((flat, depth, np.column_stack([alpha, 0.70 + 0.30 * np.abs(n @ lamp), gloss])))
        else:
            if kind != "wood":                                        # closed solids: drop the faces turned away
                flat, depth, n = flat[facing > 0], depth[facing > 0], n[facing > 0]
            else:
                n = n * np.sign(facing + 1e-9)[:, None]
            solid[0].append(flat); solid[1].append(depth); solid[2].append(np.clip(colour[None, :] * (0.50 + 0.75 * np.clip(n @ lamp, 0, 1))[:, None], 0, 1))
    flat, depth, colours = np.vstack(solid[0]), np.concatenate(solid[1]), np.vstack(solid[2])
    order = np.argsort(depth); flat, depth, colours = flat[order], depth[order], colours[order]
    everything = np.vstack([flat] + [fl for fl, _, _ in films])
    box = (everything[:, :, 0].min() - 15, everything[:, :, 0].max() + 15, everything[:, :, 1].min() - 15, everything[:, :, 1].max() + 15)
    image = raster(flat, colours, box, pixel, backdrop)
    for fl, dp, data in sorted(films, key=lambda film: film[1].mean()):
        nearer = depth > dp.min()                                    # solids that may hide this film, painted black
        both = np.argsort(np.concatenate([depth[nearer], dp]))
        layer = raster(np.vstack([flat[nearer], fl])[both], np.vstack([np.zeros((nearer.sum(), 3)), data])[both], box, pixel, ground=(0, 0, 0))
        alpha = layer[:, :, :1]
        image = image * (1 - alpha) + np.clip(FILM[None, None, :] * layer[:, :, 1:2] + layer[:, :, 2:3] * alpha, 0, 1) * alpha
    ax.imshow(np.clip(image, 0, 1), extent=box, interpolation="lanczos"); ax.set_aspect("equal"); ax.axis("off")




def scene(group, which=None, y0=None, y1=None, fin_colour=PALE, whole_door=False, margin=70.0):
    """The whole top as paint() items. group: strips() or strips_flat(); which: strip indices; y0..y1: a band of
    height; whole_door: the whole slab, otherwise only `margin` of door round the window."""
    (wx0, wy0, wx1, wy1) = porta.window()
    keep = np.array([[-1e9, -1e9], [1e9, 1e9]]) if whole_door else np.array([[wx0 - margin, wy0 - margin], [wx1 + margin, wy1 + margin]])
    if which is not None:
        keep[:, 0] = group[min(which)]["x"] - PITCH / 2 - 8, group[max(which)]["x"] + PITCH / 2 + 8
    if y0 is not None:
        keep[:, 1] = y0, y1

    def wanted(solid):
        b = solid.bounding_box()
        return b[3] > keep[0, 0] and b[0] < keep[1, 0] and b[4] > keep[0, 1] and b[1] < keep[1, 1]

    def clip(solid):
        if which is None and y0 is None:
            return solid
        lo, hi = np.maximum(keep[0], -3000), np.minimum(keep[1], 3000)
        return solid ^ Manifold.cube([hi[0] - lo[0], hi[1] - lo[1], 400]).translate([lo[0], lo[1], -200])

    items = []
    for lo, hi, colour, kind in frame_boxes():
        lo, hi = np.array(lo, float), np.array(hi, float)
        pad = 45.0 if y0 is not None and kind == "frame" else 0.0             # a close view shows the whole rail it stands on
        lo[:2], hi[:2] = np.maximum(lo[:2], keep[0] - [0, pad]), np.minimum(hi[:2], keep[1] + [0, pad])
        if (hi[:2] > lo[:2]).all() and not (y0 is not None and kind != "frame"):
            items.append((box_tris(lo, hi), colour, "wood"))
    top_combs, bottom_combs = combs()
    items += [(tris_of(clip(c)), PRINT * 1.5, "print") for c in top_combs + bottom_combs if wanted(c)]
    items += [(tris_of(clip(f)), fin_colour, "print") for f in fins() if wanted(f)]
    for i, s in enumerate(group):
        if which is not None and i not in which:
            continue
        items.append((grid_tris(ribbon(s, y0, y1, across=7, step=5.0)), FILM, "film"))
        for end in placed(s):
            if wanted(end["cradle"]):
                items += [(tris_of(end["cradle"]), PRINT * 1.5, "print"), (tris_of(end["spool"] + end["roller"]), PRINT * 2.3, "print"), (tris_of(end["bolt"]), STEELY, "print")]
    return items


def draw_slot(ax):
    """A cradle on the bottom rail from its thin-cheek side: where the journal goes in, floats, and (upside down) hangs."""
    ax.add_patch(Rectangle((-HALF_DEEP, -14), 2 * HALF_DEEP, 14, facecolor=PINE, edgecolor="k", linewidth=0.8))
    ax.add_patch(Rectangle((-HALF_DEEP, 0), 2 * HALF_DEEP, COMB_T, facecolor=PRINT * 2.2, edgecolor="k", linewidth=0.8))
    up = lambda pts: [(y, z + COMB_T) for y, z in pts]
    ax.add_patch(Polygon(up([(-CHEEK_HALF, 0), (CHEEK_HALF, 0), (CHEEK_HALF, CRADLE_H), (-CHEEK_HALF, CRADLE_H)]), facecolor=PRINT * 1.6, edgecolor="k", linewidth=0.8))
    ax.add_patch(Polygon(up(slot_outline(SLOT_B, False)), facecolor="white", edgecolor="k", linewidth=0.8))
    ax.add_patch(Rectangle((-SLOT_B + 0.4, COMB_T + FLOAT_LO - HEX_R), 2 * SLOT_B - 0.8, TRAVEL + 2 * HEX_R, facecolor=(0.3, 0.55, 0.9, 0.18), edgecolor="none"))
    ang = np.radians(np.arange(6) * 60)
    for (y, z), label, shade in (((CHEEK_HALF + 12, MOUTH_Z), "1", 1.0), ((0, MOUTH_Z), "2", 0.45), ((0, FLOAT_MID), "3", 1.0), ((0, HANG_Z), "H", 0.25)):
        ax.add_patch(Polygon(np.column_stack([y + HEX_R * np.sin(ang), COMB_T + z + HEX_R * np.cos(ang)]), facecolor=(0.80, 0.66, 0.45, shade), edgecolor=(0, 0, 0, max(shade, 0.4)), linewidth=0.8))
        ax.text(y, COMB_T + z + (3.0 if label == "H" else -3.0 if label == "2" else 0), label, ha="center", va="center", fontsize=15)
    ax.annotate("", (9.5, COMB_T + MOUTH_Z), (CHEEK_HALF + 3.5, COMB_T + MOUTH_Z), arrowprops=dict(arrowstyle="->", color="crimson", lw=2.5))
    ax.annotate("", (-15, COMB_T + FLOAT_MID), (-15, COMB_T + MOUTH_Z), arrowprops=dict(arrowstyle="->", color="crimson", lw=2.5))
    ax.annotate("", (-18, COMB_T + FLOAT_LO), (-18, COMB_T + FLOAT_LO + TRAVEL), arrowprops=dict(arrowstyle="<->", color="royalblue", lw=2))
    ax.text(-20, COMB_T + FLOAT_MID, "floats\n%.1f mm" % TRAVEL, fontsize=13, ha="right", va="center", color="royalblue")
    ax.plot([-FILM_E, -FILM_E], [COMB_T + FLOAT_MID, COMB_T + CRADLE_H + 12], color=FILM, lw=5, alpha=0.8)
    ax.text(-FILM_E + 2, COMB_T + CRADLE_H + 7, "film, pulled only by\nthe spool's weight", color=FILM * 0.75, fontsize=13)
    ax.text(0, -7, "bottom rail (2x2)", fontsize=13, ha="center", va="center"); ax.text(HALF_DEEP + 1, COMB_T / 2, "comb", fontsize=12, va="center")
    ax.text(CHEEK_HALF + 3, COMB_T + MOUTH_Z + 11, "front\nof door", fontsize=13)
    ax.set_xlim(-40, 34); ax.set_ylim(-15, COMB_T + CRADLE_H + 16); ax.set_aspect("equal"); ax.axis("off")


def draw_grip(ax):
    """The spool cut across: Tobias's core, hood and roller, the ramp behind the hood, the bolt, and the leader's path."""
    parti, _ = partners()
    for ring in parti.grip_section().to_polygons():
        ax.add_patch(Polygon(np.asarray(ring), facecolor=PRINT * 1.6, edgecolor="k", linewidth=0.8))
    ax.add_patch(plt.Circle((0, 0), BOLT_D / 2, facecolor=STEELY, edgecolor="k", linewidth=0.8))
    phi, r = parti.roller_seat()
    ax.add_patch(plt.Circle((r * np.cos(np.radians(phi)), r * np.sin(np.radians(phi))), parti.ROLLER / 2, facecolor=(0.80, 0.66, 0.45), edgecolor="k", linewidth=0.8))
    wrap = spool_facts()["roll_step"] + 60 * WRAP_DRAWN
    a = np.radians(np.linspace(-wrap, parti.HOOD_ARC - 2, 120)); rr = parti.ANVIL_R + 0.25
    ax.plot(rr * np.cos(a), rr * np.sin(a), color=FILM, lw=3.5)
    end = rr * np.array([np.cos(a[0]), np.sin(a[0])]); along = np.array([np.sin(a[0]), -np.cos(a[0])])
    ax.plot([end[0], end[0] + 17 * along[0]], [end[1], end[1] + 17 * along[1]], color=FILM, lw=3.5)
    line, _ = parti.wound_outline()
    ax.plot(line[:, 0] * 1.04, line[:, 1] * 1.04, color=FILM, lw=1.2, ls=(0, (4, 3)))
    ax.text(end[0] + 17 * along[0], end[1] + 17 * along[1] - 1.5, "to the other spool", fontsize=13, va="top", ha="center")
    ax.text(15.5, 9, "hood and loose roller: a pull on\nthe film rolls the roller tight", fontsize=13, va="center")
    ax.text(15.5, 0, "steel bolt: axle, one\njournal, and the weight", fontsize=13, va="center")
    ax.text(-12, -15, "ramp and rounding: the spare of\na long strip winds on up here\nand over the hood (dashed),\nnever under %.0f mm radius" % parti.ANVIL_R, fontsize=13, va="center", ha="right")
    ax.annotate("", (2, 0), (15, 0), arrowprops=dict(arrowstyle="-", color="k", lw=0.8)); ax.annotate("", (5.5, 9.5), (15, 9), arrowprops=dict(arrowstyle="-", color="k", lw=0.8))
    ax.set_xlim(-42, 44); ax.set_ylim(-27, 16); ax.set_aspect("equal"); ax.axis("off")


def draw_section(ax):
    """The door cut level, seen from above, at the height where the second strip is edge-on: hinge-side edge of the
    slab, the window, the frame's side and trim, two strips and two fins."""
    _, pinna = partners()
    (wx0, _, _, _), (sx0, _, _, _) = porta.window(), porta.slab()
    half, skin, d = porta.SLAB_T / 2, 3.0, HALF_DEEP
    ax.add_patch(Rectangle((sx0, -half), porta.SLAB_EDGE, 2 * half, facecolor=VENEER, edgecolor="k", linewidth=0.8))
    for z in (half - skin, -half):
        ax.add_patch(Rectangle((sx0, z), wx0 - sx0, skin, facecolor=VENEER, edgecolor="k", linewidth=0.8))
    ax.add_patch(Rectangle((sx0 + porta.SLAB_EDGE, -half + skin), wx0 - sx0 - porta.SLAB_EDGE, 2 * (half - skin), facecolor="white", edgecolor="0.6", linewidth=0.5, hatch="xx"))
    ax.add_patch(Rectangle((-porta.SIDE, -d), porta.SIDE, 2 * d, facecolor=PINE, edgecolor="k", linewidth=0.8))
    for z in (d, -d - porta.LATTICE_T):
        ax.add_patch(Rectangle((-porta.LATTICE_W, z), porta.LATTICE_W, porta.LATTICE_T, facecolor=TRIM, edgecolor="k", linewidth=0.8))
    group = strips()
    y = float(pinna.waist_y(group[1]))
    for fx in pinna.FIN_X[:2]:
        h = float(pinna.fin_half_depth(y))
        ax.add_patch(Rectangle((fx - pinna.FIN / 2, -h), pinna.FIN, 2 * h, facecolor=PALE, edgecolor="k", linewidth=0.8))
    reach = 0.0
    for s in group[:3]:
        g = ribbon(s, y - 0.5, y + 0.5, across=2, step=1.0)[0]
        ax.plot(g[:, 0], g[:, 2], color=FILM, lw=3.5, solid_capstyle="butt"); reach = max(reach, float(np.abs(g[:, 2]).max()))
    say = lambda x, z, text, **kw: ax.text(x, z, text, fontsize=14, **kw)
    say(sx0 + porta.SLAB_EDGE / 2, 0, "solid", ha="center", va="center")
    say((sx0 + porta.SLAB_EDGE + wx0) / 2, 0, "hollow", ha="center", va="center", backgroundcolor="white")
    say((sx0 + wx0) / 2, -half - 4, "%.1f of door beside the window" % porta.BESIDE, ha="center", va="top")
    say(-porta.SIDE / 2, -d - porta.LATTICE_T - 16, "frame side, 1x2:\n%.1f proud of each face" % porta.PROUD, ha="center", va="top")
    say(0, d + porta.LATTICE_T + 3, "lattice trim on both faces, screwed to\nthe frame, lapping %.0f onto the door" % porta.LAP_ON_SKIN, ha="right", va="bottom")
    say(pinna.FIN_X[0], float(pinna.fin_half_depth(y)) + 3, "fin, %.0f deep: %.0f proud\nof the door's face" % (pinna.FIN_DEEP, pinna.FIN_DEEP / 2 - half), ha="center", va="bottom")
    say(group[1]["x"] - 4, reach - 2, "a twisted strip where it is edge-on:\n%.0f proud of the door's face" % (reach - half), ha="right", va="top")
    say(group[0]["x"], -14, "the outer strip\nonly leans", ha="center", va="top")
    say(group[2]["x"] + 12, 26, "third strip", ha="left", va="bottom")
    say(sx0 - 3, 0, "hinge or\nlatch edge", ha="right", va="center")
    for z in (half, -half):
        ax.plot([wx0, pinna.FIN_X[1] + 60], [z, z], color="0.5", lw=0.8, ls=":")
    say(pinna.FIN_X[1] + 62, half, "door's face", va="center", color="0.4"); say(pinna.FIN_X[1] + 62, -half, "door's face", va="center", color="0.4")
    ax.set_xlim(sx0 - 34, pinna.FIN_X[1] + 100); ax.set_ylim(-58, 56); ax.set_aspect("equal"); ax.axis("off")


def picture(path):
    twisted, flat = strips(), strips_flat()
    newtons = spool_weight()[0]
    mid = STRIPS // 2
    fig = plt.figure(figsize=(42, 26))
    grid = fig.add_gridspec(3, 7, width_ratios=[1.2, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0], height_ratios=[1.0, 0.62, 0.5], left=0.006, right=0.994, bottom=0.008, top=0.905, wspace=0.04, hspace=0.17)
    def panel(spot, title, size=15):
        ax = fig.add_subplot(spot); ax.set_title(title, fontsize=size); return ax
    back = lambda sign: ((0, 0) if sign > 0 else (-ZONE_W, 0), ZONE_W, ZONE_H)
    dark = PRINT * 1.5
    paint(panel(grid[:, 0], "the whole slab, front, half-twist:\n32 x 80 in. hollow-core door,\nwindow %.0f mm below its top edge" % porta.WINDOW_TOP), scene(twisted, whole_door=True), 0, 0, 1.6, backdrop=back(1))
    paint(panel(grid[0, 1], "front face, half-twist (UNTRIED), pale fins\nedge-on between the strips"), scene(twisted), 0, 0, 0.7, backdrop=back(1))
    paint(panel(grid[0, 2], "rear face, half-twist, dark fins: the same figure;\neach strip shows its other side"), scene(twisted, fin_colour=dark), 180, 0, 0.7, backdrop=back(-1))
    paint(panel(grid[0, 3], "front face, every strip HUNG FLAT, pale fins:\nthe same parts if the twist disappoints"), scene(flat), 0, 0, 0.7, backdrop=back(1))
    paint(panel(grid[0, 4], "rear face, every strip hung flat, dark fins"), scene(flat, fin_colour=dark), 180, 0, 0.7, backdrop=back(-1))
    paint(panel(grid[0, 5], "30 degrees off square, pale fins: the fins close\nthe gaps and stand in front of part of the film"), scene(twisted), 30, 0, 0.7)
    paint(panel(grid[0, 6], "30 degrees off square, dark fins\n(any filament: they guard and louvre the same)"), scene(twisted, fin_colour=dark), 30, 0, 0.7)
    paint(panel(grid[1, 1], "on the bottom rail, strips %d and %d (fins cut short to show):\ncomb with fin stubs, cradle between its pegs,\nfloating spool with hood and steel bolt, fin feet" % (mid, mid + 1), 14), scene(twisted, which=(mid - 1, mid), y0=-20, y1=120), 28, 24, 0.2)
    paint(panel(grid[1, 2], "under the top rail, strips %d and %d, from below:\nthe same cradle upside down, spool hanging in its\nhooks; fin heads in the comb's forks" % (mid, mid + 1), 14), scene(twisted, which=(mid - 1, mid), y0=ZONE_H - 125, y1=ZONE_H + 20), 30, -26, 0.2)
    draw_slot(panel(grid[1, 3], "the lower spool: in at 1, across to 2,\nlet down to 3, where it floats. H: where it\nhangs when the cradle is under the top rail", 14))
    draw_grip(panel(grid[1, 4:6], "the leader in its spool, cut across: nothing the film is wound on is under 7.0 mm radius", 14))
    parts = panel(grid[1, 6], "the test parts: cradle, spool, roller,\nand the bought bolt", 14)
    parti, _ = partners()
    paint(parts, [(tris_of(cradle().rotate([-90, 0, 0])), PRINT * 1.5, "print"), (tris_of(spool().rotate([-90, 0, 0]).translate([0, -85, 0])), PRINT * 2.3, "print"),
                  (tris_of(parti.roller().rotate([0, 0, 90]).rotate([-90, 0, 0]).translate([-28, -55, 0])), PRINT * 2.3, "print"),
                  (tris_of(bolt().rotate([-90, 0, 0]).translate([34, -95, 0])), STEELY, "print")], 35, 25, 0.3)
    draw_section(panel(grid[2, 1:4], "how the frame sits in the slab: the door cut level and seen from above, at the height where strip 2 is edge-on (skin thickness and solid edge are typical, not measured)", 14))
    ax = panel(grid[2, 4:7], ""); ax.axis("off")
    ax.text(0.0, 1.0, "Per strip, seven moves; fingers touch spools and leader only:\n"
                      "1  Push the leader's end under the hood of a spool until it stops; drop a roller in behind it; a tug locks it.\n"
                      "2  Wind any spare onto the spool.   3  Hang that spool in the top cradle.\n"
                      "4  Tail under the hood of a second spool, roller in.   5  Wind on until it reaches the lower cradle.\n"
                      "6  Turn it half a turn about the strip (or not: a flat strip).\n"
                      "7  In through the mouth and let it down. It floats; its %.2f N keeps the strip straight.\n"
                      "Out: lift to the mouth, slide out, push the film in a little to free the roller.\n"
                      "Square on, four of a twisted strip's twelve frames (near the middle; which four differs from strip to\n"
                      "strip) are seen under half width. Those are read from the side.\n"
                      "Film is drawn plain amber, as an ideal twist. Real film will wrinkle or facet a little; nobody has tried it." % newtons, fontsize=15.5, va="top", transform=ax.transAxes)
    fig.suptitle("Tortile in a persiana, UNTRIED: seven uncut strips of 120 film between printed spools, in bays between guard fins, in a 1x2 and 2x2 frame set in a window cut through a hollow-core door.\n"
                 "Nobody has twisted a strip or printed a part. Ines Carrara's film, cradles and spools; Tobias Renko's combs and leader grip; Amara Okafor-Lindqvist's fins. "
                 "Film drawn amber and see-through, darker at a slant; wood drawn unfinished.", fontsize=21)
    fig.savefig(path, dpi=52, facecolor="white"); plt.close(fig)


def main():
    parti, _ = partners()
    parts = {"culla": cradle_print(), "rocchetto": spool()}     # the cradle as it prints, with the two ties under its hooks' noses
    parts["proof"] = parts["culla"] + parts["rocchetto"].translate([0, 34, 0])          # one of each on a plate
    checks(parts)
    for name, solid in parts.items():
        b = solid.bounding_box()
        kit.to_mesh(solid.translate([-(b[0] + b[3]) / 2, -(b[1] + b[4]) / 2, -b[2]])).export(os.path.join(HERE, "curva-%s.stl" % name))
    if "--no-picture" not in sys.argv:
        picture(os.path.join(HERE, "curva.png"))


if __name__ == "__main__":
    main()
