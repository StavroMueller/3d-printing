"""Foglia: a lithophane pane, the size of a slide mount, for the cells that hold no photograph. The tile is Nuvola's.

Run:  PYTHONDONTWRITEBYTECODE=1 python3 -I saliscendi/rami/foglia.py   (writes foglia-*.stl and foglia.png beside this file)
The pane is a ginkgo leaf drawn in thickness: thin plastic passes light, thick plastic holds it back. It goes in by the same
lift and drop as a slide. Four of them in the top corners of the door turn the outline of the photographs into one cloud lift.
A LITHOPHANE NEEDS A PALE, TRANSLUCENT FILAMENT (white or natural), not the lattice's dark wood-fill: this is the one part of
the door that depends on what the filament does to light. It prints flat, relief up, with no supports.
"""
import os, sys
import numpy as np
from manifold3d import Manifold, Mesh
from scipy import ndimage
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comune, nuvola
from comune import door, kit, swing
from saliscendi import row
from specchio import LIP, MOUNT, PITCH, PITCH_X, SEAM_Y, SEAT, STACK
from nuvola import PEG, PEG_HEAD, PEG_PROUD, ROW0, ROWS

# --- The pane -------------------------------------------------------------------------------------
PANE = MOUNT - 0.2            # 70.1 square: a printed edge runs a little fat, a moulded mount does not
RIM, T_RIM = 4.0, STACK       # a frame as thick as a mount, for the bars and flares to hold
T_MIN, T_GROUND = 0.6, 2.3    # the picture: three layers at its lightest; the field round the leaf is its darkest, and the rim
                              # stands 0.6 proud of that, so the relief never rubs on the lattice
GRID = 0.5                    # spacing of the height samples; a 0.6 mm nozzle draws nothing finer

# --- The leaf, in mm from the middle of the pane ----------------------------------------------------
BASE = np.array([0.0, -13.0])     # where the fan meets its stalk
AXIS, SPREAD = 86.0, 64.0         # the fan's middle line, degrees from +x, and its half angle
REACH = 31.0                      # length of the fan
NOTCH, NOTCH_WIDE = 0.36, 5.0     # the cleft in the middle of the edge: its depth as a share of the reach, and its width in degrees
T_EDGE, T_HEART = 0.6, 1.4        # the fan is lightest at its edge and darkens toward the stalk
VEIN, VEIN_WIDE, VEIN_EVERY = 0.5, 0.9, 7.0   # veins: extra thickness, width in mm, degrees apart (every second one starts further out)
STALK_TO, STALK_WIDE, T_STALK = np.array([-7.0, -32.0]), 2.2, 0.9


def thickness():
    """The pane's thickness on a square grid, row 0 at the bottom edge. The picture is blurred by one sample so nothing is a cliff."""
    n = int(round(PANE / GRID)) + 1
    x, y = np.meshgrid(np.linspace(-PANE / 2, PANE / 2, n), np.linspace(-PANE / 2, PANE / 2, n))
    dx, dy = x - BASE[0], y - BASE[1]
    r, phi = np.hypot(dx, dy), (np.degrees(np.arctan2(dy, dx)) - AXIS + 180) % 360 - 180
    edge = REACH * (1 - NOTCH * np.exp(-(phi / NOTCH_WIDE) ** 2)) * (1 + 0.03 * np.cos(np.radians(9 * phi)))
    fan = (abs(phi) <= SPREAD) & (r <= edge)
    t = np.full(x.shape, T_GROUND)
    t[fan] = (T_HEART + (T_EDGE - T_HEART) * r / REACH)[fan]
    for every, start in ((2 * VEIN_EVERY, 5.0), (VEIN_EVERY, 15.0)):      # the veins fork: half of them begin part way up
        off = np.radians(abs((phi + every / 2) % every - every / 2)) * r   # distance to the nearest vein, mm
        t[fan & (r > start) & (off < VEIN_WIDE / 2)] += VEIN
    s = np.clip((BASE[1] - y) / (BASE[1] - STALK_TO[1]), 0, 1)             # the stalk: a shallow curve down to the rim
    t[(y <= BASE[1]) & (abs(x - (BASE[0] + (STALK_TO[0] - BASE[0]) * s ** 1.6)) < STALK_WIDE / 2)] = T_STALK
    t = np.clip(ndimage.gaussian_filter(t, 1.0), T_MIN, T_GROUND)
    t[(abs(x) > PANE / 2 - RIM) | (abs(y) > PANE / 2 - RIM)] = T_RIM
    return t


def heightfield(t):
    """A solid with a flat bottom on z = 0 and the top at height t, centred on the origin."""
    n = t.shape[0]
    xy = np.stack(np.meshgrid(np.linspace(-PANE / 2, PANE / 2, n), np.linspace(-PANE / 2, PANE / 2, n)), -1).reshape(-1, 2)
    verts = np.vstack([np.column_stack([xy, t.reshape(-1)]), np.column_stack([xy, np.zeros(n * n)])])
    i, j = [a.reshape(-1) for a in np.meshgrid(np.arange(n - 1), np.arange(n - 1), indexing="ij")]
    a, b, c, d = i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j          # one grid square, anticlockwise from above
    top = np.vstack([np.column_stack([a, b, c]), np.column_stack([a, c, d])])
    bottom = top[:, ::-1] + n * n
    ring = np.concatenate([np.arange(n), np.arange(1, n) * n + n - 1, (n - 1) * n + np.arange(n - 2, -1, -1), np.arange(n - 2, 0, -1) * n])
    p, q = ring, np.roll(ring, -1)                                                       # the outline, anticlockwise from above
    sides = np.vstack([np.column_stack([p + n * n, q + n * n, q]), np.column_stack([p + n * n, q, p])])
    return Manifold(Mesh(vert_properties=np.asarray(verts, np.float32), tri_verts=np.asarray(np.vstack([top, bottom, sides]), np.uint32)))


def pane(t):
    return heightfield(t) ^ kit.slab(PANE, PANE, T_RIM + 1, 2.0)


def wedge():
    """The proof: six steps from the thinnest to the thickest the pane uses, with one vein across them. Print it in the filament
    meant for the panes and hold it to a window: it shows how many of the steps can be told apart, and whether a vein reads."""
    steps = np.linspace(T_MIN, T_RIM, 6)
    strip = sum((Manifold.cube([10, 16, float(s)]).translate([10 * k, 0, 0]) for k, s in enumerate(steps)), Manifold())
    return strip + Manifold.cube([60, VEIN_WIDE, T_MIN + VEIN]).translate([0, 8, 0]) ^ Manifold.cube([60, 16, 10])


# --- The door: Nuvola's tiles; panes where no slide goes ---------------------------------------------
PANES = {(0, ROWS - 1): False, (1, ROWS - 1): False, (door.COLS - 2, ROWS - 1): True, (door.COLS - 1, ROWS - 1): True}   # (column, row): turned over?


def door_facts():
    fr = nuvola.door_facts()
    fr.update(slides=fr["slides"] - len(PANES), panes=len(PANES), rods=ROWS // 2)
    return fr


def lit(t):
    """How the pane might look against a window: brightness falls with thickness. A guess at the filament, for the pictures only."""
    return comune.LIGHT[None, None, :] * np.exp(-(t - T_MIN) / 1.3)[:, :, None]


def checks(tile, a_pane):
    seat = lambda c, r: ((c + .5) * PITCH_X, r * PITCH + SEAT + PANE / 2 + 0.03, LIP + 0.3)
    comune.clash_report("foglia", [tile], [("seated pane", a_pane.translate(seat(c, 1))) for c in (0, 1)])
    for label, h, th in (("as drawn", PANE, T_RIM), ("printed 0.3 mm tall", PANE + 0.3, T_RIM), ("printed 0.4 mm thick", PANE, T_RIM + 0.4)):
        lift = swing.lift_to_escape(h, th, nuvola)
        print("swing foglia pane %-20s %.1f x %.1f: " % (label, h, th) + ("DOES NOT GO IN" if lift is None else "goes in; %.2f mm of lift needed to come out" % lift))


def picture(path, tile, a_pane, t):
    tiles = [(tile, i * 2 * PITCH_X, ROW0 + j * 2 * PITCH) for i in range(door.COLS // 2) for j in range(ROWS // 2)]
    centre = lambda c, r: ((c + .5) * PITCH_X, ROW0 + r * PITCH + SEAT + MOUNT / 2)
    centres = [centre(c, r) for c in range(door.COLS) for r in range(ROWS) if (c, r) not in PANES]
    joints = [(i * 2 * PITCH_X, ROW0 + j * 2 * PITCH + SEAM_Y) for i in range(1, door.COLS // 2) for j in range(1, ROWS // 2)]
    lattice = comune.field_drawer(tiles, centres, LIP, lambda x0, y0, rear: comune.peg_patches(joints, x0, y0, rear, PEG_HEAD, PEG))
    glow = lit(t)

    def field(ax, x0=0.0, y0=0.0, rear=False):
        lattice(ax, x0, y0, rear)
        for (c, r), turned in PANES.items():
            x, y = centre(c, r)
            x = comune.FIELD_W - x if rear else x
            image = glow[:, ::-1] if turned != rear else glow         # turning the pane over, or walking round the door, mirrors the leaf
            ax.imshow(image, origin="lower", extent=(x0 + x - PANE / 2, x0 + x + PANE / 2, y0 + y - PANE / 2, y0 + y + PANE / 2), zorder=3.5)

    fr = door_facts()
    top = nuvola.FIELD_TALL
    box = (-10, 330, top - 270, top + 10)
    seats = [((c + .5) * PITCH_X, r * PITCH + SEAT + MOUNT / 2) for c in (0, 1) for r in (0,)]
    mounts, films = comune.slides(seats, LIP + 0.3)
    panes = [a_pane.translate([(c + .5) * PITCH_X, PITCH + SEAT + PANE / 2, LIP + 0.3]) for c in (0, 1)]
    pale = np.array([0.93, 0.91, 0.84])
    groups = [([tile], comune.PRINT * 1.25, 0.3), (mounts, comune.MOUNT, 0.1), (films, comune.FILM, 0.3), (panes, pale, 0.25)]
    view = dict(depth=nuvola.DEPTH, wide=2 * PITCH_X)

    def window(ax):
        ax.imshow(glow, origin="lower"); ax.set_facecolor("k")

    comune.sheet(path, "Foglia: a lithophane leaf for the cells with no photograph; four in the top corners make the photographs' outline a cloud lift", [
        ("the door, front: %d x %d mm, %d slides, %d panes" % (*fr["door_mm"], fr["slides"], fr["panes"]), "draw", lambda ax: comune.draw_door(ax, fr, field)),
        ("front face, flat: top left corner (light guessed)", "draw", comune.close_view(field, False, box)),
        ("rear face, flat (mirrored): the same corner", "draw", comune.close_view(field, True, (comune.FIELD_W - box[1], comune.FIELD_W - box[0], box[2], box[3]))),
        ("Nuvola tile, two slides, two panes, front face up", "image", comune.shot_groups(groups, front_up=True, **view)),
        ("rear face up: the relief side of the panes", "image", comune.shot_groups(groups, **view)),
        ("the pane as it prints, relief up", "image", comune.shot_groups([([a_pane], pale, 0.25)], pixel=0.12, elevation=58)),
        ("the pane against a window (a guess: no filament was measured)", "draw", window)])


def main():
    t = thickness()
    a_pane, tile = pane(t), nuvola.tile(2, 2)
    facts = [comune.export("foglia-pane", a_pane), comune.export("foglia-proof", wedge())]
    print("pane thickness: picture %.2f to %.2f mm, rim %.2f mm; samples every %.1f mm" % (t[t < T_RIM].min(), t[t < T_RIM].max(), T_RIM, GRID))
    checks(tile, a_pane)
    print("door", door_facts())
    picture(os.path.join(comune.HERE, "foglia.png"), tile, a_pane, t)
    return facts


if __name__ == "__main__":
    main()
