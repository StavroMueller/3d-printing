import sys, os, numpy as np, trimesh, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import ndimage

OUT = os.path.dirname(os.path.abspath(__file__))
DESK_Z = -14.23
PIXEL = 0.14
SAMPLES = 3000000
CONCEPTS = {
    "base": "Base: Pinza Vite as printed",
    "trifoglio": "Trifoglio: three lobes round the bearings, two waists for the hand",
    "ripido": "Ripido: Trifoglio with the 7 and 11 o'clock bearings at 36 degrees (engineering pass, form not styled)",
    "corona": "Corona: a low deck, three knuckles and the key standing up from it",
    "sospeso": "Sospeso: the body floats on a smaller raked plinth",
}


def sampled(mesh, seed):
    points, face = trimesh.sample.sample_surface(mesh, SAMPLES, seed=seed)
    return points, mesh.face_normals[face]


def splat(col, row, depth, colour, shape):
    order = np.argsort(depth)
    flat = row[order] * shape[1] + col[order]
    image = np.zeros((shape[0] * shape[1], 3)); zbuf = np.full(shape[0] * shape[1], -np.inf)
    image[flat] = colour[order]; zbuf[flat] = depth[order]
    image, zbuf = image.reshape(shape[0], shape[1], 3), zbuf.reshape(shape)
    hit = np.isfinite(zbuf)
    distance, index = ndimage.distance_transform_edt(~hit, return_indices=True)
    near = (distance < 2.2) & ~hit
    image[near] = image[index[0][near], index[1][near]]; zbuf[near] = zbuf[index[0][near], index[1][near]]
    return image, zbuf


def render(solids, glass, azimuth, elevation, window):
    az, el = np.radians(azimuth), np.radians(elevation)
    forward = np.array([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)])
    right = np.cross([0, 0, 1.0], forward); right /= np.linalg.norm(right); up = np.cross(forward, right)
    light = np.array([-0.45, -0.25, 0.86]); light /= np.linalg.norm(light)
    half = forward + light; half /= np.linalg.norm(half)
    x0, x1, y0, y1 = window
    shape = (int((y1 - y0) / PIXEL) + 1, int((x1 - x0) / PIXEL) + 1)

    def to_pixels(points):
        col = ((points @ right - x0) / PIXEL).astype(int); row = ((y1 - points @ up) / PIXEL).astype(int)
        return col, row, (col >= 0) & (col < shape[1]) & (row >= 0) & (row < shape[0])

    cols, rows, depths, colours, casters = [], [], [], [], [glass[0][0][::3]]
    for (points, normals), base, gloss, power in solids:
        facing = normals @ forward > 0.0
        p, n = points[facing], normals[facing]
        shade = base[None, :] * (0.20 + 0.22 * (0.5 + 0.5 * n[:, 2]) + 0.62 * np.clip(n @ light, 0, 1))[:, None] + gloss * (np.clip(n @ half, 0, 1) ** power)[:, None] + 0.10 * ((1 - np.clip(n @ forward, 0, 1)) ** 3)[:, None]
        col, row, keep = to_pixels(p)
        cols.append(col[keep]); rows.append(row[keep]); depths.append((p @ forward)[keep]); colours.append(shade[keep]); casters.append(points[::3])
    solid_image, solid_depth = splat(np.concatenate(cols), np.concatenate(rows), np.concatenate(depths), np.vstack(colours), shape)
    covered = np.isfinite(solid_depth)
    filled = np.where(covered, solid_depth, np.nanmin(np.where(covered, solid_depth, np.nan)))
    weight = ndimage.gaussian_filter(covered.astype(float), 4.0)
    local = ndimage.gaussian_filter(filled * covered, 4.0) / np.maximum(weight, 1e-6)
    sunk = np.clip((local - filled - 0.25) / 2.2, 0, 1) * covered
    solid_image = solid_image * (1 - 0.72 * sunk)[:, :, None]
    yy = np.mgrid[0:shape[0], 0:shape[1]][0]
    desk = np.array([0.93, 0.92, 0.90])[None, None, :] * (0.86 + 0.14 * (yy / shape[0]))[:, :, None]
    cast = np.vstack(casters); cast = cast - light[None, :] * ((cast[:, 2] - DESK_Z) / light[2])[:, None]
    col, row, keep = to_pixels(cast)
    density = np.zeros(shape); np.add.at(density, (row[keep], col[keep]), 1.0)
    desk = desk * (1 - 0.42 * np.clip(ndimage.gaussian_filter((density > 0).astype(float), 9), 0, 1) - 0.18 * np.clip(ndimage.gaussian_filter((density > 0).astype(float), 3), 0, 1))[:, :, None]
    image = np.where(covered[:, :, None], solid_image, desk)
    points, normals = glass[0]
    for front in (False, True):
        facing = (normals @ forward > 0) if front else (normals @ forward < 0)
        p, n = points[facing], normals[facing] * (1 if front else -1)
        col, row, keep = to_pixels(p)
        tint = glass[1][None, :] * (0.45 + 0.55 * np.clip(n @ light, 0, 1) + 0.25 * (0.5 + 0.5 * n[:, 2]))[:, None] + 0.75 * (np.clip(n @ half, 0, 1) ** 60)[:, None]
        alpha = np.clip(0.30 + 0.55 * (1 - np.clip(n @ forward, 0, 1)) ** 2, 0, 0.92) * (1.0 if front else 0.75)
        layer, layer_depth = splat(col[keep], row[keep], (p @ forward)[keep], tint[keep], shape)
        alpha_layer, _ = splat(col[keep], row[keep], (p @ forward)[keep], np.repeat(alpha[keep][:, None], 3, axis=1), shape)
        mix = alpha_layer[:, :, 0] * (np.isfinite(layer_depth) & (layer_depth > np.where(covered, solid_depth, -np.inf)))
        image = image * (1 - mix[:, :, None]) + np.clip(layer, 0, 1.3) * mix[:, :, None]
    return np.clip(ndimage.gaussian_filter(np.clip(image, 0, 1), (0.7, 0.7, 0)), 0, 1) ** 0.92


LEFT = float(sys.argv[2]) if len(sys.argv) > 2 else 180.0
names = sys.argv[1].split(",")
BASE = os.path.dirname(OUT) + "/concepts3/vite-m3/vite-m3"
ball = trimesh.creation.icosphere(subdivisions=6, radius=19.05); ball.apply_translation([0, 0, -4.6 + 4.83 + 19.05])
ball_sample = sampled(ball, 5)
LABELS = ("from your seat", "straight down (you sit at the bottom)", "front elevation", "from the left at desk height, at the key")
all_views = {}
for name in names:
    stem = BASE if name == "base" else "%s/%s/%s" % (OUT, name, name)
    top = trimesh.load(stem + "-top.stl"); bottom = trimesh.load(stem + "-bottom.stl")
    solids = [(sampled(top, 4), np.array([0.86, 0.85, 0.82]), 0.25, 24), (ball_sample, np.array([0.70, 0.07, 0.09]), 0.95, 90)]
    glass = (sampled(bottom, 6), np.array([0.55, 0.22, 0.78]))
    views = (render(solids, glass, -62, 30, (-78, 62, -62, 62)), render(solids, glass, -90, 89.5, (-80, 62, -62, 62)), render(solids, glass, -90, 6, (-80, 62, -18, 46)), render(solids, glass, LEFT, 6, (-70, 70, -18, 46)))
    all_views[name] = views
    if name != "base":
        fig2, single = plt.subplots(1, 4, figsize=(40, 9), gridspec_kw={"width_ratios": [1.13, 1.15, 2.2, 2.2]})
        for a, picture, label in zip(single, views, LABELS):
            a.imshow(picture); a.axis("off"); a.set_title(label, fontsize=16)
        fig2.suptitle(CONCEPTS[name], fontsize=22); fig2.savefig("%s/%s/%s.png" % (OUT, name, name), dpi=62, bbox_inches="tight", facecolor="white"); plt.close(fig2)
fig, axes = plt.subplots(4, len(names), figsize=(8.2 * len(names), 27))
axes = np.asarray(axes).reshape(4, len(names))
for column, name in enumerate(names):
    for rowi, (picture, label) in enumerate(zip(all_views[name], LABELS)):
        axes[rowi, column].imshow(picture); axes[rowi, column].axis("off")
        axes[rowi, column].set_title((CONCEPTS[name].replace(": ", ":" + chr(10)) + chr(10) if rowi == 0 else "") + label, fontsize=15)
fig.tight_layout(); fig.savefig(OUT + "/concepts-sheet.png", dpi=48, bbox_inches="tight", facecolor="white")
