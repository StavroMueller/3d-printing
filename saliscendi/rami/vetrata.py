"""Vetrata: a Prairie window. Slides stand in pairs parted by a thin fin, between tall pierced piers.

Run:  PYTHONDONTWRITEBYTECODE=1 python3 -I saliscendi/rami/vetrata.py   (writes vetrata-tile-*.stl and vetrata.png beside this file)
Across the door: pier, two slides, pier, four slides, pier, two slides, pier. Eight slides a row, not ten.
The cell's vertical section is Specchio's, unchanged, so swing.py's result for Specchio holds here.
A tile is a pier and one pair; the right half of the door uses its mirror image.
Same axes as Specchio: x right, y up from the row line, z back from the front face, which prints on the bed.
"""
import os, sys
from manifold3d import Manifold, OpType
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comune
from comune import door, specchio
from saliscendi import ROD_HOLE, SEAM, groove
from specchio import DEPTH, LIP, MOUNT, OPEN_W, PITCH, PITCH_X, ROD_Y, ROD_Z, SEAM_Y, SEAT, TONGUE

# --- What changes from Specchio ---------------------------------------------------------------
TILE_W = 2.5 * PITCH_X                # 190: a quarter of the ten-cell field
FIN = 2.4             # the upright between the two slides of a pair (Specchio: 5.0); four passes of the 0.6 nozzle
EDGE = (PITCH_X - OPEN_W) / 2         # half a Specchio upright on the tile's far edge: two tiles make one post
PIER = TILE_W - 2 * OPEN_W - FIN - EDGE   # 43.1: the solid band beside the pair
PIER_X = (PIER - EDGE) / 2            # centre of the pier's pattern: the pier is seen with the next tile's edge post beside it
JEWEL, SMALL, SMALL_AT = 12.0, 6.0, 21.0   # a square piercing level with the picture's centre, and a small one above and below it
SLOT_W, SLOT_TALL, SLOT_AT = 4.0, 62.0, 12.0   # two tall slits, this far either side of the pier's centre
CELLS_X = (PIER + OPEN_W / 2, PIER + OPEN_W + FIN + OPEN_W / 2)   # slide centres across a tile
COLS = 2 * 4          # slides across the door


def pier_cut(row):
    y = row * PITCH + SEAT + MOUNT / 2
    cut = [comune.window(PIER_X, y, JEWEL, JEWEL, DEPTH)]
    cut += [comune.window(PIER_X, y + s * SMALL_AT, SMALL, SMALL, DEPTH) for s in (-1, 1)]
    cut += [comune.window(PIER_X + s * SLOT_AT, y, SLOT_W, SLOT_TALL, DEPTH) for s in (-1, 1)]
    return cut


def tile(rows=2):
    """The left-hand tile: pier, slide, fin, slide."""
    w, h = TILE_W, rows * PITCH
    body = Manifold.cube([w - SEAM, h, DEPTH]).translate([0, SEAM_Y, 0]) + specchio.ridge(w - SEAM - 6).translate([3, SEAM_Y, 0])
    void = specchio.cell_void()
    cut = [void.translate([x - PITCH_X / 2, r * PITCH, 0]) for x in CELLS_X for r in range(rows)]
    cut += [c for r in range(rows) for c in pier_cut(r)]
    lines = [groove(h, "y").translate([x, SEAM_Y, 0]) for x in (0, w)] + [groove(w, "x").translate([0, r * PITCH + SEAM_Y, 0]) for r in range(rows + 1)]
    cut += lines + [g.mirror([0, 0, 1]).translate([0, 0, DEPTH]) for g in lines]
    cut += [Manifold.cylinder(w + 2, ROD_HOLE / 2, ROD_HOLE / 2, 48).rotate([0, 90, 0]).translate([-1, r * PITCH + ROD_Y, ROD_Z]) for r in range(1, rows)]
    cut.append(specchio.ridge(w + 2, fit=0.2).translate([-1, h + SEAM_Y, 0]))
    return body - Manifold.batch_boolean(cut, OpType.Add)


def mirrored(left):
    return left.mirror([1, 0, 0]).translate([TILE_W, 0, 0])


# --- The door -------------------------------------------------------------------------------------
ROWS = door.ROWS["tela"]
FIELD_TALL = ROWS * PITCH + TONGUE
ROW0 = TONGUE - SEAM_Y
HANDS = (False, False, True, True)        # across the door: two left-hand tiles, then two mirrored


def door_facts():
    fr = comune.frame(FIELD_TALL)
    fr.update(slides=COLS * ROWS, tiles_left=2 * ROWS // 2, tiles_right=2 * ROWS // 2,
              rod_heights=[round(fr["field_from"] + ROW0 + (2 * i + 1) * PITCH + ROD_Y, 1) for i in range(ROWS // 2)],
              rod_from_front=round((door.FRAME_DEEP - DEPTH) / 2 + ROD_Z, 1))
    return fr


def picture(path, left, right):
    from matplotlib.patches import Rectangle
    seen = {(hand, rear): comune.layers(right if hand else left, LIP if not rear else LIP + 0.3, rear) for hand in (False, True) for rear in (False, True)}
    xs = [i * TILE_W + (TILE_W - x if hand else x) for i, hand in enumerate(HANDS) for x in CELLS_X]
    centres = [(x, ROW0 + r * PITCH + SEAT + MOUNT / 2) for x in xs for r in range(ROWS)]

    def field(ax, x0=0.0, y0=0.0, rear=False):
        placed = [(*seen[(hand, rear)], i * TILE_W, ROW0 + j * 2 * PITCH) for i, hand in enumerate(HANDS) for j in range(ROWS // 2)]
        comune.draw_field(ax, placed, centres, rear, (), (x0, y0))

    def close(rear):
        def draw(ax):
            field(ax, rear=rear); ax.set_xlim(150, 610); ax.set_ylim(70, 450); ax.set_aspect("equal")
            ax.add_patch(Rectangle((150, 70), 460, 380, facecolor=comune.LIGHT, zorder=0))
        return draw

    fr = door_facts()
    mounts, films = comune.slides([(x, r * PITCH + SEAT + MOUNT / 2) for x in CELLS_X for r in (0, 1)], LIP + 0.3)
    view = dict(depth=DEPTH, wide=TILE_W)
    comune.sheet(path, "Vetrata: pairs of slides between pierced piers, two - four - two across the door", [
        ("the door, front face: %d x %d mm, %d slides" % (*fr["door_mm"], fr["slides"]), "draw", lambda ax: comune.draw_door(ax, fr, field)),
        ("front face, flat: the middle of the door", "draw", close(False)),
        ("rear face, flat (mirrored)", "draw", close(True)),
        ("left-hand tile and four slides, front face up", "image", comune.shot(left, mounts, films, front_up=True, **view)),
        ("rear face up, as it prints", "image", comune.shot(left, mounts, films, **view)),
        ("empty tile, front face up", "image", comune.shot(left, [], [], front_up=True, **view)),
        ("empty tile, rear face up", "image", comune.shot(left, [], [], **view))])


def main():
    left = tile()
    right = mirrored(left)
    facts = [comune.export("vetrata-tile-left", left), comune.export("vetrata-tile-right", right)]
    print("section_yz is specchio.section_yz, unchanged; swing on Specchio:")
    comune.swing_report(specchio)
    print("door", door_facts())
    picture(os.path.join(comune.HERE, "vetrata.png"), left, right)
    return facts


if __name__ == "__main__":
    main()
