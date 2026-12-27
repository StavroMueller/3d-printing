"""Squadra: the slides make a carpenter's square. A post of slides two wide stands at the hinge stile from floor to
lintel and a beam of slides seven rows deep runs across the top; one tall painting fills the angle.

Run:  PYTHONDONTWRITEBYTECODE=1 python3 -I saliscendi/rami/squadra.py
      (writes squadra-*.stl, squadra.png and squadra-tones.json beside this file)
The cell is Cumulo's (the 5.2 mm lift, the wedge bar). What is new:
  - the rear face is 5 mm deeper and every opening widens at 45 degrees toward the room, so the bars end in ridges (coffers);
  - the post has no room for cross rods (the canvases fill the frame), so one dowel stands upright behind its middle bar,
    seen through a slot from the front and an open channel from the rear;
  - where the beam meets the painting the photographs step back and seven lithophane panes take their cells: one ginkgo
    branch drawn across all seven. THE PANES NEED A PALE TRANSLUCENT FILAMENT; nothing else depends on the filament.
Same axes as Specchio: x right, y up from the row line, z back from the front face, which prints on the bed.
"""
import json, os, sys
import numpy as np
from manifold3d import Manifold, OpType
from scipy import ndimage
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comune, cumulo, foglia, nuvola
from comune import door, kit, specchio
from saliscendi import ROD_HOLE, SEAM, groove, prism
from specchio import BEVEL, FLARE, LEDGE_Z, LIP, LIP_UP, MOUNT, OPEN_W, PITCH, PITCH_X, ROD_Y, SEAM_Y, SEAT, TONGUE
from cumulo import HIGH, LIFT
from nuvola import LOW, PEG, PEG_FIT, PEG_HEAD, PEG_PROUD, PEG_TIP
from foglia import PANE, RIM, T_MIN, T_RIM

HINGE = "left"        # which stile carries the hinges, seen from the front face; "right" mirrors the door and the seven panes

# --- The tile: Cumulo's cell, with coffers behind ---------------------------------------------------
CELL_DEPTH = cumulo.DEPTH             # 15.5: everything that touches the slide is inside this
COFFER = 5.0                          # the rear face stands this much further back; openings widen 45 degrees through it
DEPTH = CELL_DEPTH + COFFER
MID_Z = (CELL_DEPTH - specchio.DEPTH) / 2   # ridge and groove sit where Cumulo has them
PILOT, PILOT_DEEP = 2.5, 15.0         # pilot hole in each end of a one-row tile for a No. 6 x 1-1/4 in screw through the stile
PILOT_Y, PILOT_Z = PITCH - 0.3, 11.0  # in the solid of the head bar: 2.8 mm of plastic below it, clear of the groove above

# --- The post's upright dowel ---------------------------------------------------------------------
SPINE_X = PITCH_X                     # the middle bar of a two-cell tile
SPINE_Z = LEDGE_Z + 1.0 + ROD_HOLE / 2    # 11.05: the dowel stands behind the slides, 1 mm of plastic between
SPINE_HALF = 4.75                     # half width of the rib that carries it: it laps 1.9 mm behind each mount, as a flare does
SLOT, CHANNEL = 2.4, 5.0              # the dowel shows through a slot this wide in front (1.3 mm fins left) and a channel this wide behind
SLOT_FROM, SLOT_TO = LOW + 1.5, HIGH - 1.5   # both run the height of the opening; the bars across stay whole


def coffer():
    """What one cell loses behind Cumulo's depth: a well over the opening and one over the lift, each widening 45 degrees."""
    def well(x0, x1, y0, y1):
        ring = lambda grow, z: [(x0 - grow, y0 - grow, z), (x1 + grow, y0 - grow, z), (x1 + grow, y1 + grow, z), (x0 - grow, y1 + grow, z)]
        return Manifold.hull_points(ring(0, CELL_DEPTH - 0.01) + ring(COFFER + 0.02, DEPTH + 0.01))
    mid, half, reach = PITCH_X / 2, OPEN_W / 2 - FLARE + BEVEL, nuvola.LIFT_W / 2 + nuvola.EASE
    return well(mid - half, mid + half, SEAT - BEVEL, HIGH) + well(mid - reach, mid + reach, HIGH - 1, HIGH + LIFT + BEVEL)


def lattice(cols, rows, peg_rows, pilots=False):
    """A tile of Cumulo cells in this depth. V lines on the front only: the rear has ridges. peg_rows: seam lines with peg holes."""
    w, h = cols * PITCH_X, rows * PITCH
    body = Manifold.cube([w - SEAM, h, DEPTH]).translate([0, SEAM_Y, 0]) + specchio.ridge(w - SEAM - 6).translate([3, SEAM_Y, MID_Z])
    void = cumulo.cell_void() + coffer()
    cut = [void.translate([c * PITCH_X, r * PITCH, 0]) for c in range(cols) for r in range(rows)]
    cut += [groove(h, "y").translate([c * PITCH_X, SEAM_Y, 0]) for c in range(cols + 1)] + [groove(w, "x").translate([0, r * PITCH + SEAM_Y, 0]) for r in range(rows + 1)]
    cut += [Manifold.cylinder(w + 2, ROD_HOLE / 2, ROD_HOLE / 2, 48).rotate([0, 90, 0]).translate([-1, r * PITCH + ROD_Y, cumulo.ROD_Z]) for r in range(1, rows)]
    cut.append(specchio.ridge(w + 2, fit=0.2).translate([-1, h + SEAM_Y, MID_Z]))
    hole = kit.slab(PEG + 2 * PEG_FIT, PEG + 2 * PEG_FIT, DEPTH + 2).translate([0, 0, -1])
    cut += [hole.translate([x, r * PITCH + SEAM_Y, 0]) for x in (0, w) for r in peg_rows]
    if pilots:
        bore = Manifold.cylinder(PILOT_DEEP + 1, PILOT / 2, PILOT / 2, 24).rotate([0, 90, 0])
        cut += [bore.translate([x, PILOT_Y, PILOT_Z]) for x in (-1, w - SEAM - PILOT_DEEP)]
    return body - Manifold.batch_boolean(cut, OpType.Add)


def tile():
    """The beam's tile: two by two, a cross rod through its middle web, a quarter peg hole at each corner."""
    return lattice(2, 2, (0, 2))


def row_tile():
    """The beam's lowest row: two by one, no rod; it stands on the mid rail and is pegged to the row above."""
    return lattice(2, 1, (1,), pilots=True)


def spine_rib():
    """Behind the middle bar: a rib that grows 45 degrees out of the bar, as the flares do, and holds the dowel."""
    x, z0 = SPINE_X, LEDGE_Z
    lean = SPINE_HALF - (PITCH_X - OPEN_W) / 2
    side = [(x - SPINE_HALF + lean, z0), (x - SPINE_HALF, z0 + lean), (x - SPINE_HALF, CELL_DEPTH)]
    return prism(side + [(2 * x - px, pz) for px, pz in reversed(side)], PITCH, "y").translate([0, SEAM_Y, 0])


def trunk_tile():
    """The post's tile: two by one, with the upright dowel behind its middle bar. No pegs; a pilot hole at each end."""
    span = lambda wide, z0, z1: Manifold.cube([wide, SLOT_TO - SLOT_FROM, z1 - z0]).translate([SPINE_X - wide / 2, SLOT_FROM, z0])
    dowel = Manifold.cylinder(PITCH + 4, ROD_HOLE / 2, ROD_HOLE / 2, 48).rotate([-90, 0, 0]).translate([SPINE_X, SEAM_Y - 2, SPINE_Z])
    top_groove = specchio.ridge(2 * PITCH_X + 2, fit=0.2).translate([-1, PITCH + SEAM_Y, MID_Z])      # cut again: the rib crosses it
    return lattice(2, 1, (), pilots=True) + spine_rib() - dowel - top_groove - span(SLOT, -1, SPINE_Z) - span(CHANNEL, SPINE_Z, DEPTH + 1)


def plinth(tall):
    """The block the post stands on: it takes up what the rows leave, holds the first ridge and lets the dowel through."""
    w = 2 * PITCH_X
    block = Manifold.cube([w - SEAM, tall, DEPTH]) - specchio.ridge(w + 2, fit=0.2).translate([-1, tall, MID_Z])
    return block - Manifold.cylinder(tall + 2, ROD_HOLE / 2, ROD_HOLE / 2, 48).rotate([-90, 0, 0]).translate([SPINE_X, -1, SPINE_Z])


def peg():
    return comune.square_peg(PEG, PEG_HEAD, PEG_PROUD, PEG_TIP, DEPTH)


# --- The door -------------------------------------------------------------------------------------
CANVAS = (24 * 25.4, 48 * 25.4)       # one 24 x 48 in canvas a face (609.6 x 1219.2), in place of 30 x 40 in
FILLER = door.MID_RAIL                # a 2x2 crosscut to the canvas's width, between the bottom rail and the canvas
BEAM_ROWS, POST_ROWS, POST_COLS = 7, 15, 2
ANGLE = CANVAS[1] + FILLER            # height of the opening under the mid rail: 1257.2
PLINTH = ANGLE - POST_ROWS * PITCH    # 19.7
BETWEEN = CANVAS[0] + 2 * PITCH_X + 0.4   # 762: the stiles stay where they are
Y_POST = door.BOTTOM_RAIL             # heights above the door's bottom edge
Y_RAIL = Y_POST + ANGLE
Y_BEAM = Y_RAIL + door.MID_RAIL
BEAM_TALL = BEAM_ROWS * PITCH + TONGUE
DOOR = (BETWEEN + 2 * door.STILE, Y_BEAM + BEAM_TALL + door.TOP_RAIL)
ROW0 = TONGUE - SEAM_Y                # the beam's first row line above the mid rail
POST0 = Y_POST + PLINTH - SEAM_Y - Y_BEAM   # the post's first row line, measured like the beam's (so it is negative)
DOWEL_STOCK, ROD_INTO_RAIL = 48 * 25.4, door.ROD_INTO_STILE   # the upright dowel is a 48 in length, uncut, 12 mm into the bottom rail
SCREW_TILES = (3, 6, 9, 12, 15)       # which post tiles, counted from the floor, are screwed to the hinge stile

# Panes: (columns away from the post, row of the beam) -> the pane's number. The lowest row keeps five photographs, the next eight.
PANES = {(5, 0): 1, (6, 0): 2, (7, 0): 3, (8, 0): 4, (9, 0): 5, (8, 1): 6, (9, 1): 7}


def at(u, wide=0.0):
    """x in the field of something `wide` that starts u from the post's side of it."""
    return u if HINGE == "left" else comune.FIELD_W - u - wide


def beam_cells():
    return [(c, r) for c in range(door.COLS) for r in range(BEAM_ROWS)]


def centre(c, r, post=False):
    """Middle of a seated mount, in the field: c columns from the post's side, r rows up the beam or the post."""
    return at(c * PITCH_X, PITCH_X) + PITCH_X / 2, (POST0 if post else ROW0) + r * PITCH + SEAT + MOUNT / 2


def tone(c, r, post=False):
    """Tessere: how dark the picture in a cell should be, 0 (lightest) to 1. Dark up the post and round the corner,
    lightening along the beam, and lightest low down at the far end, where the pale branch is."""
    if post:
        return round(0.85 + 0.15 * r / (POST_ROWS - 1), 2)
    along = max(c - (POST_COLS - 1), 0) / (door.COLS - POST_COLS)
    low = (BEAM_ROWS - 1 - r) / (BEAM_ROWS - 1)
    return round(float(np.clip(1.0 - 0.8 * along ** 0.9 - 0.12 * low * along, 0.08, 1.0)), 2)


def door_facts():
    origin = Y_BEAM
    post_tile = lambda k: origin + POST0 + (k - 1) * PITCH                      # row line of the k-th post tile
    return {
        "door_mm": [round(DOOR[0], 1), round(DOOR[1], 1)], "door_in": [round(DOOR[0] / 25.4, 1), round(DOOR[1] / 25.4, 1)], "hinge": HINGE,
        "slides": len(beam_cells()) - len(PANES) + POST_ROWS * POST_COLS, "panes": len(PANES),
        "tiles": {"tile (2x2, beam)": 3 * door.COLS // 2, "row tile (2x1, beam)": door.COLS // 2, "trunk tile (2x1, post)": POST_ROWS, "plinth": 1},
        "pegs": 3 * (door.COLS // 2 - 1), "dowels": {"cross rods, 1/4 in": 3, "upright, 1/4 in x 48 in uncut": 1},
        "canvas_mm": [round(v, 1) for v in CANVAS], "canvas_opening_mm": [round(CANVAS[0], 1), round(ANGLE, 1)], "filler_2x2_mm": [FILLER, door.FRAME_DEEP, round(CANVAS[0], 1)],
        "plinth_mm": round(PLINTH, 1), "mid_rail_from_bottom_mm": round(Y_RAIL, 1),
        "hinge_stile_heights_mm": {
            "cross rod holes": [round(origin + ROW0 + r * PITCH + ROD_Y, 1) for r in (2, 4, 6)],
            "post screws": [round(post_tile(k) + PILOT_Y, 1) for k in SCREW_TILES],
            "beam row screw": [round(origin + ROW0 + PILOT_Y, 1)]},
        "cross_rod_from_front_mm": round((door.FRAME_DEEP - DEPTH) / 2 + cumulo.ROD_Z, 1),
        "upright_dowel": {"from_front_mm": round((door.FRAME_DEEP - DEPTH) / 2 + SPINE_Z, 1), "from_hinge_stile_mm": round(0.2 + SPINE_X, 1),
                          "top_below_mid_rail_mm": round(Y_RAIL - (Y_POST - ROD_INTO_RAIL + DOWEL_STOCK), 1)}}


# --- The branch: one drawing in thickness, cut into seven panes -----------------------------------------
# The field is thin, so the panes glow; branch and leaves are thicker, so they are drawn dark; veins are thin lines in the leaves.
T_FIELD, T_LEAF_EDGE, T_LEAF_HEART, T_WOOD, VEIN_CUT = 1.0, 1.5, 2.3, 2.6, 0.6
# Two limbs, each (start u, start y, run, rise, curve, width at start, width at tip): the main one climbs late into the
# upper pair of panes; a twig leaves it half way and stays low. u is measured from the post's side of the beam, y from its first row line.
LIMBS = {"main": (372.0, 28.0, 376.0, 112.0, 2.2, 4.6, 1.8), "twig": (560.0, 52.0, 190.0, -16.0, 1.0, 2.8, 1.4)}
LEAVES = [("main", 0.03, 100, 27), ("main", 0.14, 80, 30), ("main", 0.27, 105, 25), ("main", 0.36, 76, 28), ("main", 0.47, 262, 24),
          ("main", 0.83, 108, 24), ("main", 0.90, 290, 20), ("main", 0.91, 68, 21), ("main", 0.975, 60, 17),
          ("twig", 0.20, 268, 23), ("twig", 0.47, 97, 22), ("twig", 0.70, 262, 22), ("twig", 0.88, 82, 25), ("twig", 1.0, 15, 15)]   # (limb, place along it, direction in degrees, length)


def limb_point(name, s):
    u0, y0, run, rise, curve = LIMBS[name][:5]
    return u0 + run * s, y0 + rise * s ** curve


def leaf(t, u, y, base, axis, reach):
    """Foglia's fan, anywhere, drawn dark on light: thickest at its base, with forked veins cut into it as thin lines."""
    du, dy = u - base[0], y - base[1]
    r, phi = np.hypot(du, dy), (np.degrees(np.arctan2(dy, du)) - axis + 180) % 360 - 180
    edge = reach * (1 - foglia.NOTCH * np.exp(-(phi / foglia.NOTCH_WIDE) ** 2)) * (1 + 0.03 * np.cos(np.radians(9 * phi)))
    fan = (abs(phi) <= foglia.SPREAD) & (r <= edge)
    t[fan] = (T_LEAF_HEART + (T_LEAF_EDGE - T_LEAF_HEART) * r / reach)[fan]
    for every, start in ((2 * foglia.VEIN_EVERY, 0.16 * reach), (foglia.VEIN_EVERY, 0.5 * reach)):
        off = np.radians(abs((phi + every / 2) % every - every / 2)) * r
        t[fan & (r > start) & (off < foglia.VEIN_WIDE / 2)] -= VEIN_CUT


def drawing(u, y):
    """Thickness of the whole branch at points u from the post's side of the beam and y above its first row line."""
    t = np.full(u.shape, T_FIELD)
    for name, (u0, y0, run, rise, curve, wide0, wide1) in LIMBS.items():
        s = np.clip((u - u0) / run, 0, 1)
        slope = rise * curve * s ** (curve - 1) / run
        t[(abs(y - limb_point(name, s)[1]) < (wide0 + (wide1 - wide0) * s) / 2 * np.hypot(1, slope)) & (u >= u0 - 12 * (name == "main")) & (u <= u0 + run)] = T_WOOD
    for name, s0, axis, reach in LEAVES:
        leaf(t, u, y, limb_point(name, s0), axis, reach)
    return t


def pane_thickness(c, r):
    """One pane's piece of the drawing, row 0 at its bottom edge, columns left to right as seen from the front."""
    n = int(round(PANE / foglia.GRID)) + 1
    x, y = np.meshgrid(np.linspace(-PANE / 2, PANE / 2, n), np.linspace(-PANE / 2, PANE / 2, n))
    u = (c + .5) * PITCH_X + (x if HINGE == "left" else -x)
    t = np.clip(ndimage.gaussian_filter(drawing(u, r * PITCH + SEAT + PANE / 2 + y), 1.0), T_MIN, T_WOOD)
    t[(abs(x) > PANE / 2 - RIM) | (abs(y) > PANE / 2 - RIM)] = T_RIM
    return t


def pane(t, number):
    """The pane, with its number as dimples in the bottom rim of the relief side: count them; they also say which way is up."""
    dimple = Manifold.cylinder(1.0, 0.9, 0.9, 16).translate([0, -PANE / 2 + RIM / 2, T_RIM - 0.6])
    marks = [dimple.translate([-PANE / 2 + 6 + 3.2 * k, 0, 0]) for k in range(number)]
    return foglia.pane(t) - Manifold.batch_boolean(marks, OpType.Add)


# --- Checks ---------------------------------------------------------------------------------------
def checks(made, panes):
    seat = lambda c, r: ((c + .5) * PITCH_X, r * PITCH + SEAT + MOUNT / 2 + 0.03)
    for name, cells in (("tile", [(0, 0), (1, 0), (0, 1), (1, 1)]), ("row tile", [(0, 0), (1, 0)]), ("trunk tile", [(0, 0), (1, 0)])):
        mounts, _ = comune.slides([seat(c, r) for c, r in cells], LIP + 0.3)
        comune.clash_report("squadra " + name, [made[name]], [("seated slide", m) for m in mounts])
    a_pane = panes[1].translate([PITCH_X / 2, SEAT + PANE / 2 + 0.03, LIP + 0.3])
    comune.clash_report("squadra row tile", [made["row tile"]], [("seated pane", a_pane)])
    pegs = [made["peg"].translate([x, y, -PEG_PROUD]) for x in (0, 2 * PITCH_X) for y in (SEAM_Y, 2 * PITCH + SEAM_Y)]
    comune.clash_report("squadra tile", [made["tile"]], [("peg", p) for p in pegs])
    stack = [made["plinth"].translate([0, SEAM_Y - PLINTH, 0]), made["trunk tile"], made["trunk tile"].translate([0, PITCH, 0])]
    dowel = Manifold.cylinder(PLINTH + 2 * PITCH, 6.35 / 2, 6.35 / 2, 48).rotate([-90, 0, 0]).translate([SPINE_X, SEAM_Y - PLINTH, SPINE_Z])
    comune.clash_report("squadra post", stack, [("upright dowel", dowel)])
    print("clash squadra post: plinth against first tile %.3f mm3; tile against the tile above %.3f mm3" % (kit.clash(stack[0], stack[1]), kit.clash(stack[1], stack[2])))
    print("clash squadra beam: row tile against the tile above %.3f mm3" % kit.clash(made["row tile"], made["tile"].translate([0, PITCH, 0])))
    comune.swing_report(cumulo)                       # the slide's section is Cumulo's in every tile; swing.py cannot pass its catch
    comune.come_out_report(cumulo, "squadra cell (Cumulo's section)")
    for label, h, th in (("as drawn", PANE, T_RIM), ("printed 0.3 mm tall", PANE + 0.3, T_RIM), ("printed 0.4 mm thick", PANE, T_RIM + 0.4)):
        lift = comune.come_out_lift(h, th, cumulo)
        print("come-out squadra pane %-20s %.1f x %.1f: " % (label, h, th) + ("DOES NOT GO IN" if lift is None else "goes in; %.2f mm of lift needed to come out" % lift))


# --- Pictures -------------------------------------------------------------------------------------
def picture(path, made, maps):
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle
    W, H, s = DOOR[0], DOOR[1], door.STILE
    fx, fy = s + (BETWEEN - comune.FIELD_W) / 2, Y_BEAM                 # the field's origin on the door
    tiles = [(made["row tile"], at(i * 2 * PITCH_X, 2 * PITCH_X), ROW0) for i in range(door.COLS // 2)]
    tiles += [(made["tile"], at(i * 2 * PITCH_X, 2 * PITCH_X), ROW0 + (1 + 2 * j) * PITCH) for i in range(door.COLS // 2) for j in range(3)]
    tiles += [(made["trunk tile"], at(0, 2 * PITCH_X), POST0 + k * PITCH) for k in range(POST_ROWS)]
    photos = [(c, r, False) for c, r in beam_cells() if (c, r) not in PANES] + [(c, k, True) for c in range(POST_COLS) for k in range(POST_ROWS)]
    joints = [(at(i * 2 * PITCH_X), ROW0 + SEAM_Y + r * PITCH) for i in range(1, door.COLS // 2) for r in (1, 3, 5)]

    def wood(x0, y0, rear):
        """Pegs, and the upright dowel where it shows: a hairline in front, a strip behind."""
        wide, x = (CHANNEL if rear else SLOT), at(SPINE_X)
        x = comune.FIELD_W - x if rear else x
        strips = [Rectangle((x0 + x - wide / 2, y0 + POST0 + k * PITCH + SLOT_FROM), wide, SLOT_TO - SLOT_FROM, facecolor=comune.WOOD * 1.5, edgecolor="none", zorder=7) for k in range(POST_ROWS)]
        return comune.peg_patches(joints, x0, y0, rear, PEG_HEAD, PEG) + strips

    lattice_field = comune.field_drawer(tiles, [centre(*p) for p in photos], LIP, wood)

    def field(ax, x0, y0, rear=False):
        lattice_field(ax, x0, y0, rear)
        for (c, r), number in PANES.items():
            x, y = centre(c, r)
            x = comune.FIELD_W - x if rear else x
            ax.imshow(foglia.lit(maps[number])[:, ::-1] if rear else foglia.lit(maps[number]), origin="lower", zorder=3.5,
                      extent=(x0 + x - PANE / 2, x0 + x + PANE / 2, y0 + y - PANE / 2, y0 + y + PANE / 2))

    def boxes(rear):
        """The wood, the canvas and the plinth as (x, y, wide, tall, colour), mirrored for the rear."""
        px = s if HINGE == "left" else W - s - 2 * PITCH_X - 0.4        # the post's slot between stile and canvas
        cx = s + 2 * PITCH_X + 0.4 if HINGE == "left" else s
        parts = [(0, 0, s, H, comune.WOOD), (W - s, 0, s, H, comune.WOOD), (s, 0, BETWEEN, door.BOTTOM_RAIL, comune.WOOD),
                 (s, Y_RAIL, BETWEEN, door.MID_RAIL, comune.WOOD), (s, H - door.TOP_RAIL, BETWEEN, door.TOP_RAIL, comune.WOOD),
                 (cx, Y_POST, CANVAS[0], FILLER, comune.WOOD), (cx, Y_POST + FILLER, CANVAS[0], CANVAS[1], comune.CANVAS),
                 (px + 0.2, Y_POST, 2 * PITCH_X - SEAM, PLINTH, comune.PRINT)]
        return [(W - x - w if rear else x, y, w, h, colour) for x, y, w, h, colour in parts]

    def whole(rear):
        def draw(ax):
            ax.add_patch(Rectangle((s, Y_POST), BETWEEN, H - Y_POST - door.TOP_RAIL, facecolor=comune.LIGHT, edgecolor="none", zorder=0))
            for x, y, w, h, colour in boxes(rear):
                ax.add_patch(Rectangle((x, y), w, h, facecolor=colour, edgecolor="k", linewidth=0.4, zorder=8))
            field(ax, fx, fy, rear)
            ax.set_xlim(-30, W + 30); ax.set_ylim(-30, H + 30); ax.set_aspect("equal")
        return draw

    def close(x0, x1, y0, y1):
        def draw(ax):
            whole(False)(ax); ax.set_xlim(x0, x1); ax.set_ylim(y0, y1)
        return draw

    def test(ax):
        """Her test: slides black, canvas grey, wood white, no cell detail; panes pale grey. Nuvola beside it, drawn the same way."""
        def squares(points, x0, y0, colour="k"):
            for x, y in points:
                ax.add_patch(Rectangle((x0 + x - MOUNT / 2, y0 + y - MOUNT / 2), MOUNT, MOUNT, facecolor=colour, edgecolor="none"))
        ax.add_patch(Rectangle((0, 0), W, H, facecolor="white", edgecolor="0.5", linewidth=0.8))
        for x, y, w, h, colour in boxes(False):
            if colour is comune.CANVAS:
                ax.add_patch(Rectangle((x, y), w, h, facecolor="0.6", edgecolor="none"))
        squares([centre(*p) for p in photos], fx, fy)
        squares([centre(c, r) for c, r in PANES], fx, fy, "0.82")
        nf, gap = nuvola.door_facts(), W + 250
        ax.add_patch(Rectangle((gap, 0), nf["door_mm"][0], nf["door_mm"][1], facecolor="white", edgecolor="0.5", linewidth=0.8))
        ax.add_patch(Rectangle((gap + s, door.BOTTOM_RAIL), door.CANVAS[0], door.CANVAS[1], facecolor="0.6", edgecolor="none"))
        squares([((c + .5) * PITCH_X, nuvola.ROW0 + r * PITCH + SEAT + MOUNT / 2) for c in range(door.COLS) for r in range(nuvola.ROWS)], gap + s + 1, nf["field_from"])
        ax.text(W / 2, -90, "Squadra", ha="center", fontsize=13); ax.text(gap + W / 2, -90, "Nuvola", ha="center", fontsize=13)
        ax.set_xlim(-40, gap + W + 40); ax.set_ylim(-160, H + 40); ax.set_aspect("equal")

    def tones(ax):
        ax.add_patch(Rectangle((0, 0), W, H, facecolor="white", edgecolor="0.5", linewidth=0.8))
        for c, r, post in photos:
            x, y = centre(c, r, post)
            d = tone(c, r, post)
            ax.add_patch(Rectangle((fx + x - MOUNT / 2, fy + y - MOUNT / 2), MOUNT, MOUNT, facecolor=str(1 - d), edgecolor="0.5", linewidth=0.3))
            ax.text(fx + x, fy + y, "%d" % round(d * 10), ha="center", va="center", fontsize=5, color="w" if d > 0.5 else "k")
        for (c, r), number in PANES.items():
            x, y = centre(c, r)
            ax.add_patch(Rectangle((fx + x - MOUNT / 2, fy + y - MOUNT / 2), MOUNT, MOUNT, facecolor="#f3e9c6", edgecolor="0.5", linewidth=0.3))
            ax.text(fx + x, fy + y, "P%d" % number, ha="center", va="center", fontsize=5)
        ax.set_xlim(-40, W + 40); ax.set_ylim(-40, H + 40); ax.set_aspect("equal")

    two = lambda c, r: ((c + .5) * PITCH_X, r * PITCH + SEAT + MOUNT / 2)
    post = [made["plinth"].translate([0, SEAM_Y - PLINTH, 0]), made["trunk tile"], made["trunk tile"].translate([0, PITCH, 0])]
    mounts, films = comune.slides([two(c, r) for c in (0, 1) for r in (0, 1)], LIP + 0.3)
    dowel = [Manifold.cylinder(PLINTH + 2 * PITCH + 20, 6.35 / 2, 6.35 / 2, 32).rotate([-90, 0, 0]).translate([SPINE_X, SEAM_Y - PLINTH - 10, SPINE_Z])]
    post_groups = [(post, comune.PRINT * 1.25, 0.3), (mounts, comune.MOUNT, 0.1), (films, comune.FILM, 0.3), (dowel, comune.WOOD * 1.6, 0.35)]
    empty_post = [(post, comune.PRINT * 1.25, 0.3), (dowel, comune.WOOD * 1.6, 0.35)]
    pale = np.array([0.93, 0.91, 0.84])
    family = [p.translate([(number - 1) % 4 * (PANE + 6), -((number - 1) // 4) * (PANE + 6), 0]) for number, p in made["panes"].items()]
    view = dict(depth=DEPTH, wide=2 * PITCH_X)
    fr = door_facts()
    panels = [
        ("front: %d x %d mm, %d slides, %d panes\nhinges %s; ONE 24 x 48 in canvas a face" % (*fr["door_mm"], fr["slides"], fr["panes"], HINGE), "draw", whole(False), (slice(None), 0)),
        ("rear (mirrored): canvas opening %.0f x %.0f mm,\na 2x2 filler under the canvas" % tuple(fr["canvas_opening_mm"]), "draw", whole(True), (slice(None), 1)),
        ("the test: slides black, canvas grey, wood white, panes pale", "draw", test, (0, 2)),
        ("Tessere: darkness wanted in each cell, 0 to 10 (P: pane)", "draw", tones, (1, 2)),
        ("the corner, front, flat", "draw", close(-5, 345, Y_RAIL - 210, Y_RAIL + 250), (0, 3)),
        ("the branch across seven panes, front, flat (light guessed)", "draw", close(s + 362, W + 5, Y_BEAM - 60, Y_BEAM + 185) if HINGE == "left" else close(-5, W - s - 362, Y_BEAM - 60, Y_BEAM + 185), (1, 3)),
        ("post: plinth, two tiles, four slides, the dowel; front up", "image", comune.shot_groups(post_groups, front_up=True, **view), (0, 4)),
        ("post, rear up, empty: the dowel in its open channel", "image", comune.shot_groups(empty_post, azimuth=-70, elevation=40, **view), (1, 4)),
        ("beam tile, rear up, low light: the coffers", "image", comune.shot_groups([([made["tile"]], comune.PRINT * 1.6, 0.35)], azimuth=-78, elevation=27, pixel=0.25), (0, 5)),
        ("the seven panes as they print, relief up", "image", comune.shot_groups([(family, pale, 0.25)], pixel=0.3, elevation=58), (1, 5))]
    fig = plt.figure(figsize=(44, 17))
    grid = fig.add_gridspec(2, 6, width_ratios=[1.0, 1.0, 1.25, 1.35, 1.35, 1.35])
    for label, kind, thing, spot in panels:
        ax = fig.add_subplot(grid[spot]); ax.set_title(label, fontsize=15)
        thing(ax) if kind == "draw" else ax.imshow(thing)
        ax.axis("off")
    fig.suptitle("Squadra: a post of slides at the hinge, a beam of slides across the top, one painting in the angle. The painting changes from 30 x 40 in to 24 x 48 in.", fontsize=23)
    fig.tight_layout(); fig.savefig(path, dpi=55, bbox_inches="tight", facecolor="white"); plt.close(fig)


def write_tones(path):
    cells = [{"zone": "post", "column_from_hinge": c + 1, "row_from_floor": k + 1, "darkness": tone(c, k, True)} for k in range(POST_ROWS) for c in range(POST_COLS)]
    cells += [{"zone": "beam", "column_from_hinge": c + 1, "row_from_mid_rail": r + 1, "darkness": tone(c, r)} for c, r in beam_cells() if (c, r) not in PANES]
    note = "Sort the slides from darkest to lightest and deal them out in the order of 'darkness', highest first. 1 is the darkest picture."
    json.dump({"note": note, "hinge": HINGE, "cells": sorted(cells, key=lambda cell: -cell["darkness"])}, open(path, "w"), indent=1)


def main():
    maps = {number: pane_thickness(c, r) for (c, r), number in PANES.items()}
    panes = {number: pane(t, number) for number, t in maps.items()}
    made = {"tile": tile(), "row tile": row_tile(), "trunk tile": trunk_tile(), "plinth": plinth(PLINTH), "peg": peg()}
    proof = made["trunk tile"] + made["plinth"].translate([0, PITCH + SEAM_Y + 8, 0])      # proof: the wedge catch, the dowel in its slot and channel, a screw pilot, ridge in groove
    facts = [comune.export("squadra-" + name.replace(" ", "-"), solid) for name, solid in made.items()] + [comune.export("squadra-proof", proof)]
    facts += [comune.export("squadra-pane-%d" % number, p) for number, p in panes.items()]
    checks(made, panes)
    print("door", json.dumps(door_facts()))
    write_tones(os.path.join(comune.HERE, "squadra-tones.json"))
    picture(os.path.join(comune.HERE, "squadra.png"), {**made, "panes": panes}, maps)
    return facts


if __name__ == "__main__":
    main()
