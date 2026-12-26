"""Shared by the branches in rami/: paths, small solids, the print and swing checks, and the pictures.

Nothing here holds a dimension of the slide, the cell or the frame: those come from cell.py, specchio.py and door.py.
A tile is drawn as Specchio draws it: x to the right, y up the door, z back from the face that prints on the bed.
"""
import os, sys
import numpy as np, trimesh, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import PathPatch, Rectangle
from matplotlib.path import Path
from manifold3d import Manifold

HERE = os.path.dirname(os.path.abspath(__file__))
SALISCENDI = os.path.dirname(HERE)
sys.path[:0] = [SALISCENDI, os.path.join(os.path.dirname(SALISCENDI), "corredo")]
import door, kit, render, specchio, swing

# --- Colours for the pictures only; nothing in a design depends on them ---------------------------
WOOD = np.array([0.36, 0.19, 0.08])       # the frame and dowels: brown stain under amber shellac
PRINT = np.array([0.20, 0.12, 0.07])      # dark wood-fill PLA
MOUNT = np.array([0.80, 0.80, 0.78])      # slide mount
FILM = np.array([0.80, 0.45, 0.16])       # the picture
CANVAS = np.array([0.90, 0.87, 0.79])
LIGHT = np.array([1.00, 0.97, 0.86])      # bare daylight through an opening

FIELD_W = door.COLS * specchio.PITCH_X    # the lattice is always ten Specchio cells wide: 760


# --- Small solids ---------------------------------------------------------------------------------
def flared_xz(depth, mid=specchio.PITCH_X / 2):
    """Specchio's horizontal section for a lattice of another depth: open at the front, flared in behind the slide."""
    w, b, f = specchio.OPEN_W / 2, specchio.BEVEL, specchio.FLARE
    right = [(w + b / 2, 0), (w, b / 2), (w, specchio.LEDGE_Z), (w - f, specchio.LEDGE_Z + f), (w - f, depth - b), (w - f + b, depth)]
    return [(mid + x, z) for x, z in right] + [(mid - x, z) for x, z in reversed(right)]


def window(cx, cy, wide, tall, depth, bevel=0.6):
    """A rectangular piercing right through a tile, with a 45 degree edge on both faces."""
    def ring(grow, z):
        return [(cx + sx * (wide / 2 + grow), cy + sy * (tall / 2 + grow), z) for sx in (-1, 1) for sy in (-1, 1)]
    return Manifold.hull_points(ring(bevel, -0.01) + ring(0, bevel) + ring(0, depth - bevel) + ring(bevel, depth + 0.01))


def frustum(side0, side1, z0, z1):
    """A square block that tapers from side0 at z0 to side1 at z1, centred on the z axis."""
    return Manifold.hull_points([(sx * s / 2, sy * s / 2, z) for s, z in ((side0, z0), (side1, z1)) for sx in (-1, 1) for sy in (-1, 1)])


def slides(centres, z):
    """Mounts and films for the pictures, at (x, y) centres, their front face at z."""
    mount, film = specchio.slide()
    return [mount.translate([x, y, z]) for x, y in centres], [film.translate([x, y, z]) for x, y in centres]


# --- Checks ---------------------------------------------------------------------------------------
def export(name, solid):
    """Write one part's STL beside the branches, centred on the bed, and print its line of facts."""
    b = solid.bounding_box()
    kit.to_mesh(solid.translate([-(b[0] + b[3]) / 2, -(b[1] + b[4]) / 2, -b[2]])).export(os.path.join(HERE, name + ".stl"))
    return kit.check_part(name, solid, "PETG")


def swing_report(module):
    """swing.py's three cases for a cell module; prints and returns the lines."""
    lines = []
    for label, h, t in (("as measured", module.MOUNT, module.STACK), ("0.3 mm taller", module.MOUNT + 0.3, module.STACK), ("0.4 mm thicker", module.MOUNT, module.STACK + 0.4)):
        lift = swing.lift_to_escape(h, t, module)
        lines.append(f"{label:15s} {h:.1f} x {t:.1f}: " + ("DOES NOT GO IN" if lift is None else f"goes in; {lift:.2f} mm of lift needed to come out"))
        print("swing", module.__name__.split(".")[-1], lines[-1])
    return lines


def frame(field_tall, top_rail=door.TOP_RAIL):
    """The door round a lattice of this height, from door.py's stock sections."""
    between = max(FIELD_W, door.CANVAS[0])
    field_from = door.BOTTOM_RAIL + door.CANVAS[1] + door.MID_RAIL
    tall = field_from + field_tall + top_rail
    return {"between": between, "field_from": field_from, "field_tall": field_tall, "top_rail": top_rail,
            "door_mm": [between + 2 * door.STILE, round(tall, 1)], "door_in": [round((between + 2 * door.STILE) / 25.4, 1), round(tall / 25.4, 1)]}


# --- Pictures -------------------------------------------------------------------------------------
def _patch(cross_section, colour, dx=0.0, dy=0.0, flip_about=None, zorder=1):
    """A cross-section as one matplotlib patch, holes kept. flip_about mirrors x, for a rear view."""
    verts, codes = [], []
    for ring in cross_section.to_polygons():
        ring = np.asarray(ring, float)
        if flip_about is not None:
            ring = np.column_stack([flip_about - ring[:, 0], ring[:, 1]])[::-1]
        ring = np.vstack([ring, ring[:1]]) + [dx, dy]
        verts += list(ring); codes += [Path.MOVETO] + [Path.LINETO] * (len(ring) - 2) + [Path.CLOSEPOLY]
    return PathPatch(Path(verts, codes), facecolor=colour, edgecolor="none", zorder=zorder)


def layers(tile, plane_z, rear=False):
    """What a viewer sees of a tile: (everything, the part nearer than the slide). plane_z: the slide's near face."""
    big = Manifold.cube([2000, 2000, 100]).translate([-1000, -1000, 0])
    near = tile ^ (big.translate([0, 0, plane_z + specchio.STACK]) if rear else big.translate([0, 0, plane_z - 100]))
    return tile.project(), near.project()


def draw_field(ax, placed, mounts, rear=False, extra=(), origin=(0.0, 0.0)):
    """Draw a lattice face with its bottom left corner at origin. placed: (everything, near, x, y) per tile and mounts:
    slide centres, both measured in the field as seen from the front. extra(x0, y0): patches drawn last (wood on that face).
    A rear view is mirrored left to right."""
    x0, y0 = origin
    place = lambda cs, colour, x, y, z: _patch(cs, colour, x0 + (0.0 if rear else x), y0 + y, FIELD_W - x if rear else None, z)
    for everything, _, x, y in placed:
        ax.add_patch(place(everything, PRINT * 0.8, x, y, 2))
    m, w = specchio.MOUNT, specchio.WINDOW
    for x, y in mounts:
        x = x0 + (FIELD_W - x if rear else x)
        ax.add_patch(Rectangle((x - m / 2, y0 + y - m / 2), m, m, facecolor=MOUNT, edgecolor="none", zorder=3))
        ax.add_patch(Rectangle((x - w / 2, y0 + y - w / 2), w, w, facecolor=FILM, edgecolor="none", zorder=4))
    for _, near, x, y in placed:
        ax.add_patch(place(near, PRINT, x, y, 5))
    for p in extra:
        ax.add_patch(p)


def draw_door(ax, fr, field, rear=False):
    """The whole door face. field(ax) draws the lattice with its origin at the field's bottom left corner."""
    w, h = fr["door_mm"]
    s, between = door.STILE, fr["between"]
    for x in (0, w - s):
        ax.add_patch(Rectangle((x, 0), s, h, facecolor=WOOD, edgecolor="k", linewidth=0.4, zorder=8))
    rails = [(0, door.BOTTOM_RAIL), (door.BOTTOM_RAIL + door.CANVAS[1], door.MID_RAIL), (h - fr["top_rail"], fr["top_rail"])]
    for y, tall in rails:
        ax.add_patch(Rectangle((s, y), between, tall, facecolor=WOOD, edgecolor="k", linewidth=0.4, zorder=8))
    ax.add_patch(Rectangle((s, door.BOTTOM_RAIL), between, door.CANVAS[1], facecolor=CANVAS, edgecolor="none", zorder=1))
    ax.add_patch(Rectangle((s, fr["field_from"]), between, fr["field_tall"], facecolor=LIGHT, edgecolor="none", zorder=0))
    field(ax, s + (between - FIELD_W) / 2, fr["field_from"])
    ax.set_xlim(-30, w + 30); ax.set_ylim(-30, h + 30); ax.set_aspect("equal"); ax.axis("off")


def shot(tile, mounts, films, wood=(), front_up=False, depth=0.0, wide=0.0, azimuth=-62, elevation=50, pixel=0.3):
    """One rendered close view. front_up turns the bed face to the camera."""
    turn = (lambda m: m.rotate([0, 180, 0]).translate([wide, 0, depth])) if front_up else (lambda m: m)
    mesh = lambda solids: trimesh.util.concatenate([kit.to_mesh(turn(s)) for s in solids])
    scene = [(mesh([tile]), PRINT * 1.25, 0.3)]
    scene += [(mesh(group), colour, gloss) for group, colour, gloss in ((mounts, MOUNT, 0.1), (films, FILM, 0.3), (list(wood), WOOD * 1.3, 0.35)) if group]
    return render.render(scene, azimuth, elevation, pixel)


def sheet(path, title, panels):
    """One PNG. panels: (label, kind, thing): kind 'draw' calls thing(ax); kind 'image' shows an array. The first panel is the tall door."""
    fig = plt.figure(figsize=(30, 17))
    grid = fig.add_gridspec(2, 4, width_ratios=[1.0, 1.35, 1.35, 1.35])
    spots = [grid[:, 0], grid[0, 1], grid[1, 1], grid[0, 2], grid[1, 2], grid[0, 3], grid[1, 3]]
    for spot, (label, kind, thing) in zip(spots, panels):
        ax = fig.add_subplot(spot); ax.axis("off"); ax.set_title(label, fontsize=17)
        thing(ax) if kind == "draw" else ax.imshow(thing)
    fig.suptitle(title, fontsize=25); fig.tight_layout()
    fig.savefig(path, dpi=55, bbox_inches="tight", facecolor="white"); plt.close(fig)
