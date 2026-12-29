"""The picture for Presa: presa.png. Only drawing lives here; every dimension comes from presa.py."""
import numpy as np, trimesh, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import PathPatch, Rectangle, Polygon, Circle
from matplotlib.path import Path
from manifold3d import Manifold
import presa as P
from presa import door, kit, render

WOOD = np.array([0.36, 0.19, 0.08]); PRINT = np.array([0.20, 0.12, 0.07]); CANVAS = np.array([0.90, 0.87, 0.79])
LIGHT = np.array([1.00, 0.97, 0.86]); AMBER = np.array([0.85, 0.47, 0.12])
ROW_LENGTHS = [820, 850, 790, 835, 805, 850, 820, 790, 840, 810, 830]     # a mixed box of rolls, for the picture only
FILM_ALPHA = 0.72


def patch(cs, colour, mirror_about=None, zorder=5, dx=0.0, dy=0.0):
    verts, codes = [], []
    for ring in cs.to_polygons():
        ring = np.asarray(ring, float)
        if mirror_about is not None:
            ring = np.column_stack([mirror_about - ring[:, 0], ring[:, 1]])[::-1]
        ring = np.vstack([ring, ring[:1]]) + [dx, dy]
        verts += list(ring); codes += [Path.MOVETO] + [Path.LINETO] * (len(ring) - 2) + [Path.CLOSEPOLY]
    return PathPatch(Path(verts, codes), facecolor=colour, edgecolor="none", zorder=zorder)


def dim(ax, a, b, text, off=(0, 0), size=11, colour="k", ha="center", va="center"):
    ax.annotate("", a, b, arrowprops=dict(arrowstyle="<->", color=colour, lw=1.0, shrinkA=0, shrinkB=0), zorder=30)
    ax.text((a[0] + b[0]) / 2 + off[0], (a[1] + b[1]) / 2 + off[1], text, fontsize=size, color=colour, ha=ha, va=va, zorder=31)


def film_strip(length, phase, toward):
    """A strip seen square on as an image: brighter where it bulges towards the viewer, darker where a picture is."""
    p = P.path(length, phase)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    x = np.linspace(p[0, 0], p[-1, 0], 900)
    z, along = np.interp(x, p[:, 0], p[:, 1]), np.interp(x, p[:, 0], s)
    pitch = 62.5; lead = (length - 12 * pitch) / 2
    in_picture = ((along - lead) % pitch < P.PICTURE) & (along > lead) & (along < length - lead)
    shade = 0.86 + 0.14 * toward * z / 15.0
    rows = np.linspace(0, 61.2, 62)
    band = (rows > 2.6) & (rows < 58.6)
    img = np.ones((62, 900, 4)); img[:, :, :3] = AMBER * shade[None, :, None]
    img[:, :, :3] *= np.where(band[:, None] & in_picture[None, :], 0.62, 1.0)[:, :, None]
    img[:, :, 3] = np.where(band[:, None] & in_picture[None, :], 0.85, 0.5)
    return np.clip(img, 0, 1), (x[0], x[-1])


def draw_top(ax, x0, y0, rear=False, lengths=ROW_LENGTHS, detail=True):
    """The printed comb and its film, as seen square on from the front (or the rear, mirrored)."""
    w, toward = P.ZONE_W, (-1 if rear else 1)
    mx = (lambda x: x0 + w - x) if rear else (lambda x: x0 + x)
    ax.add_patch(Rectangle((x0, y0), w, P.ZONE_H, facecolor=LIGHT, edgecolor="none", zorder=0))
    for r, length in enumerate(lengths):
        phase = (-1) ** r
        img, (xa, xb) = film_strip(length, phase, toward)
        ax.imshow(img[:, ::-1] if rear else img, extent=sorted([mx(xa), mx(xb)]) + [y0 + P.row_y(r), y0 + P.row_y(r) + 61.2], origin="lower", zorder=3, aspect="auto", interpolation="bilinear")
    for k in range(P.STRIPS + 1):
        solids, posts = P.course(k)
        for s in solids:
            ax.add_patch(patch(s.project(), PRINT, x0 * 2 + w if rear else None, 6, 0 if rear else x0, y0))
        for j, s in enumerate(posts):
            in_front_of_film = toward * (-1) ** k * (-1) ** j < 0        # the film bows away from the viewer here, so the post is seen bare
            ax.add_patch(patch(s.project(), PRINT if in_front_of_film else PRINT * 1.6 + 0.25 * AMBER, x0 * 2 + w if rear else None, 6 if in_front_of_film else 2, 0 if rear else x0, y0))


def draw_door(ax, rear=False, labels=True):
    s, w = door.STILE, P.ZONE_W
    h = P.ZONE_FROM + P.ZONE_H + door.TOP_RAIL
    for x in (0, s + w):
        ax.add_patch(Rectangle((x, 0), s, h, facecolor=WOOD, edgecolor="k", linewidth=0.4, zorder=8))
    for y, tall in ((0, door.BOTTOM_RAIL), (door.BOTTOM_RAIL + door.CANVAS[1], door.MID_RAIL), (h - door.TOP_RAIL, door.TOP_RAIL)):
        ax.add_patch(Rectangle((s, y), w, tall, facecolor=WOOD, edgecolor="k", linewidth=0.4, zorder=8))
    ax.add_patch(Rectangle((s, door.BOTTOM_RAIL), w, door.CANVAS[1], facecolor=CANVAS, edgecolor="none", zorder=1))
    draw_top(ax, s, P.ZONE_FROM, rear)
    if labels:
        ax.text(s + w / 2, door.BOTTOM_RAIL + door.CANVAS[1] / 2, "30 x 40 in canvas", ha="center", fontsize=13, color="0.45")
    ax.set_xlim(-25, 2 * s + w + 25); ax.set_ylim(-25, h + 25); ax.set_aspect("equal"); ax.axis("off")


# --- The rendered close view ------------------------------------------------------------------------
def close_view():
    """The left end of the two lowest rows, film drawn through as a see-through ribbon (two renders blended)."""
    reach, top = 150.0, 2 * P.PITCH + P.RAIL_H
    keep = Manifold.cube([reach + 1, top + 0.01, 80]).translate([-1, 0, -40])
    turn = lambda m: m.rotate([90, 0, 0])
    printed = []
    for k in range(3):
        solids, posts = P.course(k)
        printed += [solids[0] ^ keep, solids[2] ^ keep] + (posts[:1] if k < 2 else [])
    films = [P.ribbon(length, 61.2, P.row_y(r) + 0.02, (-1) ** r, 0, reach - 2, thick=0.5) for r, length in ((0, 850), (1, 790))]
    dowel = Manifold.cylinder(top + 10, P.DOWEL / 2, P.DOWEL / 2, 32).rotate([-90, 0, 0]).translate([P.DOWEL_X, 0, 0])
    wood = [Manifold.cube([reach + 19, 38, 38]).translate([-19, -38, -19]), Manifold.cube([19, top + 10, 38]).translate([-19, 0, -19]), dowel]
    ground = Manifold.cube([reach + 150, 150, 1]).translate([-50, -60, -39])        # keeps both renders the same size
    mesh = lambda solids: trimesh.util.concatenate([kit.to_mesh(turn(s)) for s in solids])
    base = [(kit.to_mesh(ground), np.array([0.93, 0.92, 0.90]), 0.0), (mesh(wood), WOOD * 1.3, 0.3), (mesh(printed), PRINT * 1.7, 0.3)]
    bare = render.render(base, -52, 20, 0.13)
    full = render.render(base + [(mesh(films), AMBER * 1.1, 0.5)], -52, 20, 0.13)
    if bare.shape == full.shape:
        changed = np.abs(full - bare).sum(axis=2, keepdims=True) > 0.06
        full = np.where(changed, FILM_ALPHA * full + (1 - FILM_ALPHA) * bare, full)
    dark = np.argwhere(full.mean(axis=2) < 0.55)
    (r0, c0), (r1, c1) = dark.min(axis=0), dark.max(axis=0)
    return full[max(r0 - 40, 0):r1 + 40, max(c0 - 40, 0):c1 + 40]


# --- Plans (seen from above) -------------------------------------------------------------------------
def plan_parts(ax, x_from, x_to, right_end=False):
    """Rails, posts and an end column cut at film height and seen from above: (x, z)."""
    ax.add_patch(Rectangle((x_from, -P.HALF_DEEP), x_to - x_from, 2 * P.HALF_DEEP, facecolor="0.96", edgecolor="none", zorder=0))
    for z in (-P.HALF_DEEP, P.HALF_DEEP):
        ax.plot([x_from, x_to], [z, z], color=WOOD, lw=1.0, ls=(0, (6, 4)), zorder=1)
    nodes = [P.APEX_X + i * P.SPAN for i in range(1, P.SPANS)]
    edges = [x_from] + sum([[n - P.GAP / 2, n + P.GAP / 2] for n in nodes if x_from < n < x_to], []) + [x_to]
    lo = max(x_from, P.COLUMN_X); hi = min(x_to, P.ZONE_W - P.COLUMN_X)
    edges = [max(lo, min(hi, e)) for e in edges]
    for a, b in zip(edges[::2], edges[1::2]):
        ax.add_patch(Rectangle((a, -P.BLADE / 2), b - a, P.BLADE, facecolor=PRINT, edgecolor="none", zorder=4))
    for j in range(4):
        a, b = P.JOINT_X + j * P.SEGMENT + 10, P.JOINT_X + (j + 1) * P.SEGMENT - 10
        if b > x_from and a < x_to:
            ax.add_patch(Rectangle((max(a, x_from), P.BLADE / 2), min(b, x_to) - max(a, x_from), P.RIB[2], facecolor=PRINT * 2.2, edgecolor="none", zorder=2))
    for j in range(5):
        x = P.JOINT_X + j * P.SEGMENT
        if x_from < x < x_to:
            ax.add_patch(Rectangle((x - P.POST_W / 2, -P.BLADE / 2), P.POST_W, P.BLADE, facecolor="k", edgecolor="none", zorder=5))
    for stile_x, sign in ((0.0, 1), (P.ZONE_W, -1)):
        if x_from <= stile_x <= x_to:
            col = np.array([(0, -10), (P.COLUMN_X, -10), (P.COLUMN_X, -(P.COLUMN_X - P.APEX_X) * P.V_SLOPE), (P.APEX_X, 0), (P.COLUMN_X, (P.COLUMN_X - P.APEX_X) * P.V_SLOPE), (P.COLUMN_X, 10), (0, 10)], float)
            col[:, 0] = stile_x + sign * col[:, 0]
            ax.add_patch(Polygon(col, facecolor=PRINT, edgecolor="none", zorder=4))
            ax.add_patch(Circle((stile_x + sign * P.DOWEL_X, 0), P.DOWEL / 2, facecolor=WOOD * 1.8, edgecolor="none", zorder=5))
            ax.add_patch(Rectangle((stile_x - (19 if sign > 0 else 0), -P.HALF_DEEP), 19, 2 * P.HALF_DEEP, facecolor=WOOD, edgecolor="none", zorder=3))
    ax.set_aspect("equal"); ax.axis("off")


def film_line(ax, length, phase=1, x_from=-1e9, x_to=1e9, lw=2.2, alpha=0.9, **kw):
    p = P.path(length, phase); p = p[(p[:, 0] >= x_from) & (p[:, 0] <= x_to)]
    ax.plot(p[:, 0], p[:, 1], color=AMBER, lw=lw, alpha=alpha, solid_capstyle="butt", zorder=6, **kw)


def draw_plan(ax):
    plan_parts(ax, -19, 250)
    film_line(ax, 850, 1, x_to=250, lw=3.0)
    film_line(ax, 790, 1, x_to=250, lw=1.6, alpha=0.75, ls=(0, (5, 2)))
    film_line(ax, 850, -1, x_to=250, lw=1.2, alpha=0.35)
    hi, lo = P.wave(850 / P.SPANS), P.wave(790 / P.SPANS)
    xc = P.APEX_X + 2.5 * P.SPAN
    dim(ax, (xc, 0), (xc, hi["amplitude"]), "850 mm strip: %.1f" % hi["amplitude"], off=(3, 9), ha="left")
    ax.text(xc + 3, lo["amplitude"] - 14.5, "790 mm strip (dashed): %.1f" % lo["amplitude"], fontsize=11, ha="left")
    dim(ax, (P.APEX_X + P.SPAN, -24), (P.APEX_X + 2 * P.SPAN, -24), "node to node %.1f" % P.SPAN, off=(0, -5))
    ax.text(P.APEX_X + 1, 25, "end of the strip butts\ninto an upright V", fontsize=11, ha="left", va="bottom")
    ax.annotate("", (P.APEX_X + 0.5, 1.5), (P.APEX_X + 12, 24), arrowprops=dict(arrowstyle="->", lw=0.9))
    ax.text(P.JOINT_X + P.SEGMENT, -31, "post at a crest:\nfilm stands %.0f to %.0f mm off it" % (lo["amplitude"] - 1.5, hi["amplitude"] - 1.5), fontsize=11, ha="center", va="top")
    ax.annotate("", (P.JOINT_X + P.SEGMENT, -2), (P.JOINT_X + P.SEGMENT, -30), arrowprops=dict(arrowstyle="->", lw=0.9))
    ax.text(250, 21.5, "frame face", fontsize=10, color=WOOD, ha="right"); ax.text(126, 4.5, "rib", fontsize=10, color="0.3")
    ax.text(250, -15, "faint: the next row,\nopposite hand", fontsize=10, color="0.4", ha="right", va="top")
    ax.set_xlim(-22, 253); ax.set_ylim(-46, 40)


# --- Loading, four steps -----------------------------------------------------------------------------
def hand(ax, x, z, text, dx=0, dz=14):
    ax.annotate(text, (x, z), (x + dx, z + dz), fontsize=10.5, ha="center", va="bottom" if dz > 0 else "top", arrowprops=dict(arrowstyle="->", lw=0.9, color="0.2"), zorder=40)


def loose(ax, start, end, bulge, n=40):
    """Film not yet in the comb, held in the hand: a soft curve from start to end."""
    t = np.linspace(0, 1, n)[:, None]
    ctrl = (np.asarray(start) + np.asarray(end)) / 2 + np.asarray(bulge)
    c = (1 - t) ** 2 * np.asarray(start) + 2 * t * (1 - t) * ctrl + t ** 2 * np.asarray(end)
    ax.plot(c[:, 0], c[:, 1], color=AMBER, lw=2.4, alpha=0.9, zorder=6)


def step_1(ax):
    plan_parts(ax, -19, 215)
    loose(ax, (P.APEX_X, 0), (210, 60), (-30, 10))
    hand(ax, 120, 44, "hold the strip by its edges,\nstanding on edge", dx=45, dz=-74)
    hand(ax, P.APEX_X + 1, 1, "leader end\ninto the V", dx=14, dz=-30)
    ax.set_xlim(-22, 218); ax.set_ylim(-50, 70)


def step_2(ax):
    """Side section at a node (z across, y up): the lift and drop."""
    b, h, g = P.BLADE, P.RAIL_H, P.WINDOW
    for y0, cut_from, cut_to in ((0, h - P.LOWER, h), (h + g, h + g, h + g + P.UPPER)):
        ax.add_patch(Rectangle((-b / 2, y0), b, h, facecolor=PRINT, edgecolor="none", zorder=3))
        ax.add_patch(Rectangle((b / 2, y0 + P.RIB[0]), P.RIB[2], P.RIB[1] - P.RIB[0], facecolor=PRINT, edgecolor="none", zorder=3))
        ax.add_patch(Rectangle((-b / 2, cut_from), b, cut_to - cut_from, facecolor="white", edgecolor=PRINT, lw=0.8, ls=":", zorder=4))
    w, y = 61.2, h - P.LOWER
    tilt = np.radians(11)
    top = np.array([0.0, y + w + P.LIFT]); foot = top - w * np.array([-np.sin(tilt), np.cos(tilt)])
    ax.plot([foot[0], top[0]], [foot[1], top[1]], color=AMBER, lw=2.0, alpha=0.45, zorder=6)
    ax.plot([0.9, 0.9], [y + P.LIFT, y + P.LIFT + w], color=AMBER, lw=2.0, alpha=0.7, zorder=6)
    ax.plot([-0.2, -0.2], [y, y + w], color=AMBER, lw=3.0, zorder=7)
    ax.annotate("", (1.2, y + P.LIFT + 3), (foot[0], foot[1] + 3), arrowprops=dict(arrowstyle="->", lw=1.0, connectionstyle="arc3,rad=-0.25"), zorder=20)
    ax.annotate("", (-1.6, y + 0.3), (-1.6, y + 9), arrowprops=dict(arrowstyle="->", lw=1.0), zorder=20)
    ax.text(15, y + 20, "a  top edge up into\n    the deep notch\nb  foot swings over\n    the %.1f mm lip\nc  lower it: it stands\n    in the shallow notch" % P.LOWER, fontsize=10.5, va="bottom")
    ax.text(-4, y + w / 2, "rear", fontsize=9, color="0.5", ha="right"); ax.text(4.5, y + w / 2 - 12, "front", fontsize=9, color="0.5")
    ax.text(foot[0] + 1, foot[1] - 1, "a", fontsize=11, va="top"); ax.text(2.0, y + P.LIFT + 9, "b", fontsize=11); ax.text(-3.2, y + 10, "c", fontsize=11, ha="right")
    ax.text(15, 3, "section at a node; dotted: the notch\n(the blade is whole between nodes)", fontsize=9.5, color="0.35")
    ax.set_xlim(-30, 82); ax.set_ylim(-3, 2 * h + g + 3); ax.set_aspect("equal"); ax.axis("off")


def step_3(ax):
    plan_parts(ax, -19, 300)
    done = P.APEX_X + 3 * P.SPAN
    film_line(ax, 850, 1, x_to=done, lw=2.4)
    end = P.path(850, 1); end = end[end[:, 0] <= done][-1]
    mid = np.array([done + P.SPAN / 2, 27.0]); nxt = np.array([done + P.SPAN, 0.0])
    loose(ax, end, nxt, (0, 2 * 21.0 * -1))
    loose(ax, nxt, (300, 46), (20, -34))
    hand(ax, done + P.SPAN / 2, -19, "bow the next wave the other way\nand seat it in the next node (step 2)", dx=20, dz=-22)
    hand(ax, P.APEX_X + 1.5 * P.SPAN, -13, "seated", dx=-10, dz=-26)
    ax.set_xlim(-22, 303); ax.set_ylim(-52, 52)


def step_4(ax):
    w = P.ZONE_W
    plan_parts(ax, w - 250, w + 19)
    film_line(ax, 820, 1, x_from=w - 250, lw=2.4)
    last = w - P.APEX_X - P.SPAN
    loose(ax, (last, 0), (w - P.COLUMN_X - 1, 13), (-4, 44))
    ax.annotate("", (w - P.APEX_X - 1, 0.5), (w - P.COLUMN_X - 1, 13), arrowprops=dict(arrowstyle="->", lw=1.3, color="0.1", connectionstyle="arc3,rad=-0.3"), zorder=40)
    hand(ax, last + 22, 23, "bow the last wave deep, bring the tail\nto the V and let go: it springs home", dx=-70, dz=18)
    ax.text(w - 250, -30, "the strip is now squeezed end to end by about 0.1 N\nand shares its surplus evenly between the 13 waves", fontsize=10.5, va="top")
    ax.set_xlim(w - 253, w + 22); ax.set_ylim(-52, 62)


# --- The section with dimensions ------------------------------------------------------------------------
def draw_section(ax):
    """Left: a node seen square on (x, y). Right: the same node from above, at five times the scale of the left."""
    h, g, gap = P.RAIL_H, P.WINDOW, P.GAP
    x0, x1, node = -32.0, 32.0, 0.0
    rail = P.box(x0, x1, 0, h) - P.notches(node)
    ax.add_patch(patch(rail, PRINT, zorder=5)); ax.add_patch(patch(rail, PRINT, zorder=5, dy=h + g))
    for (wd, colour, xs) in ((P.FILM_W[0], AMBER, (x0, node)), (P.FILM_W[1], AMBER * 0.85, (node, x1))):
        y = h - P.LOWER
        ax.add_patch(Rectangle((xs[0], y), xs[1] - xs[0], wd, facecolor=colour, alpha=0.45, edgecolor="none", zorder=6))
        e = (wd - P.PICTURE) / 2
        ax.add_patch(Rectangle((xs[0], y + e), xs[1] - xs[0], P.PICTURE, facecolor=colour * 0.6, alpha=0.5, edgecolor="none", zorder=6))
    ax.plot([node, node], [h - P.LOWER, h + g + P.UPPER], color="w", lw=0.8, zorder=7)
    ax.text(x0 + 2, h + g / 2, "narrowest film\n%.1f" % P.FILM_W[0], fontsize=10.5, color="w", va="center", zorder=8)
    ax.text(x1 - 2, h + g / 2, "widest film\n%.1f" % P.FILM_W[1], fontsize=10.5, color="w", va="center", ha="right", zorder=8)
    ax.text(node, h + g / 2 - 16, "picture, %.0f" % P.PICTURE, fontsize=10.5, color="w", ha="center", zorder=8)
    dim(ax, (x1 + 5, h), (x1 + 5, h + g), "clear between rails %.1f" % g, off=(2, 0), ha="left")
    dim(ax, (x0 - 5, 0), (x0 - 5, h), "rail %.1f" % h, off=(-2, 0), ha="right")
    dim(ax, (-gap / 2, h + 5), (gap / 2, h + 5), "notch %.1f long" % gap, off=(0, 3.2), colour="w")
    lab = lambda xy, to, text, ha: ax.annotate(text, xy, to, fontsize=10.5, ha=ha, va="center", arrowprops=dict(arrowstyle="->", lw=0.9), zorder=40)
    lab((gap / 2 - 0.3, h - P.LOWER / 2), (x1 + 7, h - 9.5), "bottom edge stands %.1f deep\n(clear edge is at least %.2f)" % (P.LOWER, P.EDGE_MIN), "left")
    lab((-gap / 2 + 0.6, h + g + 0.7), (x0 - 4, h + g - 9), "top edge %.1f up its notch" % (P.FILM_W[0] - P.LOWER - g), "right")
    lab((gap / 2 - 0.6, h + g + 1.2), (x1 + 7, h + g + 9), "top edge %.1f up; notch %.1f deep,\nso %.1f of lift fits with %.1f to spare" % (P.FILM_W[1] - P.LOWER - g, P.UPPER, P.LIFT, P.UPPER - (P.FILM_W[1] - P.LOWER - g) - P.LIFT), "left")
    ax.text(x0, 2 * h + g + 4, "A node seen square on", fontsize=12, weight="bold")
    # the same node from above, enlarged
    s, ox, oy = 5.0, 150.0, 38.0
    T = lambda x, z: (ox + s * x, oy + s * z)
    for a, b in ((-13, -gap / 2), (gap / 2, 13)):
        ax.add_patch(Rectangle(T(a, -P.BLADE / 2), s * (b - a), s * P.BLADE, facecolor=PRINT, edgecolor="none", zorder=5))
    for length, lw, ls in ((850, 2.6, "-"), (790, 1.6, (0, (5, 2)))):
        a = np.radians(P.wave(length / P.SPANS)["angle_deg"]); r = 9.0
        ax.plot(*zip(T(-r * np.cos(a), -r * np.sin(a)), T(r * np.cos(a), r * np.sin(a))), color=AMBER, lw=lw, ls=ls, zorder=6)
        ax.text(*T(r * np.cos(a) + 0.4, r * np.sin(a)), "%.0f mm strip crosses at %.0f deg" % (length, np.degrees(a)), fontsize=10.5, va="center")
    dim(ax, T(-gap / 2, -3.2), T(gap / 2, -3.2), "notch %.1f" % gap, off=(0, -5))
    dim(ax, T(-14, -P.BLADE / 2), T(-14, P.BLADE / 2), "blade %.1f" % P.BLADE, off=(-3, 12), ha="right")
    ax.text(ox - 65, oy + 52, "The same node from above, 5 x", fontsize=12, weight="bold")
    ax.text(ox - 65, oy - 34, "The film touches plastic only where its two edges\npass the notch: %.1f mm of the bottom edge on the\nnotch floor, the top edge between the notch's ends.\nBetween nodes it touches nothing." % P.LOWER, fontsize=10.5, va="top")
    ax.set_xlim(x0 - 62, ox + 125); ax.set_ylim(-12, 2 * h + g + 10); ax.set_aspect("equal"); ax.axis("off")


def sheet(path):
    fig = plt.figure(figsize=(36, 22))
    grid = fig.add_gridspec(3, 6, width_ratios=[1.55, 1.55, 1.0, 1.0, 1.0, 1.0], height_ratios=[1.1, 0.85, 1.0])
    title = lambda ax, t: ax.set_title(t, fontsize=17)
    ax = fig.add_subplot(grid[:, 0]); draw_door(ax); title(ax, "Front face")
    ax = fig.add_subplot(grid[:, 1]); draw_door(ax, rear=True); title(ax, "Rear face (mirrored; the ripple reverses)")
    ax = fig.add_subplot(grid[0, 2:4]); ax.imshow(close_view()); ax.axis("off"); title(ax, "Left end of the two lowest rows: an 850 mm strip below, a 790 mm strip above")
    ax = fig.add_subplot(grid[0, 4:6]); draw_plan(ax); title(ax, "From above, left end: the strip ripples through gaps in a 3 mm blade")
    for i, (draw, text) in enumerate(((step_1, "1  Leader into the left V"), (step_2, "2  At each node: lift, swing, drop"), (step_3, "3  Twelve nodes, wave by wave"), (step_4, "4  Tail springs into the right V"))):
        ax = fig.add_subplot(grid[1, 2 + i]); draw(ax); title(ax, text)
    ax = fig.add_subplot(grid[2, 2:5]); draw_section(ax); title(ax, "The guide, with its numbers (mm)")
    sub = grid[2, 5].subgridspec(1, 3, width_ratios=[1, 1, 1])
    ax = fig.add_subplot(sub[0, 1]); draw_door(ax, labels=False); ax.set_title("At a distance", fontsize=13)
    fig.suptitle("Presa: %d whole strips of 120 film stood on edge, each buckled into %d waves and pinned only by its clear edges" % (P.STRIPS, P.SPANS), fontsize=25)
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    fig.savefig(path, dpi=75, facecolor="white"); plt.close(fig)
