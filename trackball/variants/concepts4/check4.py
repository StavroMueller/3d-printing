import sys, json, numpy as np, trimesh
import scipy.sparse as sp, scipy.sparse.csgraph as cg
from scipy.spatial import cKDTree
from matplotlib.path import Path
from manifold3d import Manifold, Mesh

CELL = 0.1


def load(path):
    mesh = trimesh.load(path); mesh.merge_vertices()
    return Manifold(Mesh(vert_properties=np.asarray(mesh.vertices, dtype=np.float32), tri_verts=np.asarray(mesh.faces, dtype=np.uint32))), mesh


def filled(solid, height, xs, ys):
    grid_x, grid_y = np.meshgrid(xs, ys, indexing="ij")
    points = np.column_stack([grid_x.ravel(), grid_y.ravel()])
    inside = np.zeros(len(points), bool)
    for polygon in solid.slice(height).to_polygons():
        inside ^= Path(np.asarray(polygon)).contains_points(points)
    return inside.reshape(grid_x.shape)


def run_lengths(open_cells, axis):
    moved = np.moveaxis(open_cells, axis, 0)
    forward, backward = np.zeros(moved.shape), np.zeros(moved.shape)
    for index in range(1, moved.shape[0]):
        forward[index] = np.where(moved[index], forward[index - 1] + 1, 0)
        backward[-index - 1] = np.where(moved[-index - 1], backward[-index] + 1, 0)
    return np.moveaxis((forward + backward + 1) * CELL, 0, axis)


def hanging(solid, mesh, label, limit=14):
    bed = mesh.bounds[0][2]
    normals, centres, areas = mesh.face_normals, mesh.triangles_center, mesh.area_faces
    down = (normals[:, 2] < -0.72) & (centres[:, 2] > bed + 0.05)
    adjacency = mesh.face_adjacency
    keep = down[adjacency[:, 0]] & down[adjacency[:, 1]]
    graph = sp.coo_matrix((np.ones(keep.sum()), (adjacency[keep, 0], adjacency[keep, 1])), shape=(len(areas), len(areas)))
    _, labels = cg.connected_components(graph, directed=False)
    rows = []
    for value in np.unique(labels[down]):
        faces = np.where((labels == value) & down)[0]
        if areas[faces].sum() < 4: continue
        points = mesh.triangles[faces].reshape(-1, 3)
        low, high = points.min(0), points.max(0)
        xs, ys = np.arange(low[0] - 20, high[0] + 20, CELL), np.arange(low[1] - 20, high[1] + 20, CELL)
        below = filled(solid, max(low[2] - 0.12, bed + 0.03), xs, ys)
        spans = [run_lengths(~below, axis) for axis in (0, 1)]
        sample = mesh.triangles_center[faces]
        ix = np.clip(((sample[:, 0] - xs[0]) / CELL).round().astype(int), 0, len(xs) - 1); iy = np.clip(((sample[:, 1] - ys[0]) / CELL).round().astype(int), 0, len(ys) - 1)
        over_air = ~below[ix, iy]
        if not over_air.any(): continue
        best = np.minimum(spans[0][ix, iy], spans[1][ix, iy])[over_air]
        along_x = (spans[0][ix, iy] <= spans[1][ix, iy])[over_air]
        weight = areas[faces][over_air]
        rows.append((areas[faces].sum(), low, high, float(best.max()), float(np.average(best, weights=weight)), float(np.average(along_x, weights=weight)), float(spans[0][ix, iy][over_air].max()), float(spans[1][ix, iy][over_air].max())))
    print(label, "| bed z %.2f | hanging area in regions over 4 mm2: %.0f mm2 in %d regions" % (bed, sum(row[0] for row in rows), len(rows)))
    for area, low, high, worst, mean, share_x, worst_x, worst_y in sorted(rows, key=lambda row: -row[0])[:limit]:
        print("  %4.0f mm2 | x %6.1f..%6.1f y %6.1f..%6.1f | %.1f..%.1f above bed | shortest bridge across each point: longest %.1f mm, mean %.1f mm, %3.0f %% of it spans along x | longest open run along x %.1f, along y %.1f" % (area, low[0], high[0], low[1], high[1], low[2] - bed, high[2] - bed, worst, mean, 100 * share_x, worst_x, worst_y))
    steep = (normals[:, 2] < -0.7072) & (normals[:, 2] >= -0.72) & (centres[:, 2] > bed + 0.05)
    print("  faces between 45.0 and 46.1 degrees from vertical (not counted above): %.0f mm2" % areas[steep].sum())


if sys.argv[1] == "reference":
    solid, mesh = load(sys.argv[2]); hanging(solid, mesh, "REFERENCE " + sys.argv[2].split("/")[-1]); sys.exit()
folder, name = sys.argv[1], sys.argv[2]
facts = json.load(open(folder + "/facts.json"))
top, top_mesh = load("%s/%s-top.stl" % (folder, name)); key, key_mesh = load("%s/%s-key-only.stl" % (folder, name)); fixed, fixed_mesh = load("%s/%s-fixed-only.stl" % (folder, name)); bottom, bottom_mesh = load("%s/%s-bottom.stl" % (folder, name))
print("==", name, "==")
print("top bodies:", len(top.decompose()), "| key-only bodies:", len(key.decompose()), "| fixed-only bodies:", len(fixed.decompose()), "| bottom bodies:", len(bottom.decompose()))
if len(sys.argv) < 4:
    hanging(top, top_mesh, "TOP"); hanging(key, key_mesh, "KEY ALONE"); hanging(bottom, bottom_mesh, "BOTTOM (printed desk face down)")
links = top - key - fixed
print("plastic in the top that is neither key nor fixed:", [(round(body.volume(), 2), np.round(body.bounding_box(), 1).tolist()) for body in links.decompose() if body.volume() > 0.05])
key_points, key_faces = trimesh.sample.sample_surface(key_mesh, 400000, seed=1)
away = np.ones(len(key_points), bool)
for x0, x1, y0, y1 in facts["hinge_boxes"]:
    away &= ~((key_points[:, 0] > x0) & (key_points[:, 0] < x1) & (key_points[:, 1] > y0) & (key_points[:, 1] < y1))
fixed_points, _ = trimesh.sample.sample_surface(fixed_mesh, 900000, seed=2)
distance, index = cKDTree(fixed_points).query(key_points[away])
order = np.argsort(distance)
print("smallest key-to-fixed gap away from the hinge (sampled, about 0.05 mm resolution): %.2f mm at key point %s, fixed point %s" % (distance[order[0]], np.round(key_points[away][order[0]], 1).tolist(), np.round(fixed_points[index[order[0]]], 1).tolist()))
for band_low, band_high in ((0.0, 0.3), (0.3, 3.0), (3.0, 8.0), (8.0, 30.0)):
    height = key_points[away][:, 2] - top_mesh.bounds[0][2]
    inside = (height >= band_low) & (height < band_high)
    if inside.any():
        worst = np.argmin(np.where(inside, distance, 99))
        print("   %.1f..%.1f mm above bed: smallest gap %.2f mm at %s" % (band_low, band_high, distance[worst], np.round(key_points[away][worst], 1).tolist()))
bottom_points, _ = trimesh.sample.sample_surface(bottom_mesh, 900000, seed=3)
distance_bottom, index_bottom = cKDTree(bottom_points).query(key_points)
worst = np.argmin(distance_bottom)
print("smallest key-to-bottom gap (hinge included): %.2f mm at %s" % (distance_bottom[worst], np.round(key_points[worst], 1).tolist()))
hinge_free = key
for x0, x1, y0, y1 in facts["hinge_boxes"]:
    hinge_free -= Manifold.cube([x1 - x0, y1 - y0, 60]).translate([x0, y0, -30])
print("manifold min_gap, key without hinge zones to fixed: %.2f mm" % hinge_free.min_gap(fixed, 3.0))
for grow in (0.3, 0.5, 0.7):
    fat = hinge_free
    for dx, dy, dz in ((grow, 0, 0), (-grow, 0, 0), (0, grow, 0), (0, -grow, 0), (0, 0, grow)): fat += hinge_free.translate([dx, dy, dz])
    print("key without hinge zones shifted %.1f mm in 5 directions overlaps fixed: %.2f mm3" % (grow, (fat ^ fixed).volume()))
pivot = np.array([facts["pivot_x"], 0.0, facts["pivot_z"]])
print("key swung about the pivot line x %.1f, z %.2f (switch arm %.1f mm); travel is the drop of the pad over the switch" % (pivot[0], pivot[2], facts["switch_arm"]))
for travel in (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.8, 1.0):
    angle = float(np.degrees(travel / facts["switch_arm"]))
    moved = hinge_free.translate(list(-pivot)).rotate([0, angle, 0]).translate(list(pivot))
    hit_top, hit_bottom = moved ^ fixed, moved ^ bottom
    where = np.round(hit_top.bounding_box(), 1).tolist() if hit_top.volume() > 1e-4 else "-"
    print("   %.1f mm: into fixed top %.3f mm3 %s | into bottom %.3f mm3" % (travel, hit_top.volume(), where, hit_bottom.volume()))
