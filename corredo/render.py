"""Point-splat renderer shared by every Corredo concept. Same look as the trackball sheets.

A scene is a list of (trimesh, rgb, gloss) tuples sitting on a desk at z = 0.
"""
import numpy as np, trimesh, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import ndimage

LIGHT = np.array([-0.45, -0.25, 0.86]) / np.linalg.norm([-0.45, -0.25, 0.86])
DENSITY = 28.0   # surface samples per mm2
MARGIN = 14.0    # mm of desk shown round the scene

# Material colours, so every concept sheet reads the same way.
PETG = np.array([0.52, 0.24, 0.74])       # Inland PETG+ transparent purple
TPU = np.array([0.30, 0.72, 0.42])        # Inland TPU 95A transparent green
DEVICE = np.array([0.24, 0.25, 0.27])     # the owner's gear, drawn as dark ghosts
ALUMINIUM = np.array([0.78, 0.79, 0.80])  # the MacBook
ACCENT = np.array([0.70, 0.07, 0.09])     # the trackball's ball


def _sample(mesh, seed):
    count = int(np.clip(mesh.area * DENSITY, 20000, 2500000))
    points, face = trimesh.sample.sample_surface(mesh, count, seed=seed)
    return points, mesh.face_normals[face]


def _splat(col, row, depth, colour, shape):
    # Each sample covers a 2x2 footprint, so a near surface never lets a far one speckle through.
    col = np.concatenate([np.clip(col + dx, 0, shape[1] - 1) for dx in (0, 1) for _ in (0, 1)])
    row = np.concatenate([np.clip(row + dy, 0, shape[0] - 1) for _ in (0, 1) for dy in (0, 1)])
    depth, colour = np.tile(depth, 4), np.tile(colour, (4, 1))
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


def render(scene, azimuth, elevation, pixel=0.35):
    """Orthographic picture of the scene. The camera sits at azimuth/elevation (degrees) looking at the origin."""
    az, el = np.radians(azimuth), np.radians(elevation)
    forward = np.array([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)])
    right = np.cross([0, 0, 1.0], forward); right /= np.linalg.norm(right); up = np.cross(forward, right)
    half = forward + LIGHT; half /= np.linalg.norm(half)
    samples = [(_sample(mesh, 3 + i), np.asarray(colour, float), gloss) for i, (mesh, colour, gloss) in enumerate(scene)]
    everything = np.vstack([points for (points, _), _, _ in samples])
    shadow = everything[::3] - LIGHT[None, :] * (everything[::3, 2] / LIGHT[2])[:, None]
    frame = np.vstack([everything, shadow[::10]])
    x0, x1 = (frame @ right).min() - MARGIN, (frame @ right).max() + MARGIN
    y0, y1 = (frame @ up).min() - MARGIN, (frame @ up).max() + MARGIN
    shape = (int((y1 - y0) / pixel) + 1, int((x1 - x0) / pixel) + 1)

    def to_pixels(points):
        col = ((points @ right - x0) / pixel).astype(int); row = ((y1 - points @ up) / pixel).astype(int)
        return col, row, (col >= 0) & (col < shape[1]) & (row >= 0) & (row < shape[0])

    cols, rows, depths, colours = [], [], [], []
    for (points, normals), base, gloss in samples:
        facing = normals @ forward > 0.0
        p, n = points[facing], normals[facing]
        shade = (base[None, :] * (0.22 + 0.22 * (0.5 + 0.5 * n[:, 2]) + 0.60 * np.clip(n @ LIGHT, 0, 1))[:, None]
                 + gloss * (np.clip(n @ half, 0, 1) ** 30)[:, None] + 0.08 * ((1 - np.clip(n @ forward, 0, 1)) ** 3)[:, None])
        col, row, keep = to_pixels(p)
        cols.append(col[keep]); rows.append(row[keep]); depths.append((p @ forward)[keep]); colours.append(shade[keep])
    image, depth = _splat(np.concatenate(cols), np.concatenate(rows), np.concatenate(depths), np.vstack(colours), shape)
    covered = np.isfinite(depth)
    # Darken crevices so pockets read as pockets.
    filled = np.where(covered, depth, depth[covered].min())
    weight = ndimage.gaussian_filter(covered.astype(float), 4.0)
    local = ndimage.gaussian_filter(filled * covered, 4.0) / np.maximum(weight, 1e-6)
    image = image * (1 - 0.65 * np.clip((local - filled - 0.25) / 3.0, 0, 1) * covered)[:, :, None]
    yy = np.mgrid[0:shape[0], 0:shape[1]][0]
    desk = np.array([0.93, 0.92, 0.90])[None, None, :] * (0.86 + 0.14 * (yy / shape[0]))[:, :, None]
    col, row, keep = to_pixels(shadow)
    cast = np.zeros(shape); cast[row[keep], col[keep]] = 1.0
    desk = desk * (1 - 0.40 * np.clip(ndimage.gaussian_filter(cast, 9), 0, 1) - 0.18 * np.clip(ndimage.gaussian_filter(cast, 3), 0, 1))[:, :, None]
    image = np.where(covered[:, :, None], image, desk)
    return np.clip(ndimage.gaussian_filter(np.clip(image, 0, 1), (0.7, 0.7, 0)), 0, 1) ** 0.92


def sheet(path, title, panels, columns=3, pixel=0.35):
    """panels: list of (label, scene, azimuth, elevation). Writes one PNG with a panel per view."""
    rows = -(-len(panels) // columns)
    fig, axes = plt.subplots(rows, columns, figsize=(8.0 * columns, 6.2 * rows))
    axes = np.asarray(axes).reshape(-1)
    for axis in axes:
        axis.axis("off")
    for axis, (label, scene, azimuth, elevation) in zip(axes, panels):
        axis.imshow(render(scene, azimuth, elevation, pixel)); axis.set_title(label, fontsize=15)
    fig.suptitle(title, fontsize=21); fig.tight_layout()
    fig.savefig(path, dpi=60, bbox_inches="tight", facecolor="white"); plt.close(fig)
