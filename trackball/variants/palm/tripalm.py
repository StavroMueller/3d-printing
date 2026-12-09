import os
import sys, numpy as np, trimesh, manifold3d as m3
from manifold3d import Manifold, CrossSection, JoinType
from skimage import measure
from scipy import ndimage
from matplotlib.path import Path

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BODY = ROOT + "/variants/concepts4/trifoglio/"
OUT = ROOT + "/variants/palm/"
DESK_Z = -14.23
FOOT_STANDOFF = 0.5
HAND_LENGTH, PALM_WIDTH, THUMB_LENGTH = 190.5, 82.55, 69.85
HAND_YAW_DEGREES = 8.0
BALL_AHEAD_OF_WRIST, BALL_LEFT_OF_AXIS = 126.0, 20.0
HEEL_AHEAD_OF_WRIST = 28.0
CROWN_HEIGHT = float(sys.argv[1]) if len(sys.argv) > 1 else 28.0
CROWN_DROP_ALONG, CROWN_DROP_ACROSS = 30.0, 22.0
BEHIND_LENGTH, AHEAD_LENGTH, ACROSS_LENGTH = 40.0, 78.0, 48.0
ROLL_PER_MM = 0.04
BASE_HEIGHT = 4.0
COLLAR_HEIGHT, HOOK_HEIGHT, COLLAR_WALL = 9.4, 7.0, 4.0
COLLAR_FROM_DEGREES, HOOK_UNTIL_DEGREES, COLLAR_UNTIL_DEGREES = -150.0, -175.0, -14.0
BODY_CLEARANCE = 0.3
SHOULDER = 6.0
STEP = 0.6
BIG = 400.0


def smooth_min(first, second, blend):
    mix = np.clip(0.5 + 0.5 * (second - first) / blend, 0.0, 1.0)
    return second * (1 - mix) + first * mix - blend * mix * (1 - mix)


def smooth_max(first, second, blend):
    return -smooth_min(-first, -second, blend)


def smoothstep(values, zero_at, one_at):
    fraction = np.clip((values - zero_at) / (one_at - zero_at), 0.0, 1.0)
    return fraction * fraction * (3 - 2 * fraction)


def load(path):
    mesh = trimesh.load(path, process=True)
    return Manifold(m3.Mesh(np.asarray(mesh.vertices, np.float32), np.asarray(mesh.faces, np.uint32)))


def box(x0, x1, y0, y1, z0, z1):
    return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def wedge(from_degrees, to_degrees, radius=200.0):
    angles = np.radians(np.linspace(from_degrees, to_degrees, 40))
    return CrossSection([[(0.0, 0.0)] + [(radius * np.cos(a), radius * np.sin(a)) for a in angles]])


def outer_outline(section):
    rings = [np.asarray(polygon) for polygon in section.to_polygons()]
    outer = [ring for ring in rings if 0.5 * float(np.sum(ring[:, 0] * np.roll(ring[:, 1], -1) - np.roll(ring[:, 0], -1) * ring[:, 1])) > 0]
    return CrossSection(outer) if outer else CrossSection()


def signed_distance(section, plane_x, plane_y):
    vertices, codes = [], []
    for polygon in section.to_polygons():
        ring = np.vstack([polygon, polygon[:1]])
        vertices += list(ring)
        codes += [Path.MOVETO] + [Path.LINETO] * (len(ring) - 2) + [Path.CLOSEPOLY]
    if not vertices:
        return np.full(plane_x.shape, 50.0, np.float32)
    inside = Path(vertices, codes).contains_points(np.c_[plane_x.ravel(), plane_y.ravel()]).reshape(plane_x.shape)
    return ((ndimage.distance_transform_edt(~inside) - ndimage.distance_transform_edt(inside)) * STEP).astype(np.float32)


body = (load(BODY + "trifoglio-bottom.stl") + load(BODY + "trifoglio-top.stl")).translate([0, 0, FOOT_STANDOFF])
key = load(BODY + "trifoglio-key-only.stl").translate([0, 0, FOOT_STANDOFF])
widest_foot = body.slice(DESK_Z + FOOT_STANDOFF + 1.5)

axis = np.array([-np.sin(np.radians(HAND_YAW_DEGREES)), np.cos(np.radians(HAND_YAW_DEGREES))])
right = np.array([axis[1], -axis[0]])
wrist = -BALL_AHEAD_OF_WRIST * axis + BALL_LEFT_OF_AXIS * right


def on_hand(ahead, to_right):
    return wrist + ahead * axis + to_right * right


palm_plan = CrossSection.circle(1.0, 200).scale([PALM_WIDTH / 2 + 11.0, 64.0]).rotate(HAND_YAW_DEGREES).translate(on_hand(38.0, 2.0).tolist())
pinky_plan = CrossSection.circle(15.0, 120).translate(on_hand(98.0, PALM_WIDTH / 2 - 5.0).tolist())
collar_plan = widest_foot.offset(COLLAR_WALL, JoinType.Round, 2.0, 64) ^ wedge(COLLAR_FROM_DEGREES, COLLAR_UNTIL_DEGREES)
rear_of_body = widest_foot.offset(COLLAR_WALL, JoinType.Round, 2.0, 64) ^ wedge(-150.0, -30.0)
plan = CrossSection.batch_hull([palm_plan, pinky_plan, rear_of_body]) + collar_plan
bounds = plan.bounds()
low = np.array([bounds[0] - 8.0, bounds[1] - 8.0, DESK_Z - 2.0])
axes = [np.arange(low[i], high + STEP, STEP, dtype=np.float32) for i, high in enumerate((bounds[2] + 8.0, bounds[3] + 8.0, DESK_Z + 46.0))]
gx, gy, gz = np.meshgrid(*axes, indexing="ij")
plane_x, plane_y = gx[:, :, 0], gy[:, :, 0]

plan_distance = ndimage.gaussian_filter(signed_distance(plan, plane_x, plane_y), 1.0)[:, :, None] + 0.0 * gz
ahead = (gx - wrist[0]) * axis[0] + (gy - wrist[1]) * axis[1]
across = (gx - wrist[0]) * right[0] + (gy - wrist[1]) * right[1]
along_length = np.where(ahead < HEEL_AHEAD_OF_WRIST, BEHIND_LENGTH, AHEAD_LENGTH)
palm_height = CROWN_HEIGHT - CROWN_DROP_ALONG * ((ahead - HEEL_AHEAD_OF_WRIST) / along_length) ** 2 - CROWN_DROP_ACROSS * ((across + 3.0) / ACROSS_LENGTH) ** 2 - ROLL_PER_MM * across
pinky_ridge = 0.6 * CROWN_HEIGHT - 9.0 * ((across - (PALM_WIDTH / 2 - 4.0)) / 24.0) ** 2 - 7.0 * ((ahead - 68.0) / 60.0) ** 2
foot_distance = signed_distance(widest_foot, plane_x, plane_y)[:, :, None] + 0.0 * gz
angle = np.degrees(np.arctan2(gy, gx))
collar_top = np.where(angle < HOOK_UNTIL_DEGREES, HOOK_HEIGHT, COLLAR_HEIGHT)
collar_top = HOOK_HEIGHT + (COLLAR_HEIGHT - HOOK_HEIGHT) * smoothstep(angle, HOOK_UNTIL_DEGREES - 4.0, HOOK_UNTIL_DEGREES + 6.0)
near_body = 1.0 - smoothstep(foot_distance, COLLAR_WALL - 0.5, COLLAR_WALL + 10.0)
base_height = BASE_HEIGHT + (collar_top - BASE_HEIGHT) * near_body
hand_height = smooth_max(palm_height, pinky_ridge, 12.0)
hand_height = hand_height * smoothstep(foot_distance, 1.0, 14.0) + np.minimum(hand_height, collar_top) * (1.0 - smoothstep(foot_distance, 1.0, 14.0))
height = smooth_max(hand_height, base_height, 6.0)
shape = smooth_max(plan_distance, gz - (DESK_Z + height), SHOULDER)

body_distance = np.empty(gx.shape, np.float32)
first_true_level = DESK_Z + FOOT_STANDOFF + 1.5
hole_below = CrossSection()
for index, level in enumerate(axes[2]):
    section = outer_outline(body.slice(float(max(level, first_true_level)))).offset(BODY_CLEARANCE, JoinType.Round, 2.0, 32) if level < DESK_Z + 34.0 else CrossSection()
    printable_hole = (section + hole_below.offset(-0.9 * STEP, JoinType.Round, 2.0, 32)).simplify(0.02)
    hole_below = printable_hole
    body_distance[:, :, index] = signed_distance(printable_hole, plane_x, plane_y) if not printable_hole.is_empty() else 50.0
shape = smooth_max(shape, -body_distance, 0.4)

closed = np.pad(shape, 1, constant_values=float(np.abs(shape).max()) + 1.0)
vertices, faces, _, _ = measure.marching_cubes(closed, level=1e-4, spacing=(STEP, STEP, STEP))
mesh = trimesh.Trimesh(vertices + low - STEP, faces, process=True)
mesh.update_faces(mesh.nondegenerate_faces()); mesh.remove_unreferenced_vertices(); trimesh.repair.fix_normals(mesh)
rest = Manifold(m3.Mesh(np.asarray(mesh.vertices, np.float32), np.asarray(mesh.faces, np.uint32))) ^ box(-BIG, BIG, -BIG, BIG, DESK_Z, BIG)
pieces = sorted((rest - body).decompose(), key=lambda piece: -piece.volume())
print("pieces by volume:", [round(piece.volume(), 1) for piece in pieces[:4]])
rest = pieces[0]
size = rest.bounding_box()
print("crown %.0f | status %s | solid volume %.0f cm3 | size %.0f x %.0f x %.0f mm" % (CROWN_HEIGHT, rest.status(), rest.volume() / 1000, size[3] - size[0], size[4] - size[1], size[5] - size[2]))
print("overlap rest/body %.4f mm3 | rest/key %.4f | smallest gap rest to key %.2f mm" % ((rest ^ body).volume(), (rest ^ key).volume(), rest.min_gap(key, 30.0)))
for name, shift in (("away from you", [0, 1, 0]), ("toward you", [0, -1, 0]), ("to the right", [1, 0, 0]), ("to the left", [-1, 0, 0]), ("straight up", [0, 0, 1])):
    print("   body moved %-14s" % name, ["%.0f mm: %.0f mm3" % (d, (rest ^ body.translate([s * d for s in shift])).volume()) for d in (1.0, 2.0, 4.0)])


def height_at(point):
    column = rest ^ box(point[0] - 0.5, point[0] + 0.5, point[1] - 0.5, point[1] + 0.5, -BIG, BIG)
    return column.bounding_box()[5] - DESK_Z if column.volume() > 0 else 0.0


half = PALM_WIDTH / 2
print("wrist crease at (%.0f, %.0f) | heel at (%.0f, %.0f)" % (*wrist, *on_hand(HEEL_AHEAD_OF_WRIST, 0)))
print("support along the hand centre line, mm ahead of wrist: height", [(u, round(height_at(on_hand(u, 0)), 1)) for u in (0, 15, 28, 45, 60, 75, 85)])
print("across at the heel, mm right of centre: height", [(v, round(height_at(on_hand(HEEL_AHEAD_OF_WRIST, v)), 1)) for v in (-41, -25, 0, 25, 41)])
print("right edge of palm, wrist to pinky knuckle:", [(u, round(height_at(on_hand(u, half)), 1)) for u in (0, 20, 40, 60, 80, 95)])
print("left edge, wrist to thumb web:", [(u, round(height_at(on_hand(u, -half)), 1)) for u in (0, 20, 40, 60)])
print("rest height beside the key (x -38, y -6 / -14 / -20):", [round(height_at((-38.0, y)), 1) for y in (-6.0, -14.0, -20.0)])
out = rest.to_mesh()
final = trimesh.Trimesh(np.asarray(out.vert_properties[:, :3], np.float64), np.asarray(out.tri_verts), process=False)
normals = final.face_normals; areas = final.area_faces; centres = final.triangles_center
hanging = (normals[:, 2] < -np.cos(np.radians(46.0))) & (centres[:, 2] > DESK_Z + 0.3)
print("faces leaning more than 46 degrees from vertical, above the first layer: %.0f mm2 | watertight %s" % (areas[hanging].sum(), final.is_watertight))
if hanging.any():
    spots = centres[hanging]
    print("   they sit x %.0f..%.0f y %.0f..%.0f, %.1f..%.1f above desk" % (spots[:, 0].min(), spots[:, 0].max(), spots[:, 1].min(), spots[:, 1].max(), spots[:, 2].min() - DESK_Z, spots[:, 2].max() - DESK_Z))
final.export(OUT + "trifoglio-palm-rest-right-hand-tpu.stl")
np.save(OUT + "hand.npy", np.array([wrist[0], wrist[1], axis[0], axis[1]]))
