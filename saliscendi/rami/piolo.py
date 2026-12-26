"""Piolo: the rod comes out of the web and becomes the bar behind the slide's head, a wooden rung you can see.

Run:  PYTHONDONTWRITEBYTECODE=1 python3 -I saliscendi/rami/piolo.py   (writes piolo-tile.stl and piolo.png beside this file)
With no rod inside it the web thins from 9.5 to 4 mm, so rows are 77 mm apart against 76 mm columns: a square grid.
Every row has its own rung, so a tile hangs on two rods and needs no ridge. The front face is Specchio's.
Same axes as Specchio: x right, y up from the row line, z back from the front face, which prints on the bed.
"""
import os, sys
from manifold3d import Manifold, OpType
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comune
from comune import door, kit, specchio
from saliscendi import ROD_HOLE, SEAM, groove, prism
from specchio import BACK_STOP, BEVEL, CATCH, LEDGE_Z, LIP, LIP_UP, MOUNT, PITCH_X, ROOM, SCOOP, SCOOP_BELOW, STACK

# --- What changes from Specchio ---------------------------------------------------------------
ROD = 6.35            # 1/4 in hardwood dowel, the same stock as before
SEAT = 4.0            # the web a slide stands on: no rod inside it now (Specchio: 9.5)
PITCH = SEAT + MOUNT + ROOM           # row pitch: 77.0
SEAM_Y = SEAT / 2     # tiles meet in the middle of a web
ROD_CLEAR = 0.1       # the rod's hole starts this far behind the slide's channel
ROD_Z = LEDGE_Z + ROD_CLEAR + ROD_HOLE / 2   # rung centre behind the front face
ROD_Y = PITCH - ROD_HOLE / 2          # rung centre above the row line: its hole touches the web over the slide's head
REAR_WALL = 1.4       # plastic behind the rung, in the uprights
DEPTH = ROD_Z + ROD_HOLE / 2 + REAR_WALL   # 15.0
TOP_RAIL = door.BOTTOM_RAIL           # the 55 mm saved in the rows goes to the top rail: a 2x4 like the bottom one


def section_yz():
    """The opening on a vertical plane: Specchio's front bars, and nothing printed behind the slide's head."""
    low, high = SEAT + LIP_UP, SEAT + MOUNT - CATCH
    return [(low - BEVEL, 0), (low, BEVEL), (low, LIP), (SEAT, LIP), (SEAT, DEPTH - BEVEL), (SEAT - BEVEL, DEPTH),
            (PITCH + BEVEL, DEPTH), (PITCH, DEPTH - BEVEL), (PITCH, LIP),
            (high + BEVEL, LIP), (high, LIP - BEVEL), (high, BEVEL), (high + BEVEL, 0)]


def cell_void():
    void = prism(section_yz(), PITCH_X, "x") ^ prism(comune.flared_xz(DEPTH), PITCH, "y")
    top = SEAT + LIP_UP
    scoop = kit.slab(SCOOP, LIP_UP + SCOOP_BELOW, LEDGE_Z, 1.0).translate([PITCH_X / 2, top - (LIP_UP + SCOOP_BELOW) / 2, 0])
    return void + scoop


def tile(cols, rows):
    w, h = cols * PITCH_X, rows * PITCH
    body = Manifold.cube([w - SEAM, h, DEPTH]).translate([0, SEAM_Y, 0])
    void = cell_void()
    cut = [void.translate([c * PITCH_X, r * PITCH, 0]) for c in range(cols) for r in range(rows)]
    lines = [groove(h, "y").translate([c * PITCH_X, SEAM_Y, 0]) for c in range(cols + 1)] + [groove(w, "x").translate([0, r * PITCH + SEAM_Y, 0]) for r in range(rows + 1)]
    cut += lines + [g.mirror([0, 0, 1]).translate([0, 0, DEPTH]) for g in lines]
    cut += [Manifold.cylinder(w + 2, ROD_HOLE / 2, ROD_HOLE / 2, 48).rotate([0, 90, 0]).translate([-1, r * PITCH + ROD_Y, ROD_Z]) for r in range(rows)]   # a rung behind every row
    return body - Manifold.batch_boolean(cut, OpType.Add)


def rung(length):
    return Manifold.cylinder(length, ROD / 2, ROD / 2, 48).rotate([0, 90, 0])


# --- The door -------------------------------------------------------------------------------------
ROWS = door.ROWS["tela"]
FIELD_TALL = ROWS * PITCH                 # 770: tiles stack flat, the bottom half-web stands on the mid rail
ROW0 = -SEAM_Y                            # the bottom row line above the mid rail


def door_facts():
    fr = comune.frame(FIELD_TALL, TOP_RAIL)
    fr.update(slides=door.COLS * ROWS, tiles=door.COLS * ROWS // 4, rods=ROWS, rod_length=fr["between"] + 2 * door.ROD_INTO_STILE,
              rod_heights=[round(fr["field_from"] + ROW0 + r * PITCH + ROD_Y, 1) for r in range(ROWS)],
              rod_from_front=round((door.FRAME_DEEP - DEPTH) / 2 + ROD_Z, 1))
    return fr


def picture(path, one):
    from matplotlib.patches import Rectangle
    all_near = {rear: comune.layers(one, LIP if not rear else LIP + 0.3, rear) for rear in (False, True)}
    centres = [((c + .5) * PITCH_X, ROW0 + r * PITCH + SEAT + MOUNT / 2) for c in range(door.COLS) for r in range(ROWS)]

    def field(ax, x0=0.0, y0=0.0, rear=False):
        placed = [(*all_near[rear], i * 2 * PITCH_X, ROW0 + j * 2 * PITCH) for i in range(door.COLS // 2) for j in range(ROWS // 2)]
        rods = [Rectangle((x0, y0 + ROW0 + r * PITCH + ROD_Y - ROD / 2), comune.FIELD_W, ROD, facecolor=comune.WOOD * 1.25, edgecolor="none", zorder=4.5 if rear else 1.5) for r in range(ROWS)]
        comune.draw_field(ax, placed, centres, rear, rods, (x0, y0))

    def close(rear):
        def draw(ax):
            field(ax, rear=rear); ax.set_xlim(60, 400); ax.set_ylim(60, 340); ax.set_aspect("equal")
            ax.add_patch(Rectangle((60, 60), 340, 280, facecolor=comune.LIGHT, zorder=0))
        return draw

    fr = door_facts()
    mounts, films = comune.slides([((c + .5) * PITCH_X, r * PITCH + SEAT + MOUNT / 2) for c in (0, 1) for r in (0, 1)], LIP + 0.3)
    rods = [rung(2 * PITCH_X + 30).translate([-15, r * PITCH + ROD_Y, ROD_Z]) for r in (0, 1)]
    view = dict(depth=DEPTH, wide=2 * PITCH_X)
    comune.sheet(path, "Piolo: the rod is the bar behind the slide's head, a rung on the rear face; the grid turns square", [
        ("the door, REAR face: %d x %d mm, %d slides, 2x4 top rail" % (*fr["door_mm"], fr["slides"]), "draw", lambda ax: comune.draw_door(ax, fr, lambda a, x, y: field(a, x, y, True))),
        ("front face, flat", "draw", close(False)),
        ("rear face, flat (mirrored)", "draw", close(True)),
        ("tile, four slides and two rungs, front face up", "image", comune.shot(one, mounts, films, rods, front_up=True, **view)),
        ("rear face up, as it prints", "image", comune.shot(one, mounts, films, rods, **view)),
        ("empty tile, rear face up", "image", comune.shot(one, [], [], **view)),
        ("rear, lower view: the rung passes through each upright", "image", comune.shot(one, mounts, films, rods, azimuth=-80, elevation=28, **view))])


def main():
    one = tile(2, 2)
    facts = [comune.export("piolo-tile", one)]
    comune.swing_report(sys.modules[__name__])
    print("door", door_facts())
    picture(os.path.join(comune.HERE, "piolo.png"), one)
    return facts


if __name__ == "__main__":
    main()
