"""Specchio: the Saliscendi tile without masks. The slide stands in the middle of a thin lattice and shows on both faces.

Run:  python3 -I saliscendi/specchio.py     (writes specchio-*.stl, specchio.png and specchio-facts.json beside this file)
A cell is drawn as you face the door: x to the right, y up from the row line, z back from the front face (the print height).
The two faces cannot be exact mirrors: the front prints on the bed, so its bars can be square; anything that overlaps the
slide at the rear has to grow at 45 degrees. So the rear holds the slide with a sloped top bar and two side flares.
"""
import json, os, sys
import numpy as np, trimesh
from manifold3d import Manifold, OpType
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "corredo")]
import cell, door, kit, render
from saliscendi import ROD_HOLE, SEAM, groove, poly, prism, row

# --- What goes in: the bare slide mount -----------------------------------------------------------
MOUNT, STACK, WINDOW = cell.MOUNT, cell.MOUNT_T, cell.WINDOW

# --- The cell ---------------------------------------------------------------------------------
LIP = 3.0             # depth of the front bars
CHANNEL = 3.6         # the slide's 2.9 plus 0.7 to swing
LEDGE_Z = LIP + CHANNEL
SIDE_GAP = cell.SIDE_GAP
BACK_STOP = LEDGE_Z + SIDE_GAP
OPEN_W = MOUNT + 2 * SIDE_GAP
SEAT = 9.5            # the web a slide stands on: thick enough to carry the 1/4 in rod inside it
LIP_UP, CATCH, ROOM = 2.0, 2.0, 2.7   # lower front bar in front of the foot; upper bars in front of the head; lift room above the head
FLARE = 1.5           # how far each rear side flare reaches in front of the mount's edge
BEVEL = 1.0
PITCH_X = cell.PITCH
PITCH = SEAT + MOUNT + ROOM           # row pitch: 82.5
DEPTH = LEDGE_Z + ROOM + CATCH + 0.7  # the rear top bar slopes back 4.7 mm at 45 degrees, then a 0.7 mm land
SEAM_Y = SEAT / 2     # tiles meet in the middle of a web
SCOOP, SCOOP_BELOW = 22.0, 0.5        # fingernail notch under the slide's foot, from the front
ROD_Y, ROD_Z = (SEAT - SCOOP_BELOW) / 2, DEPTH / 2    # the rod: midway between the scoop above it and the cell below, 1.05 mm of plastic each way
TONGUE = 1.5          # a ridge under each tile sits in a groove on top of the tile below, so rows cannot hinge on their rods

LATTICE = door.Lattice(PITCH_X, PITCH, DEPTH, ROD_Y, ROD_Z, TONGUE - SEAM_Y, False, foot=TONGUE)


def section_yz():
    """The opening cut on a vertical plane, as (y, z) points."""
    low, high = SEAT + LIP_UP, SEAT + MOUNT - CATCH
    return [(low - BEVEL, 0), (low, BEVEL), (low, LIP), (SEAT, LIP), (SEAT, DEPTH - BEVEL), (SEAT - BEVEL, DEPTH),
            (high, DEPTH), (high, LEDGE_Z + PITCH - high), (PITCH, LEDGE_Z), (PITCH, LIP),
            (high + BEVEL, LIP), (high, LIP - BEVEL), (high, BEVEL), (high + BEVEL, 0)]


def section_xz():
    """The opening cut on a horizontal plane, as (x, z) points: open at the front, flared in behind the slide."""
    mid, w = PITCH_X / 2, OPEN_W / 2
    right = [(w + BEVEL / 2, 0), (w, BEVEL / 2), (w, LEDGE_Z), (w - FLARE, LEDGE_Z + FLARE), (w - FLARE, DEPTH - BEVEL), (w - FLARE + BEVEL, DEPTH)]
    return [(mid + x, z) for x, z in right] + [(mid - x, z) for x, z in reversed(right)]


def cell_void():
    void = prism(section_yz(), PITCH_X, "x") ^ prism(section_xz(), PITCH, "y")
    top = SEAT + LIP_UP
    scoop = kit.slab(SCOOP, LIP_UP + SCOOP_BELOW, LEDGE_Z, 1.0).translate([PITCH_X / 2, top - (LIP_UP + SCOOP_BELOW) / 2, 0])
    return void + scoop


def ridge(length, fit=0.0):
    """The tongue under a tile: a V along x, pointing down the door, centred in the depth."""
    half = TONGUE + fit
    return poly([(-half, 0.01), (half, 0.01), (0, -half)]).extrude(length).transform([[0, 0, 1, 0], [0, 1, 0, 0], [1, 0, 0, DEPTH / 2]])


def tile(cols, rows):
    w, h = cols * PITCH_X, rows * PITCH
    body = Manifold.cube([w - SEAM, h, DEPTH]).translate([0, SEAM_Y, 0]) + ridge(w - SEAM - 6).translate([3, SEAM_Y, 0])
    void = cell_void()
    cut = [void.translate([c * PITCH_X, r * PITCH, 0]) for c in range(cols) for r in range(rows)]
    lines = [groove(h, "y").translate([c * PITCH_X, SEAM_Y, 0]) for c in range(cols + 1)] + [groove(w, "x").translate([0, r * PITCH + SEAM_Y, 0]) for r in range(rows + 1)]
    cut += lines + [g.mirror([0, 0, 1]).translate([0, 0, DEPTH]) for g in lines]          # the same V lines on both faces
    cut += [Manifold.cylinder(w + 2, ROD_HOLE / 2, ROD_HOLE / 2, 48).rotate([0, 90, 0]).translate([-1, r * PITCH + ROD_Y, ROD_Z]) for r in range(1, rows)]
    cut.append(ridge(w + 2, fit=0.2).translate([-1, h + SEAM_Y, 0]))                       # the groove for the tile above
    return body - Manifold.batch_boolean(cut, OpType.Add)


def slide():
    """A mount with its film, for pictures: (mount, film)."""
    mount = kit.slab(MOUNT, MOUNT, STACK, 2.0) - kit.slab(WINDOW, WINDOW, STACK + 2, 1.0).translate([0, 0, -1])
    return mount, kit.slab(WINDOW, WINDOW, 0.4).translate([0, 0, STACK / 2 - 0.2])


def picture(path, one):
    """The tile from both faces with four slides in it."""
    mounts, films = [], []
    for c in (0, 1):
        for r in (0, 1):
            mount, film = slide()
            at = [(c + .5) * PITCH_X, r * PITCH + SEAT + MOUNT / 2, LIP + 0.3]
            mounts.append(mount.translate(at)); films.append(film.translate(at))
    flip = lambda m: m.rotate([0, 180, 0]).translate([2 * PITCH_X, 0, DEPTH])          # front face up
    to = lambda solids, turn: trimesh.util.concatenate([kit.to_mesh(turn(s)) for s in solids])
    scene = lambda turn: [(to([one], turn), np.array([0.2, 0.2, 0.22]), 0.25), (to(mounts, turn), np.array([0.82, 0.82, 0.8]), 0.1), (to(films, turn), np.array([0.8, 0.45, 0.16]), 0.3)]
    same = lambda m: m
    render.sheet(path, "Specchio: no masks, the slide seen from both faces (film drawn orange, mount grey)", [
        ("front face: bars above and below the slide", scene(flip), -62, 50),
        ("rear face: sloped bar above, flares at the sides", scene(same), -62, 50),
        ("empty tile, rear face up (as printed)", [(kit.to_mesh(one), np.array([0.2, 0.2, 0.22]), 0.25)], -62, 40)], columns=3, pixel=0.3)


def main():
    one = tile(2, 2)
    made = {"tile": one, "proof": row([tile(1, 2), tile(1, 1)])}                        # proof: slide fit, rod hole, tongue in groove
    facts = {"door": door.facts("tela", LATTICE), "parts": [kit.check_part("specchio-" + n, m) for n, m in made.items()]}
    for name, solid in made.items():
        b = solid.bounding_box()
        kit.to_mesh(solid.translate([-(b[0] + b[3]) / 2, -(b[1] + b[4]) / 2, -b[2]])).export(os.path.join(HERE, f"specchio-{name}.stl"))
    json.dump(facts, open(os.path.join(HERE, "specchio-facts.json"), "w"), indent=1)
    d = facts["door"]; print("door", d["door_mm"], "mm,", d["door_in"], "in;", d["tiles"], "tiles; rod holes", d["rod_holes"])
    picture(os.path.join(HERE, "specchio.png"), one)


if __name__ == "__main__":
    main()
