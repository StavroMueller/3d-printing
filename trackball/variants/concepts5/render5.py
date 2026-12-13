"""Pictures of the derivation result and of the built parts, with ball, board and bearings in place.

  python3 -I render5.py          -> derive5-result.png (raw density field) and, if built, ossatura/ossatura.png
"""
import os, sys, numpy as np, scipy.ndimage as ndi
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common5 import *
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from skimage import measure as sk_measure

LIGHT = np.array([0.35, -0.45, 0.82])
COLOURS = {"limb": (0.86, 0.55, 0.25), "forced": (0.62, 0.66, 0.72), "bottom": (0.45, 0.50, 0.58), "key": (0.35, 0.65, 0.45), "ball": (0.75, 0.2, 0.25), "bearing": (0.2, 0.2, 0.25), "board": (0.1, 0.45, 0.2)}


def surface(mask, origin, step, smooth=0.7):
    field = ndi.gaussian_filter(np.pad(mask.astype(np.float32), 2), smooth)
    if field.max() < 0.5:
        return None
    vertices, faces, _, _ = sk_measure.marching_cubes(field, 0.5, spacing=(step,) * 3)
    return vertices + np.asarray(origin) - 2.5 * step, faces


class Scene:
    """Collects shaded triangles and draws them as one depth-sorted collection."""

    def __init__(self):
        self.triangles, self.colours = [], []

    def mesh(self, vertices, faces, colour, alpha=1.0):
        triangles = vertices[faces]
        normals = np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])
        normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-12)
        shade = 0.35 + 0.65 * np.clip(np.abs(normals @ LIGHT), 0, 1)
        self.triangles.append(triangles); self.colours.append(np.column_stack([np.outer(shade, colour), np.full(len(shade), alpha)]))

    def solid(self, solid, colour, alpha=1.0):
        mesh = solid.to_mesh()
        self.mesh(np.asarray(mesh.vert_properties[:, :3], np.float64), np.asarray(mesh.tri_verts), colour, alpha)

    def draw(self, ax):
        ax.add_collection3d(Poly3DCollection(np.concatenate(self.triangles), facecolors=np.concatenate(self.colours), edgecolors="none"))


def hardware(scene, with_board=True):
    scene.solid(Manifold.sphere(BALL_RADIUS, 48).translate([0, 0, BALL_CENTRE_Z]), COLOURS["ball"], 0.22)
    for azimuth, elevation in BEARINGS:
        unit_body = axis_cylinder(BODY_HOLE_RADIUS - 0.15, SEAT_DISTANCE, SEAT_DISTANCE + BODY_HOLE_DEPTH - 0.3) + axis_cylinder(FLANGE_BORE_RADIUS - 0.15, SEAT_DISTANCE - FLANGE_BORE_DEPTH, SEAT_DISTANCE) + Manifold.sphere(4.0, 24).translate([0, 0, BALL_RADIUS + 4.0])
        scene.solid(along_bearing_axis(unit_body, azimuth, elevation), COLOURS["bearing"])
    if with_board:
        pocket_plan, _, _ = tray_plans()
        scene.solid(Manifold.extrude(pocket_plan.offset(-0.4, JoinType.Round, 2.0, 16), 1.6).translate([0, 0, PARTING_Z - 1.6]), COLOURS["board"], 0.9)


def frame(ax, elevation, azimuth, title):
    ax.set_xlim(-42, 42); ax.set_ylim(-42, 42); ax.set_zlim(-30, 54)
    ax.set_box_aspect((1, 1, 1)); ax.view_init(elevation, azimuth); ax.set_axis_off(); ax.set_title(title, fontsize=11)


def plan_overlays(ax):
    t = np.linspace(0, 2 * np.pi, 200)
    ax.plot(BALL_RADIUS * np.cos(t), BALL_RADIUS * np.sin(t), color=COLOURS["ball"], lw=1.2)
    pocket_plan, _, _ = tray_plans()
    for polygon in pocket_plan.to_polygons():
        p = np.asarray(polygon); ax.plot(np.r_[p[:, 0], p[0, 0]], np.r_[p[:, 1], p[0, 1]], color=COLOURS["board"], lw=1.0)
    for azimuth, elevation in BEARINGS:
        out = bearing_axes(azimuth, elevation)[0]
        a, b = out * BALL_RADIUS, out * (SEAT_DISTANCE + BODY_HOLE_DEPTH)
        ax.plot([a[0], b[0]], [a[1], b[1]], color="k", lw=3, solid_capstyle="round")
    for sx, sy in screw_points():
        ax.plot(sx, sy, "k+", ms=10)
    for fx, fy in FEET:
        ax.add_patch(plt.Circle((fx, fy), FOOT_RADIUS, fill=False, ls=":", color="k"))
    key = load(KEY_STL)
    for polygon in key.project().to_polygons():
        p = np.asarray(polygon); ax.plot(np.r_[p[:, 0], p[0, 0]], np.r_[p[:, 1], p[0, 1]], color=COLOURS["key"], lw=1.0)
    ax.set_aspect("equal"); ax.set_xlim(-42, 44); ax.set_ylim(-38, 38)


def raw_picture():
    result = np.load(OUT5 + "/derive5-result.npz")
    xs, ys, zs, nzb = result["xs"], result["ys"], result["zs"], int(result["nz_bottom"])
    density, design, forced = result["density"], result["design"], result["forced"]
    limb = design & (density > 0.5)
    step = float(result["voxel"])
    origin = np.array([xs[0], ys[0], zs[0]])
    extent = [xs[0] - step / 2, xs[-1] + step / 2, ys[0] - step / 2, ys[-1] + step / 2]
    fig = plt.figure(figsize=(21, 14))
    ax = fig.add_subplot(2, 3, 1)
    ax.imshow((density * design)[:, :, nzb:].max(axis=2).T, origin="lower", extent=extent, cmap="Oranges", vmin=0, vmax=1)
    ax.contour(xs, ys, forced[:, :, nzb:].any(axis=2).T.astype(float), [0.5], colors="grey", linewidths=1)
    plan_overlays(ax); ax.set_title("TOP part, plan: density the optimiser kept (orange), required solids (grey outline)")
    ax = fig.add_subplot(2, 3, 2)
    ax.imshow((density * design)[:, :, :nzb].mean(axis=2).T, origin="lower", extent=extent, cmap="Blues", vmin=0, vmax=1)
    ax.contour(xs, ys, forced[:, :, :nzb].any(axis=2).T.astype(float), [0.5], colors="grey", linewidths=1)
    plan_overlays(ax); ax.set_title("BOTTOM part, plan: density kept (blue), board floor / wall / feet (grey outline)")
    ax = fig.add_subplot(2, 3, 3)
    energy = result["strain_energy"]
    ax.imshow(np.log10(np.maximum(energy.max(axis=2).T, 1e-12)), origin="lower", extent=extent, cmap="magma", vmin=-9, vmax=-5)
    plan_overlays(ax); ax.set_title("strain energy density, all load cases, log scale (where the material works)")
    for index, (view_elevation, view_azimuth, title) in enumerate(((28, -62, "raw result from the hand side"), (28, 118, "raw result from behind"), (88, -90, "raw result from above"))):
        ax = fig.add_subplot(2, 3, 4 + index, projection="3d")
        scene = Scene()
        for mask, colour in ((limb & (np.arange(len(zs)) >= nzb)[None, None, :], COLOURS["limb"]), (forced & (np.arange(len(zs)) >= nzb)[None, None, :], COLOURS["forced"]), ((limb | forced) & (np.arange(len(zs)) < nzb)[None, None, :], COLOURS["bottom"])):
            made = surface(mask, origin, step)
            if made:
                scene.mesh(made[0], made[1], colour)
        hardware(scene, with_board=False)
        scene.draw(ax)
        frame(ax, view_elevation, view_azimuth, title + "  (orange: derived limbs, grey: required solids, slate: bottom)")
    fig.suptitle("derive5: density field at volume fraction %.2f, filter radius %.1f voxels of %.2f mm | ball, bearings, board pocket, screws (+), feet (dotted) shown" % (float(result["volume_fraction"]), float(result["filter_radius"]), step), fontsize=13)
    plt.tight_layout(); plt.savefig(OUT5 + "/derive5-result.png", dpi=70); plt.close(fig)
    print("wrote derive5-result.png")


def built_picture():
    folder = OUT5 + "/" + NAME
    if not os.path.exists(folder + "/%s-fixed-only.stl" % NAME):
        return
    fixed, key, bottom = (load(folder + "/%s-%s.stl" % (NAME, part)) for part in ("fixed-only", "key-only", "bottom"))
    step = 0.6
    xs, ys, zs = np.arange(-44, 46, step), np.arange(-40, 40, step), np.arange(DESK_Z + 0.1, 19, step)
    fig = plt.figure(figsize=(21, 14))
    views = ((26, -62, "from the hand side"), (26, 118, "from behind"), (89, -90, "from above"), (18, -150, "key side"), (-60, -62, "from below"), (26, 28, "USB side"))
    meshes = [(surface(occupancy(solid, xs, ys, zs), (xs[0], ys[0], zs[0]), step, 0.6), colour) for solid, colour in ((fixed, COLOURS["limb"]), (key, COLOURS["key"]), (bottom, COLOURS["bottom"]))]
    for index, (view_elevation, view_azimuth, title) in enumerate(views):
        ax = fig.add_subplot(2, 3, index + 1, projection="3d")
        scene = Scene()
        for made, colour in meshes:
            scene.mesh(made[0], made[1], colour)
        hardware(scene)
        scene.draw(ax)
        frame(ax, view_elevation, view_azimuth, title)
    fig.suptitle("%s: raw built parts (top orange, key green, bottom slate) with ball, bearings and board" % NAME, fontsize=13)
    plt.tight_layout(); plt.savefig(folder + "/%s.png" % NAME, dpi=70); plt.close(fig)
    print("wrote %s/%s.png" % (NAME, NAME))


if __name__ == "__main__":
    raw_picture()
    built_picture()
