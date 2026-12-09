import os, sys, json, numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.path import Path
from matplotlib.patches import PathPatch
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common3 import *

TITLES = {"lamina": "Pinza Lamina", "tirante": "Pinza Tirante", "vite": "Pinza Vite"}
BED = PARTING_Z


def side_cut(path, y):
    solid = load(path).translate([0, -y, 0]).rotate([-90.0, 0, 0])
    return [np.asarray(polygon) * np.array([1, 1]) for polygon in solid.slice(0.0).to_polygons()]


def plan_cut(path, height):
    return [np.asarray(polygon) for polygon in load(path).slice(height).to_polygons()]


def draw(axis, polygons, colour):
    if not polygons:
        return
    vertices, codes = [], []
    for polygon in polygons:
        vertices += list(polygon) + [polygon[0]]
        codes += [Path.MOVETO] + [Path.LINETO] * (len(polygon) - 1) + [Path.CLOSEPOLY]
    axis.add_patch(PathPatch(Path(vertices, codes), facecolor=colour, edgecolor="black", linewidth=0.5))


def dimension(axis, start, end, text, offset=(0, 0), colour="#0b3d91"):
    axis.annotate("", start, end, arrowprops={"arrowstyle": "<->", "color": colour, "linewidth": 1.2})
    axis.text((start[0] + end[0]) / 2 + offset[0], (start[1] + end[1]) / 2 + offset[1], text, color=colour, fontsize=9.5, ha="center", va="center", bbox={"facecolor": "white", "edgecolor": "none", "pad": 0.6, "alpha": 0.85})


def note(axis, point, where, text):
    axis.annotate(text, point, where, fontsize=9.5, ha="center", arrowprops={"arrowstyle": "-", "color": "black", "linewidth": 0.8}, bbox={"facecolor": "white", "edgecolor": "none", "pad": 0.6, "alpha": 0.85})


def figure_for(name, axes):
    facts = json.load(open("%s/%s/facts.json" % (OUT, name)))
    folder = "%s/%s/%s" % (OUT, name, name)
    pivot_x, pivot_z, arm = facts["pivot_x"], facts["pivot_z"], facts["switch_arm"]
    switch_x, switch_z = -SWITCH_RADIUS, BED + SWITCH_TOP
    side, plan = axes
    for path, colour in (("-bottom.stl", "#b48ad6"), ("-fixed-only.stl", "#d9d7d2"), ("-key-only.stl", "#e9a23b")):
        draw(side, side_cut(folder + path, 0.0), colour)
    angles = np.linspace(0, 2 * np.pi, 400)
    side.plot(BALL_RADIUS * np.cos(angles), BALL_CENTRE_Z + BALL_RADIUS * np.sin(angles), color="#a01414", linewidth=1.5)
    side.add_patch(plt.Rectangle((switch_x - 3.0, switch_z - 2.5), 6.0, 2.5, facecolor="#444444", alpha=0.45, edgecolor="black", linewidth=0.5))
    side.plot([switch_x], [switch_z], marker="+", color="red", markersize=14, markeredgewidth=2.2)
    side.plot([pivot_x], [pivot_z], marker="o", color="black", markersize=8)
    side.axhline(BED, color="black", linewidth=0.5, linestyle=":")
    dimension(side, (pivot_x, BED - 2.2), (switch_x, BED - 2.2), "switch arm %.1f" % arm)
    side.plot([pivot_x, pivot_x], [pivot_z, BED - 2.6], color="#0b3d91", linewidth=0.6); side.plot([switch_x, switch_x], [switch_z, BED - 2.6], color="#0b3d91", linewidth=0.6)
    dimension(side, (switch_x + 4.6, BED), (switch_x + 4.6, BED + facts["pad"]), "pad %.1f" % facts["pad"], offset=(2.6, 0))
    note(side, (switch_x, switch_z), (switch_x + 9.5, BED - 4.4), "switch tip at 1.7 (brief),\n1.45 to 1.5 on the Ploopy pad")
    stop_z = (facts["key_top"] if facts["key_top"] else 8.0 if name == "vite" else 12.0)
    note(side, (facts["chord_x"] + facts["chord_gap"] / 2, min(stop_z, 9.0) - 1.0), (facts["chord_x"] + 9.0, 14.5), "gap %.1f behind the key:\nthe face stop" % facts["chord_gap"])
    for height in (4.0, 7.0, 10.0):
        z = BED + height
        face_x = facts["face_foot_x"] + height * facts["lean"] + max(0.0, 1.6 - (10.6 - height) ** 2 / 60.0)
        side.annotate("", (face_x, z), (face_x - 5.5, z), arrowprops={"arrowstyle": "-|>", "color": "black", "linewidth": 1.6})
        side.text(face_x - 6.0, z, "%d" % height, fontsize=9.5, ha="right", va="center")
    side.text(facts["face_foot_x"] - 6.5, BED + 11.3, "thumb,\nmm above joint", fontsize=9, ha="center")
    note(side, (pivot_x, pivot_z), (pivot_x - 5.0, BED - 4.4), "pivot line,\n%.1f from ball axis" % -pivot_x)
    side.set_xlim(-44, -6); side.set_ylim(BED - 6.0, 18.5); side.set_aspect("equal"); side.grid(alpha=0.2)
    side.set_title("%s: section at 9 o'clock through the switch (y = 0). Orange key, grey fixed top, purple bottom." % TITLES[name], fontsize=11)
    side.set_xlabel("mm from the ball axis (thumb side is left)"); side.set_ylabel("mm (joint plane dotted)")
    height = BED + 0.2
    for path, colour in (("-fixed-only.stl", "#d9d7d2"), ("-key-only.stl", "#e9a23b")):
        draw(plan, [polygon[:, ::-1] * np.array([1, 1]) for polygon in plan_cut(folder + path, height)], colour)
    plan.plot([-30, 30], [pivot_x, pivot_x], color="black", linewidth=0.8, linestyle="--")
    plan.plot([0], [switch_x], marker="+", color="red", markersize=14, markeredgewidth=2.2)
    half, free, width = facts["key_half"], facts["free"], facts["width"]
    if facts["hinge"] == "torsion":
        dimension(plan, (half, pivot_x + width / 2 + 1.9), (half + free, pivot_x + width / 2 + 1.9), "free %.1f" % free, offset=(0, 1.0))
        dimension(plan, (half + free + 2.6, pivot_x - width / 2), (half + free + 2.6, pivot_x + width / 2), "%.1f wide\n(%d lines)" % (width, round(width / LINE)), offset=(3.4, 0))
        note(plan, (-(half + free / 2), pivot_x), (-(half + 2.5), pivot_x + 7.5), "web %.1f thick (%d layers),\nslots 1.0 each side" % (facts["thickness"], round(facts["thickness"] / 0.2)))
    else:
        leaf_y = half + 1.0 + width / 2
        dimension(plan, (leaf_y + width / 2 + 1.7, pivot_x - free / 2), (leaf_y + width / 2 + 1.7, pivot_x + free / 2), "free %.1f" % free, offset=(2.8, 0))
        dimension(plan, (leaf_y - width / 2, pivot_x - free / 2 - 2.6), (leaf_y + width / 2, pivot_x - free / 2 - 2.6), "%.1f (%d lines)" % (width, round(width / LINE)), offset=(0, -1.0))
        note(plan, (-leaf_y, pivot_x), (-(half - 6.0), pivot_x + 2.4), "strap %.1f thick (%d layers),\nslots 1.0 each side" % (facts["thickness"], round(facts["thickness"] / 0.2)))
        note(plan, (-(leaf_y), pivot_x + free / 2 + 1.4), (-(half + 9.0), pivot_x + 10.0), "ear on the key")
    dimension(plan, (-half, facts["face_foot_x"] - 1.6), (half, facts["face_foot_x"] - 1.6), "key %.0f long" % (2 * half), offset=(0, -1.0))
    dimension(plan, (-POCKET_HALF, -POCKET_NEAR + 2.0), (POCKET_HALF, -POCKET_NEAR + 2.0), "switch pocket 14.4 x 6.8", offset=(0, 1.0))
    plan.set_xlim(-31, 31); plan.set_ylim(-37.5, -11); plan.set_aspect("equal"); plan.grid(alpha=0.2)
    plan.set_title("%s: plan cut 0.2 mm above the bed (first layer). Dashed: pivot line." % TITLES[name], fontsize=11)
    plan.set_xlabel("mm along the key (toward the back of the desk is left)"); plan.set_ylabel("mm from the ball axis")


names = ["lamina", "tirante", "vite"]
figure, axes = plt.subplots(3, 2, figsize=(21, 24))
for row, name in zip(axes, names):
    figure_for(name, row)
figure.tight_layout(); figure.savefig(OUT + "/mechanism-sections.png", dpi=72, facecolor="white"); plt.close(figure)
for name in names:
    figure, row = plt.subplots(1, 2, figsize=(21, 8.5))
    figure_for(name, row)
    figure.tight_layout(); figure.savefig("%s/%s/%s-section.png" % (OUT, name, name), dpi=72, facecolor="white"); plt.close(figure)
