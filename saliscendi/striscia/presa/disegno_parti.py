"""The picture for the second round: parti.png. Only drawing lives here; every number comes from parti.py."""
import numpy as np, trimesh, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Rectangle, Circle
from manifold3d import Manifold
import parti as P
from parti import kit
import render

GAP_TO_FIN = 6.7     # least distance from drawn film to a fin's face, as curva/curva.py prints it for strips that leave the cores

WOOD = np.array([0.36, 0.19, 0.08]); PRINT = np.array([0.20, 0.12, 0.07]); PALE = np.array([0.90, 0.86, 0.76]); AMBER = np.array([0.85, 0.47, 0.12])


def dim(ax, a, b, text, off=(0, 0), size=11, ha="center", va="center"):
    ax.annotate("", a, b, arrowprops=dict(arrowstyle="<->", color="k", lw=0.9, shrinkA=0, shrinkB=0), zorder=30)
    ax.text((a[0] + b[0]) / 2 + off[0], (a[1] + b[1]) / 2 + off[1], text, fontsize=size, ha=ha, va=va, zorder=31)


def note(ax, xy, to, text, ha="left", size=11):
    ax.annotate(text, xy, to, fontsize=size, ha=ha, va="center", arrowprops=dict(arrowstyle="->", lw=0.9), zorder=40)


def shot(groups, azimuth, elevation, pixel=0.16):
    """groups: (solids in zone coordinates, colour, gloss). y is turned up for the renderer."""
    mesh = lambda solids: trimesh.util.concatenate([kit.to_mesh(s.rotate([90, 0, 0])) for s in solids])
    img = render.render([(mesh(s), c, g) for s, c, g in groups], azimuth, elevation, pixel)
    return img


def comb_view():
    """Left end of both rails, brought close together: stubs and pegs below, forks above, one fin slid half on."""
    L = P.layout_84()
    top_angles, bottom_angles = P.cradle_angles()
    low = P.rail_combs(L, "stub", bottom_angles)[0]
    high = P.rail_combs(L, "fork", top_angles, top=True)[0].rotate([180, 0, 0]).translate([0, 150, 0])
    keep = Manifold.cube([400, 110, 200]).translate([-10, 0, -100])
    foot = P.fin_in_door(L["fins"][0])[0] ^ keep
    foot2 = (P.fin_in_door(L["fins"][1])[0] ^ keep).translate([0, 0, 30])
    rail = Manifold.cube([200, 20, 38]).translate([-10, -20, -19])
    return shot([([rail, rail.translate([0, 174, 0])], WOOD * 1.3, 0.3), ([low, high], PRINT * 1.9, 0.3), ([foot, foot2], PALE, 0.2)], -62, 24)


def joint_view():
    a = P.fin_segment(50.0, length=90.0)
    b = P.turned_over(P.fin_segment(50.0, length=90.0)).translate([90 - P.LAP, 0, 0])
    lay = lambda m, dz: m.rotate([-90, 0, 0]).translate([0, 0, dz])           # print frame -> the renderer's, lying flat
    mesh = lambda solids: trimesh.util.concatenate([kit.to_mesh(s) for s in solids])
    return render.render([(mesh([a]), PALE, 0.2), (mesh([b.translate([0, 26, 7])]), PALE * 0.85, 0.2)], -110, 38, 0.12)


def draw_joint(ax):
    """Two laps in section (s along, t through the thickness), 4 x scale in t."""
    k = 4.0
    def lap_outline(flip):
        r, h, f = P.RAIL_ROOT / 2, P.RAIL_H, P.JOINT_FIT
        pts = [(-24, 0), (P.LAP, 0), (P.LAP, P.LAP_T), (P.GROOVE_AT + r + f, P.LAP_T), (P.GROOVE_AT + r + f + h + f, P.LAP_T - h - f), (P.GROOVE_AT - r - f - h - f, P.LAP_T - h - f),
               (P.GROOVE_AT - r - f, P.LAP_T), (P.RAIL_AT + r, P.LAP_T), (P.RAIL_AT + r + h, P.LAP_T + h), (P.RAIL_AT - r - h, P.LAP_T + h), (P.RAIL_AT - r, P.LAP_T), (0, P.LAP_T), (0, P.FIN_T), (-24, P.FIN_T)]
        pts = np.array(pts, float)
        if flip:
            pts = np.column_stack([P.LAP - pts[:, 0], P.FIN_T - pts[:, 1]])
        return pts * [1, k]
    low = lap_outline(False); low[:, 0] = P.LAP - low[:, 0]      # this segment's end is on the right
    high = lap_outline(False); high = np.column_stack([high[:, 0], P.FIN_T * k - high[:, 1]])
    ax.add_patch(Polygon(low, facecolor=PALE, edgecolor="k", lw=0.8)); ax.add_patch(Polygon(high + [0, 0], facecolor=PALE * 0.82, edgecolor="k", lw=0.8))
    dim(ax, (0, -3), (P.LAP, -3), "lap %.0f" % P.LAP, off=(0, -2.5))
    dim(ax, (P.LAP + 3, 0), (P.LAP + 3, P.LAP_T * k), "%.2f" % P.LAP_T, off=(2, 0), ha="left")
    dim(ax, (-27, 0), (-27, P.FIN_T * k), "fin %.1f" % P.FIN_T, off=(-2, 0), ha="right")
    note(ax, (P.LAP - P.RAIL_AT, (P.LAP_T + 0.6) * k), (P.LAP - 2, P.FIN_T * k + 8), "rail %.0f from the end:\n%.1f at root, %.1f at top, %.1f high" % (P.RAIL_AT, P.RAIL_ROOT, P.RAIL_ROOT + 2 * P.RAIL_H, P.RAIL_H))
    note(ax, (P.LAP - P.GROOVE_AT, (P.LAP_T - 0.6) * k), (-20, -10), "groove %.0f from the end,\n%.1f clearance a flank" % (P.GROOVE_AT, P.JOINT_FIT), ha="center")
    ax.text(-24, P.FIN_T * k + 12, "Section through a joint (thickness drawn 4 x). Both pieces are the same end;\none is turned over. They go together by sliding across the fin's depth.", fontsize=11, va="bottom")
    ax.set_xlim(-40, 66); ax.set_ylim(-17, P.FIN_T * k + 26); ax.set_aspect("equal"); ax.axis("off")


def draw_stance(ax, stance):
    labels = list(stance)
    for i, label in enumerate(labels[::-1]):
        r = stance[label]
        ax.barh(i, r["elastic"], color=PRINT * 2.2); ax.barh(i, r["slack"], left=r["elastic"], color=AMBER)
        ax.text(r["total"] + 0.15, i, "%.1f" % r["total"], va="center", fontsize=11)
    ax.axvline(GAP_TO_FIN, color="crimson", lw=1.5); ax.text(GAP_TO_FIN + 0.05, len(labels) - 0.45, "film to fin %.1f" % GAP_TO_FIN, color="crimson", fontsize=11, va="bottom", ha="left")
    ax.set_yticks(range(len(labels))); ax.set_yticklabels(labels[::-1], fontsize=10.5)
    ax.set_xlabel("mm sideways at mid-height under 1 N (brown: bending, amber: looseness)", fontsize=11); ax.set_xlim(0, 10.5)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)


def draw_grip(ax):
    k = 1.0
    for ring in P.grip_section().to_polygons():
        ax.add_patch(Polygon(np.asarray(ring), facecolor=PRINT * 2.0, edgecolor="none"))
    ax.add_patch(Polygon([(-1.2, -1.2 * 1.732 * 0 - 3.5), (1.2, -3.5), (3.5, 0), (1.2, 3.5), (-1.2, 3.5), (-3.5, 0), (-1.2, -3.5)], facecolor=PRINT * 1.2, edgecolor="none"))
    phi_r, r_r = P.roller_seat()
    c = P._polar(r_r, phi_r)[0]
    ax.add_patch(Circle(c, P.ROLLER / 2, facecolor="0.75", edgecolor="k", lw=0.8, zorder=5))
    # the film: down from above onto the core, round it under the lip and under the roller, its end against the ramp
    wrap = np.linspace(-150, P.HOOD_ARC - 4, 200)
    path = P._polar(P.ANVIL_R + 0.25, wrap)
    start = path[0]; tangent = np.array([np.sin(np.radians(wrap[0])), -np.cos(np.radians(wrap[0]))])
    path = np.vstack([start + tangent * 26, path])
    ax.plot(path[:, 0], path[:, 1], color=AMBER, lw=2.6, alpha=0.75, zorder=6)
    g = P.grip_numbers()
    note(ax, c, (15, 9), "loose roller %.1f:\na pull on the film rolls it\ninto the narrowing channel" % P.ROLLER)
    note(ax, P._polar(P.ANVIL_R + 0.3, 0)[0], (14, -8), "lip: channel %.1f wide" % P.LIP_GAP)
    note(ax, P._polar(P.ANVIL_R + 2.5, P.HOOD_ARC + 25)[0], (-9, 20), "ramp behind the hood: the leader's end\nstops against it; spare film winds up it", ha="center")
    note(ax, P._polar(P.ANVIL_R, 215)[0], (-22, -13), "core radius %.1f:\nthe tightest bend\nthe film meets" % P.ANVIL_R, ha="center")
    note(ax, P._polar(P.ANVIL_R + P.BACK_GAP + P.HOOD_T, 80)[0], (13, 17), "hood %.1f thick, %.1f from the axis at most" % (P.HOOD_T, g["envelope_r"]))
    ax.text(path[0, 0] - 1.5, path[0, 1] - 2, "to the strip", fontsize=10.5, color=AMBER * 0.8, va="center", ha="right")
    ax.text(-30, -19, "Wedge %.1f deg: locks if friction is over %.2f. Leader inside %.0f mm.\nUp to %.2f turn of spare film winds on the bare core.\nHood gives way at about %.1f N of pull (crude); the spool weighs 0.1 to 1 N." % (
        g["wedge_deg"], g["friction_needed"], g["leader_inside"], g["free_turn"], g["pull_out_N"]), fontsize=11, va="top")
    ax.set_xlim(-31, 37); ax.set_ylim(-27, 23); ax.set_aspect("equal"); ax.axis("off")


def grip_view():
    body = P.grip_body()
    cut = body ^ Manifold.cube([40, 40, 40]).translate([-20, -20, 0])          # the lower 40 mm, so the channel shows
    pin = P.roller(38).rotate([0, -90, 0])
    phi, r = P.roller_seat(); c = P._polar(r, phi)[0]
    pin = pin.translate([c[0] + P.ROLLER / 2 - 0.1 - P.ROLLER / 2, c[1], 19 + P.FLANGE_T])
    mesh = lambda s: kit.to_mesh(s)
    return render.render([(mesh(cut), PRINT * 1.9, 0.3), (mesh(pin.translate([0, 0, 8])), np.array([0.75, 0.75, 0.75]), 0.4)], -35, 42, 0.07)


def draw_hang(ax, results):
    weights = sorted(results["hang"])
    for label, colour in (("twisted", AMBER), ("flat", PRINT * 2.2)):
        lo = [results["hang"][w][label][0]["x_max"] for w in weights]; hi = [results["hang"][w][label][1]["x_max"] for w in weights]
        ax.fill_between(weights, lo, hi, color=colour, alpha=0.35, label="%s strip: between film stiff in its plane and film as a string" % label)
        ax.plot(weights, hi, color=colour, lw=1.5); ax.plot(weights, lo, color=colour, lw=1.5, ls="--")
    ax.axhline(GAP_TO_FIN, color="crimson", lw=1.5); ax.text(1.0, GAP_TO_FIN + 0.3, "film to fin %.1f mm" % GAP_TO_FIN, color="crimson", fontsize=11, ha="right")
    ax.axhline(GAP_TO_FIN - 3.1, color="crimson", lw=1.0, ls=":"); ax.text(1.0, GAP_TO_FIN - 2.8, "less the fin's own 3.1 mm under a 1 N touch", color="crimson", fontsize=10, ha="right")
    ax.set_xscale("log"); ax.minorticks_off(); ax.set_xticks(weights); ax.set_xticklabels(["%.2f N\n(%d g)" % (w, round(w / 9.81 * 1000)) for w in weights], fontsize=10.5)
    ax.set_ylabel("belly towards a fin, mm", fontsize=11); ax.set_xlabel("weight of the floating lower spool", fontsize=11); ax.set_ylim(0, 28)
    ax.legend(fontsize=10, loc="upper right", frameon=False, bbox_to_anchor=(1.0, 0.92))
    ax.set_title("Far strip, door swung a quarter turn in 1 s: how far it bellies sideways", fontsize=14)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)


def draw_layout(ax):
    """Both combs from above (x across, z through the door): 84 mm above, 63.07 mm below."""
    for row, (L, hold, angles, label) in enumerate(((P.layout_84(), "stub", P.cradle_angles()[1], "84 mm, mid rail: stubs and cradle seats"), (P.layout_63(), "fork", None, "63.07 mm (Persiana): forks only"))):
        z0 = -row * 62.0
        for a, b in zip(L["cuts"][:-1], L["cuts"][1:]):
            ax.add_patch(Rectangle((a + 0.6, z0 - 19), b - a - 1.2, 38, facecolor=PRINT * 2.6, edgecolor="none"))
            ax.text((a + b) / 2, z0 - 25, "%.1f" % (b - a), fontsize=10, ha="center", va="top")
        for x in L["fins"]:
            if hold == "stub":
                side = P.fin_side(x)
                ax.add_patch(Rectangle((x if side > 0 else x - 2.6, z0 - 19), 2.6, 38, facecolor="k", edgecolor="none"))
            else:
                for face in (-1, 1):
                    for s in (-1, 1):
                        ax.add_patch(Rectangle((x + s * P.FORK_SLOT / 2 - (P.FORK_T if s < 0 else 0), z0 + face * 16 - (3 if face < 0 else 0)), P.FORK_T, 3, facecolor="k", edgecolor="none"))
        for i, x in enumerate(L["strips"]):
            c, s = np.cos(np.radians(angles[i])), np.sin(np.radians(angles[i]))
            for a in (-P.PEG_ALONG, P.PEG_ALONG):
                for b in (-P.PEG_OFF, P.PEG_OFF):
                    ax.add_patch(Circle((x + a * c - b * s, z0 + a * s + b * c), P.PEG / 2, facecolor="k", edgecolor="none"))
            base = np.array([(-38.3, -7), (38.3, -7), (38.3, 7), (-38.3, 7)])
            ax.add_patch(Polygon(np.column_stack([x + base[:, 0] * c - base[:, 1] * s, z0 + base[:, 0] * s + base[:, 1] * c]), facecolor="none", edgecolor=AMBER, lw=1.0))
            ax.add_patch(Circle((x, z0), P.PIVOT_HOLE / 2, facecolor="w", edgecolor="none"))
        ax.text(0, z0 + 22, label, fontsize=11.5, va="bottom")
    ax.text(762, 22, "black: fin holds and stop pegs; amber outline: a cradle's base at its printed angle", fontsize=10.5, ha="right", va="bottom")
    ax.set_xlim(-8, 770); ax.set_ylim(-98, 34); ax.set_aspect("equal"); ax.axis("off")


def sheet(path, made, results):
    fig = plt.figure(figsize=(34, 21))
    grid = fig.add_gridspec(3, 4, height_ratios=[1.15, 1.0, 0.55], width_ratios=[1.15, 1.0, 1.0, 1.0])
    t = lambda ax, s: ax.set_title(s, fontsize=15)
    ax = fig.add_subplot(grid[0, 0]); ax.imshow(comb_view()); ax.axis("off"); t(ax, "The comb: stubs and angle pegs below, forks above\n(rails drawn close together; one fin foot slid half on)")
    ax = fig.add_subplot(grid[0, 1]); draw_joint(ax); t(ax, "The fin joint: half-lap, dovetail rail and groove")
    ax = fig.add_subplot(grid[0, 2]); ax.imshow(joint_view()); ax.axis("off"); t(ax, "Two segment ends, one turned over and lifted off")
    ax = fig.add_subplot(grid[0, 3]); draw_stance(ax, results["stance"]); t(ax, "Does the fin stand? Five segments, 1 N at mid-height")
    ax = fig.add_subplot(grid[1, 0]); draw_grip(ax); t(ax, "The leader grip, in section: a roller wedged under a hood")
    ax = fig.add_subplot(grid[1, 1]); ax.imshow(grip_view()); ax.axis("off"); t(ax, "Lower 40 mm of the grip with its roller lifted out\n(the hood stands on the ramp behind it; the channel is open at the top)")
    ax = fig.add_subplot(grid[1, 2:]); draw_hang(ax, results)
    ax = fig.add_subplot(grid[2, :]); draw_layout(ax); t(ax, "Both combs from above: the pitch is printed; three segments a rail at 84 mm (the slab's window), five for Persiana (the old 762 mm zone)")
    fig.suptitle("Presa, second round: the comb, the fin joint, the leader grip and the hanging-strip mechanics for the merged design (nothing printed or tried)", fontsize=22)
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    fig.savefig(path, dpi=75, facecolor="white"); plt.close(fig)
