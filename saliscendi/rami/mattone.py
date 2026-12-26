"""Mattone: Nuvola's cells laid like the tiles of a bungalow hearth. Every second row stands half a cell to the side.

Run:  PYTHONDONTWRITEBYTECODE=1 python3 -I saliscendi/rami/mattone.py   (writes mattone-*.stl and mattone.png beside this file)
A tile is two courses fused with a half-cell lap, so it has the shape of a Z and hooks over its neighbour. No seam runs
straight up the door, and no four tiles meet at a point, so there are no pegs: the ridge under each tile sits across two
tiles below it. The rows stay level, so the five rods run straight through as before. A lapped row holds nine slides and
ends in a blank half-cell at each stile. The cell itself is Nuvola's, untouched.
Same axes as Specchio: x right, y up from the row line, z back from the front face, which prints on the bed.
"""
import os, sys
from manifold3d import Manifold, OpType
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comune, nuvola
from comune import door, kit, specchio
from saliscendi import ROD_HOLE, SEAM, groove, row
from specchio import LIP, MOUNT, PITCH, PITCH_X, ROD_Y, SEAM_Y, SEAT, TONGUE
from nuvola import DEPTH, HIGH, ROD_Z, ROW0, ROWS

# --- What changes from Nuvola ---------------------------------------------------------------------
LAP = PITCH_X / 2     # how far a lapped course stands to the side: half a cell, 38
WIDE = {"cell": PITCH_X, "half": LAP}
SKIN = LIP            # a blank half-cell is flush on the front face and a sunk panel on the rear: this much plastic is left
BLANK_EDGE = 4.0      # the frame left round the sunk panel: as wide as half an upright seen from the rear

# A tile is two courses, bottom first: (where the course starts in x, what stands in it). None: no course there.
KINDS = {
    "left": [(0.0, ["cell", "cell"]), (0.0, ["half", "cell"])],                # against the left stile: 5 a door
    "mid": [(LAP, ["cell", "cell"]), (0.0, ["cell", "cell"])],                 # the Z: 15 a door
    "right": [(LAP, ["cell", "cell"]), (0.0, ["cell", "cell", "half"])],       # against the right stile: 5 a door
}
PROOF = {"z": [(LAP, ["cell"]), (0.0, ["cell"])], "stub": [(0.0, ["half"]), None]}   # a one-cell Z and the half-cell it laps over
PLACE = [("left", 0.0)] + [("mid", 3 * LAP + i * 2 * PITCH_X) for i in range(3)] + [("right", 15 * LAP)]   # one double course, left to right


def spans(course):
    """(x, kind) of each thing standing in a course."""
    x, out = course[0], []
    for kind in course[1]:
        out.append((x, kind)); x += WIDE[kind]
    return out, x


def sunk_panel(x):
    """The rear of a blank half-cell: a panel sunk to the skin, as tall as the openings beside it."""
    wide, tall = LAP - 2 * BLANK_EDGE, HIGH - SEAT
    return kit.slab(wide, tall, DEPTH, 2.0).translate([x + LAP / 2, SEAT + tall / 2, SKIN])


def tile(courses):
    """Each course is cut exactly as a row of a Nuvola tile; the two are one solid where they overlap."""
    mid_z, void, body, cut = (DEPTH - specchio.DEPTH) / 2, nuvola.cell_void(), [], []
    for r, course in enumerate(courses):
        if course is None:
            continue
        things, end = spans(course)
        x0, y0, wide = course[0], r * PITCH, end - course[0]
        body.append(Manifold.cube([wide - SEAM, PITCH, DEPTH]).translate([x0, y0 + SEAM_Y, 0]))
        cut += [(void if kind == "cell" else sunk_panel(0)).translate([x, y0, 0]) for x, kind in things]
        lines = [groove(PITCH, "y").translate([x, y0 + SEAM_Y, 0]) for x in [x for x, _ in things] + [end]]
        lines += [groove(wide, "x").translate([x0, y, 0]) for y in (y0 + SEAM_Y, y0 + PITCH + SEAM_Y)]
        cut += lines + [g.mirror([0, 0, 1]).translate([0, 0, DEPTH]) for g in lines]          # the same V lines on both faces
        if r == 0:
            body.append(specchio.ridge(wide - SEAM - 6).translate([x0 + 3, SEAM_Y, mid_z]))   # the ridge under the tile
        if r == len(courses) - 1:
            cut.append(specchio.ridge(wide + 2, fit=0.2).translate([x0 - 1, y0 + PITCH + SEAM_Y, mid_z]))   # the groove for the tiles above
    full = max(spans(c)[1] for c in courses if c)
    cut.append(Manifold.cylinder(full + 2, ROD_HOLE / 2, ROD_HOLE / 2, 48).rotate([0, 90, 0]).translate([-1, PITCH + ROD_Y, ROD_Z]))   # the rod, along the lap
    return Manifold.batch_boolean(body, OpType.Add) - Manifold.batch_boolean(cut, OpType.Add)


def seats(courses, x=0.0, y=0.0):
    """Centres of the slides in a tile whose corner is at (x, y)."""
    return [(x + cx + PITCH_X / 2, y + r * PITCH + SEAT + MOUNT / 2) for r, course in enumerate(courses) if course
            for cx, kind in spans(course)[0] if kind == "cell"]


# --- The door -------------------------------------------------------------------------------------
FIELD_TALL = nuvola.FIELD_TALL
COURSES = ROWS // 2


def door_facts():
    fr = comune.frame(FIELD_TALL)
    count = {kind: COURSES * sum(1 for k, _ in PLACE if k == kind) for kind in KINDS}
    slides = COURSES * sum(len(seats(KINDS[k])) for k, _ in PLACE)
    fr.update(slides=slides, tiles=count, pegs=0, rods=COURSES, blanks=2 * COURSES,
              rod_heights=[round(fr["field_from"] + ROW0 + (2 * i + 1) * PITCH + ROD_Y, 1) for i in range(COURSES)],
              rod_from_front=round((door.FRAME_DEEP - DEPTH) / 2 + ROD_Z, 1))
    return fr


def checks(made):
    """Slides against their tile; neighbours in a double course against each other; a tile against the two it stands on."""
    for kind, solid in made.items():
        mounts, _ = comune.slides([(x, y + 0.03) for x, y in seats(KINDS[kind])], LIP + 0.3)
        comune.clash_report("mattone " + kind, [solid], [("seated slide", m) for m in mounts])
    lower = [made[k].translate([x, 0, 0]) for k, x in PLACE]
    for (ka, _), (kb, _), a, b in zip(PLACE, PLACE[1:], lower, lower[1:]):
        print("clash mattone: %s against %s beside it: %.3f mm3" % (ka, kb, kit.clash(a, b)))
    for k, x in PLACE:
        print("clash mattone: %s against the course below: %.3f mm3" % (k, kit.clash(Manifold.batch_boolean(lower, OpType.Add), made[k].translate([x, 2 * PITCH, 0]))))
    covered = sum(m.volume() for m in lower) / Manifold.batch_boolean(lower, OpType.Add).volume()
    print("width of a double course: %.2f mm of %.1f; summed volume over union %.6f" % (Manifold.batch_boolean(lower, OpType.Add).bounding_box()[3], comune.FIELD_W, covered))


def picture(path, made):
    tiles = [(made[k], x, ROW0 + j * 2 * PITCH) for j in range(COURSES) for k, x in PLACE]
    centres = [c for j in range(COURSES) for k, x in PLACE for c in seats(KINDS[k], x, ROW0 + j * 2 * PITCH)]
    field = comune.field_drawer(tiles, centres, LIP)
    fr = door_facts()
    with_slides = lambda kind: (made[kind], *comune.slides(seats(KINDS[kind]), LIP + 0.3))
    wide = lambda kind: max(spans(c)[1] for c in KINDS[kind])
    pair = made["left"] + made["mid"].translate([3 * LAP, 0, 0])
    pair_seats = seats(KINDS["left"]) + seats(KINDS["mid"], 3 * LAP)
    comune.sheet(path, "Mattone: every second row stands half a cell to the side; the tile is a Z that hooks over its neighbour", [
        ("the door, front face: %d x %d mm, %d slides" % (*fr["door_mm"], fr["slides"]), "draw", lambda ax: comune.draw_door(ax, fr, field)),
        ("front face, flat: the left edge", "draw", comune.close_view(field, False, (-10, 330, 70, 350))),
        ("rear face, flat (mirrored): the same edge", "draw", comune.close_view(field, True, (comune.FIELD_W - 330, comune.FIELD_W + 10, 70, 350))),
        ("the Z tile and four slides, front face up", "image", comune.shot(*with_slides("mid"), front_up=True, depth=DEPTH, wide=wide("mid"))),
        ("left tile hooked to a Z, rear face up", "image", comune.shot(pair, *comune.slides(pair_seats, LIP + 0.3), depth=DEPTH)),
        ("empty Z, rear face up, as it prints", "image", comune.shot(made["mid"], [], [], depth=DEPTH)),
        ("empty right tile, rear face up: the sunk half-cell", "image", comune.shot(made["right"], [], [], depth=DEPTH))])


def main():
    made = {kind: tile(courses) for kind, courses in KINDS.items()}
    proof = row([tile(PROOF["z"]), tile(PROOF["stub"])])       # proof: the lap seam, the rod hole split along it, the sunk panel
    facts = [comune.export("mattone-tile-" + kind, solid) for kind, solid in made.items()] + [comune.export("mattone-proof", proof)]
    checks(made)
    comune.swing_report(nuvola)           # the cell is Nuvola's
    print("door", door_facts())
    picture(os.path.join(comune.HERE, "mattone.png"), made)
    return facts


if __name__ == "__main__":
    main()
