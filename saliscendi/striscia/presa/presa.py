"""Presa: whole strips of 120 film stood on edge and rippled through a printed comb. Units are mm.

The grip. A strip is longer than the door is wide, so it is put in lightly squeezed end to end and it buckles into
thirteen even waves. Each wave is pinned where it crosses the middle of the door by a gap in a 3 mm blade that only
the film's clear edge enters: 1.2 mm of the bottom edge stands in a shallow notch, the top edge rides in a deep one
(lift and drop, as the slide door does). The two ends butt into an upright V at each stile. Nothing is threaded,
nothing is sprung in plastic: the film is the spring and its length sets the depth of the ripple.

Coordinates of the door top: x across from the left stile's inner face, y up from the mid rail, z through the door
with 0 at the middle of the frame's depth and + towards the front face.
Run: PYTHONDONTWRITEBYTECODE=1 python3 -I presa.py
"""
import os, sys
import numpy as np, trimesh
from scipy.special import ellipk, ellipe
from scipy.optimize import brentq
from scipy.integrate import solve_ivp
from manifold3d import Manifold, CrossSection, OpType

HERE = os.path.dirname(os.path.abspath(__file__))
SALISCENDI = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [SALISCENDI, os.path.join(os.path.dirname(SALISCENDI), "corredo")]
import door, kit, render, specchio

# --- The film (BRIEF.md) ----------------------------------------------------------------------
FILM_L = (790.0, 850.0)          # strip length to design for
FILM_W = (60.7, 61.7)            # strip width
FILM_T = 0.12                    # base plus emulsion; the brief says about 0.1 from memory
PICTURE = 56.0                   # picture height across the strip
EDGE_MIN = (FILM_W[0] - PICTURE) / 2   # clear edge of the narrowest film with the picture centred: 2.35
FILM_E = 4000.0                  # N/mm2, acetate or polyester base; a textbook figure, not measured
HUMID = 1.003                    # a strip in a humid summer, 0.3 % longer and wider (assumed, generous)

# --- The door top (from door.py) --------------------------------------------------------------
_facts = door.facts("tela", specchio.LATTICE)
ZONE_W = _facts["between_stiles_mm"]            # 762 between the stiles
ZONE_H = _facts["lattice_mm"][1]                # 826.5 between mid rail and top rail
ZONE_FROM = _facts["lattice_from_mm"]           # the zone starts this far above the door's bottom
HALF_DEEP = door.FRAME_DEEP / 2                 # the frame's faces are at z = +-19

# --- The comb -----------------------------------------------------------------------------------
STRIPS = 11                      # rows of film
SPANS = 13                       # half-waves per strip: odd, and 4 x 3 + 2 halves, so every joint falls on a crest
BLADE = 3.0                      # thickness of rails, posts and arms: the film crosses this much plastic at a node
LOWER = 1.2                      # depth of the notch the film's bottom edge stands in
LIFT = LOWER + 0.4               # how far a strip is lifted to clear that notch
WINDOW = 58.2                    # clear height between two rails: shows all 56 mm of picture
UPPER = 5.0                      # depth of the notch over the film's top edge: its hold plus the lift plus spare
TOP_GAP = 2.7                    # left between the top course and the top rail
RAIL_H = round((ZONE_H - TOP_GAP - STRIPS * WINDOW) / (STRIPS + 1), 1)   # 15.3
PITCH = RAIL_H + WINDOW          # row to row: 73.5
COLUMN_X = 16.0                  # the end column at each stile, measured out from the stile
COLUMN_Z = 20.0                  # its depth through the door
APEX_X = 10.0                    # the bottom of the V the film's end butts into
V_ROOF = UPPER + COLUMN_X - APEX_X   # ridge height of the gabled V under each end column: 5 mm clear at the V's mouth
V_SLOPE = 1.3                    # the V opens 52 degrees each side, wider than the steepest film (42)
DOWEL, DOWEL_HOLE, DOWEL_X = 6.35, 6.9, 5.0     # one upright 1/4 in dowel through each end column
CHORD = ZONE_W - 2 * APEX_X      # V to V: 742
SPAN = CHORD / SPANS             # node to node: 57.08
SEGMENT = 3 * SPAN               # one rail segment: 171.2
JOINT_X = APEX_X + SPAN / 2      # the first crest, where the end block's arm meets the first rail
SEAM = 0.2                       # taken off each rail's length
RIB = (5.6, 9.2, 6.0)            # stiffening rib on a rail's front: from y, to y, how far it stands off the blade
POST_W = 3.2                     # a post's width across the door: this much of the picture is behind (or before) it
KEY_Y, KEY_REACH, KEY_NECK, KEY_TIP = 4.4, 7.0, 0.9, 1.8   # bow-tie foot of a post: below rail top, reach, half heights
HEAD = 1.5                       # a post's plain head enters the rail above this far
FIT = 0.15                       # clearance each side of a key in its pocket
SHORTEST = 780.0                 # the gap in the blade is sized for a strip this short (shallowest crossing angle)


# --- The film as a spring: a pinned elastica per span --------------------------------------------
def wave(arc, chord=SPAN):
    """One half-wave of film of length `arc` between nodes `chord` apart: dict of shape and numbers."""
    k = brentq(lambda k: 2 * ellipe(k * k) / ellipk(k * k) - 1 - chord / arc, 1e-5, 0.95)
    lam = 2 * ellipk(k * k) / arc
    alpha = 2 * np.arcsin(k)
    s = np.linspace(0, arc, 81)
    theta = solve_ivp(lambda _, y: [y[1], -lam * lam * np.sin(y[0])], (0, arc), [alpha, 0.0], t_eval=s, rtol=1e-9, atol=1e-11).y[0]
    step = np.diff(s)[:, None] * 0.5
    xz = np.vstack([[0, 0], np.cumsum(step * (np.column_stack([np.cos(theta), np.sin(theta)])[1:] + np.column_stack([np.cos(theta), np.sin(theta)])[:-1]), axis=0)])
    xz[:, 0] *= chord / xz[-1, 0]; xz[:, 1] -= np.linspace(0, xz[-1, 1], len(s))        # close the last micron of integration error
    inertia = FILM_W[0] * FILM_T ** 3 / 12
    return {"xz": xz, "amplitude": float(xz[:, 1].max()), "angle_deg": float(np.degrees(alpha)), "radius": float(1 / (2 * k * lam)),
            "thrust_N": float(FILM_E * inertia * lam * lam)}


def path(length, phase=1):
    """Centre line of a whole strip, V to V, as (x, z) points. phase +1: the first wave bows to the front."""
    one = wave(length / SPANS)["xz"]
    parts = [np.column_stack([APEX_X + i * SPAN + one[:, 0], phase * (-1) ** i * one[:, 1]])[(1 if i else 0):] for i in range(SPANS)]
    return np.vstack(parts)


GAP = round(2 * (BLADE / 2 / np.tan(np.radians(wave(SHORTEST / SPANS)["angle_deg"])) + FILM_T) + 1.0, 1)   # length of each notch along the rail


def ribbon(length, width, y0, phase=1, x_from=None, x_to=None, thick=FILM_T):
    """A strip as a thin solid standing on edge at height y0 (for clash checks and pictures)."""
    p = path(length, phase)
    if x_from is not None:
        p = p[(p[:, 0] >= x_from) & (p[:, 0] <= x_to)]
    t = np.gradient(p, axis=0); n = np.column_stack([-t[:, 1], t[:, 0]]) / np.linalg.norm(t, axis=1)[:, None]
    ring = np.vstack([p + n * thick / 2, (p - n * thick / 2)[::-1]])
    return outline(ring).extrude(width).rotate([90, 0, 0]).translate([0, y0 + width, 0])


# --- Small geometry helpers ---------------------------------------------------------------------------
def outline(points):
    p = np.asarray(points, float)
    x, y = p[:, 0], p[:, 1]
    return CrossSection([p if np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)) > 0 else p[::-1]])


def box(x0, x1, y0, y1):
    return outline([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])


def blade(profile):
    """An (x, y) profile as a 3 mm blade centred on the middle of the door."""
    return profile.extrude(BLADE).translate([0, 0, -BLADE / 2])


def mirror_x(profile, about):
    return profile.mirror([1, 0]).translate([2 * about, 0])


def notches(x):
    """The two gaps at a node: a shallow one in the rail's top edge, a deep one in its bottom edge, both with a lead-in."""
    a, b, h = x - GAP / 2, x + GAP / 2, RAIL_H
    lower = outline([(a - 0.5, h + 0.01), (a, h - 0.5), (a, h - LOWER), (b, h - LOWER), (b, h - 0.5), (b + 0.5, h + 0.01)])
    upper = outline([(a - 1.0, -0.01), (a, 1.0), (a, UPPER), (b, UPPER), (b, 1.0), (b + 1.0, -0.01)])
    return lower + upper


def key_pocket():
    """What a rail end at x = 0 gives up for the posts: half a bow-tie and half a stem above, half a head notch below."""
    y, f = RAIL_H - KEY_Y, FIT
    tie = outline([(-0.01, y - KEY_NECK - f), (KEY_REACH + f, y - KEY_TIP - f), (KEY_REACH + f, y + KEY_TIP + f), (-0.01, y + KEY_NECK + f)])
    return tie + box(-0.01, POST_W / 2 + f, y, RAIL_H + 0.01) + box(-0.01, POST_W / 2 + f, -0.01, HEAD + f)


# --- The four printed parts, each in door coordinates -------------------------------------------------
def pettine():
    """Rail segment ("comb"): three nodes, a key pocket at each end, a rib on the front. Local x from its left end."""
    length = SEGMENT - SEAM
    profile = box(0, length, 0, RAIL_H) - key_pocket() - mirror_x(key_pocket(), length / 2)
    for i in range(3):
        profile -= notches((i + 0.5) * SPAN - SEAM / 2)
    rib = Manifold.cube([length - 20, RIB[1] - RIB[0], RIB[2]]).translate([10, RIB[0], BLADE / 2])
    return blade(profile) + rib


def montante():
    """Post: stands in the joint between two rails, its bow-tie foot tying them end to end, its head under the rail above.
    Local x = 0 at the joint, y = 0 at the top of the rail it stands in."""
    y = -KEY_Y
    tie = outline([(-KEY_REACH, y - KEY_TIP), (0, y - KEY_NECK), (KEY_REACH, y - KEY_TIP), (KEY_REACH, y + KEY_TIP), (0, y + KEY_NECK), (-KEY_REACH, y + KEY_TIP)])
    return blade(tie + box(-POST_W / 2, POST_W / 2, y, WINDOW + HEAD))


def end_block(tall):
    """End piece at the left stile: a column strung on the dowel, the upright V the film's end butts into, and an arm
    out to the first joint. The same piece turned half round serves the right stile."""
    column = Manifold.cube([COLUMN_X, tall, COLUMN_Z]).translate([0, 0, -COLUMN_Z / 2])
    column -= Manifold.cylinder(tall + 2, DOWEL_HOLE / 2, DOWEL_HOLE / 2, 48).rotate([-90, 0, 0]).translate([DOWEL_X, -1, 0])
    reach = COLUMN_X + 0.01 - APEX_X
    vee = outline([(APEX_X, 0), (COLUMN_X + 0.01, -reach * V_SLOPE), (COLUMN_X + 0.01, reach * V_SLOPE)])        # (x, z)
    upright = lambda y0, y1: vee.extrude(y1 - y0).rotate([90, 0, 0]).mirror([0, 0, 1]).translate([0, y1, 0])
    # over the top edge of the strip below: the same V, roofed like a gable at 45 degrees so it prints without support
    gable = outline([(-V_ROOF - 1, -1), (V_ROOF + 1, -1), (0, V_ROOF)]).extrude(COLUMN_X + 2)                    # (z, y)
    column -= upright(-0.01, V_ROOF) ^ gable.transform([[0, 0, 1, -1], [0, 1, 0, 0], [-1, 0, 0, 0]])
    if tall > RAIL_H:
        column -= upright(RAIL_H - LOWER - 0.4, tall + 0.01)           # the strip of this row
    knuckle = JOINT_X - SEAM / 2
    arm = box(COLUMN_X - 0.01, knuckle, 0, RAIL_H) - mirror_x(key_pocket(), knuckle / 2)   # the film is already clear of the blade where the arm begins
    return column + blade(arm)


def testata():
    return end_block(PITCH)


def cimasa():
    return end_block(RAIL_H)          # the top course: no row above it


# name: (builder, how it lies on the bed, how many the door takes)
flat = lambda m: m.translate([0, 0, BLADE / 2])                                  # blade on the bed, rib up
stood = lambda m: m.rotate([90, 0, 0])                                            # as it stands in the door
PARTS = {"presa-pettine": (pettine, flat, 4 * (STRIPS + 1)), "presa-montante": (montante, flat, 5 * STRIPS),
         "presa-testata": (testata, stood, 2 * STRIPS), "presa-cimasa": (cimasa, stood, 2)}


def on_bed(solid, pose):
    s = pose(solid); b = s.bounding_box()
    return s.translate([-(b[0] + b[3]) / 2, -(b[1] + b[4]) / 2, -b[2]])


# --- The assembly -------------------------------------------------------------------------------------
def right(solid):
    return solid.rotate([0, 180, 0]).translate([ZONE_W, 0, 0])


def course(k):
    """Everything printed at rail level k (0 on the mid rail): two end pieces, four rails, and the posts standing in it."""
    y = k * PITCH
    end = cimasa() if k == STRIPS else testata()
    solids = [end.translate([0, y, 0]), right(end).translate([0, y, 0])]
    solids += [pettine().translate([JOINT_X + j * SEGMENT + SEAM / 2, y, 0]) for j in range(4)]
    posts = [montante().translate([JOINT_X + j * SEGMENT, y + RAIL_H, 0]) for j in range(5)] if k < STRIPS else []
    return solids, posts


def row_y(r):
    """Height of the bottom edge of the strip in row r."""
    return r * PITCH + RAIL_H - LOWER


def union(solids):
    return Manifold.batch_boolean(list(solids), OpType.Add)


# --- Checks by geometry -----------------------------------------------------------------------------------
def checks():
    out = []
    say = lambda line: (out.append(line), print(line))
    say("zone %.1f x %.1f; %d strips at pitch %.1f; rail %.1f tall; stack %.1f (gap %.1f under the top rail)" % (
        ZONE_W, ZONE_H, STRIPS, PITCH, RAIL_H, STRIPS * PITCH + RAIL_H, ZONE_H - STRIPS * PITCH - RAIL_H))
    say("chord V to V %.1f; %d spans of %.2f; segment %.2f; notch %.1f long in a %.1f blade" % (CHORD, SPANS, SPAN, SEGMENT, GAP, BLADE))
    for length in (SHORTEST, FILM_L[0], 820.0, FILM_L[1], FILM_L[1] * HUMID):
        w = wave(length / SPANS)
        say("film %6.1f: ripple +-%5.2f mm (frame face at +-%.0f), crossing angle %4.1f deg, smallest radius %5.1f mm, end thrust %.3f N" % (
            length, w["amplitude"], HALF_DEEP, w["angle_deg"], w["radius"], w["thrust_N"]))
    for width in (FILM_W[0], FILM_W[1], FILM_W[1] * HUMID):
        hold = width - LOWER - WINDOW
        say("film %.2f wide: top edge %.2f mm up in its notch (%.2f spare above when lifted %.1f); picture clear of the rail below by %.2f, of the rail above by %.2f" % (
            width, hold, UPPER - hold - LIFT, LIFT, (width - PICTURE) / 2 - LOWER, (width - PICTURE) / 2 - hold))
    # film through the printed parts: one row between two courses, both phases, both lengths, both widths, resting and lifted
    low, posts = course(0); high, _ = course(1)
    printed = union(low + high + posts)
    worst = 0.0
    for length in (SHORTEST, FILM_L[0], FILM_L[1], FILM_L[1] * HUMID):
        for width in FILM_W:
            for phase in (1, -1):
                for lifted in (0.0, LIFT):
                    worst = max(worst, (printed ^ ribbon(length, width, row_y(0) + 0.02 + lifted, phase)).volume())
    say("film through printed parts (4 lengths x 2 widths x 2 phases x resting and lifted): worst shared volume %.4f mm3" % worst)
    inner = max((printed ^ ribbon(length, FILM_W[1], row_y(0) + 0.02, 1, APEX_X + 0.5, ZONE_W - APEX_X - 0.5)).volume() for length in (SHORTEST, FILM_L[1] * HUMID))
    say("  the same without the last 0.5 mm of each end (a square 0.12 mm end in a perfectly sharp V): %.4f mm3" % inner)
    for length in FILM_L:
        p = path(length)
        near = min(np.abs(p[np.abs(p[:, 0] - (JOINT_X + j * SEGMENT)) < POST_W / 2 + 0.5, 1]).min() for j in range(5))
        say("film %.0f: nearest the film's centre line comes to a post's middle plane %.2f mm (post face at %.1f)" % (length, near, BLADE / 2))
    # printed parts against each other
    solids = low + high + posts
    clash = sum((a ^ b).volume() for i, a in enumerate(solids) for b in solids[i + 1:])
    say("printed parts against each other in two courses: shared volume %.4f mm3" % clash)
    # what stands in front of or behind the picture, seen square on
    band_y = row_y(0) + (FILM_W[0] - PICTURE) / 2
    band = box(APEX_X, ZONE_W - APEX_X, band_y, band_y + PICTURE)
    area = lambda solids: sum((s.project() ^ band).area() for s in solids)
    total = PICTURE * CHORD
    say("picture band %.0f x %.1f = %.0f mm2 per strip; seen square on, rails cover %.1f mm2, posts %.1f mm2 (%.2f %%), end columns %.1f mm2 (%.2f %%, the first and last %.0f mm of the strip)" % (
        CHORD, PICTURE, total, area(low[2:] + high[2:]), area(posts), 100 * area(posts) / total, area(low[:2] + high[:2]), 100 * area(low[:2] + high[:2]) / total, COLUMN_X - APEX_X))
    return out


def export():
    lines = []
    for name, (build, pose, count) in PARTS.items():
        solid = on_bed(build(), pose)
        kit.to_mesh(solid).export(os.path.join(HERE, name + ".stl"))
        f = kit.check_part(name, solid, "PETG")
        lines.append((name, count, f))
    grams = sum(c * f["solid_grams"] for _, c, f in lines)
    print("pieces: " + ", ".join("%s x %d" % (n, c) for n, c, _ in lines) + "; %d in all, at most %d g if printed solid (PETG density; PLA is about the same)" % (sum(c for _, c, _ in lines), grams))
    return lines


if __name__ == "__main__":
    export()
    checks()
    sys.path.insert(0, HERE); import disegno
    disegno.sheet(os.path.join(HERE, "presa.png"))
