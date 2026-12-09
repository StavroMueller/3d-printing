import os, sys, json, numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common4 import *

STEMS = {"base (Pinza Vite)": ROOT + "/variants/concepts3/vite-m3/vite-m3", "trifoglio": OUT + "/trifoglio/trifoglio", "corona": OUT + "/corona/corona", "sospeso": OUT + "/sospeso/sospeso"}
COLOURS = {"base (Pinza Vite)": "#888888", "trifoglio": "#1b7f3b", "corona": "#b3541e", "sospeso": "#1f4fa3"}


def outer(section):
    return [np.asarray(polygon) for polygon in section.to_polygons() if signed_area(np.asarray(polygon)) > 50]


def trace(axis, polygons, colour, style, label, width):
    for index, polygon in enumerate(polygons):
        closed = np.vstack([polygon, polygon[:1]])
        axis.plot(closed[:, 0], closed[:, 1], color=colour, linestyle=style, linewidth=width, label=label if index == 0 else None)


figure, (plan, front, side) = plt.subplots(1, 3, figsize=(30, 11), gridspec_kw={"width_ratios": [1.15, 1.1, 1.1]})
for name, stem in STEMS.items():
    top, bottom = load(stem + "-top.stl"), load(stem + "-bottom.stl")
    width = 3.2 if name.startswith("base") else 1.8
    trace(plan, outer(top.slice(PARTING_Z + 0.05)), COLOURS[name], "-", name + ": top at the joint", width)
    trace(plan, outer(bottom.slice(DESK_Z + 1.2)), COLOURS[name], ":", name + ": foot on the desk", width * 0.7)
    whole = top + bottom
    trace(front, outer(whole.rotate([-90.0, 0, 0]).project()), COLOURS[name], "-", name, width)
    trace(side, outer(whole.rotate([0, 0, -90.0]).rotate([-90.0, 0, 0]).project()), COLOURS[name], "-", name, width)
    facts = stem.rsplit("/", 1)[0] + "/facts.json"
    for foot in json.load(open(facts)).get("form", {}).get("feet", []):
        plan.add_patch(plt.Circle(foot, 4.0, fill=False, color=COLOURS[name], linewidth=1.0))
angles = np.linspace(0, 2 * np.pi, 200)
plan.plot(BALL_RADIUS * np.cos(angles), BALL_RADIUS * np.sin(angles), color="#a01414", linewidth=1.2)
plan.add_patch(plt.Rectangle((-34.0, -12.0), 14.1, 24.0, fill=False, color="black", linewidth=1.0, hatch="//"))
plan.text(-27.0, 0.0, "key", ha="center", va="center", fontsize=11, bbox={"facecolor": "white", "edgecolor": "none"})
plan.text(0.0, -47.5, "you sit here", ha="center", fontsize=12)
for axis in (front, side):
    axis.plot(BALL_RADIUS * np.cos(angles), BALL_CENTRE_Z + BALL_RADIUS * np.sin(angles), color="#a01414", linewidth=1.2)
    axis.axhline(DESK_Z, color="black", linewidth=0.8); axis.axhline(PARTING_Z, color="black", linewidth=0.5, linestyle=":")
    axis.set_ylim(DESK_Z - 3, 42); axis.set_xlim(-52, 52)
plan.set_xlim(-52, 54); plan.set_ylim(-50, 50)
plan.set_title("Plan. Solid: top outline at the joint. Dotted: foot on the desk. Circles: 8 mm rubber feet.", fontsize=13)
front.set_title("Front elevation (seen from your seat): silhouettes, key on the left", fontsize=13)
side.set_title("Side elevation (seen from the right, 3 o'clock): silhouettes", fontsize=13)
for axis in (plan, front, side):
    axis.set_aspect("equal"); axis.grid(alpha=0.2); axis.legend(fontsize=9, loc="upper right"); axis.set_xlabel("mm")
figure.tight_layout(); figure.savefig(OUT + "/outlines.png", dpi=60, facecolor="white")
