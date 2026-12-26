"""Wordless assembly instructions for the canvas door, as line drawings.

Run:  python3 -I saliscendi/instructions.py     (writes instructions.png beside this file)
The door is built face down: x across, y up the door, z up from the bench. Tiles are drawn simplified
(plain openings, rod hole, key slots) so the lines stay readable.
"""
import os, sys
import numpy as np, trimesh, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Polygon, Rectangle
from manifold3d import Manifold
from scipy import ndimage
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "corredo")]
import cell, door, kit, render, saliscendi as s, swing

F = door.facts("tela")
(DOOR_W, DOOR_H), BETWEEN = F["door_mm"], F["between_stiles_mm"]
TILE = 2 * cell.PITCH
Z = door.REVEAL                                        # lattice's front face above the bench
X0 = door.STILE + (BETWEEN - F["lattice_mm"][0]) / 2   # lattice's left edge
MID_Y = door.BOTTOM_RAIL + door.CANVAS[1]
ROD_LEN = F["cut_list_mm"]["1/4 in rods (4)"]
ROD_Y, ROD_Z = cell.PITCH + door.ROD_Y, cell.ROD_Z     # the rod in a tile's own coordinates
HOLES = F["rod_holes"]
WHITE, GREY = 1.0, 0.72                                # grey marks the part each step adds


# --- Line drawing ---------------------------------------------------------------------------------
def line_art(scene, azimuth, elevation, pixel):
    """Outline picture of [(mesh, fill)]. Returns the image and a function from 3D points to pixel (column, row)."""
    az, el = np.radians(azimuth), np.radians(elevation)
    forward = np.array([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)])
    right = np.cross([0, 0, 1.0], forward); right /= np.linalg.norm(right); up = np.cross(forward, right)
    sampled = [(render._sample(mesh, 3 + i), fill) for i, (mesh, fill) in enumerate(scene)]
    everything = np.vstack([points for (points, _), _ in sampled])
    x0, y1 = (everything @ right).min() - 14, (everything @ up).max() + 14
    shape = (int((y1 - (everything @ up).min() + 14) / pixel) + 1, int(((everything @ right).max() + 14 - x0) / pixel) + 1)
    project = lambda p: np.array([(np.asarray(p, float) @ right - x0) / pixel, (y1 - np.asarray(p, float) @ up) / pixel])
    cols, rows, depths, normals, tags = [], [], [], [], []
    for i, ((points, normal), fill) in enumerate(sampled):
        seen = normal @ forward > 0.02
        col, row = project(points[seen]).astype(int)
        cols.append(col); rows.append(row); depths.append(points[seen] @ forward); normals.append(normal[seen] * 0.5 + 0.5)
        tags.append(np.tile([(i + 1) / 64, fill, 0], (seen.sum(), 1)))
    col, row, depth = np.concatenate(cols), np.concatenate(rows), np.concatenate(depths)
    normal_map, zbuf = render._splat(col, row, depth, np.vstack(normals), shape)
    tag_map, _ = render._splat(col, row, depth, np.vstack(tags), shape)
    covered = np.isfinite(zbuf)
    # A sparse spot in a near surface lets the one behind show through as a single pixel: a 3 x 3 vote removes it.
    z = ndimage.median_filter(np.where(covered, zbuf, -1e6), 3); covered = z > -1e5
    n = ndimage.median_filter(normal_map, (3, 3, 1)) * 2 - 1; tag_map = ndimage.median_filter(tag_map, (3, 3, 1))
    edge = np.zeros(shape, bool)
    for axis in (0, 1):
        a, b = [slice(None)] * 2, [slice(None)] * 2
        a[axis], b[axis] = slice(1, None), slice(None, -1); a, b = tuple(a), tuple(b)
        differs = (np.abs(z[a] - z[b]) > 4 * pixel) | ((n[a] * n[b]).sum(-1) < 0.85) | (np.abs(tag_map[a][..., 0] - tag_map[b][..., 0]) > 0.005)
        edge[a] |= differs & (covered[a] | covered[b])
    image = np.where(covered, tag_map[..., 1], 1.0)
    labels, count = ndimage.label(edge, np.ones((3, 3)))
    edge &= (ndimage.sum_labels(edge, labels, np.arange(count + 1)) >= 10)[labels]      # a line is long; a speck is not
    image[ndimage.binary_dilation(edge)] = 0.0
    return ndimage.gaussian_filter(image, 0.6), project


# --- Parts ------------------------------------------------------------------------------------------
def simple_tile():
    """A tile with its detail left out: four openings, the rod hole, the key slots."""
    body = Manifold.cube([TILE, TILE, cell.DEPTH])
    hole = kit.slab(cell.REAR_X, cell.REAR_Y, cell.DEPTH + 2).translate([0, 0, -1])
    slot = s.butterfly(s.KEY_FIT).extrude(s.KEY_DEEP + 1).translate([0, 0, cell.DEPTH - s.KEY_DEEP])
    cut = [hole.translate([(c + .5) * cell.PITCH, (r + .5) * cell.PITCH, 0]) for c in (0, 1) for r in (0, 1)]
    cut += [slot.translate([x, (r + .5) * cell.PITCH, 0]) for x in (0, TILE) for r in (0, 1)]
    cut += [slot.rotate([0, 0, 90]).translate([(c + .5) * cell.PITCH, y, 0]) for y in (0, TILE) for c in (0, 1)]
    cut.append(Manifold.cylinder(TILE + 2, s.ROD_HOLE / 2, s.ROD_HOLE / 2, 32).rotate([0, 90, 0]).translate([-1, ROD_Y, ROD_Z]))
    return body - Manifold.batch_boolean(cut, __import__("manifold3d").OpType.Add)


def rod(x_from, length=ROD_LEN):
    return Manifold.cylinder(length, 3.175, 3.175, 24).rotate([0, 90, 0]).translate([x_from, ROD_Y, ROD_Z])


def block(x, y, z, at):
    return Manifold.cube([x, y, z]).translate(at)


def stile(right=False, shift=0.0):
    x = (DOOR_W - door.STILE if right else 0) + shift
    holes = [Manifold.cylinder(HOLES["depth_mm"] + 1, 3.5, 3.5, 24).rotate([0, 90, 0]).translate([x + (-1 if right else door.STILE - HOLES["depth_mm"]), h, HOLES["from_front_face_mm"]])
             for h in HOLES["heights_from_door_bottom_mm"]]
    return block(door.STILE, DOOR_H, door.FRAME_DEEP, [x, 0, 0]) - Manifold.batch_boolean(holes, __import__("manifold3d").OpType.Add)


def rail(height, y, shift=(0, 0)):
    return block(BETWEEN, height, door.FRAME_DEEP, [door.STILE + shift[0], y + shift[1], 0])


def canvas(layer, lift=0.0):
    return block(door.CANVAS[0], door.CANVAS[1], door.CANVAS_DEEP, [door.STILE, door.BOTTOM_RAIL, layer * door.CANVAS_DEEP + lift])


def row(k, shift=0.0):
    """Tile row k of the lattice with its rod, where it sits in the door (or shifted along x)."""
    y = F["row_line_mm"] + cell.SEAM_Y + k * TILE
    tile = simple_tile()
    tiles = [tile.translate([X0 + c * TILE + shift, y, Z]) for c in range(door.COLS // 2)]
    return tiles, rod((DOOR_W - ROD_LEN) / 2 + shift).translate([0, y, Z])


def mesh(solids):
    return trimesh.util.concatenate([kit.to_mesh(solid) for solid in (solids if isinstance(solids, list) else [solids])])


# --- Page furniture -------------------------------------------------------------------------------
def show(ax, image, number):
    ax.imshow(image, cmap="gray", vmin=0, vmax=1); ax.set_xticks([]); ax.set_yticks([])
    ax.text(0.03, 0.97, str(number), transform=ax.transAxes, fontsize=54, fontweight="bold", va="top")


def arrow(ax, project, start, end, **style):
    ax.annotate("", xy=project(end), xytext=project(start), arrowprops=dict(arrowstyle="-|>", lw=4, color="black", mutation_scale=28, **style))


def note(ax, project, at, text, size=20):
    ax.text(*project(at), text, fontsize=size, fontweight="bold", ha="center", va="center", bbox=dict(fc="white", ec="none", pad=2))


def detail(ax, where, image, centre, radius, target=None):
    """A round close-up at `where` (axes fractions x, y, size) of `image` round the pixel `centre`, with a leader to `target`."""
    x, y, size = where
    inset = ax.inset_axes([x, y, size, size]); inset.axis("off")
    side = 2 * radius; c0, r0 = int(centre[0]) - radius, int(centre[1]) - radius
    padded = np.pad(image, radius, constant_values=1.0)
    picture = inset.imshow(padded[r0 + radius:r0 + radius + side, c0 + radius:c0 + radius + side], cmap="gray", vmin=0, vmax=1)
    ring = Circle((side / 2, side / 2), side / 2 - 2, fc="none", ec="black", lw=4, transform=inset.transData)
    picture.set_clip_path(ring); inset.add_patch(ring)
    if target is not None:
        ax.annotate("", xy=target, xytext=(x + size / 2, y + size / 2), textcoords="axes fraction", arrowprops=dict(arrowstyle="-", lw=2, color="black"))
    return inset, r0, c0


# --- The steps ----------------------------------------------------------------------------------------
VIEW = (-118, 52)        # from above the bench, as in assembly.png


def step_drill(ax):
    """Where the rod holes go: the inner face of each stile, from the mid rail up."""
    low, top = MID_Y - 330, DOOR_H
    ax.add_patch(Rectangle((0, low), door.FRAME_DEEP, top - low, fc="white", ec="black", lw=3))
    for y in (MID_Y, MID_Y + door.MID_RAIL, DOOR_H - door.TOP_RAIL):
        ax.plot([0, door.FRAME_DEEP], [y, y], color="0.6", lw=1.5, ls="--")
    for h in HOLES["heights_from_door_bottom_mm"]:
        ax.add_patch(Circle((HOLES["from_front_face_mm"], h), 3.5, fc="0.3", ec="black"))
        ax.annotate("%.0f mm" % h, xy=(HOLES["from_front_face_mm"] + 5, h), xytext=(75, h), fontsize=17, va="center", arrowprops=dict(arrowstyle="-", lw=1.5))
    ax.annotate("", xy=(HOLES["from_front_face_mm"], top + 25), xytext=(0, top + 25), arrowprops=dict(arrowstyle="<->", lw=2))
    ax.text(HOLES["from_front_face_mm"] / 2, top + 40, "%.1f" % HOLES["from_front_face_mm"], fontsize=15, ha="center")
    ax.text(-12, top + 5, "front", fontsize=13, ha="right", rotation=90, va="top"); ax.text(door.FRAME_DEEP + 12, top + 5, "rear", fontsize=13, rotation=90, va="top")
    ax.text(75, low + 20, "9/32 in drill\n%d mm deep\n\nheights from\nthe door's bottom\n\n2x stile" % HOLES["depth_mm"], fontsize=17, va="bottom")
    ax.plot([-6, 6, -6, 6], [low + 14, low + 6, low - 2, low - 10], color="black", lw=2)      # the stile carries on below
    ax.set_xlim(-190, 250); ax.set_ylim(low - 30, top + 70); ax.set_aspect("equal"); ax.set_xticks([]); ax.set_yticks([])
    ax.text(0.03, 0.97, "1", transform=ax.transAxes, fontsize=54, fontweight="bold", va="top")


def step_frame(ax):
    scene = [(mesh(stile()), WHITE), (mesh([rail(door.BOTTOM_RAIL, 0, (70, 0)), rail(door.MID_RAIL, MID_Y, (70, 0))]), GREY),
             (mesh([canvas(0, 150), canvas(1, 330)]), WHITE)]
    image, p = line_art(scene, *VIEW, pixel=1.3); show(ax, image, 2)
    for y in (door.BOTTOM_RAIL / 2, MID_Y + door.MID_RAIL / 2):
        arrow(ax, p, [door.STILE + 75, y, 19], [door.STILE + 8, y, 19])
    arrow(ax, p, [DOOR_W / 2, door.BOTTOM_RAIL + 500, 140], [DOOR_W / 2, door.BOTTOM_RAIL + 500, 45])
    note(ax, p, [-70, MID_Y, 19], "2x\nscrew"); note(ax, p, [-70, door.BOTTOM_RAIL / 2, 19], "2x\nscrew")
    note(ax, p, [DOOR_W / 2, door.BOTTOM_RAIL + 500, 380], "2x canvas")


def step_thread(ax):
    """The rod goes through the hole in the middle rib of every tile in a row."""
    gap, tile = 34, simple_tile()
    tiles = [tile.translate([c * (TILE + gap), 0, 0]) for c in range(5)]
    start = -330
    image, p = line_art([(mesh(tiles), WHITE), (mesh(rod(start)), GREY)], -105, 42, pixel=0.55); show(ax, image, 3)
    arrow(ax, p, [start - 150, ROD_Y, ROD_Z], [start - 20, ROD_Y, ROD_Z])
    ax.plot(*np.array([p([start + ROD_LEN, ROD_Y, ROD_Z]), p([5 * TILE + 4 * gap + 40, ROD_Y, ROD_Z])]).T, color="black", lw=2.5, ls=(0, (6, 5)))
    note(ax, p, [2 * (TILE + gap) + TILE / 2, -70, 0], "5x tile, rear face up"); note(ax, p, [start + 80, ROD_Y + 75, ROD_Z], "1x rod")
    close, q = line_art([(mesh(tile), WHITE), (mesh(rod(TILE + 22, 150)), GREY)], -28, 26, pixel=0.14)
    inset, r0, c0 = detail(ax, (0.74, 0.40, 0.25), close, q([TILE, ROD_Y, ROD_Z]), 330)
    tip, tail = q([TILE + 22, ROD_Y, ROD_Z]) - [c0, r0], q([TILE + 150, ROD_Y, ROD_Z]) - [c0, r0]
    inset.annotate("", xy=tip + (tip - tail) * 0.05, xytext=tip + (tail - tip) * 0.55, arrowprops=dict(arrowstyle="-|>", lw=4, color="black", mutation_scale=28))
    ax.text(0.865, 0.38, "the hole is in the tile's edge,\nin the middle rib", transform=ax.transAxes, fontsize=17, ha="center", va="top")


def step_keys(ax):
    tile = simple_tile()
    key = s.key().rotate([180, 0, 0])
    keys = [key.translate([TILE, (r + .5) * cell.PITCH, cell.DEPTH + 38]) for r in (0, 1)]
    image, p = line_art([(mesh([tile, tile.translate([TILE, 0, 0])]), WHITE), (mesh(keys), GREY), (mesh(rod(-40, 2 * TILE + 80)), WHITE)], -112, 48, pixel=0.3); show(ax, image, 4)
    for r in (0, 1):
        arrow(ax, p, [TILE, (r + .5) * cell.PITCH, cell.DEPTH + 30], [TILE, (r + .5) * cell.PITCH, cell.DEPTH + 6])
    note(ax, p, [TILE, -55, 0], "2x key at every joint\npress in flush")


def step_rows(ax):
    frame = [stile(), rail(door.BOTTOM_RAIL, 0), rail(door.MID_RAIL, MID_Y), canvas(0), canvas(1)]
    shift = 95
    tiles, bar = row(0, shift)
    image, p = line_art([(mesh(frame), WHITE), (mesh(tiles), WHITE), (mesh(bar), GREY)], *VIEW, pixel=1.3); show(ax, image, 5)
    y = HOLES["heights_from_door_bottom_mm"][0]
    arrow(ax, p, [DOOR_W + shift + 90, y, 24], [DOOR_W + shift - 10, y, 24])
    note(ax, p, [DOOR_W / 2 - 120, MID_Y - 230, 38], "4x\none row on another")
    piece = block(door.STILE, 150, door.FRAME_DEEP, [0, 0, 0]) - Manifold.cylinder(HOLES["depth_mm"] + 1, 3.5, 3.5, 24).rotate([0, 90, 0]).translate([door.STILE - HOLES["depth_mm"], 75, HOLES["from_front_face_mm"]])
    end = Manifold.cylinder(110, 3.175, 3.175, 24).rotate([0, 90, 0]).translate([door.STILE + 22, 75, HOLES["from_front_face_mm"]])
    close, q = line_art([(mesh(piece), WHITE), (mesh(end), GREY)], -30, 26, pixel=0.14)
    inset, r0, c0 = detail(ax, (0.50, 0.04, 0.44), close, q([door.STILE, 75, HOLES["from_front_face_mm"]]), 300, target=p([door.STILE, y, 24]))
    tip, tail = q([door.STILE + 22, 75, HOLES["from_front_face_mm"]]) - [c0, r0], q([door.STILE + 132, 75, HOLES["from_front_face_mm"]]) - [c0, r0]
    inset.annotate("", xy=tip + (tip - tail) * 0.05, xytext=tip + (tail - tip) * 0.55, arrowprops=dict(arrowstyle="-|>", lw=4, color="black", mutation_scale=28))


def step_close(ax):
    frame = [stile(), rail(door.BOTTOM_RAIL, 0), rail(door.MID_RAIL, MID_Y), canvas(0), canvas(1)]
    lattice = [part for k in range(4) for part in row(k)[0]] + [row(k)[1] for k in range(4)]
    added = [stile(True, 90), rail(door.TOP_RAIL, DOOR_H - door.TOP_RAIL, (0, 90))]
    image, p = line_art([(mesh(frame), WHITE), (mesh(lattice), WHITE), (mesh(added), GREY)], *VIEW, pixel=1.3); show(ax, image, 6)
    arrow(ax, p, [DOOR_W + 190, DOOR_H * 0.6, 19], [DOOR_W + 100, DOOR_H * 0.6, 19])
    arrow(ax, p, [DOOR_W / 2, DOOR_H + 190, 19], [DOOR_W / 2, DOOR_H + 100, 19])
    note(ax, p, [DOOR_W + 150, DOOR_H * 0.6 - 260, 19], "onto all\n4 rod ends")


def step_slide(ax):
    """Cut through one cell, front face on the left: up into the groove, in, and down behind the bar."""
    plastic = np.array([(-30, 0), (cell.PITCH + 30, 0), (cell.PITCH + 30, cell.DEPTH), (-30, cell.DEPTH)])
    ax.add_patch(Polygon(plastic[:, ::-1], fc="0.72", ec="black", lw=2))
    for offset in (-cell.PITCH, 0, cell.PITCH):
        ax.add_patch(Polygon(np.array(cell.section_yz())[:, ::-1] + [0, offset], fc="white", ec="black", lw=2))

    def stack(lift, depth, tilt, **style):
        """Mask and slide as one slab, in a pose from swing.py."""
        outline = np.array(swing.pose(cell.MOUNT, cell.STACK, lift, depth, tilt).exterior.coords)
        ax.add_patch(Polygon(outline[:, ::-1], **style))

    lifts, depths, tilts, free = swing.free_poses(cell.MOUNT, cell.STACK)
    k, i = int(np.argmin(abs(tilts - 9))), int(np.argmin(abs(lifts - 2.4)))       # tipped 9 degrees, lifted into the groove
    j = np.flatnonzero(free[i, :, k])[-1]                                          # and as far in as it goes
    stack(lifts[i], depths[j], tilts[k], fc="0.35", ec="black", lw=2)
    stack(0, 0, 0, fc="none", ec="black", lw=2.5, ls="--")
    grab = dict(arrowstyle="-|>", lw=4, color="black", mutation_scale=28)
    ax.annotate("", xy=(-14, 66), xytext=(-14, 40), arrowprops=grab); ax.text(-19, 53, "1", fontsize=26, fontweight="bold", ha="right", va="center")
    ax.annotate("", xy=(2, 14), xytext=(-18, 14), arrowprops=grab); ax.text(-8, 20, "2", fontsize=26, fontweight="bold", ha="center")
    ax.annotate("", xy=(cell.DEPTH + 10, 28), xytext=(cell.DEPTH + 10, 50), arrowprops=grab); ax.text(cell.DEPTH + 15, 39, "3", fontsize=26, fontweight="bold", va="center")
    ax.text(-26, -14, "front", fontsize=15, ha="center"); ax.text(cell.DEPTH + 16, -14, "rear", fontsize=15, ha="center")
    ax.text(cell.DEPTH + 4, cell.PITCH + 28, "mask in front,\nslide behind", fontsize=17, va="center")
    ax.set_xlim(-45, cell.DEPTH + 40); ax.set_ylim(-22, cell.PITCH + 40); ax.set_aspect("equal"); ax.set_xticks([]); ax.set_yticks([])
    ax.text(0.03, 0.97, "7", transform=ax.transAxes, fontsize=54, fontweight="bold", va="top")


def parts(ax):
    """What is on the bench before starting."""
    lines = ["%dx  tile" % F["tiles"], "%dx  key" % F["keys"], "4x  1/4 in rod, %.0f mm" % ROD_LEN, "2x  stile, 1x2, %.0f mm" % DOOR_H,
             "2x  rail, 2x2, %.0f mm" % BETWEEN, "1x  rail, 2x4, %.0f mm" % BETWEEN, "2x  canvas, 30 x 40 in", "12x  screw, 2-1/2 in", "2x  hinge, 3-1/2 in",
             "%dx  mask" % F["cells"], "%dx  slide" % F["cells"]]
    ax.text(0.08, 0.90, "\n".join(lines), transform=ax.transAxes, fontsize=24, va="top", linespacing=1.9)
    ax.set_xticks([]); ax.set_yticks([])


def main():
    fig = plt.figure(figsize=(30, 34)); grid = fig.add_gridspec(3, 4, height_ratios=[1.15, 0.62, 1.15])
    parts(fig.add_subplot(grid[0, 0])); step_drill(fig.add_subplot(grid[0, 1])); step_frame(fig.add_subplot(grid[0, 2:]))
    step_thread(fig.add_subplot(grid[1, :]))
    step_keys(fig.add_subplot(grid[2, 0])); step_rows(fig.add_subplot(grid[2, 1])); step_close(fig.add_subplot(grid[2, 2])); step_slide(fig.add_subplot(grid[2, 3]))
    fig.suptitle("SALISCENDI", fontsize=40, fontweight="bold", x=0.02, ha="left")
    fig.tight_layout(); fig.savefig(os.path.join(HERE, "instructions.png"), dpi=50, facecolor="white"); plt.close(fig)


if __name__ == "__main__":
    main()
