"""Saliscendi: printed lattice, masks and keys for a hinged screen of 6x6 slides.

Run:  python3 -I saliscendi/saliscendi.py     (writes the STLs, proof plates and facts.json beside this file)
Every part is modelled in print orientation, z = 0 on the bed. The front faces print on the bed.
"""
import json, os, sys
import numpy as np, trimesh
from manifold3d import CrossSection, JoinType, Manifold, OpType
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "corredo")]
import cell, door, kit                     # kit: the repo's shared print checks, kept with Corredo
from cell import DEPTH, MOUNT, PITCH

SEAM = 0.15                                # gap between neighbouring tiles, taken off the right-hand side only
SCOOP = 22.0                               # fingertip notch through the lower bar and the web, so a nail gets under the slide itself
SCOOP_BELOW = 1.5                          # how far the notch drops below the slide's foot
ROD_HOLE = 6.9                             # clearance for a 1/4 in (6.35 mm) rod
ROD_Z = 18.5
KEY_WAIST, KEY_WING, KEY_REACH, KEY_DEEP, KEY_FIT = 5.0, 9.0, 4.0, 5.0, 0.15
MASK = 70.0                                # masks run a hair under the slide so the slide sets the fit
MASK_BEVEL = 0.8
PANE_RIM, PANE_T, GEL_SEAT = 3.0, cell.MASK_T + cell.MOUNT_T, 0.4   # a gel pane is as thick as mask plus slide


def poly(points):
    """A closed outline as a cross-section, whichever way round its points were listed."""
    p = np.array(points, float)
    x, y = p[:, 0], p[:, 1]
    return CrossSection([p if np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)) > 0 else p[::-1]])


# --- Lattice ------------------------------------------------------------------------------------
def prism(points, length, axis):
    """Extrude an (along, z) profile along x or y."""
    if axis == "x":                        # profile is (y, z)
        return poly(points).extrude(length).transform([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0]])
    return poly(points).extrude(length).rotate([90, 0, 0]).translate([0, length, 0])


def cell_void():
    """What one slide needs removed: the opening is the overlap of its two profiles."""
    void = prism(cell.section_yz(), PITCH, "x") ^ prism(cell.section_xz(), PITCH, "y")
    top = cell.SEAT + cell.LIP_UP
    scoop = kit.slab(SCOOP, top + SCOOP_BELOW, cell.LEDGE_Z, 1.5).translate([PITCH / 2, (top - SCOOP_BELOW) / 2, 0])
    return void + scoop


def groove(length, along):
    """The V down the middle of a front bar. A seam lands in the same V, so it does not show."""
    vee = poly([(-0.9, -0.01), (0.9, -0.01), (0, 0.9)]).extrude(length)
    return vee.rotate([90, 0, 0]).translate([0, length, 0]) if along == "y" else vee.rotate([90, 0, 90])


def butterfly(fit=0.0):
    """The bow-tie that locks two tiles together from behind, centred on the seam."""
    r, n, w = KEY_REACH + fit, KEY_WAIST / 2 + fit, KEY_WING / 2 + fit
    return poly([(-r, -w), (0, -n), (r, -w), (r, w), (0, n), (-r, w)])


def tile(cols, rows):
    w, h = cols * PITCH, rows * PITCH
    body = Manifold.cube([w - SEAM, h, DEPTH]).translate([0, cell.SEAM_Y, 0])
    void = cell_void()
    slot = butterfly(KEY_FIT).extrude(KEY_DEEP + 0.3 + 1).translate([0, 0, DEPTH - KEY_DEEP - 0.3])
    cut = [void.translate([c * PITCH, r * PITCH, 0]) for c in range(cols) for r in range(-1, rows + 1)]   # neighbours too: their scoops reach over the seam
    cut += [groove(h, "y").translate([c * PITCH, 0, 0]) for c in range(cols + 1)]
    cut += [groove(w, "x").translate([0, r * PITCH + cell.SEAM_Y, 0]) for r in range(rows + 1)]
    cut += [g.mirror([0, 0, 1]).translate([0, 0, DEPTH]) for g in cut[-(cols + rows + 2):]]      # the same lines on the rear face
    cut += [slot.translate([x, (r + .5) * PITCH, 0]) for x in (0, w) for r in range(rows)]
    cut += [slot.rotate([0, 0, 90]).translate([(c + .5) * PITCH, y + cell.SEAM_Y, 0]) for y in (0, h) for c in range(cols)]
    cut += [Manifold.cylinder(w + 2, ROD_HOLE / 2, ROD_HOLE / 2, 48).rotate([0, 90, 0]).translate([-1, r * PITCH + door.ROD_Y, ROD_Z]) for r in range(1, rows)]
    return body - Manifold.batch_boolean(cut, OpType.Add)


def key():
    """Prints wide face down and goes in narrow end first: a slight wedge, pressed in until flush."""
    return Manifold.extrude(butterfly(), KEY_DEEP, scale_top=(0.95, 0.95))


# --- What stands in front of the light ------------------------------------------------------------
def opening(points):
    """A hole through a mask, flared 45 degrees toward the viewer (the bed)."""
    hole = poly(points)
    wide = hole.offset(MASK_BEVEL, JoinType.Miter, 4.0)
    flare = Manifold.batch_hull([wide.extrude(1).translate([0, 0, -1]), hole.extrude(0.01).translate([0, 0, MASK_BEVEL])])
    return flare + hole.extrude(20)


# Openings as corner points round the mask's centre. The leaning ones crop the picture by at most 5 mm a side.
OPENINGS = {
    "quadra": [(-26.8, -26.8), (26.8, -26.8), (26.8, 26.8), (-26.8, 26.8)],
    "pende-a": [(-26.8, -26.8), (26.8, -23.0), (24.2, 26.8), (-22.6, 24.4)],
    "pende-b": [(-22.4, -26.8), (26.8, -26.8), (22.2, 23.0), (-26.8, 26.8)],
    "pende-c": [(-26.8, -22.0), (23.4, -26.8), (26.8, 26.8), (-24.6, 22.4)],
}


def blank():
    return kit.slab(MASK, MASK, cell.MASK_T, 1.0)


def mask(name):
    return blank() - opening(OPENINGS[name])


def pane(lines):
    """A gel pane: tracery the full depth of mask plus slide, with a shallow seat behind for a 63 mm square of gel.

    No slide goes in it. The gel is held in its seat by a dab of glue or tape at two corners.
    """
    face = kit.rounded_rect(58, 58, 0.5)
    seat = kit.slab(MASK - 2 * PANE_RIM, MASK - 2 * PANE_RIM, 1, 0.5).translate([0, 0, PANE_T - GEL_SEAT])
    return kit.slab(MASK, MASK, PANE_T, 1.0) - seat - (face - lines).extrude(PANE_T + 1).translate([0, 0, -0.5])


def came(points, width=3.2):
    """A lead line through a list of points."""
    line = CrossSection()
    for a, b in zip(points, points[1:]):
        a, b = np.array(a, float), np.array(b, float)
        n = np.array([-(b - a)[1], (b - a)[0]]) / np.linalg.norm(b - a) * width / 2
        line += poly([a - n, b - n, b + n, a + n]) + CrossSection.circle(width / 2, 24).translate(b)
    return line


def arc(radius, cx=-PITCH / 2, cy=-PITCH / 2):
    """Centred on the cell's corner, so four turned panes close into a circle across the lattice."""
    return came([(cx + radius * np.cos(t), cy + radius * np.sin(t)) for t in np.linspace(-0.2, np.pi / 2 + 0.2, 40)])


PANES = {
    "arco": arc(PITCH / 2) + arc(PITCH * 0.86),
    "raggio": came([(-40, -40), (40, 40)]) + came([(-40, -40), (40, 0)]) + came([(-40, -40), (0, 40)]),
}


def blind():
    """For a cell with nothing in it: closed, as thick as mask plus slide, with a square drawn on both faces."""
    square = kit.rounded_rect(50, 50, 0.5)
    line = (square - square.offset(-1.6)).extrude(0.8)
    return kit.slab(MASK, MASK, PANE_T, 1.0) - line.translate([0, 0, PANE_T - 0.8]) - line.translate([0, 0, -0.01]).scale([1, 1, 0.5])


# --- Output ------------------------------------------------------------------------------------
def parts():
    made = {"tile": tile(2, 2), "key": key(), "cieco": blind()}
    made.update({f"mask-{n}": mask(n) for n in OPENINGS})
    made.update({f"pane-{n}": pane(lines) for n, lines in PANES.items()})
    return made


def row(solids, gap=5):
    """Lay parts side by side along x, each standing on the bed from y = 0."""
    out, x = Manifold(), 0
    for s in solids:
        b = s.bounding_box()
        out += s.translate([x - b[0], -b[1], 0]); x += b[3] - b[0] + gap
    return out


def plates(p):
    """The two proof plates: everything that has to fit something else."""
    tower, single = tile(1, 2), tile(1, 1)
    keys = row([p["key"]] * 3).rotate([0, 0, 90])
    lattice = row([tower, single, keys])
    lattice += row([p["mask-quadra"]]).translate([PITCH + 5, PITCH + 5, 0])
    fronts = row([p["mask-pende-a"], p["pane-arco"]]) + row([p["cieco"]]).translate([0, MASK + 5, 0])
    return {"proof-1-lattice": lattice, "proof-2-fronts": fronts}


def export(name, solid):
    b = solid.bounding_box()
    kit.to_mesh(solid.translate([-(b[0] + b[3]) / 2, -(b[1] + b[4]) / 2, -b[2]])).export(os.path.join(HERE, f"saliscendi-{name}.stl"))


def main():
    made = parts(); everything = {**made, **plates(made)}
    facts = {"doors": {name: door.facts(name) for name in door.ROWS}, "parts": [kit.check_part(n, s) for n, s in everything.items()]}
    for name, solid in everything.items():
        export(name, solid)
    json.dump(facts, open(os.path.join(HERE, "facts.json"), "w"), indent=1)
    for name, d in facts["doors"].items():
        print(name, d["cells"], "cells,", d["tiles"], "tiles,", d["keys"], "keys, door", d["door_mm"], "mm,", d["door_in"], "in")


if __name__ == "__main__":
    main()
