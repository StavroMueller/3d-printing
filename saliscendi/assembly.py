"""The canvas door in 3D, step by step: built face down on a bench, then stood up.

Run:  python3 -I saliscendi/assembly.py     (writes assembly.png beside this file)
The door's coordinates: x across, y up the door, z back from the front face.
"""
import os, sys
import numpy as np, trimesh, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from manifold3d import Manifold
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "corredo")]
import cell, door, kit, render, saliscendi as s

Z = door.REVEAL                                             # the lattice's front face, behind the frame's
WOOD, LATTICE, STEEL = np.array([0.76, 0.60, 0.40]), np.array([0.20, 0.20, 0.22]), np.array([0.72, 0.74, 0.77])
CANVAS, FILM = np.array([0.94, 0.92, 0.86]), np.array([0.80, 0.45, 0.16])
F = door.facts("tela")
(DOOR_W, DOOR_H), BETWEEN, ROWS = F["door_mm"], F["between_stiles_mm"], door.ROWS["tela"]
X0 = door.STILE + (BETWEEN - F["lattice_mm"][0]) / 2        # the lattice's left edge
MID_Y = door.BOTTOM_RAIL + door.CANVAS[1]


def block(x, y, z, at):
    return Manifold.cube([x, y, z]).translate(at)


def join(solids):
    return trimesh.util.concatenate([kit.to_mesh(solid) for solid in solids])


def stile(right):
    return block(door.STILE, DOOR_H, door.FRAME_DEEP, [DOOR_W - door.STILE if right else 0, 0, 0])


def rail(height, y):
    return block(BETWEEN, height, door.FRAME_DEEP, [door.STILE, y, 0])


def tiles(tile_rows):
    one = s.tile(2, 2)
    return [one.translate([X0 + c * 2 * cell.PITCH, F["row_line_mm"] + r * 2 * cell.PITCH, Z]) for r in range(tile_rows) for c in range(door.COLS // 2)]


def rods(count):
    length = F["cut_list_mm"]["1/4 in rods (%d)" % (ROWS // 2)]
    rod = Manifold.cylinder(length, 3.175, 3.175, 24).rotate([0, 90, 0])
    return [rod.translate([(DOOR_W - length) / 2, y, door.ROD_FROM_FRONT]) for y in F["rod_holes"]["heights_from_door_bottom_mm"][:count]]


def keys(tile_rows):
    """Bow-ties in the rear face, across every seam between the tiles laid so far."""
    key, z, p, placed = s.key().rotate([180, 0, 0]), Z + cell.DEPTH, cell.PITCH, []
    for r in range(tile_rows * 2):
        placed += [key.translate([X0 + c * 2 * p, F["row_line_mm"] + (r + .5) * p, z]) for c in range(1, door.COLS // 2)]
    for r in range(1, tile_rows):
        placed += [key.rotate([0, 0, 90]).translate([X0 + (c + .5) * p, F["row_line_mm"] + r * 2 * p + cell.SEAM_Y, z]) for c in range(door.COLS)]
    return placed


def slides(rng):
    """A mask and a slide in every cell, each mask turned so that neighbours lean together."""
    names, masks, films = list(s.OPENINGS), [], []
    for col in range(door.COLS):
        for row in range(ROWS):
            at = [X0 + (col + .5) * cell.PITCH, F["row_line_mm"] + row * cell.PITCH + cell.SEAT + cell.MOUNT / 2, Z + cell.LIP]
            masks.append(s.mask(names[(col // 2 + row // 2) % len(names)]).rotate([0, 0, 90 * ((col + row) % 4)]).translate(at))
            films.append(kit.slab(cell.MOUNT, cell.MOUNT, cell.MOUNT_T).translate([at[0], at[1], Z + cell.LIP + cell.MASK_T]))
    return masks, films


def scenes():
    frame1 = [rail(door.BOTTOM_RAIL, 0), stile(False), rail(door.MID_RAIL, MID_Y)]
    canvas = block(door.CANVAS[0], door.CANVAS[1], door.CANVAS_DEEP * door.CANVASES, [door.STILE, door.BOTTOM_RAIL, 0])
    whole = frame1 + [stile(True), rail(door.TOP_RAIL, DOOR_H - door.TOP_RAIL)]
    masks, films = slides(np.random.default_rng(3))
    wood = lambda parts: (join(parts), WOOD, 0.05)
    lattice = lambda n: (join(tiles(n) + keys(n)), LATTICE, 0.25)
    steel = lambda n: (join(rods(n)), STEEL, 0.5)
    cloth = (kit.to_mesh(canvas), CANVAS, 0.0)
    finished = [wood(whole), cloth, lattice(ROWS // 2), (join(masks), LATTICE * 0.7, 0.05), (join(films), FILM, 0.3)]
    return [
        ("1  Bottom rail, hinge stile, two canvases back to back, mid rail", [wood(frame1), cloth], False),
        ("2  Tiles go on their rods, a row at a time", [wood(frame1), cloth, lattice(2), steel(2)], False),
        ("3  Last rows, top rail, second stile, keys", [wood(whole), cloth, lattice(ROWS // 2), steel(ROWS // 2)], False),
        ("4  Stood up, front face: masks and slides go in from here", finished, "front"),
        ("5  Rear face: the film again, and the bow-tie keys", finished, "rear"),
    ]


def stand(mesh, face):
    """Tip the door up, bottom rail on the floor, and turn the named face toward the light."""
    m = mesh.copy(); m.apply_transform([[1, 0, 0, 0], [0, 0, 1, 0], [0, 1, 0, 0], [0, 0, 0, 1]]); m.invert()
    m.apply_transform(trimesh.transformations.rotation_matrix(np.radians(-60 if face == "front" else 120), [0, 0, 1]))
    return m


def close_up():
    """One tile's worth of the finished front: four slides behind their masks."""
    names = list(s.OPENINGS)
    tile, masks, films = s.tile(2, 2), [], []
    for i, (col, row) in enumerate(((0, 0), (1, 0), (0, 1), (1, 1))):
        at = [(col + .5) * cell.PITCH, row * cell.PITCH + cell.SEAT + cell.MOUNT / 2, cell.LIP]
        masks.append(s.mask(names[i]).rotate([0, 0, 90 * i]).translate(at))
        films.append(kit.slab(cell.MOUNT, cell.MOUNT, cell.MOUNT_T).translate([at[0], at[1], cell.LIP + cell.MASK_T]))
    return [(kit.to_mesh(tile), LATTICE, 0.25), (join(masks), LATTICE * 0.6, 0.05), (join(films), FILM, 0.3)]


def main():
    fig, axes = plt.subplots(2, 3, figsize=(27, 21))
    panels = scenes() + [("6  Close up: four cells, each mask a different shape", close_up(), "front")]
    for ax, (title, scene, face) in zip(axes.ravel(), panels):
        if face:
            picture = render.render([(stand(m, face), c, g) for m, c, g in scene], -128, 12, pixel=1.4 if len(scene) > 3 else 0.3)
        else:
            picture = render.render(scene, -118, 52, pixel=1.4)
        ax.imshow(picture); ax.axis("off"); ax.set_title(title, fontsize=17)
    fig.suptitle("Saliscendi, canvas layout: built face down (rear face up), then stood up", fontsize=22)
    fig.tight_layout(); fig.savefig(os.path.join(HERE, "assembly.png"), dpi=55, bbox_inches="tight", facecolor="white"); plt.close(fig)


if __name__ == "__main__":
    main()
