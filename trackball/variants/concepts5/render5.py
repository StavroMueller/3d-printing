"""Pictures of the derivation result and of the built parts, with ball, board and bearings in place.

  python3 -I render5.py          -> derive5-result.png and derive5-zampe.png (density fields) and, if built, ossatura/ossatura.png
"""
import os, sys, numpy as np, scipy.ndimage as ndi, trimesh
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


def plan_overlays(ax, feet=FEET_RAW):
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
    for fx, fy in feet:
        ax.add_patch(plt.Circle((fx, fy), FOOT_RADIUS, fill=False, ls=":", color="k"))
    key = load(KEY_STL)
    for polygon in key.project().to_polygons():
        p = np.asarray(polygon); ax.plot(np.r_[p[:, 0], p[0, 0]], np.r_[p[:, 1], p[0, 1]], color=COLOURS["key"], lw=1.0)
    ax.set_aspect("equal"); ax.set_xlim(-42, 44); ax.set_ylim(-44, 44)


def raw_picture(variant="result", feet=FEET_RAW):
    """Density field of a derivation: derive5-result.npz (the engineer's) or derive5-zampe.npz (the resolved stance)."""
    if not os.path.exists(OUT5 + "/derive5-%s.npz" % variant):
        return
    result = np.load(OUT5 + "/derive5-%s.npz" % variant)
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
    plan_overlays(ax, feet); ax.set_title("TOP part, plan: density the optimiser kept (orange), required solids (grey outline)")
    ax = fig.add_subplot(2, 3, 2)
    ax.imshow((density * design)[:, :, :nzb].mean(axis=2).T, origin="lower", extent=extent, cmap="Blues", vmin=0, vmax=1)
    ax.contour(xs, ys, forced[:, :, :nzb].any(axis=2).T.astype(float), [0.5], colors="grey", linewidths=1)
    plan_overlays(ax, feet); ax.set_title("BOTTOM part, plan: density kept (blue), board floor / wall / feet (grey outline)")
    ax = fig.add_subplot(2, 3, 3)
    energy = result["strain_energy"]
    ax.imshow(np.log10(np.maximum(energy.max(axis=2).T, 1e-12)), origin="lower", extent=extent, cmap="magma", vmin=-9, vmax=-5)
    plan_overlays(ax, feet); ax.set_title("strain energy density, all load cases, log scale (where the material works)")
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
    plt.tight_layout(); plt.savefig(OUT5 + "/derive5-%s.png" % variant, dpi=70); plt.close(fig)
    print("wrote derive5-%s.png" % variant)


# ------------------------------------------------------------------ pictures of the built parts (the real meshes, not voxels)

SPLATS_PER_MM2 = 260.0          # surface samples per mm2; about four per pixel at the closest view
KEY_LIGHT, FILL_LIGHT = np.array([0.30, -0.55, 0.78]), np.array([-0.70, 0.35, 0.30])


def camera(elevation, azimuth):
    """Unit vectors of an orthographic view: right and up in the picture, and toward the eye."""
    e, a = np.radians(elevation), np.radians(azimuth)
    eye = np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)])
    right = np.array([-np.sin(a), np.cos(a), 0.0])
    return right, np.cross(eye, right), eye


def splats(solid, colour, seed=0):
    """Points on a solid's surface with their normals and colour."""
    mesh = solid.to_mesh()
    tm = trimesh.Trimesh(np.asarray(mesh.vert_properties[:, :3], np.float64), np.asarray(mesh.tri_verts), process=False)
    points, faces = trimesh.sample.sample_surface(tm, int(tm.area * SPLATS_PER_MM2), seed=seed)
    return np.asarray(points, np.float32), np.asarray(tm.face_normals[faces], np.float32), np.tile(np.asarray(colour, np.float32), (len(points), 1))


def picture(layers, elevation, azimuth, centre, width, pixels=760, veil=None):
    """Depth-buffered picture of point layers [(points, normals, colours)]; `veil` is a see-through layer (the ball) laid over it."""
    right, up, eye = camera(elevation, azimuth)
    scale = pixels / width
    centre = np.asarray(centre, float)

    def project(points, normals, colours):
        u = np.round((points @ right - centre @ right) * scale + pixels / 2).astype(np.int64)
        v = np.round(pixels / 2 - (points @ up - centre @ up) * scale).astype(np.int64)
        depth = points @ eye
        seen = (u >= 0) & (u < pixels) & (v >= 0) & (v < pixels) & (normals @ eye > -0.05)
        key_light = KEY_LIGHT * np.array([1, 1, np.sign(eye[2])])               # the light stays on the viewer's side of the desk
        light = 0.28 + 0.50 * np.clip(normals @ key_light / np.linalg.norm(key_light), 0, 1) + 0.18 * np.clip(normals @ FILL_LIGHT / np.linalg.norm(FILL_LIGHT), 0, 1) + 0.12 * np.clip(normals @ eye, 0, 1)
        cover = max(2, int(np.ceil(2.4 * scale / np.sqrt(SPLATS_PER_MM2))))      # each sample covers enough pixels to leave no gaps
        offsets = [(du, dv) for du in range(cover) for dv in range(cover)]
        spot = np.concatenate([np.clip(v[seen] + dv, 0, pixels - 1) * pixels + np.clip(u[seen] + du, 0, pixels - 1) for du, dv in offsets])
        source = np.tile(np.flatnonzero(seen), len(offsets))
        order = np.argsort(depth[source], kind="stable")                         # nearest written last
        image, deep = np.ones((pixels * pixels, 3), np.float32), np.full(pixels * pixels, -1e9, np.float32)
        image[spot[order]] = colours[source[order]] * light[source[order], None]
        deep[spot[order]] = depth[source[order]]
        return np.clip(image, 0, 1).reshape(pixels, pixels, 3), deep.reshape(pixels, pixels)

    points, normals, colours = (np.concatenate([layer[i] for layer in layers]) for i in range(3))
    image, deep = project(points, normals, colours)
    hole = deep < -1e8
    near = ndi.maximum_filter(deep, 3)                                        # close pinholes between samples
    filled = ndi.maximum_filter(np.where(hole[:, :, None], 0, image), size=(3, 3, 1))
    image = np.where((hole & (near > -1e8))[:, :, None], filled, image)
    deep = np.where(hole, near, deep)
    calm = ndi.median_filter(np.where(deep < -1e8, deep[deep > -1e8].min() - 30.0, deep), 3)
    jump = ndi.maximum_filter(calm, 3) - ndi.minimum_filter(calm, 3)
    image *= (1 - 0.40 * np.clip((jump - 2.5) / 2.5, 0, 1))[:, :, None]         # a line where the depth jumps by millimetres: outlines, not steep faces
    if veil is not None:
        veil_image, veil_deep = project(*veil)
        front = veil_deep > np.maximum(deep, -1e8) - 1e-3
        front &= veil_deep > -1e8
        image = np.where(front[:, :, None], 0.62 * image + 0.38 * veil_image, image)
    return image


def built_picture():
    folder = OUT5 + "/" + NAME
    if not os.path.exists(folder + "/%s-fixed-only.stl" % NAME):
        return
    fixed, key, bottom = (load(folder + "/%s-%s.stl" % (NAME, part)) for part in ("fixed-only", "key-only", "bottom"))
    bearings = Manifold()
    for azimuth, elevation in BEARINGS:
        unit_body = axis_cylinder(BODY_HOLE_RADIUS - 0.15, SEAT_DISTANCE, SEAT_DISTANCE + BODY_HOLE_DEPTH - 0.3) + axis_cylinder(FLANGE_BORE_RADIUS - 0.15, SEAT_DISTANCE - FLANGE_BORE_DEPTH, SEAT_DISTANCE) + Manifold.sphere(4.0, 48).translate([0, 0, BALL_RADIUS + 4.0])
        bearings += along_bearing_axis(unit_body, azimuth, elevation)
    pocket_plan, _, _ = tray_plans()
    board = Manifold.extrude(pocket_plan.offset(-0.4, JoinType.Round, 2.0, 16), 1.6).translate([0, 0, PARTING_Z - 1.6])
    body = [splats(fixed, COLOURS["limb"], 1), splats(key, COLOURS["key"], 2), splats(bottom, COLOURS["bottom"], 3)]
    hardware_layers = [splats(bearings, COLOURS["bearing"], 4), splats(board, COLOURS["board"], 5)]
    ball = splats(Manifold.sphere(BALL_RADIUS, 256).translate([0, 0, BALL_CENTRE_Z]), COLOURS["ball"], 6)
    node = ball_centre() + bearing_axes(*BEARINGS[1])[0] * SEAT_DISTANCE
    views = (  # title, elevation, azimuth, centre, width in mm, layers, with the ball
        ("from the user's seat", 38, -78, (0, 0, 6), 104, body + hardware_layers, True),
        ("from the user's seat, ball lifted out", 38, -78, (0, 0, 2), 104, body + hardware_layers, False),
        ("one bearing node (7 o'clock), bearing out", 38, 48, node + [0, 0, -2], 46, body, False),
        ("from above", 89.9, -90, (0, 0, 0), 104, body + hardware_layers, True),
        ("fingers' side: the counter-grip over the cable", 22, 18, (4, 0, 4), 104, body + hardware_layers, True),
        ("thumb's side: the key", 22, -160, (-4, 0, 4), 104, body + hardware_layers, True),
        ("from behind", 30, 112, (0, 0, 4), 104, body + hardware_layers, True),
        ("from below", -55, -62, (0, 0, -6), 104, body, False),
    )
    fig, axes = plt.subplots(2, 4, figsize=(28, 14.6))
    for ax, (title, elevation, azimuth, centre, width, layers, with_ball) in zip(axes.ravel(), views):
        ax.imshow(picture(layers, elevation, azimuth, centre, width, veil=ball if with_ball else None), interpolation="bilinear")
        ax.set_axis_off(); ax.set_title(title, fontsize=13)
    fig.suptitle("%s: resolved parts (top orange, key green, bottom slate) with ball, bearings and board" % NAME, fontsize=15)
    plt.tight_layout(rect=(0, 0, 1, 0.96), h_pad=3.0); plt.savefig(folder + "/%s.png" % NAME, dpi=64); plt.close(fig)
    print("wrote %s/%s.png" % (NAME, NAME))


if __name__ == "__main__":
    raw_picture()
    raw_picture("zampe", FEET)
    built_picture()
