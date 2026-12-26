"""Cumulo: Nuvola with the cloud lift over each slide grown from 2.2 mm to 5.2 mm, on both faces.

Run:  PYTHONDONTWRITEBYTECODE=1 python3 -I saliscendi/rami/cumulo.py   (writes cumulo-*.stl and cumulo.png beside this file)
The head bar hangs 5.5 mm in front of the slide at its two ends instead of 2.5. A bar that deep would trap the slide, so its
inner face is a wedge: it leans 1 mm away from the slide toward its lower edge, and the head swings out past it.
The rear bar has to slope 3 mm further to match, so the lattice is 15.5 mm deep. Rows, columns, rods and pegs are Nuvola's.
Same axes as Specchio: x right, y up from the row line, z back from the front face, which prints on the bed.
"""
import os, sys
from manifold3d import Manifold, OpType
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comune, nuvola
from comune import door, kit, specchio
from saliscendi import ROD_HOLE, SEAM, groove, prism, row
from specchio import BACK_STOP, BEVEL, LEDGE_Z, LIP, LIP_UP, MOUNT, PITCH, PITCH_X, ROD_Y, ROOM, SEAM_Y, SEAT, STACK, TONGUE
from nuvola import LOW, PEG, PEG_FIT, PEG_HEAD, PEG_PROUD, PEG_TIP

# --- What changes from Nuvola ---------------------------------------------------------------------
CATCH = 5.5           # the head bar hangs this far in front of the slide at its two ends (Nuvola: 2.5); 6.5 also goes in
WEDGE = 1.0           # the bar's inner face leans this far away from the slide between the head's top edge and the bar's lower edge
LIFT = CATCH - 0.3    # the rise in the middle: the bar still overlaps the head by 0.3, so no light leaks over it
DEPTH = LEDGE_Z + ROOM + CATCH + 0.7   # 15.5: the rear bar slopes back 8.2 mm at 45 degrees, then a 0.7 mm land
ROD_WALL = 2.2        # plastic behind the rod: 1.3 mm is left under the V line on the rear face (Nuvola: 1.2, so 0.3)
ROD_Z = DEPTH - ROD_WALL - ROD_HOLE / 2

HEAD = SEAT + MOUNT   # the top edge of a seated slide
HIGH = HEAD - CATCH   # lower edge of the head bar at its ends


def section_yz():
    """The opening at the ends of the bars, where they hold the slide. The head bar's inner face is the wedge."""
    return [(LOW - BEVEL, 0), (LOW, BEVEL), (LOW, LIP), (SEAT, LIP), (SEAT, DEPTH - BEVEL), (SEAT - BEVEL, DEPTH),
            (HIGH, DEPTH), (HIGH, LEDGE_Z + PITCH - HIGH), (PITCH, LEDGE_Z), (PITCH, LIP),
            (HEAD, LIP), (HIGH, LIP - WEDGE), (HIGH, BEVEL), (HIGH + BEVEL, 0)]


def head_lift():
    """Through the front bar and the sloped rear bar alike, bevelled on both faces."""
    through = lambda y, grow: [(y + grow, -0.01), (y, BEVEL), (y, DEPTH - BEVEL), (y + grow, DEPTH + 0.01)]
    return comune.cloud_cut(nuvola.cloud(), HIGH, LIFT, through, DEPTH)


def cell_void():
    return (prism(section_yz(), PITCH_X, "x") ^ prism(comune.flared_xz(DEPTH), PITCH, "y")) + head_lift() + nuvola.foot_lift()


def tile(cols, rows):
    """Nuvola's tile in this depth: ridge and groove, V lines on both faces, the rod behind the scoop, a quarter peg hole at each corner."""
    w, h, mid = cols * PITCH_X, rows * PITCH, (DEPTH - specchio.DEPTH) / 2
    body = Manifold.cube([w - SEAM, h, DEPTH]).translate([0, SEAM_Y, 0]) + specchio.ridge(w - SEAM - 6).translate([3, SEAM_Y, mid])
    void = cell_void()
    cut = [void.translate([c * PITCH_X, r * PITCH, 0]) for c in range(cols) for r in range(rows)]
    lines = [groove(h, "y").translate([c * PITCH_X, SEAM_Y, 0]) for c in range(cols + 1)] + [groove(w, "x").translate([0, r * PITCH + SEAM_Y, 0]) for r in range(rows + 1)]
    cut += lines + [g.mirror([0, 0, 1]).translate([0, 0, DEPTH]) for g in lines]
    cut += [Manifold.cylinder(w + 2, ROD_HOLE / 2, ROD_HOLE / 2, 48).rotate([0, 90, 0]).translate([-1, r * PITCH + ROD_Y, ROD_Z]) for r in range(1, rows)]
    cut.append(specchio.ridge(w + 2, fit=0.2).translate([-1, h + SEAM_Y, mid]))
    hole = kit.slab(PEG + 2 * PEG_FIT, PEG + 2 * PEG_FIT, DEPTH + 2).translate([0, 0, -1])
    cut += [hole.translate([x, y, 0]) for x in (0, w) for y in (SEAM_Y, h + SEAM_Y)]
    return body - Manifold.batch_boolean(cut, OpType.Add)


def peg():
    """Nuvola's peg, 3 mm longer for this depth."""
    return comune.square_peg(PEG, PEG_HEAD, PEG_PROUD, PEG_TIP, DEPTH)


# --- The door: Nuvola's, unchanged in height and count --------------------------------------------
ROWS, ROW0, FIELD_TALL = nuvola.ROWS, nuvola.ROW0, nuvola.FIELD_TALL


def door_facts():
    fr = comune.frame(FIELD_TALL)
    fr.update(slides=door.COLS * ROWS, tiles=door.COLS * ROWS // 4, pegs=(door.COLS // 2 - 1) * (ROWS // 2 - 1), rods=ROWS // 2,
              rod_heights=[round(fr["field_from"] + ROW0 + (2 * i + 1) * PITCH + ROD_Y, 1) for i in range(ROWS // 2)],
              rod_from_front=round((door.FRAME_DEEP - DEPTH) / 2 + ROD_Z, 1))
    return fr


def clashes(one, a_peg):
    """Four seated slides and four pegs against the tile they sit in."""
    seats = [((c + .5) * PITCH_X, r * PITCH + SEAT + MOUNT / 2 + 0.03) for c in (0, 1) for r in (0, 1)]
    mounts, _ = comune.slides(seats, LIP + 0.3)
    pegs = [a_peg.translate([x, y, -PEG_PROUD]) for x in (0, 2 * PITCH_X) for y in (SEAM_Y, 2 * PITCH + SEAM_Y)]
    return comune.clash_report("cumulo", [one], [("seated slide", m) for m in mounts] + [("peg", p) for p in pegs])


def picture(path, one, a_peg):
    tiles = [(one, i * 2 * PITCH_X, ROW0 + j * 2 * PITCH) for i in range(door.COLS // 2) for j in range(ROWS // 2)]
    centres = [((c + .5) * PITCH_X, ROW0 + r * PITCH + SEAT + MOUNT / 2) for c in range(door.COLS) for r in range(ROWS)]
    joints = [(i * 2 * PITCH_X, ROW0 + j * 2 * PITCH + SEAM_Y) for i in range(1, door.COLS // 2) for j in range(1, ROWS // 2)]
    field = comune.field_drawer(tiles, centres, LIP, lambda x0, y0, rear: comune.peg_patches(joints, x0, y0, rear, PEG_HEAD, PEG))
    fr = door_facts()
    mounts, films = comune.slides([((c + .5) * PITCH_X, r * PITCH + SEAT + MOUNT / 2) for c in (0, 1) for r in (0, 1)], LIP + 0.3)
    pegs = [a_peg.translate([x, y, -PEG_PROUD]) for x in (0, 2 * PITCH_X) for y in (SEAM_Y, 2 * PITCH + SEAM_Y)]
    view = dict(depth=DEPTH, wide=2 * PITCH_X)
    comune.sheet(path, "Cumulo: the cloud lift over every slide grown to %.1f mm on both faces; the head bar is a wedge" % LIFT, [
        ("the door, front face: %d x %d mm, %d slides" % (*fr["door_mm"], fr["slides"]), "draw", lambda ax: comune.draw_door(ax, fr, field)),
        ("front face, flat", "draw", comune.close_view(field, False)),
        ("rear face, flat (mirrored)", "draw", comune.close_view(field, True)),
        ("tile and four slides, front face up", "image", comune.shot(one, mounts, films, pegs, front_up=True, **view)),
        ("rear face up, as it prints", "image", comune.shot(one, mounts, films, pegs, **view)),
        ("empty tile, front face up", "image", comune.shot(one, [], [], front_up=True, **view)),
        ("empty tile, rear face up, lower view", "image", comune.shot(one, [], [], azimuth=-75, elevation=32, **view))])


def main():
    one, a_peg = tile(2, 2), peg()
    proof = row([tile(1, 2), tile(1, 1), a_peg, a_peg])       # proof: the wedge catch with a real slide, both lifts, rod hole, ridge in groove, a peg at a seam
    facts = [comune.export("cumulo-tile", one), comune.export("cumulo-peg", a_peg), comune.export("cumulo-proof", proof)]
    clashes(one, a_peg)
    me = sys.modules[__name__]
    comune.swing_report(me)               # swing.py stops the foot at the seat line, so it cannot pass a catch this deep
    comune.come_out_report(me, "cumulo")  # the same search with the foot free to drop once it is in front of the face
    comune.come_out_report(nuvola, "nuvola (for comparison)")
    print("door", door_facts())
    picture(os.path.join(comune.HERE, "cumulo.png"), one, a_peg)
    return facts


if __name__ == "__main__":
    main()
