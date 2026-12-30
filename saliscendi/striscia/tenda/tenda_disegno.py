"""Drawing only: tenda.png. Every shape comes from tenda.py."""
import numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Circle, Rectangle
from manifold3d import Manifold
import kit, render, porta, pinna, parti
import tenda as T

PRINT, COMB, FILM, PINE, FIN, PALE = (0.33, 0.20, 0.11), (0.50, 0.36, 0.22), (0.86, 0.48, 0.12), (0.86, 0.74, 0.54), (0.42, 0.27, 0.16), (0.80, 0.80, 0.78)
UP = [[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0]]           # zone (x, y, z) -> a scene with y up


def mesh(solid, colour, gloss=0.15, lift=0.0):
    return (kit.to_mesh(solid.translate([0, -lift, 0]).transform(UP)), colour, gloss)


def end_scene(top):
    """The middle strip's bay at one rail: rail, comb, two fins, the holder with its bar out, and the film."""
    i = porta.STRIPS // 2
    s, travel = T.strips()[i], T.pull(T.HOLES_D)[1]
    x0, x1 = s["x"] - 62, s["x"] + 62
    y0, y1 = (T.ZONE_H - 150, T.ZONE_H + 20) if top else (-20, 150)
    window = parti.block(x0, x1, y0, y1, -60, 60)
    rail = parti.block(x0, x1, T.ZONE_H if top else -20, T.ZONE_H + 20 if top else 0, -T.HALF_DEEP, T.HALF_DEEP)
    combs = T.union(T.combs()[0 if top else 1]) ^ window
    fins = T.union(pinna.fins_in_place()) ^ window
    held = T.holder_moved(travel).transform(T.seat(s["x"], s["top"] if top else s["bottom"], top))
    film = T.film_solid(s, travel, 0.0) ^ window
    return [mesh(part, colour, gloss, y0) for part, colour, gloss in ((rail, PINE, 0.1), (combs, COMB, 0.15), (fins, FIN, 0.15), (held, PRINT, 0.15), (film, FILM, 0.4))]


def draw_outline(ax, travel, colour, dy=0.0, alpha=1.0):
    o = T.outline(travel)
    for key in ("foot", "fixed post", "moving post", "bar"):
        ax.add_patch(Polygon(o[key] + [0, dy], closed=True, fc=colour, ec="k", lw=0.6, alpha=alpha))
    for leaf in o["leaves"]:
        ax.add_patch(Polygon(leaf + [0, dy], closed=True, fc=colour, ec="k", lw=0.4, alpha=alpha))
    for u, sp in o["pegs"]:
        ax.add_patch(Circle((u, sp + dy), T.PEG / 2, fc="0.2", ec="k", lw=0.5, alpha=alpha))


def panel_spring(ax):
    rate, strain = T.spring()
    t_nom, travel = T.pull(T.HOLES_D)
    worst = T.pull(T.HOLES_D - T.HUMIDITY - T.PUNCH_ERROR)[1]
    draw_outline(ax, 0.0, "#c9a57a")
    draw_outline(ax, travel, "#8a5a33", dy=34.0)
    ax.text(-36, 26.5, "at rest", fontsize=10)
    ax.text(-36, 34 + 26 + travel, "holding a strip: bar out %.1f mm, pull %.2f N" % (travel, t_nom), fontsize=10)
    ax.annotate("", xy=(40, 34 + T.BAR[0] + travel), xytext=(40, 34 + T.BAR[0]), arrowprops=dict(arrowstyle="<->", lw=1))
    ax.text(41.5, 34 + T.BAR[0] + travel / 2, "%.1f\n(%.1f to %.1f)" % (travel, T.pull(T.HOLES_D + T.HUMIDITY + T.PUNCH_ERROR)[1], worst), fontsize=8, va="center")
    ax.text(0, -5, "leaves %.0f long, %.1f thick at the ends, %.1f in the middle; %.3f N/mm; peak strain %.2f %% as punched, %.2f %% at worst" % (
        T.BEAM_LONG, T.BEAM_ROOT, T.BEAM_WAIST, rate, 100 * strain * travel, 100 * strain * worst), fontsize=8, ha="center")
    ax.set_xlim(-42, 56); ax.set_ylim(-9, 72); ax.set_aspect("equal"); ax.axis("off")
    ax.set_title("The spring: the holder seen from the front, at rest and holding", fontsize=11)


def panel_section(ax):
    """Through the middle of a bottom holder, (n, s): n to the right is the front of the holder."""
    travel = T.pull(T.HOLES_D)[1]
    ax.add_patch(Rectangle((-19, -T.FLOOR - 12), 38, 12, fc="#dcc08f", ec="k", lw=0.6)); ax.text(-18, -T.FLOOR - 8, "rail", fontsize=8)
    ax.add_patch(Rectangle((-19, -T.FLOOR), 38, T.COMB_T, fc="#b08a5e", ec="k", lw=0.6)); ax.text(-18.5, -T.FLOOR + 0.6, "comb", fontsize=7)
    foot = np.vstack([[-T.PLATE, 0], T.sweep_profile()[:, ::-1][::-1][:-1], [T.TOE_N, T.TOE_T], [T.TOE_N, 0]])
    sw = T.sweep_profile()
    foot = np.vstack([[-T.PLATE, 0], [-T.PLATE, T.BASE_H], np.column_stack([sw[1:-1, 1], sw[1:-1, 0]]), [T.TOE_N, T.TOE_T], [T.TOE_N, 0]])
    ax.add_patch(Polygon(foot, closed=True, fc="#8a5a33", ec="k", lw=0.6))
    for c in T.BEAM_AT:
        ax.add_patch(Rectangle((-T.PLATE, c - T.BEAM_ROOT / 2 + travel / 2), T.BEAM_Z, T.BEAM_ROOT, fc="#c9a57a", ec="k", lw=0.4))
    bar = T.bar_profile()
    ax.add_patch(Polygon(np.column_stack([bar[:, 1] - T.PLATE, bar[:, 0] + travel]), closed=True, fc="#8a5a33", ec="k", lw=0.6))
    lean = T.PEG_H * np.tan(np.radians(T.PEG_LEAN)); ps = T.PEG_S + travel
    ax.add_patch(Polygon([(0, ps - 2.5), (0, ps + 2.5), (T.PEG_H, ps + 2.5 - lean), (T.PEG_H, ps - 2.5 - lean)], closed=True, fc="0.25", ec="k", lw=0.5))
    # the film: up from the peg, and a long strip's tail down the face, round the sweep and out
    a = np.radians(np.linspace(-90, -180, 30))
    tail = np.vstack([[0.25, ps - 3.2], [0.25, T.BASE_H], np.column_stack([T.SWEEP + (T.SWEEP - 0.25) * np.sin(a), T.TOE_T + T.SWEEP + (T.SWEEP - 0.25) * np.cos(a)]), [18.5, T.TOE_T + 0.25]])
    ax.plot(tail[:, 0], tail[:, 1], color=FILM, lw=2.2); ax.plot([0.25, 0.25], [ps + 3.2, 62], color=FILM, lw=2.2)
    ax.plot([0.25, 0.25], [ps - 3.2, ps + 3.2], color=FILM, lw=1.0, ls=":")
    ax.annotate("hole on the peg:\nthe film is not bent here", xy=(2, ps), xytext=(9, ps + 9), fontsize=8, arrowprops=dict(arrowstyle="->", lw=0.7))
    ax.annotate("bar's edge rounded at %.1f:\nthe smallest radius the film meets" % T.NOSE_R, xy=(-0.3, T.BAR[1] + travel), xytext=(-40, 44), fontsize=8, arrowprops=dict(arrowstyle="->", lw=0.7))
    ax.annotate("sweep %.1f: the tail of a long\nstrip turns out along the comb" % T.SWEEP, xy=(2.5, 6), xytext=(9, 15), fontsize=8, arrowprops=dict(arrowstyle="->", lw=0.7))
    ax.annotate("one wood screw", xy=(T.SCREW_N, 1.5), xytext=(13, -9), fontsize=8, arrowprops=dict(arrowstyle="->", lw=0.7))
    ax.plot([T.SCREW_N, T.SCREW_N], [-T.FLOOR - 10, T.TOE_T], color="0.4", lw=2.5)
    ax.text(1.5, 58, "to the pictures", fontsize=8, color=FILM)
    ax.axvline(19, color="0.6", lw=0.6, ls="--"); ax.text(19.5, 30, "frame's face", fontsize=7, rotation=90, color="0.4")
    ax.set_xlim(-42, 30); ax.set_ylim(-15, 64); ax.set_aspect("equal"); ax.axis("off")
    ax.set_title("Section through a bottom holder: the film's path", fontsize=11)


def panel_steps(ax):
    """Three sketches: dot and punch on the jig, hang the top, hook the bottom."""
    half = T.FILM_W / 2
    # 1: the jig (shortened in the middle)
    ax.add_patch(Rectangle((-12, 37), 24, 84, fc="#c9a57a", ec="k", lw=0.6))
    for y, flip in ((20, 1), (138, -1)):
        ax.add_patch(Rectangle((-34, y - 17 if flip > 0 else y - 17), 68, 34, fc="#c9a57a", ec="k", lw=0.6))
    ax.add_patch(Rectangle((-half, 10), T.FILM_W, 138, fc=FILM, ec="k", lw=0.4, alpha=0.75))
    for y in (20, 138):
        for u in (-20, 20):
            ax.add_patch(Circle((u, y), T.PUNCH / 2, fc="white", ec="k", lw=0.6))
    ax.plot([-44, -40, -44, -40], [72, 76, 80, 84], color="k", lw=0.8); ax.plot([40, 44, 40, 44], [72, 76, 80, 84], color="k", lw=0.8)
    ax.annotate("", xy=(48, 138), xytext=(48, 20), arrowprops=dict(arrowstyle="<->", lw=0.8)); ax.text(50, 79, "%.0f" % T.HOLES_D, fontsize=9, rotation=90, va="center")
    ax.text(0, -6, "1  once per strip: lay it on the jig,\nslide it till the pictures sit as you like,\ndot through the four pen holes, punch", fontsize=8.5, ha="center", va="top")
    # 2 and 3: the door's two ends
    for x0, hooked, label in ((130, False, "2  hang the top holes\non the top pegs"), (250, True, "3  pull the tail down by its\nblank end; hook the bottom holes on")):
        tr = T.pull(T.HOLES_D)[1] if hooked else 0.0
        for flip, base in ((-1, 158), (1, 0)):
            o = T.outline(tr if (hooked or False) else 0.0)
            for key in ("foot", "fixed post", "moving post", "bar"):
                ax.add_patch(Polygon(np.column_stack([x0 + o[key][:, 0], base + flip * o[key][:, 1]]), closed=True, fc="#8a5a33", ec="k", lw=0.5))
            for leaf in o["leaves"]:
                ax.add_patch(Polygon(np.column_stack([x0 + leaf[:, 0], base + flip * leaf[:, 1]]), closed=True, fc="#c9a57a", ec="k", lw=0.3))
        top_peg = 158 - T.PEG_S - tr
        bottom_peg = T.PEG_S + tr
        end = bottom_peg - 12 if hooked else bottom_peg + 14
        ax.add_patch(Rectangle((x0 - half, end), T.FILM_W, top_peg + 10 - end, fc=FILM, ec="k", lw=0.4, alpha=0.75))
        for u in (-20, 20):
            ax.add_patch(Circle((x0 + u, top_peg), T.PEG / 2, fc="0.2", ec="k", lw=0.4))
            ax.add_patch(Circle((x0 + u, bottom_peg), T.PEG / 2, fc="0.2", ec="k", lw=0.4))
            if not hooked:
                ax.add_patch(Circle((x0 + u, end + 10), T.PUNCH / 2, fc="white", ec="k", lw=0.5))
        ax.plot([x0 - 44, x0 - 40, x0 - 44, x0 - 40], [72, 76, 80, 84], color="k", lw=0.8)
        if hooked:
            ax.annotate("", xy=(x0 + 44, bottom_peg - 16), xytext=(x0 + 44, bottom_peg + 6), arrowprops=dict(arrowstyle="->", lw=1.2))
        ax.text(x0, -6, label, fontsize=8.5, ha="center", va="top")
    ax.text(190, 79, "(door shortened;\ntwist not drawn)", fontsize=7, ha="center", color="0.4")
    ax.set_xlim(-50, 300); ax.set_ylim(-34, 164); ax.set_aspect("equal"); ax.axis("off")
    ax.set_title("Loading: punch once, then two moves", fontsize=11)


def sheet(path):
    fig = plt.figure(figsize=(21, 19))
    grid = fig.add_gridspec(3, 3, height_ratios=[1.0, 1.25, 1.0])
    views = [("The holder alone, as it prints: foot, two spring leaves, bar with two pegs", [(kit.to_mesh(T.holder()), PRINT, 0.2)], -62, 38, 0.11, grid[0, 0]),
             ("The punching jig: two ends and four links, clipped together (no screws)", [(kit.to_mesh(p), PRINT, 0.2) for p in T.jig()], -62, 42, 0.12, grid[0, 1]),
             ("The test plate: 2 seats, 2 holders, the jig's 2 ends", [(kit.to_mesh(T.proof_plate()), PRINT, 0.2)], -60, 48, 0.16, grid[0, 2]),
             ("Top end in the frame, from the front: middle strip, a fin each side", end_scene(True), -68, 14, 0.2, grid[1, 0]),
             ("Bottom end, from the REAR: that holder stands turned half round,\nso the strip arrives with its half-twist", end_scene(False), 112, 18, 0.2, grid[1, 1])]
    for title, scene, az, el, pixel, cell in views:
        ax = fig.add_subplot(cell); ax.imshow(render.render(scene, az, el, pixel)); ax.axis("off"); ax.set_title(title, fontsize=11)
    panel_section(fig.add_subplot(grid[1, 2]))
    panel_spring(fig.add_subplot(grid[2, 0]))
    panel_steps(fig.add_subplot(grid[2, 1:]))
    fig.suptitle("Tenda: a 120 strip hung on two pegs at each end, tensioned by the holder's own printed springs. UNTRIED: nothing printed, no film punched.", fontsize=15)
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    fig.savefig(path, dpi=70, facecolor="white"); plt.close(fig)
