"""Tortile in a persiana: nine whole strips of 120 film between printed spools, the inner seven given a half-twist,
standing in bays between guard fins. UNTRIED: nobody has twisted a strip of film or printed any of this.

Run:  python3 -I -B saliscendi/striscia/curva/curva.py
Writes curva-culla.stl, curva-rocchetto.stl, curva-proof.stl and curva.png beside this file, and prints the checks.

This file owns the film's shape, the cradle and the spool, and assembles the merged top. It imports, and does not copy:
  ../presa/parti.py  (Tobias Renko): the combs on the rails, the leader grip on the spool, the hanging-strip mechanics
  ../luce/pinna.py   (Amara Okafor-Lindqvist): the guard fins and the light shares
Both of those import this file for the film, so they are imported here inside functions, not at the top.

Zone coordinates, as you face the door: x to the right from the left stile's inner face, y up from the top of the
mid rail, z towards you from the middle of the frame's depth (the frame's faces are at z = +19 and -19).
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
sys.path[:0] = [SALISCENDI, os.path.join(os.path.dirname(SALISCENDI), "corredo"), os.path.join(STRISCIA, "presa"), os.path.join(STRISCIA, "luce"), HERE]
import door, kit, specchio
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

# --- The zone (door.py) ---------------------------------------------------------------------------
_facts = door.facts("tela", specchio.LATTICE)
ZONE_W, ZONE_H = _facts["between_stiles_mm"], _facts["lattice_mm"][1]      # 762 x 826.5
HALF_DEEP = door.FRAME_DEEP / 2            # 19: the frame's faces
COMB_T = 4.0                   # Tobias's comb is a plate this thick on each rail; everything of mine stands on it

# --- The composition ------------------------------------------------------------------------------
STRIPS = 9
PITCH = 84.0                   # strip to strip; a fin stands on every line between
DIAL = 11.0                    # the most a cradle is turned: spool, hood and cheeks then stay inside the frame's depth
TOP_LEAD = DIAL                # (round 1 had a separate, smaller limit at the top; one figure now serves both rails)
TWIST = 180.0                  # the half-twist of the seven inner strips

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


# --- Printed parts --------------------------------------------------------------------------------
def hexagon(angle=0.0):
    """The journal's section; angle is the direction one flat faces."""
    return CrossSection.circle(HEX_R, 6).rotate(30 + angle)


@lru_cache(None)
def spool():
    """Prints standing on the flange the bolt's head will bear on: Tobias's grip (flange, core and hood, flange), then
    the hexagonal journal. The bolt goes up a bore from below and is the other journal, the axle and the weight."""
    parti, _ = partners()
    body_len = parti.CORE_LEN + 2 * parti.FLANGE_T
    port = parti.HOOD_ARC * (1 - 0.5 * (parti.BACK_GAP - parti.ROLLER_PORT) / (parti.BACK_GAP - parti.LIP_GAP)) - 4   # where his roller port is
    journal = hexagon(port).extrude(JOURNAL + 0.01).translate([0, 0, body_len - 0.01])      # a flat towards the port keeps it open
    journal += hexagon(port).scale([0.86, 0.86]).extrude(1.2, scale_top=[1 / 0.86, 1 / 0.86]).translate([0, 0, body_len - 1.2])   # its corners grow out of the flange at 45 degrees
    free = BOLT_LEN - GRIP_LEN
    bore = (Manifold.cylinder(free + 1, BORE / 2, BORE / 2, 48).translate([0, 0, -1])
            + Manifold.cylinder(0.51, BORE / 2, BORE_GRIP / 2, 48).translate([0, 0, free - 0.01])
            + Manifold.cylinder(GRIP_LEN, BORE_GRIP / 2, BORE_GRIP / 2, 48).translate([0, 0, free + 0.49])
            + Manifold.cylinder(BORE_GRIP / 2, BORE_GRIP / 2, 0.01, 48).translate([0, 0, BOLT_LEN + 0.49]))  # a 45 degree roof prints without support
    return parti.grip_body(parti.CORE_LEN) + journal - bore


def spool_facts():
    parti, _ = partners()
    body_len = parti.CORE_LEN + 2 * parti.FLANGE_T
    port = parti.HOOD_ARC * (1 - 0.5 * (parti.BACK_GAP - parti.ROLLER_PORT) / (parti.BACK_GAP - parti.LIP_GAP)) - 4
    return {"body_len": body_len, "port": port, "roll_step": (-port - 180) % 60}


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
    The outer two only lean: they are within 60 mm of a stile and must stay inside the frame. The inner seven make a
    half-twist, mirrored about the middle, and their cradles' angles move the edge-on 'waist' up towards the middle of
    the door: an arch of light."""
    out = []
    for i in range(STRIPS):
        x, k = (ZONE_W - (STRIPS - 1) * PITCH) / 2 + i * PITCH, i - STRIPS // 2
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


def film_ends(s, float_at=FLOAT_MID):
    """Where the film leaves each core: (y, angle in degrees, offset along the film's width, offset off its face)."""
    ends = []
    for (m, z), angle in zip(seats(s, True, float_at), (s["top"], s["bottom"])):
        p = (m @ np.array([C_OFF, -FILM_E, z, 1.0]))[:3] - np.array([s["x"], 0, 0])      # the tangent point on the core, at the film's middle
        a = np.radians(angle)
        ends.append((p[1], angle, p[0] * np.cos(a) + p[2] * np.sin(a), -p[0] * np.sin(a) + p[2] * np.cos(a)))
    return ends


def ribbon(s, y0=None, y1=None, across=9, step=6.0, width=FILM_W, float_at=FLOAT_MID):
    """Points on the film as a grid [along, across, xyz]: a uniform twist between the two cores. This is the ideal
    shape, drawn; real film will not take it exactly (see the notes)."""
    (yt, at, ct, et), (yb, ab, cb, eb) = film_ends(s, float_at)
    y0, y1 = yb if y0 is None else max(y0, yb), yt if y1 is None else min(y1, yt)
    ys = np.linspace(y0, y1, max(2, int((y1 - y0) / step) + 1))
    t = ((yt - ys) / (yt - yb))[:, None]
    phi, c, e = np.radians(at + (ab - at) * t), ct + (cb - ct) * t, et + (eb - et) * t
    u = np.linspace(-width / 2, width / 2, across)[None, :] + c
    return np.stack([s["x"] + u * np.cos(phi) - e * np.sin(phi), ys[:, None] + 0 * u, u * np.sin(phi) + e * np.cos(phi)], axis=2)


def ribbon_solid(s, float_at=FLOAT_MID):
    """The film as a thin solid, for the clash checks."""
    g = ribbon(s, across=2, step=3.0, float_at=float_at)
    n = np.cross(g[:, 1] - g[:, 0], np.gradient(g[:, 0], axis=0)); n /= np.linalg.norm(n, axis=1)[:, None]
    ring = np.concatenate([g + n[:, None] * FILM_T / 2, g - n[:, None] * FILM_T / 2], axis=1)           # four corners per station
    return Manifold.batch_boolean([Manifold.hull_points(np.vstack([ring[i], ring[i + 1]])) for i in range(len(ring) - 1)], OpType.Add)


def comb_angles():
    """The cradle angles the combs must print, strip 1 first: (top rail, mid rail). A bar looks the same turned half round."""
    fold = lambda a: (a + 90) % 180 - 90
    return [fold(s["seat_top"]) for s in strips()], [fold(s["seat_bottom"]) for s in strips()]


@lru_cache(None)
def combs():
    """Tobias's ten comb segments, built from his module with this file's angles and placed: (top rail's, mid rail's)."""
    parti, _ = partners()
    top, bottom = comb_angles()
    layout = parti.layout_84()
    return ([parti.under_top_rail(c) for c in parti.rail_combs(layout, "fork", top, top=True)], parti.rail_combs(layout, "stub", bottom))


@lru_cache(None)
def fins():
    """Amara's forty fin segments, in place."""
    return partners()[1].fins_in_place()


def frame_boxes():
    """The door in zone coordinates: (lo, hi, colour)."""
    s, deep, below = door.STILE, HALF_DEEP, door.MID_RAIL + door.CANVAS[1] + door.BOTTOM_RAIL
    return [((-s, -below, -deep), (0, ZONE_H + door.TOP_RAIL, deep), WOOD), ((ZONE_W, -below, -deep), (ZONE_W + s, ZONE_H + door.TOP_RAIL, deep), WOOD),
            ((0, ZONE_H, -deep), (ZONE_W, ZONE_H + door.TOP_RAIL, deep), WOOD), ((0, -door.MID_RAIL, -deep), (ZONE_W, 0, deep), WOOD),
            ((0, -below, -deep), (ZONE_W, -below + 89, deep), WOOD), ((0, -below + 89, -deep), (ZONE_W, -below + 178, deep), WOOD),
            ((0, -door.MID_RAIL - door.CANVAS[1], -deep), (ZONE_W, -door.MID_RAIL, deep), CANVAS)]


def union(solids):
    return Manifold.batch_boolean(list(solids), OpType.Add)


# --- Checks ---------------------------------------------------------------------------------------
def nearest_to_fins(s, float_at=FLOAT_MID):
    """How near the drawn film of one strip comes to the face of a fin beside it, where the fin is deep enough to be met."""
    _, pinna = partners()
    g = ribbon(s, across=41, step=1.0, float_at=float_at)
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


def checks(parts):
    parti, pinna = partners()
    print("=== UNTRIED: no film has been twisted and nothing here has been printed. Every figure below is computed from drawn shapes. ===")
    print("--- kit.check_part, my two parts in print orientation (grams are for PETG density) ---")
    for name, solid in parts.items():
        kit.check_part("curva-" + name, solid)
    print("--- zone and span ---")
    print("zone %.1f x %.1f from door.facts; combs %.1f on each rail; film leaves the upper core at y = %.2f and the lower at %.2f in mid float: %.2f between the cores" % (ZONE_W, ZONE_H, COMB_T, Y_TOP, Y_BOTTOM, SPAN))
    print("  (not 765.5: two combs take 8.0; the upper spool hangs %.1f below its comb, not 30.5, because one cradle STL has both the hook and the float; the lower floats %.1f to %.1f above its comb)" % (HANG_Z, FLOAT_LO, FLOAT_LO + TRAVEL))

    twisted, flat = strips(), strips_flat()
    sets = (("half-twist", twisted), ("hung flat", flat))
    held = [end for s in twisted for end in placed(s)]
    mine = union([end[k] for end in held for k in ("cradle", "spool", "roller")])
    steel = union([end["bolt"] for end in held])
    top_combs, bottom_combs = combs()
    comb_all, fin_all = union(top_combs + bottom_combs), union(fins())
    wood = union([Manifold.cube(np.subtract(hi, lo)).translate(lo) for lo, hi, _ in frame_boxes()])
    print("--- clashes in the merged top (mm3 shared; 0 means clear) ---")
    for label, group in sets:
        films = [ribbon_solid(s) for s in group]
        print("film, %-10s: against cradles, spools, rollers and bolts %.3f; fins %.3f; combs %.3f; frame and canvas %.3f; the next strip %.3f" % (
            label, max(kit.clash(f, mine + steel) for f in films), max(kit.clash(f, fin_all) for f in films), max(kit.clash(f, comb_all) for f in films),
            max(kit.clash(f, wood) for f in films), max(kit.clash(a, b) for a, b in zip(films, films[1:]))))
    print("my cradles, spools and rollers: against the fins %.3f; against the combs %.3f; against the frame %.3f; bolts against all of those %.3f" % (
        kit.clash(mine, fin_all), kit.clash(mine, comb_all), kit.clash(mine, wood), kit.clash(steel, fin_all + comb_all + wood)))
    print("Tobias's combs against Amara's fins %.3f; combs and fins against the frame %.3f" % (kit.clash(comb_all, fin_all), kit.clash(comb_all + fin_all, wood)))
    turned = cradle().rotate([0, 0, 3.0]).transform((spin(twisted[4]["x"], twisted[4]["seat_bottom"]) @ stand(COMB_T))[:3])
    print("a cradle turned 3 degrees off its printed angle shares %.1f mm3 with the comb's pegs: the pegs set the angle" % kit.clash(turned, comb_all))
    for label, group in sets:
        near = [nearest_to_fins(s) for s in group]
        print("film to fin face, %-10s, strips 1 to 9: %s mm; least %.1f" % (label, " ".join("%.1f" % v for v in near), min(near)))
    clearance = min(nearest_to_fins(s) for s in twisted)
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
        worst = max(kit.clash(cradle(), loose(z, y)) for y, z in way((0, seat), (0, MOUTH_Z)) + way((0, MOUTH_Z), (CHEEK_HALF + HEX_R + 2, MOUTH_Z)))
        print("out of the %s: %.1f mm to the mouth's height, then out through the front: worst clash %.3f mm3" % (label, abs(seat - MOUTH_Z), worst))
    print("pushed straight out of the float without lifting: shares %.1f mm3 with the cheeks after 2 mm; out of the hook: %.1f mm3" % (
        min(kit.clash(cradle(), loose(z, 2.0)) for z in floats), kit.clash(cradle(), loose(HANG_Z, 2.0))))
    print("travel %.1f mm = 5.0 (the lead's) + 3.8 (half a 60 degree seating step, Tobias's) + %.1f; sideways play of the journals in their slots %.1f mm (hexagon) and %.1f mm (bolt head)" % (
        TRAVEL, TRAVEL - 8.8, 2 * (SLOT_B - HEX / 2), 2 * (SLOT_A - HEX / 2)))

    print("--- depth ---")
    b = (mine + steel).bounding_box()
    worst = 0.0
    for w in range(6):
        for s in twisted:
            for m, z in seats(s):
                box = in_cradle(spool(), z, 0.0, w).transform(m[:3]).bounding_box()
                worst = max(worst, abs(box[2]), abs(box[5]))
    print("my printed parts and bolts reach z = %.2f to %.2f as drawn, and %.2f at the worst of the six seatings; the frame's faces are at +-%.1f" % (b[2], b[5], worst, HALF_DEEP))
    for i, s in enumerate(twisted):
        g = ribbon(s, step=1.0)
        reach = np.abs(g[:, :, 2]).max(axis=1)
        proud = reach > HALF_DEEP
        if proud.any():
            ys = g[proud, 0, 1]
            print("strip %d: film stands %.1f mm proud of each face between y = %.0f and %.0f (%.0f mm below the top rail); the fins beside it stand %.1f mm further out than the film at their closest" % (
                i + 1, reach.max() - HALF_DEEP, ys.min(), ys.max(), ZONE_H - ys.max(), float((pinna.fin_half_depth(g[:, 0, 1]) - reach)[proud].min())))
        else:
            print("strip %d: film stays inside the frame (reaches %.1f of %.1f); nearest stile %.1f mm" % (i + 1, reach.max(), HALF_DEEP, min(g[:, :, 0].min(), ZONE_W - g[:, :, 0].max())))

    print("--- lengths and radii ---")
    grip = parti.grip_numbers()
    inside, turn = grip["leader_inside"], 2 * np.pi * FILM_E
    back = parti.HOOD_ARC + np.degrees(parti.HOOD_T / (parti.ANVIL_R + parti.BACK_GAP))
    clear_wrap = 360 - back - np.degrees(np.arccos(FILM_E / grip["envelope_r"]))       # more wrap than this and the leaving film meets the hood's back
    longest = SPAN + 2 * inside + 2 * clear_wrap / 360 * turn
    newtons, steel_g, print_g = spool_weight()
    over = np.arccos(FILM_E / grip["envelope_r"])
    edge_radius = 2 / (over * np.sqrt(newtons / parti.FILM_EI_FLAT))
    for length in (FILM_SHORT, 820.0, FILM_LONG):
        spare = length - SPAN - 2 * inside
        print("a %d mm strip: %.1f between the cores, %.1f under each hood, %.1f to wind on = %.0f degrees on each spool%s" % (
            length, SPAN, inside, spare, spare / 2 / turn * 360, "" if spare / 2 / turn * 360 <= clear_wrap else ": MORE than the %.0f a bare core takes" % clear_wrap))
    print("a spool takes %.0f degrees (%.1f mm) with the film on nothing but its %.1f mm core, so strips up to %.0f mm; a longer leader lies over the hood's back, where I estimate it bends at about %.0f mm radius under %.2f N (2 / (angle x sqrt(pull / stiffness)), not a printed radius)" % (
        clear_wrap, clear_wrap / 360 * turn, parti.ANVIL_R, longest, edge_radius, newtons))
    print("smallest radius of anything the film is wrapped on: %.1f mm (the core; leader only; Tobias's grip, no slit). The pictures are wrapped on nothing." % grip["smallest_radius"])
    print("seating steps: every 60 degrees = %.1f mm of film; the float takes up the rest" % (turn / 6))
    rate = np.radians(TWIST) / SPAN
    g = ribbon(twisted[4], step=0.5)
    run = lambda line: float(np.linalg.norm(np.diff(line, axis=0), axis=1).sum())
    print("half-twist drawn as a helicoid: centre line %.2f mm, edges %.2f and %.2f mm (up to %.2f %% longer). Film does not stretch like that." % (run(g[:, 4]), run(g[:, 0]), run(g[:, -1]), 100 * (max(run(g[:, 0]), run(g[:, -1])) / run(g[:, 4]) - 1)))
    print("  held as a helicoid with no pull: edge strain +%.2f %%, centre -%.2f %% (the lead: about 180 times what buckles it), cores %.1f mm closer. It will wrinkle or facet; whether that harms it is the test in presa/PROVA.md" % (
        100 * rate ** 2 * FILM_W ** 2 / 12, 100 * rate ** 2 * FILM_W ** 2 / 24, rate ** 2 * FILM_W ** 2 / 24 * SPAN))
    for i in range(1, STRIPS - 1):
        s = twisted[i]
        t = np.linspace(0, 1, 2001)
        narrow = np.abs(np.cos(np.radians(s["top"] + (s["bottom"] - s["top"]) * t))) < 0.5
        frames = sorted(set(int(f) + 1 for f in np.floor(t[narrow] * FRAMES) if np.mean(narrow[(t >= np.floor(f) / FRAMES) & (t < (np.floor(f) + 1) / FRAMES)]) > 0.5))
        print("strip %d: under half width square on over %.0f %% of its length, y = %.0f to %.0f: frames %s of %d counted from the top, if the frames were evenly spaced (they are not: BRIEF.md)" % (
            i + 1, 100 * narrow.mean(), Y_TOP - t[narrow].max() * SPAN, Y_TOP - t[narrow].min() * SPAN, ", ".join(map(str, frames)), FRAMES))

    print("--- the weight and the swing (Tobias's parti.hanging, his assumptions: film E %.0f, span %.1f; the far strip) ---" % (parti.FILM_E, parti.SPAN))
    print("lower spool: bolt %.0f g (3/8 in.-16 x 2-1/2 in. hex bolt, computed from its size; weigh one) + print %.0f g = %.2f N on the film; %.3f N/mm2 in the film; Tobias's grip pulls out at about %.1f N" % (
        steel_g, print_g, newtons, newtons / (FILM_W * FILM_T), grip["pull_out_N"]))
    t, speed, accel = parti.door_motion()
    far = parti.HINGE_TO_ZONE + twisted[-1]["x"]
    for seconds in (1.0, 2.0):
        qz = parti.FILM_MASS * np.abs(accel).max() / seconds ** 2 * far / 1000; qx = parti.FILM_MASS * (speed.max() / seconds) ** 2 * far / 1000
        for label, twist, lean in (("half-twist", np.pi, 0.0), ("hung flat", 0.0, np.radians(DIAL))):
            lo = parti.hanging(newtons, twist, lean, load=(qx, qz)); hi = parti.hanging(newtons, twist, lean, load=(qx, qz), edge_stiff=False)
            print("door a quarter turn in %.0f s, %-10s: belly towards a fin %.1f to %.1f mm against %.1f mm of clearance (%s); through the door %.1f to %.1f mm" % (
                seconds, label, lo["x_max"], hi["x_max"], clearance, "inside" if hi["x_max"] < clearance else "inside only if the film keeps some stiffness in its own plane", lo["z_max"], hi["z_max"]))
    print("  (each pair: film stiff in its own plane, then film as a string. The float changes the film's length by under 1.3 %, not its pull, so the belly is the same at the top and bottom of the travel.)")

    print("--- light: share of the zone between the cores (Amara's pinna.shares, both faces, both senses) ---")
    T, B = pinna.THROUGH, pinna.BACKED
    for label, group, style, do_fins, angles in (("half-twist, no fins", twisted, ("plain",), False, (0,)), ("half-twist, plain fins", twisted, ("plain",), True, (0, 15, 30, 45)),
                                                 ("hung flat, plain fins", flat, ("plain",), True, (0, 15, 30, 45)), ("OPTION, not built: half-twist with Amara's leaves", twisted, ("leaf",), True, (0,))):
        for angle in angles:
            sh = pinna.shares(angle, group, style, do_fins)
            print("%-50s %2d degrees off square: film %5.1f %% (%.1f of it against a fin wall), bare daylight %5.1f %%, fin or stile %5.1f %%" % (
                label, angle, sh[T] + sh[B], sh[B], sh[pinna.BARE], sh[pinna.WALL] + sh[pinna.STILE]))

    print("--- strength across layer lines (item 9) ---")
    hole = np.pi * max(0.0, BOLT_LEN + 0.49 + BORE_GRIP / 2 - spool_facts()["body_len"]) ** 2
    journal = np.sqrt(3) / 2 * HEX ** 2 - hole
    core = np.pi * (parti.ANVIL_R ** 2 - (BORE / 2) ** 2)
    moment = newtons * (spool_facts()["body_len"] / 2 + JOURNAL)
    print("spool: the 42 mm2 neck, the 1.5 mm slit lip and the foot disc are gone. Printed journal %.0f mm2 at its root; core round the bolt %.0f mm2 (wall %.2f mm). Lifted by the printed journal alone, with its bolt: %.0f N mm, %.2f N/mm2 across the layers" % (
        journal, core, parti.ANVIL_R - BORE / 2, moment, moment / (0.1203 * HEX ** 3)))
    print("cradle: thin cheek %.0f mm2 at its root (%.1f x %.1f), hook walls %.1f and %.1f mm; a journal hanging in the hooks loads them with the film's pull, about %.1f N" % (
        2 * CHEEK_HALF * CHEEK_B, 2 * CHEEK_HALF, CHEEK_B, CHEEK_HALF - SLOT_A, CHEEK_HALF - SLOT_B, newtons + 0.1 + 0.5))

    print("--- what the merged top is made of ---")
    shapes = []
    for c in top_combs + bottom_combs:
        if not any(parti.same_shape(c, d) or parti.is_mirror(c, d) for d in shapes):
            shapes.append(c)
    top_a, bottom_a = comb_angles()
    print("comb angles for Tobias (curva.comb_angles): top rail %s; mid rail %s" % (" ".join("%+.1f" % a for a in top_a), " ".join("%+.1f" % a for a in bottom_a)))
    rows = [("curva-culla.stl (cradle)", "Ines", 2 * STRIPS), ("curva-rocchetto.stl (spool)", "Ines", 2 * STRIPS), ("presa-rullo.stl (grip roller)", "Tobias", 2 * STRIPS),
            ("comb segments, %d distinct shapes with these angles (mirrors not counted)" % len(shapes), "Tobias", len(top_combs) + len(bottom_combs)),
            ("pinna-mezzo.stl (fin segment)", "Amara", len(pinna.FIN_X) * (pinna.SEGS - 1)), ("pinna-capo.stl (fin head segment)", "Amara", len(pinna.FIN_X))]
    for name, who, count in rows:
        print("  %3d  %-72s %s" % (count, name, who))
    print("  %3d  printed pieces in all, from %d distinct STLs" % (sum(r[2] for r in rows), 5 + len(shapes)))
    comb_screws = 2 * (len(top_combs) + len(bottom_combs))
    print("screws: %d through the combs + %d, one through each cradle and its comb = %d (round 1: 36, two per cradle, and every angle set by eye). Bolts: %d, one in each spool. Dowels and lumber: none added." % (
        comb_screws, 2 * STRIPS, comb_screws + 2 * STRIPS, 2 * STRIPS))
    print("glue joints: %d (the four inner laps of each of %d fins, Tobias's figure); a fin's foot and head are dry" % (len(pinna.FIN_X) * (pinna.SEGS - 1), len(pinna.FIN_X)))
    print("fitting, once: 10 comb segments screwed on; 18 cradles dropped between their pegs, one screw each (round 1: place, screw, turn by eye, lock: 4 operations a cradle, 72; now 2 a cradle, 36); 18 bolts turned into 18 spools, 18 rollers dropped in; 8 fins glued up, slid on and stood")
    print("loading, per strip, 7 operations (63 for the door): leader under the hood of a spool; wind the spare on; hang it in the top cradle; tail under the hood of a second spool; wind on until it hangs in the lower cradle's float; half a turn about the strip; in through the mouth and let it down")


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


def scene(group, which=None, y0=None, y1=None, fin_colour=PALE, whole_door=False, wrap=WRAP_DRAWN):
    """The merged top as paint() items. group: strips() or strips_flat(); which: strip indices; y0..y1: a band of height."""
    tall = lambda b: b[4] - b[1]
    keep_x = (-1e9, 1e9) if which is None else (group[min(which)]["x"] - PITCH / 2 - 8, group[max(which)]["x"] + PITCH / 2 + 8)
    def wanted(solid):
        b = solid.bounding_box()
        return (y0 is None or (b[4] > y0 and b[1] < y1)) and b[3] > keep_x[0] and b[0] < keep_x[1]
    def clip(solid):
        if y0 is None and which is None:
            return solid
        lo, hi = (-2000 if y0 is None else y0, 3000 if y1 is None else y1)
        return solid ^ Manifold.cube([keep_x[1] - keep_x[0] if which is not None else 4000, hi - lo, 400]).translate([keep_x[0] if which is not None else -2000, lo, -200])
    items = []
    for lo, hi, colour in frame_boxes():
        lo, hi = np.array(lo, float), np.array(hi, float)
        if not whole_door:
            lo[1], hi[1] = max(lo[1], -door.MID_RAIL - (0 if y0 is None else 0)), hi[1]
        if y0 is not None:
            lo[1], hi[1] = max(lo[1], y0 - 45), min(hi[1], y1 + 45)
        if which is not None:
            lo[0], hi[0] = max(lo[0], keep_x[0]), min(hi[0], keep_x[1])
        if hi[1] > lo[1] and hi[0] > lo[0]:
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
    """A cradle on the mid rail from its thin-cheek side: where the journal goes in, floats, and (upside down) hangs."""
    ax.add_patch(Rectangle((-HALF_DEEP, -14), 2 * HALF_DEEP, 14, facecolor=WOOD, edgecolor="k", linewidth=0.8))
    ax.add_patch(Rectangle((-HALF_DEEP, 0), 2 * HALF_DEEP, COMB_T, facecolor=PRINT * 2.2, edgecolor="k", linewidth=0.8))
    up = lambda pts: [(y, z + COMB_T) for y, z in pts]
    ax.add_patch(Polygon(up([(-CHEEK_HALF, 0), (CHEEK_HALF, 0), (CHEEK_HALF, CRADLE_H), (-CHEEK_HALF, CRADLE_H)]), facecolor=PRINT * 1.6, edgecolor="k", linewidth=0.8))
    ax.add_patch(Polygon(up(slot_outline(SLOT_B, False)), facecolor="white", edgecolor="k", linewidth=0.8))
    ax.add_patch(Rectangle((-SLOT_B + 0.4, COMB_T + FLOAT_LO - HEX_R), 2 * SLOT_B - 0.8, TRAVEL + 2 * HEX_R, facecolor=(0.3, 0.55, 0.9, 0.18), edgecolor="none"))
    ang = np.radians(np.arange(6) * 60)
    for (y, z), label, shade in (((CHEEK_HALF + 12, MOUTH_Z), "1", 1.0), ((0, MOUTH_Z), "2", 0.45), ((0, FLOAT_MID), "3", 1.0), ((0, HANG_Z), "H", 0.25)):
        ax.add_patch(Polygon(np.column_stack([y + HEX_R * np.sin(ang), COMB_T + z + HEX_R * np.cos(ang)]), facecolor=(0.80, 0.66, 0.45, shade), edgecolor=(0, 0, 0, max(shade, 0.4)), linewidth=0.8))
        ax.text(y, COMB_T + z, label, ha="center", va="center", fontsize=15)
    ax.annotate("", (9.5, COMB_T + MOUTH_Z), (CHEEK_HALF + 3.5, COMB_T + MOUTH_Z), arrowprops=dict(arrowstyle="->", color="crimson", lw=2.5))
    ax.annotate("", (-15, COMB_T + FLOAT_MID), (-15, COMB_T + MOUTH_Z), arrowprops=dict(arrowstyle="->", color="crimson", lw=2.5))
    ax.annotate("", (-18, COMB_T + FLOAT_LO), (-18, COMB_T + FLOAT_LO + TRAVEL), arrowprops=dict(arrowstyle="<->", color="royalblue", lw=2))
    ax.text(-20, COMB_T + FLOAT_MID, "floats\n%.1f mm" % TRAVEL, fontsize=13, ha="right", va="center", color="royalblue")
    ax.plot([-FILM_E, -FILM_E], [COMB_T + FLOAT_MID, COMB_T + CRADLE_H + 12], color=FILM, lw=5, alpha=0.8)
    ax.text(-FILM_E + 2, COMB_T + CRADLE_H + 7, "film, pulled only by\nthe spool's weight", color=FILM * 0.75, fontsize=13)
    ax.text(0, -7, "mid rail", fontsize=13, ha="center", va="center", color="white"); ax.text(HALF_DEEP + 1, COMB_T / 2, "comb", fontsize=12, va="center")
    ax.text(CHEEK_HALF + 3, COMB_T + MOUTH_Z + 11, "front\nof door", fontsize=13)
    ax.set_xlim(-40, 34); ax.set_ylim(-15, COMB_T + CRADLE_H + 16); ax.set_aspect("equal"); ax.axis("off")


def draw_grip(ax):
    """The spool cut across: Tobias's core, hood and roller, the bolt down the middle, and the leader's path."""
    parti, _ = partners()
    for ring in parti.grip_section().to_polygons():
        ax.add_patch(Polygon(np.asarray(ring), facecolor=PRINT * 1.6, edgecolor="k", linewidth=0.8))
    ax.add_patch(plt.Circle((0, 0), BOLT_D / 2, facecolor=STEELY, edgecolor="k", linewidth=0.8))
    phi, r = parti.roller_seat()
    ax.add_patch(plt.Circle((r * np.cos(np.radians(phi)), r * np.sin(np.radians(phi))), parti.ROLLER / 2, facecolor=(0.80, 0.66, 0.45), edgecolor="k", linewidth=0.8))
    wrap = spool_facts()["roll_step"] + 60 * WRAP_DRAWN
    a = np.radians(np.linspace(-wrap, phi + 14, 120)); rr = parti.ANVIL_R + 0.25
    ax.plot(rr * np.cos(a), rr * np.sin(a), color=FILM, lw=3.5)
    end = rr * np.array([np.cos(a[0]), np.sin(a[0])]); along = np.array([np.sin(a[0]), -np.cos(a[0])])
    ax.plot([end[0], end[0] + 17 * along[0]], [end[1], end[1] + 17 * along[1]], color=FILM, lw=3.5)
    ax.text(end[0] + 17 * along[0], end[1] + 17 * along[1] - 1.5, "to the other spool", fontsize=13, va="top", ha="center")
    ax.text(13.5, 9, "hood and loose roller\n(Tobias's grip): a pull on the\nfilm rolls the roller tight", fontsize=13, va="center")
    ax.text(13.5, -3, "steel bolt: axle, one\njournal, and the weight", fontsize=13, va="center")
    ax.annotate("", (2, 0), (13, -3), arrowprops=dict(arrowstyle="-", color="k", lw=0.8)); ax.annotate("", (5.5, 9.5), (13, 9), arrowprops=dict(arrowstyle="-", color="k", lw=0.8))
    ax.set_xlim(-20, 46); ax.set_ylim(-25, 15); ax.set_aspect("equal"); ax.axis("off")


def picture(path):
    twisted, flat = strips(), strips_flat()
    newtons = spool_weight()[0]
    fig = plt.figure(figsize=(40, 20))
    grid = fig.add_gridspec(2, 7, width_ratios=[0.95, 1.0, 1.0, 1.0, 1.0, 1.0, 0.5], height_ratios=[1.0, 0.92], left=0.006, right=0.994, bottom=0.008, top=0.89, wspace=0.04, hspace=0.16)
    def panel(spot, title, size=15):
        ax = fig.add_subplot(spot); ax.set_title(title, fontsize=size); return ax
    back = lambda sign: ((0, 0) if sign > 0 else (-ZONE_W, 0), ZONE_W, ZONE_H)
    dark = PRINT * 1.5
    paint(panel(grid[:, 0], "front face, whole door, half-twist (UNTRIED)\npale fins, edge-on between the strips"), scene(twisted, whole_door=True), 0, 0, 0.9, backdrop=back(1))
    paint(panel(grid[0, 1], "rear face, half-twist, dark fins: the same figure;\neach strip shows its other side"), scene(twisted, fin_colour=dark), 180, 0, 0.7, backdrop=back(-1))
    paint(panel(grid[0, 2], "front face, every strip HUNG FLAT, pale fins: what the owner\nhas if the twist fails (same combs, cradles, spools and fins)"), scene(flat), 0, 0, 0.7, backdrop=back(1))
    paint(panel(grid[0, 3], "rear face, every strip hung flat, dark fins"), scene(flat, fin_colour=dark), 180, 0, 0.7, backdrop=back(-1))
    paint(panel(grid[0, 4], "30 degrees off square, pale fins: the fins close\nthe gaps and stand in front of part of the film"), scene(twisted), 30, 0, 0.7)
    paint(panel(grid[0, 5], "30 degrees off square, dark fins\n(any filament: they guard and louvre the same)"), scene(twisted, fin_colour=dark), 30, 0, 0.7)
    paint(panel(grid[0, 6], "across the room", 14), scene(twisted, whole_door=True), 0, 0, 4.5, backdrop=back(1))
    paint(panel(grid[1, 1], "on the mid rail, strips 4 and 5 (fins cut short to show):\ncomb with fin stubs, cradle between its pegs, floating\nspool with hood and steel bolt, fin feet", 14), scene(twisted, which=(3, 4), y0=-20, y1=120), 28, 24, 0.2)
    paint(panel(grid[1, 2], "under the top rail, strips 4 and 5, from below:\nthe same cradle upside down, spool hanging in its\nhooks; fin heads in the comb's forks", 14), scene(twisted, which=(3, 4), y0=ZONE_H - 125, y1=ZONE_H + 20), 30, -26, 0.2)
    draw_slot(panel(grid[1, 3], "the lower spool: in at 1, across to 2,\nlet down to 3, where it floats. H: where it\nhangs when the cradle is under the top rail", 14))
    notes = grid[1, 4:6].subgridspec(2, 1, height_ratios=[1.0, 1.0], hspace=0.05)
    draw_grip(panel(notes[0], "the leader in its spool, cut across: nothing the film meets is under 7.0 mm radius", 14))
    ax = panel(notes[1], ""); ax.axis("off")
    ax.text(0.0, 1.0, "Per strip, seven moves; fingers touch spools and leader only:\n"
                      "1  Push the leader's end 8 mm under the hood of a spool; a tug locks it.\n"
                      "2  Wind any spare onto the core.   3  Hang that spool in the top cradle.\n"
                      "4  Tail under the hood of a second spool.   5  Wind until it reaches the lower cradle.\n"
                      "6  Turn it half a turn about the strip (or not: a flat strip).\n"
                      "7  In through the mouth and let it down. It floats; its %.2f N keeps the strip straight.\n"
                      "Out: lift to the mouth, slide out, push the film in a little to free the roller.\n\n"
                      "Square on, four of a twisted strip's twelve frames (near the middle; which four differs\n"
                      "from strip to strip) are seen under half width. Those are read from the side.\n"
                      "Film is drawn plain amber, as an ideal twist. Real film will wrinkle or facet a little;\n"
                      "nobody has tried it. Test first: presa/PROVA.md, one dead roll, no printing." % newtons, fontsize=16, va="top", transform=ax.transAxes)
    parts = panel(grid[1, 6], "my two prints,\nand the bolt", 14)
    paint(parts, [(tris_of(cradle().rotate([-90, 0, 0])), PRINT * 1.5, "print"), (tris_of(spool().rotate([-90, 0, 0]).translate([0, -85, 0])), PRINT * 2.3, "print"),
                  (tris_of(bolt().rotate([-90, 0, 0]).translate([32, -95, 0])), STEELY, "print")], 35, 25, 0.3)
    fig.suptitle("Tortile in a persiana, UNTRIED: nine uncut strips of 120 film between printed spools, in bays between guard fins. Nobody has twisted a strip or printed a part.\n"
                 "Ines Carrara's film, cradles and spools; Tobias Renko's combs and leader grip; Amara Okafor-Lindqvist's fins. Film drawn amber and see-through, darker at a slant.", fontsize=22)
    fig.savefig(path, dpi=52, facecolor="white"); plt.close(fig)


def main():
    parts = {"culla": cradle(), "rocchetto": spool()}
    parts["proof"] = parts["culla"] + parts["rocchetto"].translate([0, 34, 0])          # one of each on a plate
    checks(parts)
    for name, solid in parts.items():
        b = solid.bounding_box()
        kit.to_mesh(solid.translate([-(b[0] + b[3]) / 2, -(b[1] + b[4]) / 2, -b[2]])).export(os.path.join(HERE, "curva-%s.stl" % name))
    if "--no-picture" not in sys.argv:
        picture(os.path.join(HERE, "curva.png"))


if __name__ == "__main__":
    main()
