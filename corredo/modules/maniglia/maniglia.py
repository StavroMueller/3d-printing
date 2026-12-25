"""Maniglia (the handle) - a Corredo module: a carry handle as a CASSETTE any case can adopt.

One idea: the grip bar hangs on two swinging links (after the Panasonic Toughbook CF-33; the inside is invented).
Each link turns on an M3 in the cassette and carries an M3 pin whose two printed cups run in grooves inside the bar.
Stowed, the links fold flat inside the bar and the bar lies flush in the cassette's notch.
Each link's foot carries a heel, a cam lobe as wide as the swing; a printed hook spring beside it puts its nose on one flank of the heel when the
bar is stowed and on the other when it is out, and the same flanks are the hard stop. The spring acts in the plane of the link (radially), so the link's
float across its pocket is not in the click. The grip's section is two numbers, GRIP_ACROSS and GRIP_TALL; its rounding follows from them.

Run alone:  cd corredo && python3 -I modules/maniglia/maniglia.py        (--no-render skips the sheet)
As a module: `import maniglia; M = maniglia.cassette(case_t=<host PETG thickness>, sole_proud=<host foot height>)` builds every part and
returns them with all the numbers below; nothing is printed, written or drawn until M.main() is called.
Frame: x along the host's edge (0 = middle of the cassette), y out of the edge (0 = the mounting face),
z through the thickness (0 and CASE_T = the host's two PETG faces).

=== INTERFACE: what a host case must provide (also in facts.json under "interface") =====================
 * A straight edge CASE_T thick (the host sets it; 43 mm when run alone) with a flat face at y = 0 at least 208 mm long.
   Behind that face the host's wall must be 7 mm of solid PETG wherever bolts and keys are, |x| <= 67.9; beyond that the face must
   stay flat but the host's ordinary wall will do.
 * Eight M3 bolts on an 18 mm pitch at x = -63, -45, -27, -9, +9, +27, +45, +63, zig-zag in z: 11, CASE_T - 11, 11, ... (from the
   z = 0 face). Each is an M3x8 cap screw driven from the cassette's notch floor (head sunk 3.2 mm there) into an M3 nut trapped in
   the HOST: a slot 5.7 wide (x) by 2.6 (y) at y = -4.9 .. -2.3, entered from the nearer outside face (or any face the host can
   reach), with a 3.4 mm bore from the face to y = -6.5.
 * Four keys ON THE HOST: ribs 6.0 wide (x), 2.0 proud (y), the host's full thickness in z, centred on x = -54, -18, +18, +54.
   The cassette carries the matching grooves (6.6 wide, 2.4 deep). The keys take shear along the edge, the bolts only clamp.
 * A seam between two host parts may lie in |x| < 4 (four bolts and two keys each side: a splice), or between two bolts where no
   key stands, |x| from 32.3 to 36.6 (six bolts and three keys one side, two and one the other; tested on Compasso at +33.8).
 * Keep clear: nothing of the host above y = 0 for |x| < 104.5; the bar sweeps up to y = 49.5 when out.
   The host may carry its own band of the same 21.2 mm height beyond |x| = 104.5.
 * Four TPU soles, two on each outside face, stand SOLE_PROUD (the host's foot height, 0.3 by default) out of the cassette, so its
   edge meets a desk in the plane of the host's TPU feet and never on bare PETG. Each is a keel_strip: a dovetail keel pressed into an undercut channel, the attachment proven on Compasso's skids. No glue, replaceable.
 * Left-right and face-face symmetric: the cassette cannot be mounted the wrong way round.
"""
import os, sys, json, types
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
import kit, render
from manifold3d import Manifold, CrossSection, OpType, JoinType

NAME = "maniglia"

# --- TPU on PETG: one attachment, used by the cassette's soles and by any host's runners and pads -------------------------------------
# A TPU strip whose back is a dovetail keel, pressed into an undercut channel in the PETG's bed face. It is the dovetail proven in print
# on Compasso's skids, turned inside out: there a PETG rail (2.0 root, 3.6 crest, 1.2 high) carries a TPU slab; here the TPU is the male
# part and has to pass through its own mouth, in flanges 5.6 to 6 mm wide. So the neck is 2.4 mm (four beads of a 0.6 nozzle, where the
# skid's PETG root is 2.0), the undercut is 0.5 a side (the skid's is 0.8: 1.2 mm of PETG has to stay either side of the channel), and the
# flank keeps the skid's slope. The ends are raked the same way: the keel is undercut on all four sides.
KEEL = dict(w=4.4,            # the foot: what stands proud and touches the table
            neck=2.4,         # the keel at the mouth
            under=0.5,        # undercut per side
            slope=1.2 / 0.8,  # flank height per mm of undercut: the skid rail's
            land=0.2,         # straight crest above the flank
            lead=(0.3, 0.45), # lead chamfer on the crest, in and up (the flank's own slope), to start the keel into the mouth
            play=0.1,         # channel bigger than keel, per side (the mouth is on the bed, where the first layer spreads)
            room=0.2)         # channel deeper than keel
KEEL["crest"] = KEEL["neck"] + 2 * KEEL["under"]
KEEL["shoulder"] = (KEEL["w"] - KEEL["neck"]) / 2                                            # 45 degrees from the foot's edge to the neck
KEEL["flank"] = KEEL["under"] * KEEL["slope"]
KEEL["tall"] = KEEL["shoulder"] + KEEL["flank"] + KEEL["land"] + KEEL["lead"][1]            # keel height above the PETG face
KEEL["deep"] = KEEL["tall"] + KEEL["room"]                                                  # channel depth into the PETG
KEEL["roof"] = KEEL["crest"] + 2 * KEEL["play"] - 2 * KEEL["lead"][0]                        # the bridge that closes the channel


def keel_strip(length, proud, cut=False, crest=None):
    """TPU strip lying along +x from 0 to length, centred on y = 0. The PETG face is z = 0 and the strip stands `proud` below it.
    Going into the PETG: 45 degree shoulders close the foot to the neck, the flank opens to the crest, a short land, a lead chamfer.
    Printed foot down nothing overhangs more than 45 degrees; the channel (cut=True), printed mouth down, the same, under a KEEL['roof']
    bridge. crest: another crest width for a strip that goes into the same channel tighter or easier (its length is not changed)."""
    k = KEEL; p = k["play"] if cut else 0.0; sh = k["shoulder"]
    def half(a, c):
        n = a - sh; z1 = sh + k["slope"] * (c - n); z2 = sh + k["flank"] + k["land"]; z3 = z2 + k["lead"][1] + (k["room"] if cut else 0.0)
        assert z1 <= z2 + 1e-9 and n > 0, "crest too wide for the channel, or strip too short"
        r = [(a + p, -1.0 if cut else -proud), (a + p, 0.0), (n + p, sh), (c + p, z1), (c + p, z2), (c + p - k["lead"][0], z3)]
        return CrossSection([r + [(-x, z) for x, z in reversed(r)]])
    across = Manifold.extrude(half(k["w"] / 2, k["crest"] / 2 if crest is None or cut else crest / 2), length + 2).transform([[0, 0, 1, -1], [1, 0, 0, 0], [0, 1, 0, 0]])
    along = Manifold.extrude(half(length / 2, length / 2 - sh + k["under"]), k["w"] + 2).rotate([90, 0, 0]).translate([length / 2, k["w"] / 2 + 1, 0])
    return across ^ along


def channel_wall(channel, solid, above=0.7, limit=3.0):
    """Least PETG round a keel channel cut in `solid` (mouth on z = 0), found by growing the channel sideways and upward until it breaks
    out. Returns (mm to the nearest 0.1, bounds of where it broke out). The first `above` mm are left out: there the foot's own recess
    flares to the face like a chamfer, and the PETG beside it starts as thin as the foot is close to the wall's face."""
    ch = channel ^ Manifold.cube([4000, 4000, 100]).translate([-2000, -2000, above]); whole = solid + ch
    for t in np.arange(0.1, limit + 0.01, 0.1):
        grown = Manifold.batch_boolean([ch.translate([np.cos(w) * (t - 0.01), np.sin(w) * (t - 0.01), 0]) for w in np.radians(np.arange(0, 360, 30))] + [ch.translate([0, 0, t - 0.01])], OpType.Add)
        out = grown - whole
        if out.volume() > 0.01:
            return round(float(t - 0.1), 1), [round(float(v), 1) for v in out.bounding_box()]
    return limit, None


def keel_hold(crest=None, modulus=26.0, friction=0.4, band=0.5):
    """What it takes to press a keel in or pull it out, per mm of strip: an ESTIMATE from assumed figures, not a measurement. The crest is
    squeezed to the mouth's width; TPU 95A is taken as linear at `modulus` MPa, bearing on the mouth's edge over `band` mm of height, and
    the edge rides the flank (or the lead, which has the same slope) as a wedge with `friction`. Solid rubber is stiffer than this in
    plane strain and a printed keel is softer than solid, so read the result as good to a factor of two or three either way."""
    k = KEEL; c = k["crest"] if crest is None else crest; mouth = k["neck"] + 2 * k["play"]; a = np.arctan2(1.0, k["slope"])
    strain = (c - mouth) / c; side = modulus * strain * band
    per_mm = 2 * side * (np.sin(a) + friction * np.cos(a)) / (np.cos(a) - friction * np.sin(a))
    return {"crest_mm": c, "mouth_mm": round(mouth, 2), "hooked_behind_each_edge_mm": round((c - mouth) / 2, 2), "squeeze_pct": round(100 * strain, 1),
            "N_per_mm_of_strip": round(float(per_mm), 1), "assumed": {"TPU_modulus_MPa": modulus, "friction": friction, "bearing_band_mm": band}}


def cassette(case_t=None, sole_proud=0.3):
    """Build the whole cassette for a host edge case_t thick (default: the bag limit in devices.json) whose TPU feet stand sole_proud.
    Returns a namespace of every parameter, part, pose function, clash figure and fact; its main() writes STLs, facts and the sheet."""
    # --- Parameters -----------------------------------------------------------------------------------
    CASE_T = kit.size("bag")[2] if case_t is None else float(case_t); ZM = CASE_T / 2   # the host's PETG thickness; the links run on the middle plane
    SOLE_PROUD = float(sole_proud)                 # how far the TPU soles stand out of each face: the host's feet (and pads)
    RUN = 0.3                                      # running clearance per side on every sliding fit (0.6 on a width)
    M3_CLEAR, NUT_AF, NUT_T, HEAD_D = 3.4, 5.7, 2.6, 6.2   # clearance bore, nut slot across flats and thickness, head counterbore
    SILL = 5.0                                     # cassette under the notch: 3.2 for a sunk cap head + 1.8 under it
    SKIN = 1.2                                     # TPU grip skin, two 0.6 perimeters
    # TPU sole on each cheek's outside face: a keel_strip in its channel
    SOLE = dict(x0=78.0, x1=94.0, y=8.2, w=KEEL["w"])
    GRIP_ACROSS, GRIP_TALL = 23.8, 16.2            # THE GRIP'S SECTION with its skin: across the case's thickness, and tall. One line to change when the
                                                   # Toughbook CF-33's caliper figures arrive (scan: 22 to 25 across); the rounding below follows from these two
    LIP = 3.6                                      # grip material under the runner groove
    CUP_D, CUP_H, CUP_FLOOR = 9.0, 4.5, 1.2        # printed cup on each end of a pin: traps the nut (or head), runs in the groove
    NUT_C = NUT_AF / np.sqrt(3)                     # a nut slides in flats first: the slot's blind end is a corner's reach past the axis
    WASHER_D = 6.6                                 # round seat for a 6.2 lock washer under the nut
    GROOVE_W, GROOVE_D = CUP_D + 2 * RUN, CUP_H + 0.4
    BAR_Y0 = SILL + SKIN                           # underside of the grip's PETG when stowed
    PIVOT_Y = BAR_Y0 + LIP + GROOVE_W / 2          # link pivots, and the pins when stowed
    TOP_WALL = GRIP_TALL - SKIN - LIP - GROOVE_W   # grip material over the runner groove (1.8 at 16.2 tall)
    BAND = SILL + GRIP_TALL                        # what the cassette adds to the case height: the bar stows flush in it
    assert TOP_WALL >= 1.2 - 1e-9, "grip too low: %.1f mm is the least that leaves 1.2 mm over the runner groove" % (SKIN + LIP + GROOVE_W + 1.2)
    assert BAND <= 21.2 + 1e-9, "grip taller than 16.2 mm stands out of the 21.2 mm band every host was cut for (INTERFACE)"
    LINK_T, LINK_W, FOOT_R = 6.0, 9.0, 6.4         # the link's section AT THE PIN, where the grip's channel and the M3x12 pin fix it
    BOSS, RAMP = 4.0, 2.4                          # the link's ROOT is this much thicker, on one face only (the face that prints upward); its ramp's run
    RIB = 1.2                                      # between boss and pin the same face stands this much proud: one flange of the grip is cut back for it
    BELLY, BELLY_IN, BELLY_END, BELLY_R = 4.2, 5.0, 22.0, 1.5   # and the under edge swells this far where the boss runs out, from and to these distances from the pivot
    HALF = LINK_T / 2 + RUN                        # half the height of the link pocket and of the bar's channel
    SLEEVE_D = 6.4                                 # printed sleeve round each pivot screw; the link foot bore is this + 2 RUN
    SWING, RISE, OPEN_W = 55.0, 28.25, 120.0       # link swing (deg), bar rise, finger opening wanted
    ARM_R = RISE / np.sin(np.radians(SWING))       # pivot to pin
    PIN_OUT = OPEN_W / 2 + LINK_W / 2 / np.sin(np.radians(SWING))   # pin x when out (outer groove end = the travel stop)
    PIVOT_X = PIN_OUT + ARM_R * np.cos(np.radians(SWING))
    PIN_STOW = PIVOT_X - ARM_R
    # The boss may reach from the pivot only as far as never to enter the grip's runner grooves or the lip under them: 1.2 mm of grip stays between
    ROOT_R = float(np.floor(10 * np.sqrt((PIVOT_X - PIN_OUT - GROOVE_W / 2 - 1.2 - RUN) ** 2 - (LINK_W / 2) ** 2)) / 10)
    CAS_X = 104.0                                  # cassette half-length
    RAKE = np.tan(np.radians(20.0))                # notch ends and bar ends lean out 20 degrees
    BAR_X = 73.0                                   # grip half-length at its underside
    FLANGE = GRIP_ACROSS / 2 - SKIN - HALF         # PETG each side of the link channel: runner groove, a wall, and the skin's lip groove in it
    GRIP_MIN = 2 * (HALF + GROOVE_D + 1.2 + 1.2 + SKIN)   # channel + groove + 1.2 wall + 1.2 lip groove + skin, both sides: the least across with these cups
    assert GRIP_MIN - 1e-9 <= GRIP_ACROSS <= CASE_T - 2.0, "grip across must lie between %.1f (runner cups) and %.1f (the cassette)" % (GRIP_MIN, CASE_T - 2.0)
    LIP_Y = BAND - 5.6                             # middle of the skin's lip and its groove in each face of the grip
    R_UNDER_MAX = min(0.65 * (GRIP_ACROSS / 2 - SKIN), (LIP_Y - 1.6 - BAR_Y0) / (2 - np.sqrt(2)))   # underside radius wanted: as big as leaves a flat for the lip
    R_TOP_MAX = min(4.0, (BAND - LIP_Y - 1.5) / (2 - np.sqrt(2)))                                   # top corner radius wanted; both are cut back below to
                                                                                                    # leave 1.2 mm of PETG round the runner grooves
    CROWN, SWELL = 0.5, 0.8                        # how far the top falls from its middle to its corners; how much thicker each side of the skin is at mid-length
    BAR_T = 2 * (HALF + FLANGE)                    # grip in PETG, across
    SOLID_X = PIN_STOW - LINK_W / 2 - 0.9          # the grip is solid between the folded link tips
    RIB_END = ARM_R - CUP_D / 2 - RUN              # the rib stops short of the runner cup that sits on the link's face
    ROOT_C = 0.8                                   # chamfer in the blind corner of each link channel, where the grip's prong springs from the solid middle
    GRIP_SCREWS, GRIP_Y = (12.0, 34.0), BAR_Y0 + 6.5
    # Detent, round two: the spring acts RADIALLY on the heel (in the plane of the link), so the link's float across its pocket is out of it.
    TAIL_R, EDGE = 9.0, 0.4                        # heel (a cam lobe) on the link foot; plain elephant-foot chamfer on its edges
    NOSE_DEG, FLANK = 250.0, 45.0                  # where the spring's nose stands, seen from the left pivot; slope of nose and heel flanks from the tangent
    RIDE, SEAT, TOL = 2.0, 0.4, 0.3                # nose lift to pass the heel / spring deflection left when clicked home / what each dimension may be out
    CREST, NOSE_H, FLANK_H = 1.2, 3.0, 2.5         # nose: flat crest, height under the beam, height of its flanks
    SPINE_T, SLOT, T_ROOT, T_TIP, TAPER = 2.0, 0.8, 1.65, 1.2, 0.6    # spring: spine on the end wall, slot, beam thickness at root and nose, taper exponent
    SPRING_H = 9.0                                 # spring height (it is taller than the link is thick)
    SPRING_W = {"soft": 4.5, "standard": 6.5, "firm": 9.0}          # height of the bending beam: the three strengths. Same shape, same strain
    PK = SPRING_H / 2 + RUN                        # half the height of the spring pocket
    BOLT_X = [-63.0 + 18.0 * k for k in range(8)]; BOLT_Z = [11.0 if k % 2 == 0 else CASE_T - 11.0 for k in range(8)]
    KEY_X, KEY_W, KEY_H = (-54.0, -18.0, 18.0, 54.0), 6.0, 2.0
    HOST_WALL = 7.0
    LAND_X = BOLT_X[-1] + NUT_AF / 2 + 2.0             # the host wall must be HOST_WALL deep out to here; beyond, only flat
    SEAM_WINDOW = (27.0 + NUT_AF / 2 + 2.4, 45.0 - NUT_AF / 2 - 5.6)   # a seam between the +-27 and +-45 bolts: clear of both nut traps
    CLAMP = (99.3, 4.1)                            # second screw through each cheek (moved 0.5 out of the spring's way)
    NUT_IN = 6.0; CBORE = CASE_T - 30.0 - NUT_IN    # M3x30 across the thickness: nut slot 6 in from one face, head sunk what is left on the other (7 at 43)
    assert 3.4 <= CBORE <= 9.0, "an M3x30 does not suit a %g mm edge" % CASE_T
    E_PETG, MU = 2000.0, 0.3                       # ASSUMED: modulus MPa, PETG on PETG friction
    S_IN, S_ACROSS, S_STEEL = 25.0, 10.0, 400.0    # ASSUMED allowables, MPa
    STATIC, SNATCH, HAND = 27.0, 100.0, 100.0
    SEG = 64
    STEEL = np.array([0.62, 0.64, 0.67])

    rect = lambda x0, x1, y0, y1: CrossSection.square([x1 - x0, y1 - y0]).translate([x0, y0])
    disc = lambda r, x=0.0, y=0.0: CrossSection.circle(r, SEG).translate([x, y])
    ext = lambda cs, z0, z1: Manifold.extrude(cs, z1 - z0).translate([0, 0, z0])
    cyl = lambda r, x, y, z0, z1, n=SEG: Manifold.cylinder(z1 - z0, r, r, n).translate([x, y, z0])
    box = lambda x0, x1, y0, y1, z0, z1: Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])
    union = lambda items: Manifold.batch_boolean(list(items), OpType.Add)
    union2 = lambda items: CrossSection.batch_boolean(list(items), OpType.Add)
    mirror = lambda m: m.mirror([1, 0, 0])
    turn = lambda m: m.rotate([0, 180, 0]).translate([0, 0, CASE_T])       # half a turn about the y axis through the middle
    u = lambda deg: np.array([np.cos(np.radians(deg)), np.sin(np.radians(deg))])
    def sector(r, a0, a1, x=0.0, y=0.0):
        a = np.radians(np.linspace(a0, a1, 40))
        return CrossSection([[(0.0, 0.0)] + [(r * np.cos(t), r * np.sin(t)) for t in a]]).translate([x, y])
    def prism_x(yz, x0, x1):
        """Polygon drawn in (y, z), extruded along x."""
        return Manifold.extrude(CrossSection([yz]), x1 - x0).transform(np.array([[0, 0, 1.0, x0], [1.0, 0, 0, 0], [0, 1.0, 0, 0]]))
    def poly(pts):
        """A simple polygon as a CrossSection, whichever way round its points were given."""
        pts = [(float(q[0]), float(q[1])) for q in pts]
        return CrossSection([pts if sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(pts, pts[1:] + pts[:1])) > 0 else pts[::-1]])
    def along_y(xz, y0, y1):
        """Polygon drawn in (x, -z), extruded along y."""
        a = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(xz, xz[1:] + xz[:1]))
        return Manifold.extrude(CrossSection([xz if a > 0 else xz[::-1]]), y1 - y0).transform(np.array([[1.0, 0, 0, 0], [0, 0, 1.0, y0], [0, -1.0, 0, 0]]))
    def cham(cs, z0, z1, c):
        """Convex outline extruded z0..z1 with a 45 degree chamfer round its lower edge (elephant-foot relief, soft edge)."""
        return Manifold.batch_hull([ext(cs.offset(-c, JoinType.Miter, 2.0), z0, z0 + 0.01), ext(cs, z0 + c, z1)])
    def teardrop_y(r, x, z, y0, y1):
        """Hole along y that prints with z up: a plain circle, or with kit.TEARDROP_HOLES a 45 degree roof on it."""
        k = r / np.sqrt(2)
        cs = disc(r) + CrossSection([[(-k, k), (k, k), (0.0, r * np.sqrt(2))]]) if kit.TEARDROP_HOLES else disc(r)
        return Manifold.extrude(cs, y1 - y0).transform(np.array([[1.0, 0, 0, x], [0, 0, -1.0, y1], [0, 1.0, 0, z]]))
    def cbore_up(x, y, depth):
        """Counterbore on the bed face for a cap head, with a two-step roof so nothing bridges round a hole."""
        return union([cyl(HEAD_D / 2, x, y, -1, depth), box(x - HEAD_D / 2, x + HEAD_D / 2, y - M3_CLEAR / 2, y + M3_CLEAR / 2, depth - 0.01, depth + 0.3),
                      box(x - M3_CLEAR / 2, x + M3_CLEAR / 2, y - M3_CLEAR / 2, y + M3_CLEAR / 2, depth, depth + 0.6)])
    def on_bed(m):
        b = m.bounding_box()
        return m.translate([-(b[0] + b[3]) / 2, -(b[1] + b[4]) / 2, -b[2]])

    # --- Kinematics -------------------------------------------------------------------------------------
    P = np.array([-PIVOT_X, PIVOT_Y])                            # left pivot; everything on the right is the mirror
    # The heel is a cam lobe as wide as the swing. The nose stands at one fixed angle: on one flank of the heel when stowed, on the other when out,
    # and each flank is also parallel to the nose's own flank there, so they meet face to face.
    HEEL_C = NOSE_DEG - SWING / 2                                # middle of the heel in the link's frame (link along +x)
    R_FREE = TAIL_R - RUN - RIDE - SEAT                          # nose crest, spring relaxed. The spring pushes the link RUN off centre: allowed for here
    R_BEAM = R_FREE + NOSE_H                                     # inside face of the beam over the nose
    _rh, _th, _f = u(NOSE_DEG), u(NOSE_DEG + 90), np.radians(FLANK)
    def heel_2d():
        """Heel in the pivot's frame, link stowed: a disc of TAIL_R cut by the two flank planes. Convex."""
        c0 = -CREST / 2 * _th + (TAIL_R - RIDE) * _rh            # where the crest's corner rests on the stowed flank
        n = np.sin(_f) * _th + np.cos(_f) * _rh                  # that flank's outward normal
        d = np.array([-n[1], n[0]])
        hp = [c0 + 40 * d, c0 - 40 * d, c0 - 40 * d - 80 * n, c0 + 40 * d - 80 * n]
        ax = np.radians(HEEL_C); m = np.array([[np.cos(2 * ax), np.sin(2 * ax)], [np.sin(2 * ax), -np.cos(2 * ax)]])   # mirror in the heel's own axis
        return sector(TAIL_R, HEEL_C - 80, HEEL_C + 80) ^ poly(hp) ^ poly([m @ q for q in hp])
    HEEL = heel_2d()
    _hb = np.array([q for q in HEEL.to_polygons()[0] if abs(np.hypot(*q) - TAIL_R) < 1e-3])
    HEEL_TOP = float(np.degrees(np.ptp(np.unwrap(np.arctan2(_hb[:, 1], _hb[:, 0])))))   # angle the heel's full-height top spans
    RIDGE_AT = TAIL_R - RIDE / 2                                 # mean radius of the flank contact
    D = P + RIDGE_AT * u(NOSE_DEG)
    OPEN_H = RISE
    assert abs(2 * (PIN_OUT - LINK_W / 2 / np.sin(np.radians(SWING))) - OPEN_W) < 1e-6 and OPEN_H >= 25
    assert PIVOT_Y + FOOT_R <= BAND and TAIL_R - RIDE >= FOOT_R + 0.5 and FLANK_H >= RIDE + 0.3 and HEEL_TOP > 10

    # --- Link: one flat symmetric plate, the same on both sides ----------------------------------------------
    def build_link():
        """Link frame: pivot at the origin, pin at (ARM_R, 0), heel pointing down and back. Printed flat, one face only (it is handed by its heel:
        the right-hand link is the same print turned over)."""
        w, top = LINK_W / 2, LINK_T + BOSS
        both = lambda cs, c: Manifold.batch_hull([cham(cs, 0, top - 0.4, c), ext(cs.offset(-0.4, JoinType.Miter, 2.0), top - 0.01, top)])   # and 0.4 off the top edge
        body = union([both(disc(FOOT_R), 0.4), cham(rect(0, ARM_R, -w, w), 0, LINK_T, 0.4), cham(belly_2d(), 0, LINK_T, 0.4),
                      cham(disc(w, ARM_R), 0, LINK_T, 0.4), both(HEEL, EDGE),
                      Manifold.batch_hull([ext(rect(0, ROOT_R, -w, w), LINK_T - 0.4, LINK_T), ext(rect(0, ROOT_R - RAMP, -w, w), top - 0.01, top)]),    # the ramp
                      ext((rect(0, RIB_END - RIB, -w, w) + belly_2d()) ^ rect(0, RIB_END - RIB, -40, 40), LINK_T - 0.4, LINK_T + RIB),                # the rib
                      Manifold.batch_hull([ext(rect(RIB_END - RIB - 0.1, RIB_END, -w, w), LINK_T - 0.4, LINK_T), ext(rect(RIB_END - RIB - 0.1, RIB_END - RIB, -w, w), LINK_T + RIB - 0.01, LINK_T + RIB)])])
        return body - cyl(SLEEVE_D / 2 + RUN, 0, 0, -1, top + 1) - cyl(M3_CLEAR / 2, ARM_R, 0, -1, LINK_T + 1)
    def belly_2d():
        """The swelling on the link's under edge, link frame: a triangle with its point where the boss's ramp ends, drawn up to the centre line so that only
        the point is rounded."""
        w = LINK_W / 2
        tri = poly([(BELLY_IN - w * (ROOT_R - BELLY_IN) / BELLY, 0.0), (ROOT_R, -w - BELLY), (BELLY_END + w * (BELLY_END - ROOT_R) / BELLY, 0.0)])
        return tri.offset(-BELLY_R, JoinType.Round, 2.0, 32).offset(BELLY_R, JoinType.Round, 2.0, 32) ^ rect(0, ARM_R, -40, 0)
    def boss_2d():
        """Everything of the link that is thicker than LINK_T, seen flat: foot, heel and the ramp's foot."""
        return union2([disc(FOOT_R), HEEL, rect(0, ROOT_R, -LINK_W / 2, LINK_W / 2)])
    link = build_link()

    def build_cup():
        """Runner: a round cup with a hexagonal pocket. One goes under the pin's head, one traps its nut. Printed floor down."""
        pocket = union([cyl(NUT_AF / np.sqrt(3), 0, 0, CUP_FLOOR, CUP_H + 1, 6), cyl(WASHER_D / 2, 0, 0, CUP_FLOOR, CUP_FLOOR + 0.9),      # lock washer on the floor,
                        Manifold.cylinder(0.45, WASHER_D / 2, NUT_AF / 2, SEG).translate([0, 0, CUP_FLOOR + 0.9])])                           # a 45 degree roof over it, the nut above
        return cham(disc(CUP_D / 2), 0, CUP_H, 0.4) - pocket - cyl(M3_CLEAR / 2, 0, 0, -1, CUP_H)
    cup = build_cup()

    # --- Spring: a hook. A spine stands against the cheek's end wall, a lug along its roof; the beam hangs from the lug, runs down behind the
    #     heel and curls under it to the nose. Printed flat (this outline on the bed), so it bends in the plane of its layers.
    XW, Y_TOP = -CAS_X + 1.8, BAND - 1.7                          # the end wall's inside face; top of spine and lug
    Y_SP0, LUG_T = 7.8, 2.0                                      # foot of the spine; thickness of the lug
    X_LUG = P[0] - (FOOT_R + 0.4) - 1.4                          # the lug's nose: 1.4 mm of shell between it and the link foot's pocket
    X_LEG = XW + SPINE_T + SLOT                                  # outside face of the beam where it hangs straight
    R_ROOT = P[0] - (X_LEG + T_ROOT)                              # inside face of the beam at the pivot's height, from the pivot
    ROOT = np.array([X_LEG + T_ROOT / 2, Y_TOP - LUG_T])         # where the beam leaves the lug
    L_STR = ROOT[1] - P[1]
    def beam(n=240):
        """Centre line of the beam from root to nose with its thickness: array of (x, y, t)."""
        l_arc = np.radians(NOSE_DEG - 180) * ((R_ROOT + R_BEAM) / 2 + (T_ROOT + T_TIP) / 4); out = []
        for sl in np.linspace(0, L_STR + l_arc, n):
            t = T_ROOT + (T_TIP - T_ROOT) * (sl / (L_STR + l_arc)) ** TAPER
            if sl < L_STR:
                c = np.array([P[0] - (R_ROOT + t / 2), ROOT[1] - sl])
            else:
                g = (sl - L_STR) / l_arc
                c = P + (R_ROOT + (R_BEAM - R_ROOT) * g + t / 2) * u(180 + g * (NOSE_DEG - 180))
            out.append((c[0], c[1], t))
        return np.array(out)
    BEAM = beam()
    def spring_2d(part="all"):
        b = BEAM; d = np.gradient(b[:, :2], axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; nrm = np.c_[-d[:, 1], d[:, 0]]
        side = lambda sg, sel: [tuple(q) for q in (b[sel, :2] + sg * nrm[sel] * b[sel, 2:3] / 2)]
        band = lambda sel: poly(side(1, sel) + side(-1, sel)[::-1])
        q = lambda t, r: tuple(P + t * _th + r * _rh)             # a point in the nose's frame: t along the heel's travel, r from the pivot
        nose = poly([q(-CREST / 2, R_FREE), q(-CREST / 2 - FLANK_H / np.tan(_f), R_FREE + FLANK_H), q(-CREST / 2 - FLANK_H / np.tan(_f), R_BEAM + T_TIP * 0.6),
                              q(0.0, R_BEAM + T_TIP), q(CREST / 2 + 0.6, R_BEAM + T_TIP), q(CREST / 2 + 2.2 / np.tan(_f), R_FREE + 2.2 + 1.3),
                              q(CREST / 2 + 2.2 / np.tan(_f), R_FREE + 2.2)])
        every = slice(None)
        flex = band(every) + nose
        anchor = rect(XW, XW + SPINE_T, Y_SP0, Y_TOP) + rect(XW, X_LUG, Y_TOP - LUG_T, Y_TOP) + rect(X_LEG, X_LEG + T_ROOT, ROOT[1] - 0.5, Y_TOP - LUG_T + 0.1)
        if part == "flex":
            return flex
        if part == "anchor":
            return anchor
        if part == "thin":                                        # the stretch of beam whose height sets the strength: root to just short of the nose
            k = np.where(np.linalg.norm(b[:, :2] - (P + (R_BEAM + T_TIP / 2) * _rh), axis=1) > FLANK_H + CREST + 1.0)[0]
            return band(slice(1, int(k.max()) + 1)).offset(0.05, JoinType.Miter, 2.0)
        whole = flex + anchor
        return whole.offset(0.3, JoinType.Round, 2.0, 24).offset(-0.3, JoinType.Round, 2.0, 24) + whole      # 0.3 fillets in the inside corners, crest left sharp
    def build_spring(w):
        """Spring in the left cheek's own x and y, standing on z = 0, SPRING_H tall; its beam is cut down to w for the softer two."""
        prof = spring_2d()
        m = ext(prof.offset(-0.2, JoinType.Round), 0, 0.21) + ext(prof, 0.2, SPRING_H)       # first layer drawn in 0.2: no elephant foot on the nose
        if w < SPRING_H - 0.01:
            m -= ext(spring_2d("thin"), w, SPRING_H + 1)
        zc = SPRING_H / 2                                         # a groove round the spine's back at mid-height for the shells' lip, and a lead-in each side
        tri = lambda pts: along_y(pts, Y_SP0 - 0.5, Y_SP0 + LIP_LEN + 0.5)
        m -= tri([(XW - 0.1, -(zc - 1.0)), (XW + 0.6, -(zc - 0.3)), (XW + 0.6, -(zc + 0.3)), (XW - 0.1, -(zc + 1.0))])
        m -= tri([(XW - 0.1, 0.1), (XW + 0.5, 0.1), (XW - 0.1, -0.6)]) + tri([(XW - 0.1, -SPRING_H - 0.1), (XW - 0.1, -SPRING_H + 0.6), (XW + 0.5, -SPRING_H - 0.1)])
        return m
    LIP_LEN, LIP_OUT = 4.0, 0.4                                   # the lip that keeps a spring in its shell: a 45 degree ridge on the end wall at the split
    Z_SPR = ZM - SPRING_H / 2
    def leaf_frame(m):
        """From the spring's own frame (standing on z = 0) to its place round the left link."""
        return m.translate([0, 0, Z_SPR])
    leaves = {k: build_spring(w) for k, w in SPRING_W.items()}
    def ridden(deg):
        """The flexing part turned stiffly about its root by deg: near enough the beam's shape for clearances."""
        return spring_2d("flex").translate(list(-ROOT)).rotate(deg).translate(list(ROOT))
    _tip = P + (R_BEAM + T_TIP / 2) * _rh - ROOT
    RIDE_DEG = float(np.degrees((RIDE + SEAT + 3 * TOL) / np.hypot(*_tip)))     # full lift, and a link that sits three tolerances proud

    # --- Cassette shell: ONE part, printed twice. The second is the first turned half a turn about y. -------------------
    def cheek_2d():
        f = lambda y: -(BAR_X + 0.5) - RAKE * (y - SILL)          # left end of the notch
        return CrossSection([[(-CAS_X + 2, 0), (f(0), 0), (f(BAND), BAND), (-CAS_X, BAND), (-CAS_X, 2)]])
    def link_pocket_2d():
        arm = rect(0, 46, -LINK_W / 2 - RUN, LINK_W / 2 + RUN) + belly_2d().offset(RUN, JoinType.Round, 2.0, 24)
        sweep = [arm.rotate(a).translate(list(P)) for a in np.arange(0, SWING + 0.1, 2.5)]
        heel = [HEEL.rotate(a) for a in np.arange(-1.0, SWING + 0.01, 1.0)]                # its last position is exact: the HARD STOP at out
        room = [HEEL.scale([1 + 0.4 / TAIL_R] * 2).rotate(a) for a in np.arange(3.0, SWING - 2.99, 1.0)]
        return union2([disc(FOOT_R + 0.4, *P), union2(heel + room).translate(list(P))] + sweep)
    def spring_pocket_2d():
        """Room for the spring: 0.2 round its anchor but none on the three faces that seat it (end wall, the ledge under the spine, the wall the lug
        butts), and the beam's whole sweep plus 0.3."""
        sweep = union2([ridden(-a) for a in np.linspace(0, RIDE_DEG, 33)]).offset(0.3, JoinType.Round, 2.0, 24)
        anchor = spring_2d("anchor").offset(0.2, JoinType.Miter, 2.0) + rect(XW, X_LEG + 0.2, Y_SP0, Y_TOP)       # the slot is the spine's room to snap past the lip
        pocket = sweep + anchor
        return pocket - rect(XW - 5, XW, 0, BAND) - rect(XW - 1, X_LEG - 0.31, 0, Y_SP0) - rect(X_LUG, X_LUG + 1.3, Y_TOP - LUG_T - 0.3, BAND)
    def mid_cuts():
        """(link pocket, spring pocket) of the left cheek, with any sliver of shell thinner than 1.2 mm between or beside them taken out."""
        pk, sp = link_pocket_2d(), spring_pocket_2d()
        solid = cheek_2d() - pk - sp
        thin = solid - solid.offset(-0.59, JoinType.Round, 2.0, 16).offset(0.6, JoinType.Round, 2.0, 16)
        thin = union2([CrossSection([c]) for c in thin.to_polygons() if abs(CrossSection([c]).area()) > 0.05] or [rect(0, 0.01, 0, 0.01)])
        return pk, sp + (thin ^ (pk + sp).offset(1.3, JoinType.Round, 2.0, 16))
    def cone(r0, r1, x, y, z0, z1):
        return Manifold.cylinder(z1 - z0, r0, r1, 32).translate([x, y, z0])
    def build_sole(cut=False):
        """TPU sole of the right cheek, foot at z = -SOLE_PROUD: a keel_strip pressed into its dovetail channel in the shell's bed face.
        Pressed in from one end to the other, levered out with a small blade and pulled with pliers; no glue. cut=True: the channel."""
        return keel_strip(SOLE["x1"] - SOLE["x0"], SOLE_PROUD, cut).translate([SOLE["x0"], SOLE["y"], 0])
    def build_shell():
        """Shell for z = 0 .. ZM, outside face on the bed. Carries both pivots, both stops, a spring seat and the whole interface."""
        left, (pk, sp) = cheek_2d(), mid_cuts()
        sill = CrossSection([[(-CAS_X + 2, 0), (CAS_X - 2, 0), (CAS_X, 2), (CAS_X, SILL), (-CAS_X, SILL), (-CAS_X, 2)]])
        body = union([cham(left, 0, ZM, 1.2), cham(left.mirror([1, 0]), 0, ZM, 1.2), cham(sill, 0, ZM, 1.2)])
        body -= ext(pk + pk.mirror([1, 0]), ZM - HALF, ZM + 1) + ext(sp + sp.mirror([1, 0]), ZM - PK, ZM + 1)
        body -= ext((pk ^ disc(float(np.hypot(ROOT_R, LINK_W / 2)) + RUN, *P)).mirror([1, 0]), ZM - HALF - BOSS, ZM + 1)   # right cheek: the boss of the link that lies turned over
        lip = along_y([(XW - 0.01, -(ZM - LIP_OUT)), (XW + LIP_OUT, -ZM), (XW - 0.01, -ZM)], Y_SP0, Y_SP0 + LIP_LEN)     # 45 degrees under: prints without support
        body += lip + mirror(lip)
        for s in (-1, 1):
            body += cyl(SLEEVE_D / 2, s * PIVOT_X, PIVOT_Y, ZM - HALF - (BOSS if s > 0 else 0.0) - 0.01, ZM)
        for x, y in ((PIVOT_X, PIVOT_Y), CLAMP):                  # left: sunk head; right: nut in a side-entry slot
            body -= cyl(M3_CLEAR / 2, -x, y, CBORE, ZM + 1) + cbore_up(-x, y, CBORE) + cyl(M3_CLEAR / 2, x, y, NUT_IN, ZM + 1)
        body -= box(PIVOT_X - NUT_AF / 2, PIVOT_X + NUT_AF / 2, PIVOT_Y - NUT_C, BAND + 1, NUT_IN, NUT_IN + NUT_T)       # from the top face
        body -= box(CLAMP[0] - NUT_C, CAS_X + 1, CLAMP[1] - NUT_AF / 2, CLAMP[1] + NUT_AF / 2, NUT_IN, NUT_IN + NUT_T)   # from the end face
        for x, z in zip(BOLT_X, BOLT_Z):                          # the interface: bolts through the sill, heads sunk in the notch floor
            if z < ZM:
                body -= teardrop_y(M3_CLEAR / 2, x, z, -1, SILL + 1) + teardrop_y(HEAD_D / 2, x, z, SILL - 3.2, SILL + 1)
        for x in KEY_X:
            body -= box(x - KEY_W / 2 - RUN, x + KEY_W / 2 + RUN, -1, KEY_H + 0.4, -1, ZM + 1)
        return body - build_sole(True) - mirror(build_sole(True))
    shell = build_shell()
    SOLE_WALL = channel_wall(build_sole(True), shell)[0]
    assert SOLE_WALL >= 1.2, "PETG round the sole channel is %.1f mm" % SOLE_WALL
    sole = build_sole()
    soles = union([sole, mirror(sole), turn(sole), turn(mirror(sole))])     # two on each face: the cassette stays face-face symmetric

    # --- Grip: ONE half, printed twice, clamped by four M3x12 through the solid middle ------------------------------------
    BAR_TOP_X = BAR_X + (BAND - BAR_Y0) * RAKE
    def grip_section(R_UNDER, R_TOP, n=12):
        """The grip's PETG section in (across, up), everything derived from GRIP_ACROSS and GRIP_TALL: a radius R_UNDER under each side for the fingers,
        a crowned top with R_TOP corners for the palm. Each half prints with its outside face on the bed, so the last 45 degrees of every round next to
        that face is drawn as the round's own tangent (chamfers under, radii on top); the skin rounds that shoulder again."""
        h, y0, y1 = BAR_T / 2, BAR_Y0, BAND
        cu = np.array([h - R_UNDER, y0 + R_UNDER]); pts = [cu + R_UNDER * u(a) for a in np.linspace(-90, -45, n)]
        pts.append(np.array([h, y0 + R_UNDER * (2 - np.sqrt(2))]))
        rc = (h * h + CROWN * CROWN) / (2 * CROWN); c0 = np.array([0.0, y1 - rc])
        ct = np.array([h - R_TOP, c0[1] + np.sqrt((rc - R_TOP) ** 2 - (h - R_TOP) ** 2)]); p45 = ct + R_TOP * u(45)
        pts.append(np.array([h, p45[1] - (h - p45[0])]))
        phi = np.degrees(np.arctan2(ct[1] - c0[1], ct[0] - c0[0]))
        pts += [ct + R_TOP * u(a) for a in np.linspace(45, phi, n)] + [c0 + rc * u(a) for a in np.linspace(phi, 90, n)[1:]]
        right = [(float(q[0]), float(q[1])) for q in pts]
        return CrossSection([right + [(-z, y) for z, y in right[::-1]][1:]])
    def old_section():
        """Round one's grip, kept only to be drawn beside the new one: 21.4 across, 3 mm chamfers under, 1.5 on top."""
        h, y0, y1 = 10.7, BAR_Y0, BAND
        return CrossSection([[(-h + 3, y0), (h - 3, y0), (h, y0 + 3), (h, y1 - 1.5), (h - 1.5, y1), (-h + 1.5, y1), (-h, y1 - 1.5), (-h, y0 + 3)]])
    along = lambda cs, x0, x1: Manifold.extrude(cs, x1 - x0).transform(np.array([[0, 0, 1.0, x0], [0, 1.0, 0, 0], [-1.0, 0, 0, 0]]))   # a section in (across, up), run along x
    _groove = rect(HALF - 0.1, HALF + GROOVE_D, PIVOT_Y - GROOVE_W / 2, PIVOT_Y + GROOVE_W / 2)
    _thin = lambda ru, rt: (_groove - grip_section(ru, rt).offset(-1.25, JoinType.Round, 2.0, 24)).area() > 1e-6
    R_UNDER = next(r for r in np.arange(R_UNDER_MAX, 0.9, -0.05) if not _thin(r, 1.0)); R_TOP = next(r for r in np.arange(R_TOP_MAX, 0.9, -0.05) if not _thin(R_UNDER, r))
    R_UNDER, R_TOP = round(float(R_UNDER), 2), round(float(R_TOP), 2)
    SEC = grip_section(R_UNDER, R_TOP)
    RIB_X = PIN_STOW + CUP_D / 2 - 2 * RUN                        # the rib's foot when stowed is RUN beyond this; it swings 0.34 nearer as the bar starts to rise
    def boss_room(extra=0.0):
        """What the boss of the right-hand link sweeps in the BAR's frame (the bar rises as the link turns), with the running clearance: cut from the grip
        half below the middle plane at its +x end, and from the skin."""
        b = boss_2d().offset(RUN + extra, JoinType.Round, 2.0, 24)
        sw = union2([b.rotate(a).translate([P[0], P[1] - ARM_R * np.sin(np.radians(a))]) for a in np.arange(0, SWING + 0.1, 1.25)]).mirror([1, 0])
        return ext(sw, -HALF - BOSS - extra, 0)
    def build_grip():
        """Half for z below the middle plane, in the cassette's frame with the bar stowed. Outside face on the bed."""
        h = BAR_T / 2
        plan = CrossSection([[(-BAR_X, BAR_Y0), (BAR_X, BAR_Y0), (BAR_TOP_X, BAND), (-BAR_TOP_X, BAND)]])
        soft = plan ^ (plan.offset(-3.0, JoinType.Round, 2.0, 32).offset(3.0, JoinType.Round, 2.0, 32) + rect(-200, 200, BAR_Y0 - 1, BAR_Y0 + 7))   # the two top corners of each end rounded
        ends = Manifold.batch_hull([ext(plan.offset(-2.0, JoinType.Miter, 2.0), -h, -h + 0.01), ext(plan, -h + 2.0, 0.01)])   # and a 2 mm chamfer round the bed face
        half = (ext(soft, -h, 0) ^ along(SEC, -100, 100)) ^ ends
        stadium = union2([rect(PIN_STOW, PIN_OUT, PIVOT_Y - GROOVE_W / 2, PIVOT_Y + GROOVE_W / 2), disc(GROOVE_W / 2, PIN_STOW, PIVOT_Y), disc(GROOVE_W / 2, PIN_OUT, PIVOT_Y)])
        cuts = [ext(stadium + stadium.mirror([1, 0]), -HALF - GROOVE_D, 0)]
        for s in (1, -1):
            cuts.append(box(min(s * SOLID_X, s * 100), max(s * SOLID_X, s * 100), 0, PIVOT_Y + LINK_W / 2 + RUN, -HALF, 1)    # the channel,
                        - along_y([(s * (SOLID_X - 0.01), HALF + 0.01), (s * (SOLID_X + ROOT_C), HALF + 0.01), (s * (SOLID_X - 0.01), HALF - ROOT_C)], -1, 30))   # less a chamfer in its blind corner
        cuts.append(boss_room())
        cuts.append(box(RIB_X, 100, 0, PIVOT_Y + LINK_W / 2 + RUN, -HALF - RIB, 0))               # this flange cut back for the rib of the right-hand link
        for x in GRIP_SCREWS:                                     # +x: sunk head; -x: nut in a slot entered from the underside, under the skin
            cuts += [cyl(M3_CLEAR / 2, x, GRIP_Y, -h + 6.2, 1), cbore_up(x, GRIP_Y, 6.2).translate([0, 0, -h]), cyl(M3_CLEAR / 2, -x, GRIP_Y, -h + 3.0, 1),
                     box(-x - NUT_AF / 2, -x + NUT_AF / 2, BAR_Y0 - 1, GRIP_Y + NUT_C, -h + 3.0, -h + 3.0 + NUT_T)]
        cuts.append(prism_x([(LIP_Y - 1.2, -h - 0.01), (LIP_Y + 1.2, -h - 0.01), (LIP_Y, -h + 1.2)], -BAR_X + 0.5, BAR_X - 0.5))   # the skin's lip
        return half - union(cuts)
    grip = build_grip()

    def build_skin():
        """TPU skin: a U under the grip and up both faces to a lip that snaps into a groove in each. It follows the rounded section 1.2 thick, and its
        two sides swell by SWELL toward the middle of the bar's length. Printed upside down (lips on the bed), so the finger side is a dome on top."""
        h, x1 = BAR_T / 2, BAR_X - 0.5
        outer = SEC.offset(SKIN, JoinType.Round, 2.0, 48)
        body = Manifold.batch_hull([along(outer.scale([1 + SWELL * np.cos(np.pi * x / (2 * x1)) ** 2 / (h + SKIN), 1.0]), x - 0.005, x + 0.005) for x in np.linspace(-x1, x1, 17)])
        body = body - along(SEC, -100, 100) - box(-100, 100, LIP_Y + 1.2, BAND + 5, -50, 50)
        lip = prism_x([(LIP_Y - 1.2, -h - 0.3), (LIP_Y + 1.2, -h - 0.3), (LIP_Y + 1.2, -h), (LIP_Y, -h + 1.2), (LIP_Y - 1.2, -h)], -x1, x1)
        body += lip + lip.mirror([0, 0, 1])
        slot = box(SOLID_X, 100, SILL - 1, BAR_Y0 + 0.1, -HALF - RUN, HALF + RUN)
        rib = box(RIB_X, 100, SILL - 1, BAR_Y0 + 0.1, -HALF - RIB - RUN, 0) + boss_room(RUN)
        return body - slot - mirror(slot) - rib - rib.rotate([0, 180, 0])
    skin = build_skin()
    GRIP_OUT = {"across_at_the_ends": round(BAR_T + 2 * SKIN, 1), "across_at_mid_length": round(BAR_T + 2 * SKIN + 2 * SWELL, 1), "tall": round(BAND - SILL, 1)}
    Q_FINGER = 2.8 * 9.81 / 88.0                                 # N per mm of bar from a 2.8 kg case on four fingers 88 mm wide: the section does not change it
    BEAR = {"before": 2 * (10.7 - 3.0 + SKIN * (np.sqrt(2) - 1)), "after": 2 * (BAR_T / 2 - R_UNDER + (R_UNDER + SKIN) * np.sqrt(0.5))}   # width the fingers bear on

    # --- Dummy host: ONE part, printed twice, butted at a seam under the middle of the cassette --------------------------------
    def build_stub():
        """A piece of host edge for x > 0 that reproduces the interface: keys, nut slots, and a lug to hang weight from."""
        body = cham(rect(0.1, CAS_X, -8.0, 0), 0, CASE_T, 0.6) + cham(rect(30, 42, -20.0, -7.9), 0, 17.0, 0.6) - cyl(4.0, 36, -14.0, -1, 18)
        for x in KEY_X:
            if x > 0:
                body += cham(rect(x - KEY_W / 2, x + KEY_W / 2, -0.1, KEY_H), 0, CASE_T, 0.6)
        for x, z in zip(BOLT_X, BOLT_Z):
            if x > 0:
                body -= teardrop_y(M3_CLEAR / 2, x, z, -6.5, 1)
                body -= box(x - NUT_AF / 2, x + NUT_AF / 2, -4.9, -4.9 + NUT_T, -1 if z < ZM else z - NUT_C, z + NUT_C if z < ZM else CASE_T + 1)
        return body
    stub = build_stub()

    # --- Hardware ----------------------------------------------------------------------------------------
    def screw(length, x, y, seat_z, nut_z=None, flats_x=False):
        """M3 cap screw pointing -z, head seated at seat_z; nut_z is the nut's lower face; flats_x turns its flats to face +-x."""
        parts = [cyl(1.5, x, y, seat_z - length, seat_z), cyl(2.75, x, y, seat_z, seat_z + 3.0)]
        if nut_z is not None:
            parts.append(Manifold.cylinder(2.4, 3.175, 3.175, 6).rotate([0, 0, 30.0 if flats_x else 0.0]).translate([x, y, nut_z]))
        return union(parts)
    def pin_set():
        """Pin in the link's frame: M3x12 through the tip, a cup under the head, a cup over lock washer and nut."""
        s = screw(12, ARM_R, 0, LINK_T + CUP_FLOOR, -CUP_FLOOR - 0.8 - 2.4) + (cyl(3.1, ARM_R, 0, -CUP_FLOOR - 0.8, -CUP_FLOOR) - cyl(1.6, ARM_R, 0, -3, 0))
        cups = cup.translate([ARM_R, 0, LINK_T]) + cup.rotate([180, 0, 0]).translate([ARM_R, 0, 0])
        return s, cups
    _right = screw(30, PIVOT_X, PIVOT_Y, CASE_T - CBORE, NUT_IN + 0.1, True) + screw(30, *CLAMP, CASE_T - CBORE, NUT_IN + 0.1)
    cas_screws = _right + turn(_right)
    _gl = union([screw(12, -x, GRIP_Y, ZM + BAR_T / 2 - 6.2, ZM - BAR_T / 2 + 3.1, True) for x in GRIP_SCREWS])
    grip_screws = _gl + turn(_gl)
    bolt = lambda x, z: screw(8, 0, 0, 0, -6.6, True).rotate([-90, 0, 0]).translate([x, SILL - 3.2, z])     # head in the notch floor, nut in the host
    bolts = union([bolt(x, z) for x, z in zip(BOLT_X, BOLT_Z)])

    # --- Poses ---------------------------------------------------------------------------------------------
    def pose(left, right):
        """Everything that moves, for link angles left/right (deg). The bar rides on the two pins and tilts if they differ."""
        out = {}
        place = lambda m, a: m.translate([0, 0, ZM - LINK_T / 2]).rotate([0, 0, a]).translate([P[0], P[1], 0])
        s, cups = pin_set()
        out["link-l"], out["pin-l"], out["cups-l"] = place(link, left), place(s, left), place(cups, left)
        out["link-r"], out["pin-r"], out["cups-r"] = turn(place(link, right)), mirror(place(s, right)), mirror(place(cups, right))   # the same link, turned over
        tl, tr = P + ARM_R * u(left), np.array([-P[0], P[1]]) + ARM_R * u(180 - right)
        tilt, mid = np.degrees(np.arctan2(tr[1] - tl[1], tr[0] - tl[0])), (tl + tr) / 2
        move = lambda m: m.translate([0, -PIVOT_Y, -ZM]).rotate([0, 0, tilt]).translate([mid[0], mid[1], ZM])
        g = grip.translate([0, 0, ZM])
        out.update({"grip-a": move(g), "grip-b": move(turn(g)), "skin": move(skin.translate([0, 0, ZM])), "grip-screws": move(grip_screws)})
        return out
    def follow(lifted):
        """Lift one end only: the other link cannot stay flat, it lies along the tilted bar. Returns its angle (deg)."""
        b = 0.0
        for _ in range(60):
            b = float(np.degrees(np.arctan2(ARM_R * (np.sin(np.radians(lifted)) - np.sin(np.radians(b))),
                                            2 * PIVOT_X - ARM_R * (np.cos(np.radians(lifted)) + np.cos(np.radians(b))))))
        return b
    FOLLOW = follow(SWING)
    def fixed(spring="standard", host=True):
        lf = leaf_frame(leaves[spring])
        out = {"shell-a": shell, "shell-b": turn(shell), "spring-l": lf, "spring-r": mirror(lf), "soles": soles, "cas-screws": cas_screws}
        if host:
            out.update({"stub-r": stub, "stub-l": turn(stub), "bolts": bolts})
        return out

    # --- Print orientation and checks ------------------------------------------------------------------------
    HOLES = "cross holes have teardrop roofs" if kit.TEARDROP_HOLES else "cross holes are plain circles, the largest the %.1f mm head counterbore" % HEAD_D
    PRINT = {  # name: (solid on the bed, material, bed face, count, note on supports and bridges)
        "shell":         (shell, "PETG", "outside face", 2, "none; bridges: 6.2 mm counterbore roofs, 5.7 mm nut-slot roofs; " + HOLES),
        "link":          (link, "PETG", "its flat face, the boss up; the two are the same print, one turned over", 2, "none"),
        "spring-soft":     (on_bed(leaves["soft"]), "PETG", "flat: the hook's outline on the bed", 2, "none; first layer inset 0.2; the lip groove is a 0.6 mm vee"),
        "spring-standard": (on_bed(leaves["standard"]), "PETG", "flat", 2, "none; first layer inset 0.2"),
        "spring-firm":     (on_bed(leaves["firm"]), "PETG", "flat", 2, "none; first layer inset 0.2"),
        "cup":           (cup, "PETG", "floor", 4, "none"),
        "grip":          (on_bed(grip), "PETG", "outside face", 2, "none; bridges: 6.2 mm counterbore roofs, 5.7 mm nut-slot roofs"),
        "sole":          (on_bed(sole), "TPU", "pad face", 4, "none"),
        "skin":          (on_bed(skin.transform(np.array([[0, 0, 1.0, 0], [-1.0, 0, 0, 0], [0, -1.0, 0, 0]]))), "TPU", "its two lips: it prints upside down, a long arch", 1,
                          "none; the web between the two sides bridges %.1f mm" % (BAR_T - 2 * R_UNDER * np.sqrt(0.5))),
        "host-stub":     (stub, "PETG", "one outside face (stands 43 tall)", 2, "none; " + HOLES),
    }
    facts = {"name": "Maniglia", "variant": "Altalena cassette: a grip bar on two swinging links, as a bolt-on module", "parts": []}
    FLOW = {"PETG": 6.0, "TPU": 3.0}                             # mm3/s caps; 70 % of the cap is taken as the average
    def print_minutes(m, material):
        shell_v = min(m.volume(), m.surface_area() * 1.2)        # three perimeters, 0.9 mm skins
        return (shell_v + 0.2 * (m.volume() - shell_v)) / (FLOW[material] * 0.7) / 60.0
    minutes = {label: print_minutes(m, material) for label, (m, material, face, count, supports) in PRINT.items()}

    # --- Clash: the whole motion, one end up, and screws against everything but their own bores -----------------------
    def clash_report():
        fx = fixed()
        printed_fixed = fx["shell-a"] + fx["shell-b"] + fx["stub-l"] + fx["stub-r"]
        steel_fixed, springs = fx["cas-screws"] + fx["bolts"], fx["spring-l"] + fx["spring-r"]
        w = {k: 0.0 for k in ("links_vs_cassette", "bar_vs_cassette_and_host", "links_vs_bar", "runners_vs_bar", "screws_vs_printed", "skin_vs_links_and_runners")}
        poses = [(a, a) for a in np.linspace(0, SWING, 12)] + [(a, follow(a)) for a in np.linspace(8, SWING, 6)] + [(follow(a), a) for a in (20.0, SWING)]
        for left, right in poses:
            p = pose(left, right)
            links, pins, cups, bar = p["link-l"] + p["link-r"], p["pin-l"] + p["pin-r"], p["cups-l"] + p["cups-r"], p["grip-a"] + p["grip-b"]
            for key, v in (("links_vs_cassette", kit.clash(links + cups, printed_fixed)), ("bar_vs_cassette_and_host", kit.clash(bar + p["skin"], printed_fixed + springs)),
                           ("links_vs_bar", kit.clash(links, bar)), ("runners_vs_bar", kit.clash(cups + pins, bar)),
                           ("screws_vs_printed", kit.clash(steel_fixed + p["grip-screws"], printed_fixed + links + bar + cups + springs + p["skin"])
                            + kit.clash(pins, printed_fixed + links + cups + p["skin"])),
                           ("skin_vs_links_and_runners", kit.clash(p["skin"], links + pins + cups))):
                w[key] = max(w[key], round(v, 2))
        w["poses_checked"] = len(poses)
        w["springs_vs_shells"] = round(kit.clash(springs, fx["shell-a"] + fx["shell-b"]), 2)
        w["shell_vs_shell"] = round(kit.clash(fx["shell-a"], fx["shell-b"]), 2)
        w["soles_vs_shells_and_screws"] = round(kit.clash(fx["soles"], fx["shell-a"] + fx["shell-b"] + steel_fixed), 2)
        w["cassette_vs_host"] = round(kit.clash(fx["shell-a"] + fx["shell-b"], fx["stub-l"] + fx["stub-r"]), 2)
        w["grip_half_vs_half"] = round(kit.clash(grip.translate([0, 0, ZM]), turn(grip.translate([0, 0, ZM]))), 2)
        w["intended"] = {"spring_preload_on_heel_stowed_mm3": round(kit.clash(springs, pose(0, 0)["link-l"] + pose(0, 0)["link-r"]), 2),
                         "spring_preload_on_heel_out_mm3": round(kit.clash(springs, pose(SWING, SWING)["link-l"] + pose(SWING, SWING)["link-r"]), 2),
                         "skin_squeezed_on_grip_mm3": round(kit.clash(skin, grip + turn(grip.translate([0, 0, ZM])).translate([0, 0, -ZM])), 1)}
        return w
    clash = clash_report()
    assert all(clash[n] < 0.05 for n in ("links_vs_cassette", "bar_vs_cassette_and_host", "links_vs_bar", "runners_vs_bar", "screws_vs_printed",
                                         "skin_vs_links_and_runners", "springs_vs_shells", "shell_vs_shell", "soles_vs_shells_and_screws", "cassette_vs_host", "grip_half_vs_half")), "clash: %s" % clash
    # room for the beam at full lift, and the walls round the spring pocket
    _sp, _lifted = spring_pocket_2d(), ridden(-RIDE_DEG)
    assert (_lifted - _sp).area() < 0.01, "the lifted beam leaves its pocket"
    WALLS = {"spring pocket to the mounting face": round(float(min(q[1] for q in _sp.to_polygons()[0])), 2), "to the cheek's end": round(float(XW + CAS_X), 2),
             "to the top of the band": round(float(BAND - max(q[1] for q in _sp.to_polygons()[0])), 2),
             "to the clamp screw's bore": round(float(min(np.hypot(q[0] + CLAMP[0], q[1] - CLAMP[1]) for q in _sp.to_polygons()[0]) - M3_CLEAR / 2), 2)}
    assert min(WALLS.values()) >= 1.2, "spring pocket leaves a wall under 1.2 mm: %s" % WALLS

    # --- Detent: the hook's nose rides the heel. Unit-load integrals along the tapered beam give its compliance at the contact; the click is the
    #     force to push a flank up the nose's flank against friction, in each direction; three beam heights give three strengths at one strain.
    def detent(w, mu=MU, lift=RIDE + SEAT):
        b = BEAM; mid = (b[1:, :2] + b[:-1, :2]) / 2; tm = (b[1:, 2] + b[:-1, 2]) / 2; ds = np.linalg.norm(np.diff(b[:, :2], axis=0), axis=1)
        ei = E_PETG * w * tm ** 3 / 12; arm = P + RIDGE_AT * _rh - mid
        mr, mt = arm[:, 0] * _rh[1] - arm[:, 1] * _rh[0], arm[:, 0] * _th[1] - arm[:, 1] * _th[0]
        crr, crt = float(np.sum(mr * mr / ei * ds)), float(np.sum(mr * mt / ei * ds))
        out = {"beam_height_mm": w, "stiffness_N_per_mm": round(1 / crr, 2), "nose_force_at_full_lift_N": round(lift / crr, 1),
               "bending_strain_at_full_lift_percent": round(float(100 * np.max(np.abs(mr) * lift / crr * tm / 2 / ei)), 2),
               "strain_left_when_clicked_percent": round(float(100 * np.max(np.abs(mr) * SEAT / crr * tm / 2 / ei)), 2),
               "drag_between_clicks_N": round(2 * mu * lift / crr * TAIL_R / ARM_R, 1)}
        for name, sg in (("leaving_stowed", 1), ("leaving_out", -1)):          # the heel pushes the nose toward the beam's root, or away from it
            a, t = np.cos(_f) - mu * np.sin(_f), sg * (np.sin(_f) + mu * np.cos(_f))
            n = lift / (crr * a + crt * t)
            out["click_force_on_bar_%s_N" % name] = round(2 * n * abs(t) * RIDGE_AT / ARM_R, 1)
            out["peak_strain_%s_percent" % name] = round(float(100 * np.max(np.abs(mr * a + mt * t) * n * tm / 2 / ei)), 2)
        out["click_force_on_bar_N"] = round((out["click_force_on_bar_leaving_stowed_N"] + out["click_force_on_bar_leaving_out_N"]) / 2, 1)
        return {k: float(v) for k, v in out.items()}
    DETENT = {k: detent(w) for k, w in SPRING_W.items()}
    BEAM_LEN = float(np.sum(np.linalg.norm(np.diff(BEAM[:, :2], axis=0), axis=1)))
    # Tolerance stack, every dimension TOL out the unfavourable way. The spine and the lug seat the spring on two walls 'SEAT_BASE' apart, so an error in
    # the spring's own span or the pocket's turns it about the spine's foot and the nose moves SEAT_LEVER / SEAT_BASE times as far.
    SEAT_BASE = float(Y_TOP - LUG_T / 2 - Y_SP0 - 1.0); SEAT_LEVER = float(np.hypot(*(P + R_FREE * _rh - np.array([XW, Y_SP0 + 1.0]))))
    STACK = {"heel radius (bore to heel top)": TOL, "pivot clearance, sleeve and bore together": TOL, "nose height on the spring": TOL,
             "spring: lug nose to spine back, x %.2f" % (SEAT_LEVER / SEAT_BASE): round(TOL * SEAT_LEVER / SEAT_BASE, 2),
             "shell: end wall to lug wall, x %.2f" % (SEAT_LEVER / SEAT_BASE): round(TOL * SEAT_LEVER / SEAT_BASE, 2)}
    STACK_SUM = round(sum(STACK.values()), 2); WORST = round(RIDE + SEAT - STACK_SUM, 2)
    TIGHT = {k: detent(w, lift=RIDE + SEAT + STACK_SUM)["bending_strain_at_full_lift_percent"] for k, w in SPRING_W.items()}
    assert WORST >= 0.3, "the detent does not survive its tolerance stack: %.2f mm left" % WORST
    assert all(v["bending_strain_at_full_lift_percent"] <= 1.5 for v in DETENT.values()), DETENT
    STOP_AREA = (LINK_T + BOSS - 2 * EDGE) * (TAIL_R - FOOT_R - 0.6)             # the flank's radial depth less the sliver trimmed at its foot
    STOP_SHOVE = S_IN * STOP_AREA * ((TAIL_R + FOOT_R) / 2) / ARM_R       # sideways force at the pin that the heel stop carries

    # --- Loads: fingers -> skin -> grip -> two grooves -> cups -> pins -> links in tension -> pivot screws -> shells -> bolts and keys -> host
    def stresses(per_side):
        t = per_side / np.sin(np.radians(SWING))
        m_bar = 2 * per_side * (2 * PIN_OUT / 4 - HAND / 8)
        out = {"link_tension_N": t,
               "grip_bending_flanges_only_MPa": (m_bar / ((2 * FLANGE - RIB) * (BAND - BAR_Y0) ** 2 / 6), S_IN),
               "link_net_at_foot_MPa": (t / ((2 * FOOT_R - SLEEVE_D - 2 * RUN) * LINK_T), S_IN),
               "link_net_at_pin_MPa": (t / ((LINK_W - M3_CLEAR) * LINK_T), S_IN),
               "link_bearing_on_pin_MPa": (t / (3.0 * LINK_T), S_IN),
               "cup_bearing_in_groove_MPa": (t / 2 / (CUP_D * (CUP_H - RIB) * 0.5), S_IN),             # the cup beside the rib stands RIB less deep in its groove
               "groove_lip_bending_ACROSS_layers_MPa": (6 * (t / 2) * (GROOVE_D / 2) / (12.0 * LIP ** 2), S_ACROSS),
               "pivot_screw_bending_steel_MPa": (t * (2 * HALF) / 8 / (np.pi * 2.39 ** 3 / 32), S_STEEL),
               "pin_screw_bending_steel_MPa": (t / 2 * (CUP_H / 2 + 0.2) / (np.pi * 2.39 ** 3 / 32), S_STEEL),
               "mount_bolt_head_on_1.8mm_sill_ACROSS_layers_MPa": (2 * per_side / 8 / (np.pi * 2.75 * 2 * 1.8), S_ACROSS),
               "host_nut_on_2.3mm_wall_MPa": (2 * per_side / 8 / (3 * NUT_AF * 2.3), S_IN)}
        res = {k: (round(float(v), 1) if not isinstance(v, tuple) else {"stress": round(float(v[0]), 2), "allow": v[1], "safety_factor": round(float(v[1] / v[0]), 1)}) for k, v in out.items()}
        gov = min((v for v in res.values() if isinstance(v, dict)), key=lambda v: v["safety_factor"])
        res["governing"] = [k for k, v in res.items() if v is gov][0]; res["governing_safety_factor"] = gov["safety_factor"]
        return res
    load = {"snatch_100N_shared": stresses(SNATCH / 2), "snatch_100N_all_on_one_link": stresses(SNATCH), "static_27N_shared": stresses(STATIC / 2)}

    # --- Sideways knock, the bar out: a force ACROSS the case on the top edge of the grip. The grip half it lands on carries it out along its two
    #     prongs to the faces of the links; each link is a cantilever from its pocket in the cheek, bent flatwise; the cheeks are held shut by the
    #     pivot screws. Sections are cut from the solids themselves, so holes, chamfers, boss and belly are all in them.
    def flatwise(m, at):
        """Section of a solid at x = at, bent by a force along z: (area, second moment about its own centroid, farthest fibre)."""
        cs = m.transform(np.array([[0, 0, -1.0, 0], [0, 1.0, 0, 0], [1.0, 0, 0, 0]])).slice(float(at))
        a = sx = sxx = 0.0; lo, hi = 1e9, -1e9
        for c in cs.to_polygons():
            c = np.asarray(c); d = np.roll(c, -1, axis=0); k = c[:, 0] * d[:, 1] - d[:, 0] * c[:, 1]
            a += k.sum() / 2; sx += ((c[:, 0] + d[:, 0]) * k).sum() / 6; sxx += ((c[:, 0] ** 2 + c[:, 0] * d[:, 0] + d[:, 0] ** 2) * k).sum() / 12
            lo, hi = min(lo, c[:, 0].min()), max(hi, c[:, 0].max())
        xc = sx / a
        return float(a), float(sxx - a * xc * xc), float(max(hi - xc, xc - lo))
    KNOCK = 100.0                                                # ASSUMED: N across the case on the bar, as the snatch is along it
    KNOCK_SF = 1.8                                               # least margin on the PETG in-plane allowable wanted of link and grip with the knock shared
    def knock(per_link, m=None):
        """Stresses for per_link N of sideways force reaching each link (m: another link solid to judge by the same rule)."""
        roll = per_link * (BAND - PIVOT_Y) * np.sin(np.radians(SWING))       # the force is on the grip's top edge, that far above the pins
        worst = (0.0, 0.0, 0.0)
        for r in np.arange(FOOT_R, ARM_R - LINK_W / 2 + 0.01, 0.25):         # from the edge of the foot, which the pocket holds, to the pin's eye
            a, i, c = flatwise(link if m is None else m, r)
            worst = max(worst, ((per_link * (ARM_R - r) + roll) * c / i, float(r), 6 * i / c))
        prong = (0.0, 0.0)
        for x in np.arange(SOLID_X + 0.05, PIN_OUT, 0.25):                  # one prong of one grip half, from the solid middle to the pin
            a, i, c = flatwise(grip, x)
            prong = max(prong, (per_link * (PIN_OUT - x) * c / i, float(x)))
        lever = FOOT_R + (BAND - PIVOT_Y) / np.sin(np.radians(SWING))        # the foot's back edge to where the link leaves the cheek: the pocket's couple
        pry = (per_link * (ARM_R - lever + FOOT_R) + roll) / lever           # the force of that couple on each cheek = what the pivot screw must hold shut
        torque = per_link * (BAND - PIVOT_Y) * np.cos(np.radians(SWING))     # the rest of the roll twists the link's 9 x 6 neck
        out = {"link_flatwise_bending_MPa": (worst[0], S_IN), "grip_prong_bending_MPa": (prong[0], S_IN),
               "link_neck_torsion_MPa": (torque / (0.231 * LINK_W * LINK_T ** 2), S_IN / 2),
               "link_face_on_cheek_pocket_edge_MPa": (pry / (LINK_W * 1.0), S_IN),                     # ASSUMED: it beds on a strip 1 mm wide
               "pivot_screw_tension_steel_MPa": (pry / 5.03, S_STEEL),
               "pivot_nut_on_its_slot_floor_MPa": (pry / (0.866 * 5.5 ** 2 - np.pi * M3_CLEAR ** 2 / 4), S_IN),
               "pivot_head_on_its_counterbore_MPa": (pry / (np.pi * (5.5 ** 2 - M3_CLEAR ** 2) / 4), S_IN)}
        res = {k: {"stress": round(float(v[0]), 2), "allow": v[1], "safety_factor": round(float(v[1] / v[0]), 1)} for k, v in out.items()}
        gov = min(res, key=lambda k: res[k]["safety_factor"])
        res.update(link_worst_at_mm_from_pivot=round(worst[1], 2), link_section_modulus_there_mm3=round(worst[2] / 6, 1), prong_worst_at_x_mm=round(prong[1], 2),
                   force_prying_the_cheeks_apart_N=round(float(pry)), governing=gov, governing_safety_factor=res[gov]["safety_factor"])
        return res
    _w, _old = LINK_W / 2, None
    _old = union([cham(disc(FOOT_R), 0, LINK_T, 0.4), cham(rect(0, ARM_R, -_w, _w), 0, LINK_T, 0.4), cham(disc(_w, ARM_R), 0, LINK_T, 0.4)]) \
        - cyl(SLEEVE_D / 2 + RUN, 0, 0, -1, LINK_T + 1) - cyl(M3_CLEAR / 2, ARM_R, 0, -1, LINK_T + 1)          # the plain plate this link replaces
    knocks = {"knock_%.0fN_shared" % KNOCK: knock(KNOCK / 2), "knock_%.0fN_all_on_one_link" % KNOCK: knock(KNOCK),
              "the_plain_%gx%g_link_by_the_same_rule" % (LINK_W, LINK_T): {k: knock(f, _old)["link_flatwise_bending_MPa"] for k, f in (("shared", KNOCK / 2), ("all_on_one_link", KNOCK))}}
    _k = knocks["knock_%.0fN_shared" % KNOCK]
    assert _k["link_flatwise_bending_MPa"]["safety_factor"] >= KNOCK_SF and _k["grip_prong_bending_MPa"]["safety_factor"] >= KNOCK_SF, "sideways knock: %s" % _k
    assert _k["link_flatwise_bending_MPa"]["stress"] <= _k["grip_prong_bending_MPa"]["stress"], "the link is again the weakest part in a sideways knock: %s" % _k

    # --- Facts ---------------------------------------------------------------------------------------------------
    mins = lambda names: round(sum(minutes[n] * c for n, c in names))
    FIRST = (("shell", 2), ("link", 2), ("spring-soft", 2), ("spring-standard", 2), ("spring-firm", 2), ("cup", 4))
    SECOND = (("grip", 2), ("host-stub", 2))
    facts.update(
        interface={
            "host_edge": {"thickness_mm": CASE_T, "thickness": "the host's PETG thickness, set by the host: cassette(case_t=...); 43 when run alone",
                          "flat_face_length_mm": 2 * CAS_X, "min_solid_PETG_wall_behind_face_mm": HOST_WALL,
                          "wall_needed_where": "only where bolts and keys are, |x| <= %g; beyond that the face must be flat but the host's ordinary wall will do" % LAND_X},
            "frame": "x along the edge from the cassette's middle, y out of the mounting face, z from one outside face",
            "bolts": {"screw": "M3x8 socket cap, eight", "pitch_mm": 18.0, "x_mm": BOLT_X, "z_mm": BOLT_Z, "driven_from": "the cassette's notch floor; heads sunk 3.2 mm",
                      "nut": "M3, trapped in the HOST: slot %.1f (x) by %.1f (y) at y = -4.9 .. -2.3, entered from the nearer outside face; %.1f bore from the face to y = -6.5" % (NUT_AF, NUT_T, M3_CLEAR)},
            "keys_on_host": {"x_mm": list(KEY_X), "width_x_mm": KEY_W, "proud_y_mm": KEY_H, "z": "the host's full PETG thickness", "cassette_groove_mm": [KEY_W + 2 * RUN, KEY_H + 0.4],
                             "job": "shear along the edge and the splice; the bolts only clamp. Across the thickness the bolts locate (3.4 bores)"},
            "seam": "a host seam may lie in |x| < 4 mm (four bolts and two keys each side), or between two bolts where no key stands: |x| from %.1f to %.1f (six bolts and three keys one side, two bolts and one key the other; tested on Compasso at +33.8, worst case 20 N a bolt in a 100 N snatch)" % SEAM_WINDOW,
            "soles": {"what": "four TPU strips, two on each outside face, each a dovetail keel pressed into an undercut channel in the shell (KEEL: neck %g, crest %g, %g hooked behind each edge of the mouth, ends raked the same); no glue, levered out with a blade and pulled with pliers" % (KEEL["neck"], KEEL["crest"], keel_hold()["hooked_behind_each_edge_mm"]),
                      "attachment": {"keel_mm": {k: (list(v) if isinstance(v, tuple) else round(v, 2)) for k, v in KEEL.items()}, "hold_estimate": keel_hold(), "one_sole_N": round(keel_hold()["N_per_mm_of_strip"] * (SOLE["x1"] - SOLE["x0"] - 2 * KEEL["under"])),
                                     "petg_behind_channel_mm": SOLE_WALL},
                      "stand_proud_mm": SOLE_PROUD, "set_by": "cassette(sole_proud=...): the height of the host's TPU feet, so the cassette's edge grips the desk in the same plane",
                      "contact_mm2_per_face": round(2 * (SOLE["x1"] - SOLE["x0"]) * SOLE["w"]), "centre_line_y_mm": SOLE["y"]},
            "keep_clear": {"above_face_for_abs_x_below_mm": CAS_X + 0.5, "bar_sweeps_to_y_mm": round(BAND + RISE, 1), "cassette_envelope_mm": [2 * CAS_X, BAND, CASE_T + 2 * SOLE_PROUD]},
            "symmetry": "left-right and face-face: it cannot be mounted the wrong way round",
            "reference_host": "maniglia-host-stub.stl, printed twice, is a complete example"},
        kinematics={"pivot_xy_mm": [round(PIVOT_X, 2), PIVOT_Y], "link_pivot_to_pin_mm": round(ARM_R, 2), "swing_deg": SWING, "rise_mm": RISE,
                    "pin_groove_in_grip_mm": [round(PIN_STOW, 2), round(PIN_OUT, 2)], "one_end_lifted_fully_other_link_follows_deg": round(FOLLOW, 1),
                    "stops": {"out_travel": "both runners at the outer ends of their grooves", "out_rotation": "heel of each link foot against the shell: carries about %.0f N sideways at the pin (assumed 25 MPa bearing)" % STOP_SHOVE,
                              "stowed": "TPU skin on the notch floor"}},
        finger_opening_mm=[OPEN_W, OPEN_H], grip_mm={"length_top": round(2 * BAR_TOP_X, 1), "across_with_skin": round(BAR_T + 2 * SKIN, 1), "deep_with_skin": round(BAND - SILL, 1),
                 "parameters": {"GRIP_ACROSS": GRIP_ACROSS, "GRIP_TALL": GRIP_TALL, "both_include_the_skin": True,
                                "GRIP_ACROSS_may_be": [round(GRIP_MIN, 1), CASE_T - 2.0], "GRIP_ACROSS_floor_is": "link channel %.1f + two runner grooves %.1f + 1.2 wall + 1.2 lip groove + skin, each side" % (2 * HALF, GROOVE_D),
                                "GRIP_TALL_may_be": [round(SKIN + LIP + GROOVE_W + 1.2, 1), 16.2], "GRIP_TALL_ceiling_is": "the 21.2 mm band (INTERFACE) less the 5 mm sill; its floor is 1.2 mm of grip over the runner groove"},
                 "section": {"underside_radius": R_UNDER, "top_corner_radius": R_TOP, "crown": CROWN, "skin_swell_each_side_at_mid_length": SWELL, **GRIP_OUT,
                             "before": {"across": 23.8, "tall": 16.2, "under": "3 mm chamfers", "top": "flat, 1.5 mm chamfers"},
                             "print_rule": "each PETG half lies on its outside face, so the last 45 degrees of each round beside that face is the round's tangent; the skin's 1.2 mm round softens that shoulder",
                             "ends": "top corners of each end rounded 3 mm, 2 mm chamfer round each side face", "no_swell_in_PETG": "the outside face is the bed face and the underside is the stowed stop: only the skin's sides swell"},
                 "finger_load": {"case_kg": 2.8, "fingers_mm": 88, "N_per_mm_of_bar": round(Q_FINGER, 3), "note": "per mm of bar the load is the same for any section; what the rounding changes is the width the fingers bear on",
                                 "bearing_width_mm": {k: round(float(v), 1) for k, v in BEAR.items()}, "mean_pressure_kPa": {k: round(float(1000 * Q_FINGER / v), 1) for k, v in BEAR.items()}},
                 "under_the_fingers": "a %.1f mm radius each side under a 1.2 mm TPU skin" % R_UNDER},
        added_height_mm={"cassette": BAND, "bar_top_when_out": round(BAND + RISE, 1),
                         "floor": {"sill: sunk M3 head 3.2 + 1.8 under it": SILL, "TPU skin": SKIN, "grip under the runner groove": LIP,
                                   "runner groove: nut 6.6 across corners + two 1.2 cup walls + 0.6 running clearance": GROOVE_W, "grip over the groove": TOP_WALL}},
        detent={"type": "a PETG hook spring beside each link foot, acting RADIALLY on the heel: its nose sits on one flank of the heel when stowed and on the other when out, "
                        "so the link's float across its pocket no longer matters. The heel's flanks are also the hard stop at out",
                "spring": {"shape": "spine on the cheek's end wall, lug under its roof, a tapered beam %.1f mm long down behind the heel and under it to the nose" % BEAM_LEN,
                           "beam_thickness_root_to_nose_mm": [T_ROOT, T_TIP], "height_mm": SPRING_H, "strengths_are": "the height of the bending beam: same outline, same deflection, same strain",
                           "nose": "flat crest %.1f mm, %g degree flanks %.1f mm high; nothing narrower than 1.2 mm, no crest that is one bead's rounding" % (CREST, FLANK, FLANK_H),
                           "seated_by": "three faces it is pushed onto by its own load: the end wall, the ledge under the spine, the wall the lug butts",
                           "kept_in_by": "a %.1f mm lip, 45 degrees under, on each shell's end wall at the split; the spine springs past it into a groove at its mid-height. A spring stays in a shell turned upside down" % LIP_OUT},
                "heel": {"radius_mm": TAIL_R, "foot_radius_mm": FOOT_R, "top_spans_deg": round(HEEL_TOP, 1), "nose_at_deg_from_left_pivot": NOSE_DEG},
                "ride_mm": RIDE, "seat_mm": SEAT, "nominal_engagement": "%.1f mm of lift to pass the heel, on top of %.1f mm of deflection already in the spring when home" % (RIDE, SEAT),
                "tolerance_stack_mm": {"each_dimension_out_by": TOL, "contributions_at_the_nose": STACK, "sum": STACK_SUM,
                                       "engagement_left_at_worst_case_loose": WORST, "of_nominal_lift_plus_preload": RIDE + SEAT,
                                       "what_is_lost_first": "the %.1f mm preload: beyond that the link has a little free play before the nose bites, and the click gets lighter in proportion" % SEAT,
                                       "worst_case_tight_bending_strain_percent": TIGHT,
                                       "not_in_the_stack": "the link's 0.6 mm float across its pocket and the layer height of any pocket floor: the spring no longer acts across the thickness"},
                "options": DETENT, "assumed": {"E_MPa": E_PETG, "friction": MU, "method": "beam bending only, unit-load integrals; not tested"}},
        fits={"link in pocket and in grip channel": "%.1f in %.1f (%.1f per side); boss and rib have the same %.1f over them" % (LINK_T, 2 * HALF, RUN, RUN), "link foot on sleeve": "%.1f bore on %.1f (%.1f per side)" % (SLEEVE_D + 2 * RUN, SLEEVE_D, RUN),
              "runner cup in groove": "%.1f in %.1f wide; %.1f in %.1f deep" % (CUP_D, GROOVE_W, CUP_H, GROOVE_D), "pin in link": "M3 in %.1f, clamped by its nut" % M3_CLEAR,
              "nut in cup": "5.5 nut in %.1f hexagon" % NUT_AF, "nut slots": "%.1f across flats, %.1f thick" % (NUT_AF, NUT_T), "screw bores": M3_CLEAR, "head counterbores": HEAD_D,
              "spring in its pocket": "seated on three faces, 0.2 elsewhere round its anchor, 0.3 round the beam's sweep; %.1f tall in %.1f" % (SPRING_H, 2 * PK), "walls_round_spring_pocket_mm": WALLS, "key in groove": "%.1f in %.1f wide (%.1f per side), 2.0 in 2.4 deep" % (KEY_W, KEY_W + 2 * RUN, RUN),
              "grip in notch": "0.9 at each raked end, 0 under (the skin rests on the floor)", "skin on grip": "size for size; a 1.2 mm lip each side in a 45 degree groove",
              "thinnest printed features": "1.2 (spring beam at the nose, cup wall, cup floor, skin)"},
        loads={"assumed_allowables_MPa": {"PETG_in_plane": S_IN, "PETG_across_layers": S_ACROSS, "M3_steel": S_STEEL}, **load,
               "sideways_knock_bar_out": {"case": "%.0f N across the case on the top edge of the grip, bar out; shared by the two links, or all on one" % KNOCK,
                                          "path": "grip half -> its prong -> the link's face -> the link bent flatwise -> its foot in the cheek pocket -> pivot screw holding the cheeks shut",
                                          "method": "beam bending on sections cut from the solids every 0.25 mm; the pocket-edge strip is assumed; not tested",
                                          "asserted": "with the knock shared, link and prong each keep %.1f on the in-plane allowable, and the link is not the weaker of the two" % KNOCK_SF, **knocks}},
        link={"section_at_pin_mm": [LINK_W, LINK_T], "boss": "foot, heel and the first %.1f mm of the arm are %.1f thick: %.1f more on one face, run out in a %.1f mm ramp" % (ROOT_R, LINK_T + BOSS, BOSS, RAMP),
              "rib": "from the boss to %.1f mm short of the pin the same face is %.1f proud (%.1f thick)" % (ARM_R - RIB_END, RIB, LINK_T + RIB),
              "belly": "the under edge swells %.1f mm at %.1f mm from the pivot (%.1f wide there), from nothing at %.0f and at %.0f mm" % (BELLY, ROOT_R, LINK_W + BELLY, BELLY_IN, BELLY_END),
              "why_no_thicker_at_the_pin": "the M3x12 pin and the %.1f mm grip: skin, lip groove, 1.2 wall, runner groove and channel use every 0.1 mm across" % GRIP_ACROSS,
              "boss_limit": "it may reach %.1f mm from the pivot: farther and it would cut the lip under a runner cup" % ROOT_R,
              "room_for_it": {"cheek": "the pocket of each shell's right-hand cheek is %.1f deeper within %.1f mm of the pivot" % (BOSS, float(np.hypot(ROOT_R, LINK_W / 2)) + RUN),
                              "grip": "one flange of each half is cut back %.1f from x = %.1f to its end, and %.1f where the boss passes" % (RIB, RIB_X, BOSS),
                              "skin": "its slot is as much wider on that side"},
              "handed": "by its heel as before; the boss and rib are on the face that prints upward, and the second link is the same print turned over"},
        hardware={"cassette": {"M3x30 (pivots, cheeks)": 4, "M3x12 (pins)": 2, "M3 nut": 6, "M3 lock washer (pins)": 2},
                  "grip": {"M3x12": 4, "M3 nut": 4}, "mounting": {"M3x8": 8, "M3 nut": 8},
                  "total": {"M3x30": 4, "M3x12": 6, "M3x8": 8, "M3 nut": 18, "M3 lock washer": 2}},
        sole={"count": 4, "strip_mm": [SOLE["x1"] - SOLE["x0"], SOLE["w"], round(KEEL["tall"] + SOLE_PROUD, 2)], "keel": "dovetail, neck %g" % KEEL["neck"], "proud_mm": SOLE_PROUD},
        print_plan={"first_print_PETG": {"parts": dict(FIRST), "minutes": mins(FIRST), "proves": "pivot fit, heel stops, the click with each of the three springs"},
                    "second_print_PETG": {"parts": dict(SECOND), "minutes": mins(SECOND)}, "third_print_TPU": {"parts": {"skin": 1, "sole": 4}, "minutes": mins((("skin", 1), ("sole", 4)))},
                    "note": "volume of shells plus 20 % infill over 70 % of the flow cap (PETG 6, TPU 3 mm3/s); not sliced"},
        clash_mm3=clash,
        history="Round one also weighed a rail slide (band +43 mm) and a bar on M3x30 rods (14 mm travel); both lost, neither is modelled here.")

    def main():
        facts["parts"] = []
        print("Maniglia cassette: %.0f x %.1f x %.0f mm, +%.1f mm on the case; bar rises %.1f, opening %.0f x %.1f; grip %.1f x %.1f" % (
            2 * CAS_X, BAND, CASE_T, BAND, RISE, OPEN_W, OPEN_H, BAR_T + 2 * SKIN, BAND - SILL))
        for label, (m, material, face, count, supports) in PRINT.items():
            f = kit.check_part(label, m, material)
            assert f["fits_bed"] and f["pieces"] == 1 and f["on_bed_z0"], label
            f.update(bed_face=face, count=count, supports=supports, stl="%s-%s.stl" % (NAME, label), estimated_print_min_each=round(minutes[label], 1))
            facts["parts"].append(f)
            kit.to_mesh(m).export(os.path.join(HERE, "%s-%s.stl" % (NAME, label)))
        print("clash", clash)
        for k, v in DETENT.items():
            print("spring %-9s %s" % (k, v))
        for k, v in load.items():
            print("load %-28s governing: %s, safety factor %.1f" % (k, v["governing"], v["governing_safety_factor"]))
        for k, v in knocks.items():
            if "governing" in v:
                print("%-28s link %.1f MPa at %.1f mm from the pivot, prong %.1f MPa; governing: %s, safety factor %.1f" % (
                    k, v["link_flatwise_bending_MPa"]["stress"], v["link_worst_at_mm_from_pivot"], v["grip_prong_bending_MPa"]["stress"], v["governing"], v["governing_safety_factor"]))
            else:
                print("%-28s %s" % (k, {a: b["stress"] for a, b in v.items()}))
        json.dump(facts, open(os.path.join(HERE, "facts.json"), "w"), indent=1)
        print("print minutes: first %d, second %d, skin and soles %d" % (mins(FIRST), mins(SECOND), mins((("skin", 1), ("sole", 4)))))

        # --- Sheet -------------------------------------------------------------------------------------------------------
        if "--no-render" not in sys.argv:
            LIGHT = np.clip(render.PETG * 1.45, 0, 1)
            MAT = {"skin": (render.TPU, 0.15), "soles": (render.TPU, 0.15), "stub-l": (render.PETG * 0.72, 0.2), "stub-r": (render.PETG * 0.9, 0.2)}
            MAT.update({k: (LIGHT, 0.3) for k in ("link-l", "link-r", "cups-l", "cups-r", "spring-l", "spring-r")})
            MAT.update({k: (STEEL, 0.6) for k in ("pin-l", "pin-r", "grip-screws", "cas-screws", "bolts")})
            def scene(parts, up=None, hide=()):
                groups = {}
                for k, m in parts.items():
                    if k in hide:
                        continue
                    colour, gloss = MAT.get(k, (render.PETG, 0.25))
                    groups.setdefault((tuple(colour), gloss), []).append(up(m) if up else m)
                return [(kit.to_mesh(union(ms)), np.array(c), g) for (c, g), ms in groups.items()]
            stand = lambda m: m.rotate([90, 0, 0]).translate([0, 0, 20])                                  # on edge, as in the bag
            hand = box(-44, 44, SILL + 3.0, SILL + 25.0, ZM - 30, ZM + 30)
            all_in, all_out, half_up = ({**fixed(), **pose(a, b)} for a, b in ((0, 0), (SWING, SWING), (SWING, FOLLOW)))
            slab = Manifold.cube([400, 400, 100]).translate([-200, -200, ZM])                             # cut everything above the middle plane away
            cut = lambda parts: scene({k: (m - slab) for k, m in parts.items() if k not in ("skin", "grip-b", "shell-b", "stub-l", "stub-r", "bolts", "grip-screws", "cas-screws")})
            face_up = lambda m: m.rotate([-90, 0, 0]).translate([0, 0, BAND])                             # mounting face to the sky
            alone = {**fixed(host=False), **pose(0, 0), "bolts": bolts}
            apart = dict(all_in); apart.update({k: all_in[k].translate([0, -26, 0]) for k in ("stub-l", "stub-r")})
            layout = []
            for label, x, y in (("shell", 0, 0), ("shell", 0, -30), ("grip", 0, -62), ("grip", 0, -92), ("skin", 222, 5), ("host-stub", 0, -124), ("host-stub", 112, -124),
                                ("link", 168, -75), ("link", 168, -96), ("cup", 168, -112), ("cup", 180, -112), ("cup", 192, -112), ("cup", 204, -112),
                                ("spring-soft", 168, -24), ("spring-standard", 168, -40), ("spring-firm", 168, -56), ("spring-soft", 190, -24), ("spring-standard", 190, -40), ("spring-firm", 190, -56),
                                    ("sole", 222, -70), ("sole", 222, -80), ("sole", 222, -90), ("sole", 222, -100)):
                m, material = PRINT[label][0], PRINT[label][1]
                b = m.bounding_box()
                layout.append(m.translate([x - b[0], y - b[4], 0]))
            lay = [(kit.to_mesh(union(layout[:4] + layout[5:-4])), render.PETG, 0.25), (kit.to_mesh(union([layout[4]] + layout[-4:])), render.TPU, 0.15)]
            near = box(-CAS_X - 1, -58, -1, BAND + 1, -1, CASE_T + 1)                                   # the left end only
            seat = {"shell-a": shell ^ near, "spring-l": leaf_frame(leaves["standard"]), "link-l": pose(0, 0)["link-l"]}
            seat_out = {"shell-a": shell ^ near, "spring-l": leaf_frame(leaves["soft"]), "link-l": pose(SWING, SWING)["link-l"] ^ box(-200, 0, -50, 50, 0, CASE_T)}
            first = {k: v for k, v in {**fixed(host=False), **pose(0, SWING)}.items() if k.split("-")[0] in ("shell", "spring", "cas", "link", "pin", "cups")}
            render.sheet(os.path.join(HERE, NAME + ".png"),
                         "Maniglia cassette - a bolt-on swing handle: +%.1f mm of case, %.0f x %.0f mm for the hand, grip %.0f x %.0f, click %.0f / %.0f / %.0f N by spring" % (
                             BAND, OPEN_W, OPEN_H, BAR_T + 2 * SKIN, BAND - SILL, *(DETENT[k]["click_force_on_bar_N"] for k in SPRING_W)),
                         [("Stowed, on its two host stubs (the full test piece): all inside %g x %.1f" % (CASE_T + 2 * SOLE_PROUD, BAND), scene(all_in, stand), -62, 22),
                          ("Out: bar risen %.0f mm; block = four fingers, 88 x 22" % RISE, scene(all_out, stand) + [(kit.to_mesh(stand(hand)), render.DEVICE, 0.1)], -115, 12),
                          ("Cassette alone, mounting face up: 8 x M3x8 on 18 mm, four key grooves; TPU soles on the cheeks", scene(alone, face_up), -65, 40),
                          ("Cut at the middle plane, stowed: links folded inside the grip", cut(all_in), -90, 89.9),
                          ("Cut at the middle plane, out: runners at the groove ends, heels on their stops", cut(all_out), -90, 89.9),
                          ("One shell's left end, stowed: the hook spring (standard) on its end wall, nose on the heel's flank", scene(seat), -90, 75),
                          ("The same, out (soft spring: its beam is cut lower): nose on the other flank, heel on its stop", scene(seat_out), -90, 75),
                          ("A splice: the cassette lifted off two host parts, seam under its middle", scene(apart, stand), -60, 30),
                          ("FIRST PRINT assembled: swing the links by hand, swap springs", scene(first, stand), -70, 28),
                          ("All printed parts as they lie on the bed (not one plate)", lay, -75, 55)], columns=3, pixel=0.25)
            section_figure(os.path.join(HERE, NAME + ".png"))
        print("done")

    def section_figure(sheet_png):
        """The grip's section before and after, to scale, with the 88 x 22 finger block and the load; drawn under the rendered sheet."""
        import matplotlib; matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from matplotlib.patches import Polygon, Rectangle
        img = plt.imread(sheet_png); wide = img.shape[1] / 60.0
        fig, axes = plt.subplots(1, 3, figsize=(wide, wide * 0.3), gridspec_kw={"width_ratios": [1, 1, 1.25]})
        old_skin_k = SKIN * (np.sqrt(2) - 1)
        old = old_section().to_polygons()[0]
        old_out = [(-10.7 + 3 - old_skin_k, SILL), (10.7 - 3 + old_skin_k, SILL), (11.9, BAR_Y0 + 3 + old_skin_k), (11.9, 19.6), (10.7, 19.6), (10.7, BAR_Y0 + 3), (7.7, BAR_Y0), (-7.7, BAR_Y0),
                   (-10.7, BAR_Y0 + 3), (-10.7, 19.6), (-11.9, 19.6), (-11.9, BAR_Y0 + 3 + old_skin_k)]
        new = SEC.to_polygons()[0]
        new_out = ((SEC.offset(SKIN, JoinType.Round, 2.0, 48) - SEC) ^ rect(-50, 50, 0, LIP_Y + 1.2)).to_polygons()
        mid_out = ((SEC.offset(SKIN, JoinType.Round, 2.0, 48).scale([1 + SWELL / (BAR_T / 2 + SKIN), 1.0]) - SEC) ^ rect(-50, 50, 0, LIP_Y + 1.2)).to_polygons()
        for ax, name, core, skins, bear, extra in ((axes[0], "before", old, [old_out], BEAR["before"], None), (axes[1], "after", new, new_out, BEAR["after"], mid_out)):
            if extra:
                for c in extra:
                    ax.add_patch(Polygon(c, closed=True, fc="none", ec="#c07020", lw=1.0, ls="--"))
            for c in skins:
                ax.add_patch(Polygon(c, closed=True, fc="#e8a050", ec="black", lw=1.0))
            ax.add_patch(Polygon(core, closed=True, fc="#b8c4d0", ec="black", lw=1.2))
            for sg in (1, -1):                                    # link channel and runner grooves
                ax.add_patch(Rectangle((sg * HALF if sg > 0 else -HALF - GROOVE_D, PIVOT_Y - GROOVE_W / 2), GROOVE_D, GROOVE_W, fc="white", ec="black", lw=0.8))
            ax.add_patch(Rectangle((-HALF, BAR_Y0), 2 * HALF, PIVOT_Y + LINK_W / 2 + RUN - BAR_Y0, fc="white", ec="black", lw=0.8))
            ax.add_patch(Rectangle((-16, SILL - 22), 32, 22, fc="#f0d8c8", ec="#906050", lw=1.0, zorder=0))
            ax.text(0, SILL - 11, "fingers: block 88 long x 22", ha="center", va="center", fontsize=13)
            ax.annotate("", xy=(0, SILL - 21), xytext=(0, SILL - 31), arrowprops=dict(arrowstyle="<-", lw=2.5, color="#b02020"))
            ax.text(1.5, SILL - 29, "2.8 kg: %.0f N = %.2f N per mm of bar" % (2.8 * 9.81, Q_FINGER), fontsize=13, color="#b02020")
            ax.plot([-bear / 2, bear / 2], [SILL - 0.9, SILL - 0.9], color="#b02020", lw=4)
            ax.text(0, BAND + 4.5, "%s: %s across, %.1f tall" % (name.upper(), "23.8" if name == "before" else "%.1f (%.1f at mid-length, dashed)" % (GRIP_OUT["across_at_the_ends"], GRIP_OUT["across_at_mid_length"]),
                                                              16.2 if name == "before" else GRIP_OUT["tall"]), ha="center", fontsize=15)
            ax.text(0, BAND + 1.5, "fingers bear on %.1f mm (red): %.1f kPa mean" % (bear, 1000 * Q_FINGER / bear), ha="center", fontsize=13)
            ax.plot([-14, 14], [BAND, BAND], color="gray", lw=0.6, ls=":"); ax.plot([-14, 14], [SILL, SILL], color="gray", lw=0.6, ls=":")
            ax.plot([-10, 0], [SILL - 34, SILL - 34], color="black", lw=3); ax.text(-5, SILL - 36.5, "10 mm", ha="center", fontsize=12)
            ax.set_xlim(-30, 30); ax.set_ylim(SILL - 38, BAND + 8); ax.set_aspect("equal"); ax.axis("off")
        ax = axes[2]; ax.axis("off")
        d = DETENT
        lines = ["GRIP (both sections drawn to one scale, bar out, mounting face down)",
                 "  two parameters: GRIP_ACROSS = %.1f, GRIP_TALL = %.1f (with skin)" % (GRIP_ACROSS, GRIP_TALL),
                 "  across may be %.1f .. %.1f; tall %.1f .. 16.2 (the 21.2 band)" % (GRIP_MIN, CASE_T - 2.0, SKIN + LIP + GROOVE_W + 1.2),
                 "  derived: R %.2f under each side, R %.2f top corners, crown %.1f," % (R_UNDER, R_TOP, CROWN),
                 "  skin 1.2, its sides swelling %.1f at mid-length" % SWELL, "",
                 "DETENT (radial hook spring, PETG, three beam heights)",
                 "  lift to pass the heel %.1f + preload %.1f mm; beam %.1f mm long" % (RIDE, SEAT, BEAM_LEN),
                 "  tolerance stack %.2f mm -> %.2f mm left at worst case" % (STACK_SUM, WORST)] + [
                 "  %-8s beam %.1f high: click %.1f N leaving stowed, %.1f N leaving out; strain %.2f %%" % (
                     k, v["beam_height_mm"], v["click_force_on_bar_leaving_stowed_N"], v["click_force_on_bar_leaving_out_N"], v["bending_strain_at_full_lift_percent"]) for k, v in d.items()] + [
                 "  calculated (E %g MPa, friction %.1f), not tested" % (E_PETG, MU)]
        ax.text(0.0, 0.98, "\n".join(lines), va="top", ha="left", fontsize=14, family="monospace", transform=ax.transAxes)
        fig.tight_layout(); tmp = sheet_png + ".section.png"
        fig.savefig(tmp, dpi=60, facecolor="white"); plt.close(fig)
        low = plt.imread(tmp); os.remove(tmp)
        w = min(img.shape[1], low.shape[1]); pad = lambda a: np.concatenate([a[:, :w, :3], np.ones((a.shape[0], max(0, w - a.shape[1]), 3), a.dtype)], axis=1)[:, :w]
        plt.imsave(sheet_png, np.concatenate([pad(img), pad(low)], axis=0))

    return types.SimpleNamespace(**locals())


if __name__ == "__main__":
    cassette().main()
