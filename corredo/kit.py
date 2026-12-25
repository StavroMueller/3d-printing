"""Shared ground truth for every Corredo concept: the printer, the gear, and the print checks.

Concept files import this, never redefine a dimension. Units are millimetres.
Each concept models parts in PRINT orientation (z = 0 on the bed) and places them with `.translate/.rotate`.
"""
import json, os
import numpy as np, trimesh
from manifold3d import Manifold, CrossSection, JoinType

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)

# --- Printer: Creality Ender 3 V2, see ender3v2/README.md -------------------------------------
BED = (220.0, 220.0, 250.0)
USABLE = (210.0, 210.0, 240.0)   # skirt, clips and the purge line eat the edges
NOZZLE, LAYER = 0.6, 0.2
WALL = 1.8                        # three 0.6 mm perimeters: the thinnest structural PETG wall
FLOOR = 1.2
FIT = 0.5                         # clearance per side round a hard device in a PETG pocket
TPU_GRIP = -0.3                   # TPU pockets run undersize and squeeze
MAX_OVERHANG_DEG = 50.0           # from vertical; steeper than this needs support
MAX_BRIDGE = 25.0
TEARDROP_HOLES = False            # True: small holes that print with a horizontal axis get a 45 degree teardrop roof; False: they are plain circles
DENSITY = {"PETG": 1.27, "TPU": 1.21}   # g/cm3

DEVICES = {k: v for k, v in json.load(open(os.path.join(HERE, "devices.json"))).items() if not k.startswith("_")}


def size(name):
    """(x, y, z) envelope of a device as it lies flat on a desk."""
    return tuple(DEVICES[name]["size"])


# --- Geometry helpers ---------------------------------------------------------------------------
def rounded_rect(x, y, r, segments=48):
    r = min(r, x / 2 - 0.01, y / 2 - 0.01)
    return CrossSection.square([x - 2 * r, y - 2 * r], center=True).offset(r, JoinType.Round, 2.0, segments)


def slab(x, y, z, r=0.0):
    """Rounded-corner block, centred in x/y, standing on z = 0."""
    if r <= 0:
        return Manifold.cube([x, y, z]).translate([-x / 2, -y / 2, 0])
    return Manifold.extrude(rounded_rect(x, y, r), z)


def _solid(x, y, z, shape, r):
    if shape == "sphere":
        return Manifold.sphere(x / 2, 96).translate([0, 0, x / 2])
    if shape == "disc":
        return Manifold.cylinder(z, x / 2, x / 2, 96)
    return slab(x, y, z, r)


def pocket(name, depth=None, fit=FIT):
    """Cutter for a device lying flat: its shape grown by `fit` all round, `depth` tall (default: full height)."""
    x, y, z = size(name)
    d = DEVICES[name]
    cutter = _solid(x + 2 * fit, y + 2 * fit, z + 2 * fit, d.get("shape"), d.get("corner_radius", 2.0) + fit).translate([0, 0, -fit])
    return cutter if depth is None else cutter ^ slab(x + 4 * fit + 2, y + 4 * fit + 2, depth)


def ghost(name):
    """The device itself, for renders and clash checks. Centred in x/y, on z = 0."""
    x, y, z = size(name)
    d = DEVICES[name]
    return _solid(x, y, z, d.get("shape"), d.get("corner_radius", 2.0))


def to_mesh(manifold):
    m = manifold.to_mesh()
    return trimesh.Trimesh(vertices=np.asarray(m.vert_properties)[:, :3], faces=np.asarray(m.tri_verts), process=False)


# --- Print checks -----------------------------------------------------------------------------
def check_part(label, manifold, material="PETG"):
    """Print one line of facts about a part in its print orientation and return them. Fails loudly on a bad mesh."""
    assert manifold.status().name == "NoError" and manifold.volume() > 0, "%s is not a valid solid" % label
    mesh = to_mesh(manifold)
    lo, hi = mesh.bounds
    ex = hi - lo
    fits = bool(ex[0] <= USABLE[0] and ex[1] <= USABLE[1] and ex[2] <= USABLE[2])
    steep = mesh.face_normals[:, 2] < -np.sin(np.radians(MAX_OVERHANG_DEG))
    on_bed = mesh.triangles_center[:, 2] < lo[2] + 0.05
    overhang = float(mesh.area_faces[steep & ~on_bed].sum())
    facts = {"part": label, "material": material, "extents": [round(float(v), 1) for v in ex], "fits_bed": fits,
             "on_bed_z0": bool(abs(lo[2]) < 0.05), "bed_contact_mm2": round(float(mesh.area_faces[steep & on_bed].sum())),
             "unsupported_overhang_mm2": round(overhang), "solid_cm3": round(manifold.volume() / 1000, 1),
             "solid_grams": round(manifold.volume() / 1000 * DENSITY[material]), "pieces": len(manifold.decompose())}
    print("%-22s %-4s %6.1f x %6.1f x %5.1f  bed:%-5s  overhang %6d mm2  %5.1f cm3  <= %4d g solid  pieces %d" % (
        label, material, ex[0], ex[1], ex[2], "OK" if fits else "TOO BIG", overhang, facts["solid_cm3"], facts["solid_grams"], facts["pieces"]))
    return facts


def clash(a, b):
    """Volume two solids share, mm3. Use it to prove devices seat and moving parts clear."""
    return (a ^ b).volume()
