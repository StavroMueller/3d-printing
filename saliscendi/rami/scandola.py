"""Scandola: the rows of slides stand on two planes, like courses of shingles. Every second row is set 13 mm deeper.

Run:  PYTHONDONTWRITEBYTECODE=1 python3 -I saliscendi/rami/scandola.py   (writes scandola-*.stl and scandola.png beside this file)
One tile, 26 mm deep, two rows. Its upper row is Nuvola's cell at the front face. Its lower row is the same cell pushed
13 mm back: in front of that slide the tile opens as a well with a sloped floor and roof, so the slide still tilts in and a
finger reaches its foot. Behind, it is the other way round: the deep row's slides lie just under the rear face and the
front row's slides lie at the bottom of a trough 13.5 mm deep that runs the width of the door. The two faces are each
other's cast. The canvases, the frame, the five rods and the hundred slides are as in Nuvola.
Same axes as Specchio: x right, y up from the row line, z back from the front face, which prints on the bed.
"""
import os, sys, types
import numpy as np
from manifold3d import Manifold, OpType
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comune, nuvola
from comune import door, kit, render, specchio
from saliscendi import ROD_HOLE, SEAM, groove, prism, row
from specchio import BEVEL, CHANNEL, FLARE, LIP, LIP_UP, MOUNT, OPEN_W, PITCH, PITCH_X, ROD_Y, SCOOP_BELOW, SEAM_Y, SEAT, SIDE_GAP, STACK
from nuvola import HIGH, LIFT, LOW

# --- The two planes ---------------------------------------------------------------------------------
NEAR = LIP                    # 3.0: the front row's bars are this deep, as in Nuvola
FAR = 16.0                    # the deep row's slide stands behind bars this deep
NOSE = 2.0                    # the last 2 mm of a bar in front of the slide is square, as in Nuvola; before that it slopes
SLOPE = 0.65                  # the well's floor and roof open by this much for each mm toward the face (33 degrees from straight in)
SPLAY = (FAR - NOSE) * SLOPE  # 9.1: how much lower the floor, and higher the roof, are at the face than at the slide
BEHIND = nuvola.DEPTH - LIP   # 9.5: what a Nuvola cell needs behind its bars
DEPTH = FAR + BEHIND + 0.5    # 26: the tile. The frame is 38, so it stands 6 mm inside each face
REAR = {NEAR: NEAR + BEHIND, FAR: FAR + BEHIND}   # where each cell's own rear face is; behind it the tile is cut away
TROUGH_GROW = 3.0             # behind a cell the opening widens 45 degrees for 3 mm, which takes the uprights away, then runs straight
ROD_Z = DEPTH / 2             # the rods run down the middle of the tile, which is the middle of the frame
RIDGE_Z = DEPTH / 2 - specchio.DEPTH / 2    # and so do the ridge and groove
PEG, PEG_FIT, PEG_HEAD, PEG_PROUD, PEG_TIP = 4.0, nuvola.PEG_FIT, 7.0, nuvola.PEG_PROUD, nuvola.PEG_TIP   # slimmer than Nuvola's: its hole must stay inside the 5 mm upright beside a well


def section_far():
    """The deep cell on a vertical plane: Nuvola's section 13 mm back, and the well in front of it."""
    p, rear, ledge = FAR, REAR[FAR], FAR + CHANNEL
    return [(LOW - SPLAY, 0), (LOW, p - NOSE), (LOW, p), (SEAT, p), (SEAT, rear - BEVEL), (SEAT - BEVEL, rear),
            (HIGH, rear), (HIGH, ledge + PITCH - HIGH), (PITCH, ledge), (PITCH, p),
            (HIGH + BEVEL, p), (HIGH, p - BEVEL), (HIGH, p - NOSE), (HIGH + SPLAY, 0)]


def plan_far(mid=PITCH_X / 2):
    """The deep cell on a horizontal plane: straight walls down the well, then Nuvola's flares behind the slide."""
    w, ledge, rear = OPEN_W / 2, FAR + CHANNEL, REAR[FAR]
    right = [(w + BEVEL / 2, 0), (w, BEVEL / 2), (w, ledge), (w - FLARE, ledge + FLARE), (w - FLARE, rear - BEVEL), (w - FLARE + BEVEL, rear)]
    return [(mid + x, z) for x, z in right] + [(mid - x, z) for x, z in reversed(right)]


def far_lifts():
    """Nuvola's two cloud lifts for the deep cell: each is carried out to the face along the well's slope."""
    ledge = FAR + CHANNEL
    head = comune.cloud_cut(nuvola.cloud(), HIGH, LIFT, lambda y, grow: [(y + SPLAY, -0.01), (y, FAR - NOSE), (y, DEPTH + 0.01)], DEPTH)
    def scoop(y, grow):
        under = max(0.0, SEAT - y)                # how far this point is below the slide's foot
        return [(y - SPLAY, -0.01), (y, FAR - NOSE), (y, ledge - under), (max(y, SEAT), ledge)]
    foot = comune.cloud_cut(nuvola.cloud(), LOW, -(LIP_UP + SCOOP_BELOW), scoop, DEPTH)
    return head + (foot ^ Manifold.cube([PITCH_X, 3 * PITCH, ledge + 1]).translate([0, -PITCH, -0.5]))


def trough(plane):
    """What is cut away behind a cell, from its own rear face to the tile's: wider by 45 degrees at the sides and top, then straight.
    The floor side does not widen, so the web a slide stands on keeps its full height round the rod."""
    z0, mid, half, reach = REAR[plane], PITCH_X / 2, OPEN_W / 2 - FLARE + BEVEL, nuvola.LIFT_W / 2 + nuvola.EASE
    def block(x0, x1, y0, y1):
        ring = lambda g, z: [(x0 - g, y0, z), (x1 + g, y0, z), (x1 + g, y1 + g, z), (x0 - g, y1 + g, z)]
        g = TROUGH_GROW + 0.02
        return Manifold.hull_points(ring(0, z0 - 0.01) + ring(g, z0 + g)) + Manifold.hull_points(ring(g, z0 + g - 0.01) + ring(g, DEPTH + 1))
    return block(mid - half, mid + half, SEAT - BEVEL, HIGH) + block(mid - reach, mid + reach, HIGH - 1, HIGH + LIFT + BEVEL)


def void(plane):
    if plane == NEAR:
        return nuvola.cell_void() + trough(NEAR)
    return (prism(section_far(), PITCH_X, "x") ^ prism(plan_far(), PITCH + 12, "y")) + far_lifts() + trough(FAR)


PLANES = (FAR, NEAR)          # a tile's rows, bottom first


def tile(cols, rows=2):
    """Deep row below, front row above. The deep row of the tile above reaches 0.1 mm over the top seam, so it is cut here too."""
    w, h = cols * PITCH_X, rows * PITCH
    body = Manifold.cube([w - SEAM, h, DEPTH]).translate([0, SEAM_Y, 0]) + specchio.ridge(w - SEAM - 6).translate([3, SEAM_Y, RIDGE_Z])
    voids = {plane: void(plane) for plane in PLANES}
    cut = [voids[PLANES[r % 2]].translate([c * PITCH_X, r * PITCH, 0]) for c in range(cols) for r in range(rows + 1)]
    cut += [groove(h, "y").translate([c * PITCH_X, SEAM_Y, 0]) for c in range(cols + 1)]          # V lines down the uprights, front face only
    cut += [Manifold.cylinder(w + 2, ROD_HOLE / 2, ROD_HOLE / 2, 48).rotate([0, 90, 0]).translate([-1, r * PITCH + ROD_Y, ROD_Z]) for r in range(1, rows)]
    cut.append(specchio.ridge(w + 2, fit=0.2).translate([-1, h + SEAM_Y, RIDGE_Z]))
    hole = kit.slab(PEG + 2 * PEG_FIT, PEG + 2 * PEG_FIT, DEPTH + 2).translate([0, 0, -1])
    cut += [hole.translate([x, y, 0]) for x in (0, w) for y in (SEAM_Y, h + SEAM_Y)]
    return body - Manifold.batch_boolean(cut, OpType.Add)


def peg():
    return comune.square_peg(PEG, PEG_HEAD, PEG_PROUD, PEG_TIP, DEPTH)


# --- The door: Nuvola's --------------------------------------------------------------------------------
ROWS, ROW0, FIELD_TALL = nuvola.ROWS, nuvola.ROW0, nuvola.FIELD_TALL
REVEAL = (door.FRAME_DEEP - DEPTH) / 2


def door_facts():
    fr = comune.frame(FIELD_TALL)
    face = lambda plane: plane + 0.3                  # a seated slide's front face behind the tile's front face
    fr.update(slides=door.COLS * ROWS, tiles=door.COLS * ROWS // 4, tile_kinds=1, pegs=(door.COLS // 2 - 1) * (ROWS // 2 - 1), rods=ROWS // 2,
              rod_heights=[round(fr["field_from"] + ROW0 + (2 * i + 1) * PITCH + ROD_Y, 1) for i in range(ROWS // 2)],
              rod_from_front=round(REVEAL + ROD_Z, 1), tile_deep=DEPTH, tile_inside_frame_each_face=REVEAL,
              slide_front_behind_frame_front={"front rows": round(REVEAL + face(NEAR), 1), "deep rows": round(REVEAL + face(FAR), 1)},
              slide_rear_behind_frame_rear={"front rows": round(REVEAL + DEPTH - face(NEAR) - STACK, 1), "deep rows": round(REVEAL + DEPTH - face(FAR) - STACK, 1)})
    return fr


def far_cell():
    """The deep cell as swing.py and the pose search read a cell."""
    return types.SimpleNamespace(section_yz=section_far, PITCH=PITCH, DEPTH=DEPTH, SEAT=SEAT, LIP=FAR, BACK_STOP=FAR + CHANNEL + SIDE_GAP, MOUNT=MOUNT, STACK=STACK, __name__="scandola deep cell")


def seats(cols=2, rows=2, x=0.0, y=0.0):
    """(centre x, centre y, front face z) of each seated mount in a tile."""
    return [(x + (c + .5) * PITCH_X, y + r * PITCH + SEAT + MOUNT / 2, PLANES[r % 2] + 0.3) for c in range(cols) for r in range(rows)]


def slides(places, nudge=0.0):
    mount, film = specchio.slide()
    return [mount.translate([x, y + nudge, z]) for x, y, z in places], [film.translate([x, y + nudge, z]) for x, y, z in places]


def checks(one, a_peg):
    mounts, _ = slides(seats(), 0.03)
    pegs = [a_peg.translate([x, y, -PEG_PROUD]) for x in (0, 2 * PITCH_X) for y in (SEAM_Y, 2 * PITCH + SEAM_Y)]
    comune.clash_report("scandola", [one], [("seated slide, deep row", m) for m in mounts[::2]] + [("seated slide, front row", m) for m in mounts[1::2]] + [("peg", p) for p in pegs])
    print("clash scandola: tile against the tile above %.3f mm3; against the tile beside %.3f mm3" % (kit.clash(one, one.translate([0, 2 * PITCH, 0])), kit.clash(one, one.translate([2 * PITCH_X, 0, 0]))))
    rod = Manifold.cylinder(2 * PITCH_X, 6.35 / 2, 6.35 / 2, 48).rotate([0, 90, 0]).translate([0, PITCH + ROD_Y, ROD_Z])
    comune.clash_report("scandola", [one], [("rod", rod)])
    comune.swing_report(nuvola)                           # the front row is Nuvola's cell
    comune.swing_report(far_cell())                       # swing.py lets the stack travel 14 mm forward; the deep slide needs 16 to be out
    for cell, name, reach in ((nuvola, "front row", 14.0), (far_cell(), "deep row", FAR + 12)):
        for label, h, th in (("as measured", MOUNT, STACK), ("0.3 mm taller", MOUNT + 0.3, STACK), ("0.4 mm thicker", MOUNT, STACK + 0.4)):
            lift = comune.come_out_lift(h, th, cell, drop=14.0, reach=reach)
            print("come-out scandola %-9s %-15s %.1f x %.1f: " % (name, label, h, th) + ("DOES NOT GO IN" if lift is None else "goes in; %.2f mm of lift needed to come out" % lift))


# --- Pictures -------------------------------------------------------------------------------------
def faces(one, rear):
    """comune.layers for a tile with two planes: (everything, the part nearer the viewer than the slide in its own row)."""
    slab = lambda plane: Manifold.cube([400, 400, 100]).translate([-50, -50, plane + 0.3 + STACK if rear else plane + 0.3 - 100])
    lower = Manifold.cube([400, PITCH + 50, 200]).translate([-50, -50, -100])          # everything up to the mid web's lower edge: the deep row
    near = (one ^ lower ^ slab(FAR)) + ((one - lower) ^ slab(NEAR))
    return one.project(), near.project()


def section_cut(one, x):
    """The tile cut on a vertical plane at x, as rings of (y, z)."""
    turned = one.transform([[0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, 0]])      # y, z, x
    return [np.asarray(ring) for ring in turned.slice(x).to_polygons()]


def raking(scene, azimuth, elevation, pixel, light):
    """render.render with the lamp moved, for a raking light; the module's lamp is put back afterwards."""
    kept = render.LIGHT
    render.LIGHT = np.asarray(light, float) / np.linalg.norm(light)
    try:
        return render.render(scene, azimuth, elevation, pixel)
    finally:
        render.LIGHT = kept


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
        """Her test, three times: Nuvola; Scandola straight on (the same picture); Scandola under a lamp 45 degrees overhead,
        where each bar throws a shadow as tall as its slide is deep. Slides black, shadow dark grey on mid grey, canvas grey, wood white."""
        for k, (name, lit) in enumerate((("Nuvola", None), ("Scandola,\nstraight on", None), ("Scandola,\nlamp overhead", True))):
            x0 = k * (W + 220)
            ax.add_patch(Rectangle((x0, 0), W, H, facecolor="white", edgecolor="0.5", linewidth=0.8))
            ax.add_patch(Rectangle((x0 + s, door.BOTTOM_RAIL), door.CANVAS[0], door.CANVAS[1], facecolor="0.6", edgecolor="none"))
            for i, (x, y) in enumerate(centres):
                plane = PLANES[(i % ROWS) % 2]
                ax.add_patch(Rectangle((x0 + s + 1 + x - MOUNT / 2, fr["field_from"] + y - MOUNT / 2), MOUNT, MOUNT, facecolor="0.45" if lit else "k", edgecolor="none"))
                if lit:
                    shade = plane + 0.3            # at 45 degrees the shadow is as tall as the slide is deep
                    ax.add_patch(Rectangle((x0 + s + 1 + x - MOUNT / 2, fr["field_from"] + y + MOUNT / 2 - shade), MOUNT, shade, facecolor="k", edgecolor="none"))
            ax.text(x0 + W / 2, -70, name, ha="center", va="top", fontsize=12)
        ax.set_xlim(-40, 3 * W + 480); ax.set_ylim(-330, H + 40); ax.set_aspect("equal")

    def section(ax):
        """One tile cut through the end of a cell, where the bars hold the slide, lying on its side: the front face is at the top
        of the drawing and the door's height runs to the right. The frame's two faces are the heavy lines."""
        tall = 2 * PITCH + 2 * SEAM_Y
        ax.add_patch(Rectangle((-20, -REVEAL), tall + 40, door.FRAME_DEEP, facecolor=comune.WOOD * 2.2, alpha=0.3, edgecolor="none"))
        for ring in section_cut(one, 10.0):
            ax.add_patch(Polygon(ring, closed=True, facecolor=comune.PRINT * 1.4, edgecolor="k", linewidth=0.5))
        for r, name in ((0, "deep row"), (1, "front row")):
            z, y = PLANES[r] + 0.3, r * PITCH + SEAT
            ax.add_patch(Rectangle((y, z), MOUNT, STACK, facecolor=comune.FILM, edgecolor="k", linewidth=0.5))
            ax.text(y + MOUNT / 2, door.FRAME_DEEP - REVEAL + 8, "%s:\n%.1f mm behind the front face,\n%.1f mm inside the rear face" % (name, REVEAL + z, REVEAL + DEPTH - z - STACK), ha="center", va="top", fontsize=10)
        ax.add_patch(Circle((PITCH + ROD_Y, ROD_Z), 6.35 / 2, facecolor=comune.WOOD * 1.6, edgecolor="k", linewidth=0.5))
        for z, label, va in ((-REVEAL, "frame, front face (the tile prints this side down)", "bottom"), (door.FRAME_DEEP - REVEAL, "frame, rear face", "top")):
            ax.plot([-20, tall + 20], [z, z], color="k", linewidth=1.6); ax.text(tall / 2, z + (-1.5 if va == "bottom" else 1.5), label, ha="center", va=va, fontsize=10)
        ax.text(-22, DEPTH / 2, "down the door", rotation=90, ha="right", va="center", fontsize=9); ax.text(tall + 22, DEPTH / 2, "up the door", rotation=90, ha="left", va="center", fontsize=9)
        ax.set_xlim(-34, tall + 34); ax.set_ylim(door.FRAME_DEEP - REVEAL + 24, -REVEAL - 10); ax.set_aspect(2.5)   # depth drawn 2.5 times its true size

    mounts, films = slides(seats())
    pegs = [a_peg.translate([x, y, -PEG_PROUD]) for x in (0, 2 * PITCH_X) for y in (SEAM_Y, 2 * PITCH + SEAM_Y)]
    groups = [([one], comune.PRINT * 1.4, 0.3), (mounts, comune.MOUNT, 0.1), (films, comune.FILM, 0.3), (pegs, comune.WOOD * 1.3, 0.35)]
    view = dict(depth=DEPTH, wide=2 * PITCH_X)
    patch = [one.translate([i * 2 * PITCH_X, j * 2 * PITCH, 0]) for i in (0, 1) for j in (0, 1)]
    m4, f4 = slides([p for i in (0, 1) for j in (0, 1) for p in seats(x=i * 2 * PITCH_X, y=j * 2 * PITCH)])
    flip = lambda solid: solid.rotate([0, 180, 0]).translate([4 * PITCH_X, 0, DEPTH])          # front face up
    mesh = lambda solids, turn: trimesh.util.concatenate([kit.to_mesh(turn(m)) for m in solids])
    scene = lambda turn: [(mesh(patch, turn), comune.PRINT * 1.6, 0.35), (mesh(m4, turn), comune.MOUNT, 0.1), (mesh(f4, turn), comune.FILM, 0.3)]
    same = lambda solid: solid
    panels = [
        ("front: %d x %d mm, %d slides\n(two 30 x 40 in canvases, unchanged)" % (W, H, fr["slides"]), "draw", lambda ax: comune.draw_door(ax, fr, field), (slice(None), 0)),
        ("rear (mirrored)", "draw", lambda ax: comune.draw_door(ax, fr, lambda a, x, y: field(a, x, y, True)), (slice(None), 1)),
        ("the test: flat, it is Nuvola; the difference is shadow", "draw", thumbs, (0, 2)),
        ("section through one tile, laid on its side (depth drawn 2.5 times true size)", "draw", section, (1, 2)),
        ("four tiles, front, light raking down the door", "image", raking(scene(flip), -90, 52, 0.3, (0.0, 0.93, 0.36)), (0, 3)),
        ("four tiles, rear, light raking down the door", "image", raking(scene(same), -90, 52, 0.3, (0.0, 0.93, 0.36)), (1, 3)),
        ("front, seen from 60 degrees to one side", "image", comune.shot_groups([(patch, comune.PRINT * 1.6, 0.35), (m4, comune.MOUNT, 0.1), (f4, comune.FILM, 0.3)], front_up=True, depth=DEPTH, wide=4 * PITCH_X, azimuth=-12, elevation=30), (0, 4)),
        ("front, seen from 60 degrees below", "image", comune.shot_groups([(patch, comune.PRINT * 1.6, 0.35), (m4, comune.MOUNT, 0.1), (f4, comune.FILM, 0.3)], front_up=True, depth=DEPTH, wide=4 * PITCH_X, azimuth=-90, elevation=30), (1, 4)),
        ("one tile, front up: deep row nearest, front row behind", "image", comune.shot_groups(groups, front_up=True, azimuth=-70, elevation=42, **view), (0, 5)),
        ("one tile, rear up as it prints: the trough and the shelf", "image", comune.shot_groups(groups, azimuth=-70, elevation=42, **view), (1, 5))]
    fig = plt.figure(figsize=(44, 17))
    grid = fig.add_gridspec(2, 6, width_ratios=[1.0, 1.0, 1.3, 1.35, 1.35, 1.35])
    for label, kind, thing, spot in panels:
        ax = fig.add_subplot(grid[spot]); ax.set_title(label, fontsize=15)
        thing(ax) if kind == "draw" else ax.imshow(thing)
        ax.axis("off")
    fig.suptitle("Scandola: the rows stand on two planes, 13 mm apart, inside the 38 mm frame; each face is the cast of the other", fontsize=23)
    fig.tight_layout(); fig.savefig(path, dpi=55, bbox_inches="tight", facecolor="white"); plt.close(fig)


def main():
    one, a_peg = tile(2), peg()
    proof = row([tile(1), a_peg, a_peg])          # proof: one deep cell and one front cell with real slides, the rod hole, the ridge, a peg
    facts = [comune.export("scandola-tile", one), comune.export("scandola-peg", a_peg), comune.export("scandola-proof", proof)]
    checks(one, a_peg)
    print("door", door_facts())
    picture(os.path.join(comune.HERE, "scandola.png"), one, a_peg)
    return facts


if __name__ == "__main__":
    main()
