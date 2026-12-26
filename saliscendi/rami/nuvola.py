"""Nuvola: the Specchio tile with a Greene and Greene cloud lift cut into the bars above and below each slide.

Run:  PYTHONDONTWRITEBYTECODE=1 python3 -I saliscendi/rami/nuvola.py   (writes nuvola-*.stl and nuvola.png beside this file)
The lift under the slide is the finger scoop; the lift over it lets the head show. The bars hold the slide at their two
ends only. A square peg goes through the point where four tiles meet and keeps their faces flush.
Same axes as Specchio: x right, y up from the row line, z back from the front face, which prints on the bed.
"""
import os, sys
import numpy as np
from manifold3d import Manifold, OpType
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comune
from comune import door, kit, specchio
from saliscendi import ROD_HOLE, SEAM, groove, prism, row
from specchio import (BACK_STOP, BEVEL, LEDGE_Z, LIP, LIP_UP, MOUNT, PITCH, PITCH_X, ROD_Y, ROOM, SCOOP_BELOW, SEAM_Y, SEAT,
                      STACK, TONGUE)

# --- What changes from Specchio ---------------------------------------------------------------
CATCH = 2.5           # the head bar hangs this far in front of the slide at its two ends (Specchio: 2.0 all along); at 3.0 a mount 0.3 mm taller no longer goes in
LIFT = CATCH - 0.3    # how far the bar rises in the middle: it still overlaps the head by 0.3, so no light leaks over it
LIFT_W, EASE = 44.0, 7.0   # width of the raised middle, and the length of the S-curve at each end of it
DEPTH = LEDGE_Z + ROOM + CATCH + 0.7   # 12.5: the rear bar slopes back 5.2 mm at 45 degrees, then a 0.7 mm land
ROD_WALL = 1.2        # plastic left behind the rod
ROD_Z = DEPTH - ROD_WALL - ROD_HOLE / 2   # the rod sits back in the web, clear of the scoop that is cut in from the front
PEG, PEG_FIT = 5.0, 0.15   # square peg where four tiles meet, and its clearance a side
PEG_HEAD, PEG_PROUD, PEG_TIP = 8.5, 1.6, 1.2   # head across, head height, how far the tip stands out of the rear face

HIGH = SEAT + MOUNT - CATCH   # lower edge of the head bar at its ends
LOW = SEAT + LIP_UP           # upper edge of the foot bar at its ends


def section_yz():
    """The opening at the ends of the bars, where they hold the slide: Specchio's section with a deeper catch."""
    return [(LOW - BEVEL, 0), (LOW, BEVEL), (LOW, LIP), (SEAT, LIP), (SEAT, DEPTH - BEVEL), (SEAT - BEVEL, DEPTH),
            (HIGH, DEPTH), (HIGH, LEDGE_Z + PITCH - HIGH), (PITCH, LEDGE_Z), (PITCH, LIP),
            (HIGH + BEVEL, LIP), (HIGH, LIP - BEVEL), (HIGH, BEVEL), (HIGH + BEVEL, 0)]


def cloud(n=28):
    """The lift as (x, t): t goes 0 to 1 along an S-curve, stays at 1 across the middle, and comes back."""
    x0 = PITCH_X / 2 - LIFT_W / 2 - EASE
    xs = np.linspace(x0, PITCH_X - x0, 2 * n + 1)
    ramp = np.clip(np.minimum(xs - x0, PITCH_X - x0 - xs) / EASE, 0, 1)
    return xs, (1 - np.cos(np.pi * ramp)) / 2


def lift_cut(base, rise, profile):
    """Cut a cloud lift into a bar edge at y = base. profile(y_edge, grow) lists (y, z) points of the cut for one x."""
    xs, ts = cloud()
    away = base - np.sign(rise)                   # a point on the open side of the edge
    strips = []
    for i in range(len(xs) - 1):
        points = [(x, y, z) for x, t in ((xs[i], ts[i]), (xs[i + 1], ts[i + 1])) for y, z in profile(base + rise * t, np.sign(rise) * BEVEL)]
        points += [(x, away, z) for x in (xs[i], xs[i + 1]) for z in (-0.01, DEPTH + 0.01)]
        strips.append(Manifold.hull_points(points))
    return Manifold.batch_boolean(strips, OpType.Add)


def head_lift():
    """Through the front bar and the sloped rear bar alike, bevelled on both faces."""
    return lift_cut(HIGH, LIFT, lambda y, grow: [(y + grow, -0.01), (y, BEVEL), (y, DEPTH - BEVEL), (y + grow, DEPTH + 0.01)])


def foot_lift():
    """The finger scoop: through the front bar, then under the slide's foot with a 45 degree roof so it needs no bridge."""
    def profile(y, grow):
        under = max(0.0, SEAT - y)                # how far this point of the scoop is below the foot
        return [(y + grow, -0.01), (y, BEVEL), (y, LEDGE_Z - under), (max(y, SEAT), LEDGE_Z)]
    return lift_cut(LOW, -(LIP_UP + SCOOP_BELOW), profile) ^ Manifold.cube([PITCH_X, PITCH, LEDGE_Z + 1]).translate([0, 0, -0.5])


def cell_void():
    return (prism(section_yz(), PITCH_X, "x") ^ prism(comune.flared_xz(DEPTH), PITCH, "y")) + head_lift() + foot_lift()


def tile(cols, rows):
    w, h = cols * PITCH_X, rows * PITCH
    ridge = specchio.ridge(w - SEAM - 6).translate([3, SEAM_Y, (DEPTH - specchio.DEPTH) / 2])   # Specchio's tongue, centred in this depth
    body = Manifold.cube([w - SEAM, h, DEPTH]).translate([0, SEAM_Y, 0]) + ridge
    void = cell_void()
    cut = [void.translate([c * PITCH_X, r * PITCH, 0]) for c in range(cols) for r in range(rows)]
    lines = [groove(h, "y").translate([c * PITCH_X, SEAM_Y, 0]) for c in range(cols + 1)] + [groove(w, "x").translate([0, r * PITCH + SEAM_Y, 0]) for r in range(rows + 1)]
    cut += lines + [g.mirror([0, 0, 1]).translate([0, 0, DEPTH]) for g in lines]
    cut += [Manifold.cylinder(w + 2, ROD_HOLE / 2, ROD_HOLE / 2, 48).rotate([0, 90, 0]).translate([-1, r * PITCH + ROD_Y, ROD_Z]) for r in range(1, rows)]
    cut.append(specchio.ridge(w + 2, fit=0.2).translate([-1, h + SEAM_Y, (DEPTH - specchio.DEPTH) / 2]))
    hole = kit.slab(PEG + 2 * PEG_FIT, PEG + 2 * PEG_FIT, DEPTH + 2).translate([0, 0, -1])
    cut += [hole.translate([x, y, 0]) for x in (0, w) for y in (SEAM_Y, h + SEAM_Y)]       # a quarter of a peg hole at each corner
    return body - Manifold.batch_boolean(cut, OpType.Add)


def peg():
    """Prints head down. The head's pillowed face is the one seen on the front; the chamfered tip shows at the rear."""
    head = comune.frustum(PEG_HEAD - 2 * 0.8, PEG_HEAD, 0, 0.8) + comune.frustum(PEG_HEAD, PEG_HEAD, 0.8, PEG_PROUD)
    top = PEG_PROUD + DEPTH + PEG_TIP
    return head + comune.frustum(PEG, PEG, PEG_PROUD - 0.01, top - 0.6) + comune.frustum(PEG, PEG - 1.2, top - 0.6, top)


# --- The door -------------------------------------------------------------------------------------
ROWS = door.ROWS["tela"]
FIELD_TALL = ROWS * PITCH + TONGUE        # the bottom row's ridge stands on the mid rail
ROW0 = TONGUE - SEAM_Y                    # the bottom row line above the mid rail


def door_facts():
    fr = comune.frame(FIELD_TALL)
    fr.update(slides=door.COLS * ROWS, tiles=door.COLS * ROWS // 4, pegs=(door.COLS // 2 - 1) * (ROWS // 2 - 1),
              rod_heights=[round(fr["field_from"] + ROW0 + (2 * i + 1) * PITCH + ROD_Y, 1) for i in range(ROWS // 2)],
              rod_from_front=round((door.FRAME_DEEP - DEPTH) / 2 + ROD_Z, 1))
    return fr


def picture(path, one, a_peg):
    from matplotlib.patches import Rectangle
    all_near = {rear: comune.layers(one, LIP if not rear else LIP + 0.3, rear) for rear in (False, True)}
    centres = [((c + .5) * PITCH_X, ROW0 + r * PITCH + SEAT + MOUNT / 2) for c in range(door.COLS) for r in range(ROWS)]
    joints = [(i * 2 * PITCH_X, ROW0 + j * 2 * PITCH + SEAM_Y) for i in range(1, door.COLS // 2) for j in range(1, ROWS // 2)]

    def field(ax, x0=0.0, y0=0.0, rear=False):
        placed = [(*all_near[rear], i * 2 * PITCH_X, ROW0 + j * 2 * PITCH) for i in range(door.COLS // 2) for j in range(ROWS // 2)]
        size = PEG_HEAD if not rear else PEG
        pegs = [Rectangle((x0 + (comune.FIELD_W - x if rear else x) - size / 2, y0 + y - size / 2), size, size, facecolor=comune.PRINT * 0.45, edgecolor=comune.WOOD * 1.6, linewidth=0.6, zorder=9) for x, y in joints]
        comune.draw_field(ax, placed, centres, rear, pegs, (x0, y0))

    def close(rear):
        def draw(ax):
            field(ax, rear=rear); ax.set_xlim(60, 400); ax.set_ylim(70, 350); ax.set_aspect("equal")
            ax.add_patch(Rectangle((60, 70), 340, 280, facecolor=comune.LIGHT, zorder=0))
        return draw

    fr = door_facts()
    mounts, films = comune.slides([((c + .5) * PITCH_X, r * PITCH + SEAT + MOUNT / 2) for c in (0, 1) for r in (0, 1)], LIP + 0.3)
    pegs = [a_peg.translate([x, y, -PEG_PROUD]) for x in (0, 2 * PITCH_X) for y in (SEAM_Y, 2 * PITCH + SEAM_Y)]
    view = dict(depth=DEPTH, wide=2 * PITCH_X)
    comune.sheet(path, "Nuvola: a cloud lift over and under every slide; the lower one is the finger scoop", [
        ("the door, front face: %d x %d mm, %d slides" % (*fr["door_mm"], fr["slides"]), "draw", lambda ax: comune.draw_door(ax, fr, field)),
        ("front face, flat", "draw", close(False)),
        ("rear face, flat (mirrored)", "draw", close(True)),
        ("tile and four slides, front face up", "image", comune.shot(one, mounts, films, pegs, front_up=True, **view)),
        ("rear face up, as it prints", "image", comune.shot(one, mounts, films, pegs, **view)),
        ("empty tile, front face up", "image", comune.shot(one, [], [], front_up=True, **view)),
        ("the peg, as it prints (head down)", "image", comune.shot(a_peg, [], [], pixel=0.05))])


def main():
    one, a_peg = tile(2, 2), peg()
    proof = row([tile(1, 2), tile(1, 1), a_peg, a_peg])       # proof: slide fit, both lifts, rod hole, ridge in groove, a peg at a seam
    facts = [comune.export("nuvola-tile", one), comune.export("nuvola-peg", a_peg), comune.export("nuvola-proof", proof)]
    comune.swing_report(sys.modules[__name__])
    print("door", door_facts())
    picture(os.path.join(comune.HERE, "nuvola.png"), one, a_peg)
    return facts


if __name__ == "__main__":
    main()
