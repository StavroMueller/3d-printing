"""Pictures of Saliscendi: the tile in 3D, the door against the light, and the two sections that explain the fit.

Run:  python3 -I saliscendi/sheet.py     (writes saliscendi.png and door.png beside this file)
"""
import os, sys
import numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Rectangle
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "corredo")]
import cell, door, kit, render, saliscendi as s
from cell import PITCH

PLASTIC, FILM, WOOD = "#16130f", "#c9772e", "#b98d5a"
GELS = ["#a8261c", "#1f4e8c", "#2f7d4f", "#d8a520", "#6b2d7a"]


def light_through(name):
    """The shapes light gets through for a mask or pane, as point lists round the cell's centre."""
    if name in s.OPENINGS:
        return [np.array(s.OPENINGS[name])]
    return (kit.rounded_rect(58, 58, 0.5) - s.PANES[name]).to_polygons()


def turned(points, quarter_turns):
    c, n = np.cos(quarter_turns * np.pi / 2), np.sin(quarter_turns * np.pi / 2)
    return points @ np.array([[c, n], [-n, c]])


def draw_door(ax, layout, rng):
    """The door as it stands against a window: slides behind masks, gel panes where there is no slide."""
    f = door.facts(layout); (w, h), (dw, dh), y0 = f["lattice_mm"], f["door_mm"], f["lattice_from_mm"]
    rows, x0 = door.ROWS[layout], (dw - w) / 2
    ax.add_patch(Rectangle((0, 0), dw, dh, fc=WOOD, ec="none"))
    ax.add_patch(Rectangle((x0, y0), w, h, fc=PLASTIC, ec="none"))
    if f["canvas_mm"]:
        ax.add_patch(Rectangle((door.STILE, door.BOTTOM_RAIL), *f["canvas_mm"], fc="#efe9dc", ec="none"))
        ax.text(dw / 2, door.BOTTOM_RAIL + f["canvas_mm"][1] / 2, "30 x 40 in canvas", ha="center", fontsize=11, color="#8a8172")
    ax.set_title("%s: %d slides, %d tiles\n%d x %d mm (%.1f x %.1f in)" % (layout, f["cells"], f["tiles"], *f["door_mm"], *f["door_in"]), fontsize=12)
    for col in range(door.COLS):
        for row in range(rows):
            centre = np.array([x0 + (col + .5) * PITCH, y0 + row * PITCH + cell.SEAT + cell.MOUNT / 2])
            ring = np.hypot(col - 4.5, row - (rows - 7.5))          # a rose of arcs high in the door, rays along the foot
            if rows > 8 and 2.2 < ring < 3.6:
                name, colour = "arco", GELS[1]
                turn = {(True, True): 2, (False, True): 3, (False, False): 0, (True, False): 1}[(col > 4, row > rows - 7.5)]
            elif row < (2 if rows > 8 else 1):
                name, turn, colour = "raggio", 0 if col > 4 else 1, GELS[0]
            else:
                name, turn, colour = rng.choice(list(s.OPENINGS)), rng.integers(4), FILM
            for shape in light_through(name):
                shade = 0.55 + 0.45 * rng.random() if colour == FILM else 1.0
                ax.add_patch(Polygon(turned(shape, turn) + centre, fc=colour, ec="none", alpha=shade))
    ax.set_xlim(-40, 860); ax.set_ylim(-40, 1840); ax.set_aspect("equal"); ax.axis("off")


def draw_section(ax, outline, stack_at, title, across):
    """One cell cut through, with the slide stack in place. `across` is the axis label."""
    ax.add_patch(Rectangle((-8, 0), PITCH + 16, cell.DEPTH, fc="#8a63c9", ec="none"))
    ax.add_patch(Polygon(outline, fc="white", ec="none"))
    z = cell.LIP + 0.05
    for thick, colour, label in ((cell.MASK_T, PLASTIC, "mask"), (cell.MOUNT_T, "#9aa0a6", "slide mount"), (cell.DIFFUSER_T, "#5fb0e8", "frosted film")):
        ax.add_patch(Rectangle((stack_at, z), cell.MOUNT, thick, fc=colour, ec="none", label=label)); z += thick
    ax.set_xlim(-8, PITCH + 8); ax.set_ylim(cell.DEPTH + 2, -2); ax.set_aspect("equal")
    ax.set_xlabel(across); ax.set_ylabel("mm back from the front face"); ax.set_title(title, fontsize=13); ax.legend(loc="lower center", ncol=3, fontsize=8)


def main():
    parts = s.parts()
    tile = kit.to_mesh(parts["tile"])
    back = tile.copy(); back.apply_transform([[1, 0, 0, 0], [0, -1, 0, 152], [0, 0, -1, 24], [0, 0, 0, 1]])
    bits = s.row([parts["mask-quadra"], parts["mask-pende-a"], parts["pane-arco"], parts["pane-raggio"], parts["cieco"], parts["key"]], gap=8)
    colour = render.PETG
    render.sheet(os.path.join(HERE, "saliscendi.png"), "Saliscendi: one 2 x 2 tile, and what goes in it (as printed, viewer's face down)", [
        ("tile, rear face up (as printed)", [(tile, colour, 0.25)], -60, 40),
        ("tile, front face up", [(back, colour, 0.25)], -60, 40),
        ("square mask, leaning mask, two gel panes, blind, key", [(kit.to_mesh(bits), colour, 0.25)], -75, 50)], columns=3, pixel=0.3)

    fig = plt.figure(figsize=(20, 12)); grid = fig.add_gridspec(2, 3, width_ratios=[1, 1, 1.9])
    for i, layout in enumerate(door.ROWS):
        draw_door(fig.add_subplot(grid[:, i]), layout, np.random.default_rng(7))
    draw_section(fig.add_subplot(grid[0, 2]), cell.section_yz(), cell.SEAT, "Cut top to bottom: the slide stands on the web, behind the lower bar, under the upper bar", "mm up from the row line (up is to the right)")
    draw_section(fig.add_subplot(grid[1, 2]), cell.section_xz(), (PITCH - cell.MOUNT) / 2, "Cut side to side: no lips at the sides; the flares behind stop the slide", "mm across one cell")
    fig.tight_layout(); fig.savefig(os.path.join(HERE, "door.png"), dpi=75, facecolor="white"); plt.close(fig)


if __name__ == "__main__":
    main()
