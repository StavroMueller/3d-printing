"""Scacchiera: Scandola's two planes laid out as a chequerboard. Every second cell, in both directions, is set 19 mm deeper.

Run:  PYTHONDONTWRITEBYTECODE=1 python3 -I saliscendi/rami/scacchiera.py   (writes scacchiera-*.stl and scacchiera.png beside this file)
One tile, 32 mm deep, two by two cells, the deep ones on one diagonal; it tiles the door without turning. A front cell is
Nuvola's. A deep cell is Nuvola's 19 mm further back, at the bottom of a well whose floor and roof slope; from behind it is
the front cells that lie at the bottom of square coffers 19.5 mm deep. No two deep cells share an edge, so every upright and
every bar has a well on one face and a coffer on the other: the 5 mm upright is a full wall 32 mm deep, stepping from face to face.
Same axes as Specchio: x right, y up from the row line, z back from the front face, which prints on the bed.
"""
import os, sys, types
import numpy as np
from manifold3d import Manifold, OpType
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comune, nuvola, scandola
from comune import door, kit, render, specchio
from saliscendi import ROD_HOLE, SEAM, groove, prism, row
from specchio import BEVEL, CHANNEL, FLARE, LIP, LIP_UP, MOUNT, OPEN_W, PITCH, PITCH_X, SCOOP_BELOW, SEAM_Y, SEAT, SIDE_GAP, STACK
from nuvola import HIGH, LIFT, LOW

NEAR = LIP                    # 3.0
FAR = 22.0                    # the deepest that keeps the tile inside the frame with 3 mm to spare each face; the search passes 24 too
NOSE = 2.0
SPLAY = 8.2                   # how far the well's floor and roof open at the face: 0.9 less than Scandola, which thickens the bar between a well and the cell over it
SLOPE = SPLAY / (FAR - NOSE)  # 0.41: the floor and roof lean 22 degrees
BEHIND = nuvola.DEPTH - LIP
DEPTH = FAR + BEHIND + 0.5    # 32
REAR = {NEAR: NEAR + BEHIND, FAR: FAR + BEHIND}
ROD_UP, ROD_Z = 3.5, 18.9     # the rod's centre above the mid row line and behind the front face: the one place with 1.2 mm of plastic all round it
RIDGE_Z = DEPTH / 2 - specchio.DEPTH / 2
PEG, PEG_FIT, PEG_HEAD, PEG_PROUD, PEG_TIP = scandola.PEG, scandola.PEG_FIT, scandola.PEG_HEAD, scandola.PEG_PROUD, scandola.PEG_TIP
REVEAL = (door.FRAME_DEEP - DEPTH) / 2


def plane(c, r):
    return FAR if (c + r) % 2 == 0 else NEAR


def section_far():
    p, rear, ledge = FAR, REAR[FAR], FAR + CHANNEL
    return [(LOW - SPLAY, 0), (LOW, p - NOSE), (LOW, p), (SEAT, p), (SEAT, rear - BEVEL), (SEAT - BEVEL, rear),
            (HIGH, rear), (HIGH, ledge + PITCH - HIGH), (PITCH, ledge), (PITCH, p),
            (HIGH + BEVEL, p), (HIGH, p - BEVEL), (HIGH, p - NOSE), (HIGH + SPLAY, 0)]


def plan_far(mid=PITCH_X / 2):
    w, ledge, rear = OPEN_W / 2, FAR + CHANNEL, REAR[FAR]
    right = [(w + BEVEL / 2, 0), (w, BEVEL / 2), (w, ledge), (w - FLARE, ledge + FLARE), (w - FLARE, rear - BEVEL), (w - FLARE + BEVEL, rear)]
    return [(mid + x, z) for x, z in right] + [(mid - x, z) for x, z in reversed(right)]


def far_lifts():
    """Nuvola's two cloud lifts carried out to the face along the well's slope. Each is cut in two pieces, in front of the nose and
    behind it, because one convex piece would cut a straight line from the face to the back and bite into the web round the rod."""
    ledge, nose = FAR + CHANNEL, FAR - NOSE
    head = comune.cloud_cut(nuvola.cloud(), HIGH, LIFT, lambda y, grow: [(y + SPLAY, -0.01), (y, nose)], nose - 0.01) \
        + comune.cloud_cut(nuvola.cloud(), HIGH, LIFT, lambda y, grow: [(y, nose - 0.02), (y, DEPTH + 0.01)], DEPTH)
    def scoop(y, grow):
        under = max(0.0, SEAT - y)
        return [(y, nose - 0.02), (y, ledge - under), (max(y, SEAT), ledge)]
    rise = -(LIP_UP + SCOOP_BELOW)
    foot = comune.cloud_cut(nuvola.cloud(), LOW, rise, lambda y, grow: [(y - SPLAY, -0.01), (y, nose)], nose - 0.01) + comune.cloud_cut(nuvola.cloud(), LOW, rise, scoop, DEPTH)
    return head + (foot ^ Manifold.cube([PITCH_X, 3 * PITCH, ledge + 1]).translate([0, -PITCH, -0.5]))


def coffer(p):
    """Behind a cell, from its own rear face to the tile's: straight sided, because its four walls are the walls of four wells."""
    z0, mid, half, reach = REAR[p], PITCH_X / 2, OPEN_W / 2 - FLARE + BEVEL, nuvola.LIFT_W / 2 + nuvola.EASE
    block = lambda x0, x1, y0, y1: Manifold.cube([x1 - x0, y1 - y0, DEPTH + 1 - z0]).translate([x0, y0, z0 - 0.01])
    return block(mid - half, mid + half, SEAT - BEVEL, HIGH) + block(mid - reach, mid + reach, HIGH - 1, HIGH + LIFT + BEVEL)


def void(p):
    if p == NEAR:
        return nuvola.cell_void() + coffer(NEAR)
    return (prism(section_far(), PITCH_X, "x") ^ prism(plan_far(), PITCH + 12, "y")) + far_lifts() + coffer(FAR)


def tile(cols=2, rows=2):
    w, h = cols * PITCH_X, rows * PITCH
    body = Manifold.cube([w - SEAM, h, DEPTH]).translate([0, SEAM_Y, 0]) + specchio.ridge(w - SEAM - 6).translate([3, SEAM_Y, RIDGE_Z])
    voids = {p: void(p) for p in (NEAR, FAR)}
    cut = [voids[plane(c, r)].translate([c * PITCH_X, r * PITCH, 0]) for c in range(cols) for r in range(rows + 1)]
    cut += [groove(h, "y").translate([c * PITCH_X, SEAM_Y, 0]) for c in range(cols + 1)]
    cut += [Manifold.cylinder(w + 2, ROD_HOLE / 2, ROD_HOLE / 2, 48).rotate([0, 90, 0]).translate([-1, r * PITCH + ROD_UP, ROD_Z]) for r in range(1, rows)]
    cut.append(specchio.ridge(w + 2, fit=0.2).translate([-1, h + SEAM_Y, RIDGE_Z]))
    hole = kit.slab(PEG + 2 * PEG_FIT, PEG + 2 * PEG_FIT, DEPTH + 2).translate([0, 0, -1])
    cut += [hole.translate([x, y, 0]) for x in (0, w) for y in (SEAM_Y, h + SEAM_Y)]
    return body - Manifold.batch_boolean(cut, OpType.Add)


def peg():
    return comune.square_peg(PEG, PEG_HEAD, PEG_PROUD, PEG_TIP, DEPTH)


ROWS, ROW0, FIELD_TALL = nuvola.ROWS, nuvola.ROW0, nuvola.FIELD_TALL


def door_facts():
    fr = comune.frame(FIELD_TALL)
    face = lambda p: p + 0.3
    fr.update(slides=door.COLS * ROWS, tiles=door.COLS * ROWS // 4, tile_kinds=1, pegs=(door.COLS // 2 - 1) * (ROWS // 2 - 1), rods=ROWS // 2,
              rod_heights=[round(fr["field_from"] + ROW0 + (2 * i + 1) * PITCH + ROD_UP, 1) for i in range(ROWS // 2)],
              rod_from_front=round(REVEAL + ROD_Z, 1), tile_deep=DEPTH, tile_inside_frame_each_face=REVEAL,
              slide_front_behind_frame_front={"front cells": round(REVEAL + face(NEAR), 1), "deep cells": round(REVEAL + face(FAR), 1)},
              slide_rear_behind_frame_rear={"front cells": round(REVEAL + DEPTH - face(NEAR) - STACK, 1), "deep cells": round(REVEAL + DEPTH - face(FAR) - STACK, 1)})
    return fr


def far_cell():
    return types.SimpleNamespace(section_yz=section_far, PITCH=PITCH, DEPTH=DEPTH, SEAT=SEAT, LIP=FAR, BACK_STOP=FAR + CHANNEL + SIDE_GAP, MOUNT=MOUNT, STACK=STACK, __name__="scacchiera deep cell")


def seats(cols=2, rows=2, x=0.0, y=0.0):
    return [(x + (c + .5) * PITCH_X, y + r * PITCH + SEAT + MOUNT / 2, plane(c, r) + 0.3) for c in range(cols) for r in range(rows)]


def checks(one, a_peg):
    mounts, _ = scandola.slides(seats(), 0.03)
    pegs = [a_peg.translate([x, y, -PEG_PROUD]) for x in (0, 2 * PITCH_X) for y in (SEAM_Y, 2 * PITCH + SEAM_Y)]
    comune.clash_report("scacchiera", [one], [("seated slide, deep cell", m) for m in (mounts[0], mounts[3])] + [("seated slide, front cell", m) for m in mounts[1:3]] + [("peg", p) for p in pegs])
    around = {"above": (0, 2 * PITCH), "below": (0, -2 * PITCH), "left": (-2 * PITCH_X, 0), "right": (2 * PITCH_X, 0)}
    print("clash scacchiera: tile against its neighbours: " + "; ".join("%s %.3f mm3" % (k, kit.clash(one, one.translate([x, y, 0]))) for k, (x, y) in around.items()))
    rod = Manifold.cylinder(2 * PITCH_X, 6.35 / 2, 6.35 / 2, 48).rotate([0, 90, 0]).translate([0, PITCH + ROD_UP, ROD_Z])
    comune.clash_report("scacchiera", [one], [("rod", rod)])
    comune.swing_report(nuvola)
    comune.swing_report(far_cell())
    for cell, name, reach in ((nuvola, "front cell", 14.0), (far_cell(), "deep cell", FAR + 14)):
        for label, h, th in (("as measured", MOUNT, STACK), ("0.3 mm taller", MOUNT + 0.3, STACK), ("0.4 mm thicker", MOUNT, STACK + 0.4)):
            lift = comune.come_out_lift(h, th, cell, drop=14.0, reach=reach)
            print("come-out scacchiera %-10s %-15s %.1f x %.1f: " % (name, label, h, th) + ("DOES NOT GO IN" if lift is None else "goes in; %.2f mm of lift needed to come out" % lift))


def faces(one, rear):
    """(everything, the part nearer the viewer than the slide of its own cell), for comune.draw_field."""
    near = []
    for c in (0, 1):
        for r in (0, 1):
            z = plane(c, r) + 0.3
            box = Manifold.cube([PITCH_X, PITCH, 100]).translate([c * PITCH_X - SEAM / 2, r * PITCH + SEAM_Y, z + STACK if rear else z - 100])
            near.append(one ^ box)
    return one.project(), Manifold.batch_boolean(near, OpType.Add).project()


def picture(path, one, a_peg):
    import matplotlib.pyplot as plt, trimesh
    from matplotlib.patches import Polygon, Rectangle, Circle
    both = {rear: faces(one, rear) for rear in (False, True)}
    centres = [((c + .5) * PITCH_X, ROW0 + r * PITCH + SEAT + MOUNT / 2) for c in range(door.COLS) for r in range(ROWS)]
    joints = [(i * 2 * PITCH_X, ROW0 + j * 2 * PITCH + SEAM_Y) for i in range(1, door.COLS // 2) for j in range(1, ROWS // 2)]

    def field(ax, x0=0.0, y0=0.0, rear=False):
        placed = [(*both[rear], i * 2 * PITCH_X, ROW0 + j * 2 * PITCH) for i in range(door.COLS // 2) for j in range(ROWS // 2)]
        comune.draw_field(ax, placed, centres, rear, comune.peg_patches(joints, x0, y0, rear, PEG_HEAD, PEG), (x0, y0))

    fr = door_facts()
    W, H, s = fr["door_mm"][0], fr["door_mm"][1], door.STILE

    def thumbs(ax):
        """Slides black; a lit slide mid grey with the shadow of its own well black; canvas grey; wood white."""
        for k, (name, lamp) in enumerate((("Nuvola", None), ("straight on,\nflat light", "flat"), ("lamp 45 degrees\noverhead", "over"), ("lamp 45 degrees\nto the left", "side"))):
            x0 = k * (W + 200)
            ax.add_patch(Rectangle((x0, 0), W, H, facecolor="white", edgecolor="0.5", linewidth=0.8))
            ax.add_patch(Rectangle((x0 + s, door.BOTTOM_RAIL), door.CANVAS[0], door.CANVAS[1], facecolor="0.6", edgecolor="none"))
            for i, (x, y) in enumerate(centres):
                p = plane(i // ROWS, i % ROWS) + 0.3 if lamp else NEAR + 0.3
                lit = lamp in ("over", "side")
                x1, y1 = x0 + s + 1 + x - MOUNT / 2, fr["field_from"] + y - MOUNT / 2
                ax.add_patch(Rectangle((x1, y1), MOUNT, MOUNT, facecolor="0.45" if lit else "k", edgecolor="none"))
                if lamp == "over":
                    ax.add_patch(Rectangle((x1, y1 + MOUNT - p), MOUNT, p, facecolor="k", edgecolor="none"))
                if lamp == "side":
                    ax.add_patch(Rectangle((x1, y1), p, MOUNT, facecolor="k", edgecolor="none"))
            ax.text(x0 + W / 2, -70, name, ha="center", va="top", fontsize=12)
        ax.set_xlim(-40, 4 * W + 640); ax.set_ylim(-330, H + 40); ax.set_aspect("equal")

    def section(ax, rings, slide_at, rod, across, name):
        """A cut through a deep cell and its front neighbour. The front face is at the top; the frame's faces are the heavy lines."""
        ax.add_patch(Rectangle((-20, -REVEAL), across + 40, door.FRAME_DEEP, facecolor=comune.WOOD * 2.2, alpha=0.3, edgecolor="none"))
        for ring in rings:
            ax.add_patch(Polygon(ring, closed=True, facecolor=comune.PRINT * 1.4, edgecolor="k", linewidth=0.5))
        for (a, p), label in zip(slide_at, ("deep", "front")):
            ax.add_patch(Rectangle((a, p + 0.3), MOUNT, STACK, facecolor=comune.FILM, edgecolor="k", linewidth=0.5))
            ax.text(a + MOUNT / 2, door.FRAME_DEEP - REVEAL + 3, "%s: %.1f mm behind the frame's front face,\n%.1f mm inside its rear face" % (label, REVEAL + p + 0.3, REVEAL + DEPTH - p - 0.3 - STACK), ha="center", va="top", fontsize=10)
        if rod:
            ax.add_patch(Circle((PITCH + ROD_UP, ROD_Z), 6.35 / 2, facecolor=comune.WOOD * 1.6, edgecolor="k", linewidth=0.5))
        for z in (-REVEAL, door.FRAME_DEEP - REVEAL):
            ax.plot([-20, across + 20], [z, z], color="k", linewidth=1.6)
        ax.text(across / 2, -REVEAL - 1.5, "frame, front face (the tile prints this side down); " + name, ha="center", va="bottom", fontsize=10)
        ax.set_xlim(-30, across + 30); ax.set_ylim(door.FRAME_DEEP - REVEAL + 22, -REVEAL - 9); ax.set_aspect(2.0)

    flat = one.transform([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0]])           # x, z, -y: a horizontal cut
    level = [np.asarray(r) for r in flat.slice(-(SEAT + 12.0)).to_polygons()]
    mounts, films = scandola.slides(seats())
    pegs = [a_peg.translate([x, y, -PEG_PROUD]) for x in (0, 2 * PITCH_X) for y in (SEAM_Y, 2 * PITCH + SEAM_Y)]
    groups = [([one], comune.PRINT * 1.4, 0.3), (mounts, comune.MOUNT, 0.1), (films, comune.FILM, 0.3), (pegs, comune.WOOD * 1.3, 0.35)]
    patch = [one.translate([i * 2 * PITCH_X, j * 2 * PITCH, 0]) for i in (0, 1) for j in (0, 1)]
    m4, f4 = scandola.slides([p for i in (0, 1) for j in (0, 1) for p in seats(x=i * 2 * PITCH_X, y=j * 2 * PITCH)])
    flip = lambda solid: solid.rotate([0, 180, 0]).translate([4 * PITCH_X, 0, DEPTH])
    mesh = lambda solids, turn: trimesh.util.concatenate([kit.to_mesh(turn(m)) for m in solids])
    scene = lambda turn: [(mesh(patch, turn), comune.PRINT * 1.6, 0.35), (mesh(m4, turn), comune.MOUNT, 0.1), (mesh(f4, turn), comune.FILM, 0.3)]
    g4 = [(patch, comune.PRINT * 1.6, 0.35), (m4, comune.MOUNT, 0.1), (f4, comune.FILM, 0.3)]
    panels = [
        ("front: %d x %d mm, %d slides" % (W, H, fr["slides"]), "draw", lambda ax: comune.draw_door(ax, fr, field), (slice(None), 0)),
        ("rear (mirrored)", "draw", lambda ax: comune.draw_door(ax, fr, lambda a, x, y: field(a, x, y, True)), (slice(None), 1)),
        ("the test: Nuvola, then Scacchiera in three lights", "draw", thumbs, (0, 2)),
        ("cut down the door: deep cell below, front cell above (depth drawn twice true size)", "draw", lambda ax: section(ax, scandola.section_cut(one, 10.0), ((SEAT, FAR), (PITCH + SEAT, NEAR)), True, 2 * PITCH, "up the door is to the right"), (1, 2)),
        ("four tiles, front, light raking down the door", "image", scandola.raking(scene(flip), -90, 52, 0.3, (0.0, 0.93, 0.36)), (0, 3)),
        ("four tiles, rear, light raking down the door", "image", scandola.raking(scene(lambda m: m), -90, 52, 0.3, (0.0, 0.93, 0.36)), (1, 3)),
        ("front, seen from 60 degrees to one side", "image", comune.shot_groups(g4, front_up=True, depth=DEPTH, wide=4 * PITCH_X, azimuth=-12, elevation=30), (0, 4)),
        ("cut across the door: deep cell left, front cell right", "draw", lambda ax: section(ax, level, (((PITCH_X - MOUNT) / 2, FAR), (PITCH_X + (PITCH_X - MOUNT) / 2, NEAR)), False, 2 * PITCH_X, "across the door"), (1, 4)),
        ("one tile, front up", "image", comune.shot_groups(groups, front_up=True, depth=DEPTH, wide=2 * PITCH_X, azimuth=-70, elevation=42), (0, 5)),
        ("one tile, rear up as it prints", "image", comune.shot_groups(groups, azimuth=-70, elevation=42), (1, 5))]
    fig = plt.figure(figsize=(44, 17))
    grid = fig.add_gridspec(2, 6, width_ratios=[1.0, 1.0, 1.5, 1.35, 1.35, 1.35])
    for label, kind, thing, spot in panels:
        ax = fig.add_subplot(grid[spot]); ax.set_title(label, fontsize=15)
        thing(ax) if kind == "draw" else ax.imshow(thing)
        ax.axis("off")
    fig.suptitle("Scacchiera: deep and front cells alternate both ways, 19 mm apart, inside the 38 mm frame; one tile, not turned", fontsize=23)
    fig.tight_layout(); fig.savefig(path, dpi=55, bbox_inches="tight", facecolor="white"); plt.close(fig)


def main():
    one, a_peg = tile(), peg()
    proof = row([tile(2, 1), a_peg])              # proof: one deep cell and one front cell side by side, one peg (the proof has no rod hole: that is in the mid web)
    for name, solid in (("scacchiera-tile", one), ("scacchiera-peg", a_peg), ("scacchiera-proof", proof)):
        comune.export(name, solid)
    checks(one, a_peg)
    print("door", door_facts())
    picture(os.path.join(comune.HERE, "scacchiera.png"), one, a_peg)


if __name__ == "__main__":
    main()
