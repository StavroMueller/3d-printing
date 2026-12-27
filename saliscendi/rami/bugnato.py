"""Bugnato: every slide is a flat facet turned 17 degrees about its diagonal, and four of them make one pyramid.

Run:  PYTHONDONTWRITEBYTECODE=1 python3 -I saliscendi/rami/bugnato.py   (writes bugnato-*.stl and bugnato.png beside this file)
One tile is one pyramid of four slides: its centre stands 17 mm in front of the plane the slides' centres share and its four
corners lie 17 mm behind it, so where four tiles meet there is a hollow. Front relief, peak to hollow, is 34 mm.
The tile prints in one piece with its REAR face on the bed and the pyramid upward: every bar is a wall that stands on the bed,
so the rear face is flat and the slides are seen from behind at the bottom of square funnels.
Nothing lies flat over a slide: it stands in a V at its foot and under a sloped catch at its head, and each sloped face is
set per cell so that it prints at 45 degrees or steeper. No pegs: tiles key into each other with two printed tongues.
Axes here: x right, y up the door, z back; z = 0 is the plane of the slides' centres. Negative z is toward the front.
"""
import os, sys, types
from collections import deque
from itertools import product
import numpy as np
from manifold3d import Manifold, OpType
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comune, nuvola, scandola
from comune import door, kit, render, specchio, swing
from saliscendi import ROD_HOLE, SEAM, prism
from specchio import CHANNEL, MOUNT, OPEN_W, PITCH, PITCH_X, STACK

# --- The facet ----------------------------------------------------------------------------------------
RISE = 17.0                    # a cell's corner at the tile's centre is this far in front of the slides' plane, its opposite corner as far behind
TILT = float(np.degrees(np.arctan(RISE * np.hypot(1 / PITCH_X, 1 / PITCH))))    # 16.9 degrees
M, T, CH = MOUNT / 2, STACK / 2, CHANNEL / 2
FRONT = 5.0                    # plastic in front of the slide's front face, measured square to the slide
LEDGE = 2.0                    # the rear opening is this much smaller than the mount all round: the slide lies on a real ledge
LIP_UP, ROOM, CATCH = 1.5, 2.4, 2.0   # the lip in front of the foot; the room above the head to lift over it; how much of the head the catch covers
RELIEF = 4.0                   # cells that lean toward the viewer: the ledge falls away this much at the head, so the head can go back to lift
PLAY = 0.3                     # in those cells the catch passes this far in front of the seated mount's top edge
FACE = 0.69                    # cosine of 46 degrees: every face over a slide is at least this steep as printed
NOTCH, NOTCH_DOWN = 18.0, 3.0  # a square thumb notch in the lip, to get a nail under the mount's foot
FLARE = 4.0                    # behind the ledge each funnel widens for 4 mm at 45 degrees or steeper, then runs straight to the rear
BACK = 1.5                     # plastic behind the deepest ledge corner
TABLE = 1.0                    # the pyramid's point is cut off this far down: a small flat diamond, not a spike
ROD_WALL = 1.2
TONGUE_W, TONGUE_H, TONGUE_OUT, TONGUE_FIT = 14.0, 7.0, 3.0, 0.25
WIDE, TALL = 2 * PITCH_X, 2 * PITCH


def slope(c, r):
    """(dz/dx, dz/dy) of the facet in column c, row r of a tile."""
    return (-1, 1)[c] * RISE / PITCH_X, (-1, 1)[r] * RISE / PITCH


def centre(c, r):
    return np.array([(c + .5) * PITCH_X, (r + .5) * PITCH, 0.0])


def turn(c, r):
    """The facet's own axes (across the slide, up the slide, back through it) as the columns of a rotation."""
    gx, gy = slope(c, r)
    n = np.array([-gx, -gy, 1.0]); n /= np.linalg.norm(n)
    axis = np.cross([0, 0, 1.0], n); s = np.linalg.norm(axis); axis /= s
    k = np.array([[0, -axis[2], axis[1]], [axis[2], 0, -axis[0]], [-axis[1], axis[0], 0]])
    return np.eye(3) + s * k + (1 - n[2]) * k @ k


def place(solid, c, r):
    """A solid drawn in a facet's own axes, put in the tile."""
    return solid.transform(np.hstack([turn(c, r), centre(c, r)[:, None]]).tolist())


def face_angle(c, r, up):
    """The smallest angle between the slide and a face over it (up=+1: the foot lip; -1: the head catch) that prints at 46 degrees."""
    R = turn(c, r)
    for a in np.radians(np.arange(25.0, 80.0, 0.25)):
        if R[2, 1] * up * np.sin(a) + R[2, 2] * np.cos(a) <= FACE:
            return float(a)


def section(c, r):
    """What is cut away round one slide, on the plane up the middle of the slide: (up the slide, back through it), origin at its centre."""
    head, foot, far = np.tan(face_angle(c, r, -1)), np.tan(face_angle(c, r, +1)), -(T + FRONT + 4)
    lip = [(M - CATCH, far), (-M + LIP_UP, far), (-M + LIP_UP, -CH - foot * LIP_UP)]
    if r == 0:      # leans toward the viewer: rests in the V at its foot and on the catch at its head
        catch = lambda v: -(T + PLAY) + head * (v - M)
        return [(-M, -CH), (-M, CH), (M + ROOM, CH + RELIEF), (M + ROOM, catch(M + ROOM)), (M - CATCH, catch(M - CATCH))] + lip
    return [(-M, -CH), (-M, CH), (M + ROOM, CH), (M + ROOM, -CH), (M - CATCH, -CH - head * (ROOM + CATCH))] + lip   # leans back: lies on its ledge


def ledge(r, v):
    return CH + (RELIEF * (v + M) / (2 * M + ROOM) if r == 0 else 0.0)


def void(c, r):
    sec = section(c, r)
    notch = Manifold.cube([NOTCH, LIP_UP + NOTCH_DOWN + 0.01, -sec[5][1] - CH]).translate([-NOTCH / 2, -M - NOTCH_DOWN, sec[5][1]])
    own = Manifold.cube([PITCH_X - 2.8, PITCH - 5.0, 200]).translate([c * PITCH_X + 1.4, r * PITCH + 2.5, -100])   # never thins the walls between cells
    return place(prism(sec, OPEN_W, "x").translate([-OPEN_W / 2, 0, 0]) + notch, c, r) ^ own


def window(c, r):
    """The four corners of the rear opening, on the ledge, in the tile."""
    R, o, k = turn(c, r), centre(c, r), M - LEDGE
    return [(su, sv, o + R @ np.array([su * k, sv * k, ledge(r, sv * k) - 0.02])) for su in (-1, 1) for sv in (-1, 1)]


def funnel(c, r, rear):
    """Behind the ledge: straight back in the tile's own axes (not the slide's), widening at the start."""
    P = [p for _, _, p in window(c, r)]
    web = 1 if r == 0 else -1                 # the side that faces the tile's middle bar widens only a third as much: the rod runs there
    Q = [p + np.array([su * 0.85 * FLARE, sv * 0.85 * FLARE * (0.35 if sv == web else 1.0), FLARE]) for su, sv, p in window(c, r)]
    return Manifold.hull_points(P + Q + [np.array([q[0], q[1], max(rear, q[2]) + 1]) for q in Q])


def _depths():
    rear = max(p[2] for c in (0, 1) for r in (0, 1) for _, _, p in window(c, r)) + BACK
    head = max((centre(c, 0) + turn(c, 0) @ np.array([su * OPEN_W / 2, M + ROOM, CH + RELIEF]))[2] for c in (0, 1) for su in (-1, 1))
    nz = turn(0, 0)[2, 2]
    return float(np.ceil(rear * 10) / 10), float(np.ceil((head + ROD_WALL + ROD_HOLE / 2) * 10) / 10), -(RISE + (T + FRONT) / nz) + TABLE


REAR, ROD_Z, PEAK = _depths()   # the flat rear face; the rods' centre line; the cut-off point of the pyramid
DEPTH = REAR - PEAK
assert ROD_Z + ROD_HOLE / 2 + 2.0 <= REAR, "no wall behind the rod"


def column(c, r):
    """One cell's block: from the facet's front plane straight back to the rear face."""
    R, o = turn(c, r), centre(c, r); n = R[:, 2]; f = o - n * (T + FRONT)
    pts = []
    for x in (c * PITCH_X - 0.01, (c + 1) * PITCH_X + 0.01):
        for y in (r * PITCH - 0.01, (r + 1) * PITCH + 0.01):
            pts += [(x, y, f[2] - (n[0] * (x - f[0]) + n[1] * (y - f[1])) / n[2]), (x, y, REAR)]
    return Manifold.hull_points(pts)


def tongue(x, y0, y1, grow=0.0):
    """A key with a triangular section, flat on the bed (the rear face), pointing up or down the door."""
    w, h = TONGUE_W / 2 + grow, TONGUE_H + grow
    return Manifold.hull_points([(x + dx, y, z) for y in (y0, y1) for dx, z in ((-w, REAR), (w, REAR), (0, REAR - h))])


def tile(cols=(0, 1)):
    """The whole tile, or one of its columns for the proof."""
    top = TALL - SEAM
    x0, x1 = cols[0] * PITCH_X, (cols[-1] + 1) * PITCH_X - SEAM
    body = Manifold.batch_boolean([column(c, r) for c in cols for r in (0, 1)], OpType.Add) ^ Manifold.cube([x1 - x0, top, 200]).translate([x0, 0, PEAK])
    cut = [void(c, r) + funnel(c, r, REAR) for c in cols for r in (0, 1)]
    cut.append(Manifold.cylinder(WIDE + 2, ROD_HOLE / 2, ROD_HOLE / 2, 48).rotate([0, 90, 0]).translate([-1, PITCH, ROD_Z]))
    cut.append(tongue(PITCH_X / 2, -1, TONGUE_OUT + 0.3, TONGUE_FIT))                 # takes the tongue of the tile below
    add = [tongue(PITCH_X / 2, top - 0.01, top + TONGUE_OUT)]
    if 1 in cols:
        cut.append(tongue(1.5 * PITCH_X, top - TONGUE_OUT - 0.45, top + 1, TONGUE_FIT))   # takes the tongue of the tile above
        add.append(tongue(1.5 * PITCH_X, -TONGUE_OUT, 0.01))
    return body - Manifold.batch_boolean(cut, OpType.Add) + Manifold.batch_boolean(add, OpType.Add)


def as_printed(solid):
    """Rear face on the bed, pyramid up."""
    return solid.rotate([180, 0, 0]).translate([0, TALL, REAR])


def rest(c, r):
    """Where a seated mount's centre is, in its facet's axes: on the seat; leaning-back cells lie on the ledge."""
    return np.array([0.0, 0.03, 0.0 if r == 0 else CH - T - 0.03])


def slides(tiles=((0.0, 0.0),)):
    mount, film = specchio.slide()
    mounts, films = [], []
    for x, y in tiles:
        for c in (0, 1):
            for r in (0, 1):
                at = rest(c, r) - np.array([0, 0, T])
                mounts.append(place(mount.translate(at.tolist()), c, r).translate([x, y, 0])); films.append(place(film.translate(at.tolist()), c, r).translate([x, y, 0]))
    return mounts, films


# --- The door ---------------------------------------------------------------------------------------
ROWS, FIELD_TALL = nuvola.ROWS, nuvola.FIELD_TALL
Y0 = (FIELD_TALL - ROWS * PITCH) / 2          # the field is 825 tall in Nuvola's 826.5: 0.75 mm of air under the top rail and over the mid rail
INSIDE = 0.3                                  # the flat rear face is this far inside the frame's rear face
Z0 = door.FRAME_DEEP - INSIDE - REAR          # the slides' plane behind the frame's front face
BAND = 60.0                                   # within this of a stile or the top rail nothing may be proud


def front_at(x, y):
    """How far behind the frame's front face the lattice's front surface is, x and y from the field's corner."""
    xs, ys = x % WIDE, y % TALL
    c, r = int(xs >= PITCH_X), int(ys >= PITCH)
    gx, gy = slope(c, r); o = centre(c, r)
    return Z0 + max(gx * (xs - o[0]) + gy * (ys - o[1]) - (T + FRONT) / turn(c, r)[2, 2], PEAK)


def door_facts():
    fr = comune.frame(FIELD_TALL)
    band = min(front_at(x, y) for x in np.arange(0, 760.1, 2.0) for y in np.arange(0, 825.1, 2.5) if min(x, 760 - x) <= BAND or 825 - y <= BAND)
    fr.update(slides=door.COLS * ROWS, tiles=door.COLS * ROWS // 4, tile_kinds=1, pegs=0, rods=ROWS // 2,
              rod_heights=[round(fr["field_from"] + Y0 + (2 * i + 1) * PITCH, 1) for i in range(ROWS // 2)], rod_from_front=round(Z0 + ROD_Z, 1),
              tilt_degrees=round(TILT, 1), tile_deep=round(DEPTH, 1), front_relief_peak_to_hollow=round(2 * RISE - TABLE, 1),
              peak_proud_of_frame_front=round(-(Z0 + PEAK), 1), rear_face_inside_frame_rear=INSIDE,
              front_surface_nearest_frame_face_within_60mm_of_stiles_and_top_rail=round(band, 2),
              mount_corner_travel_each_way=round(RISE * (M / PITCH_X + M / PITCH), 1), slide_centres_behind_frame_front=round(Z0, 1),
              funnel_depth_behind_slide_min_max=[round(REAR - max(p[2] for _, _, p in window(0, 1)), 1), round(REAR - min(p[2] for _, _, p in window(0, 0)), 1)])
    return fr


# --- The way in and out -------------------------------------------------------------------------------
def local_section(solid, c, r, across=NOTCH / 2 + 6):
    """The plastic cut on a plane up a slide, 15 mm off its middle so that it misses the thumb notch, in that slide's axes, as a shapely shape of (up, back)."""
    from shapely.geometry import Polygon, box
    from shapely.ops import unary_union
    Rt, o = turn(c, r).T, centre(c, r)
    m = np.vstack([Rt[1], Rt[2], Rt[0]]); rings = [np.asarray(p) for p in solid.transform(np.hstack([m, (-m @ o)[:, None]]).tolist()).slice(across).to_polygons()]
    area = lambda p: 0.5 * float(np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]))
    shape = unary_union([Polygon(p) for p in rings if area(p) > 0]).difference(unary_union([Polygon(p) for p in rings if area(p) < 0]))
    return shape.intersection(box(-90, -70, 90, 40))


def way_out(plastic, height, thick, drop=3.5, reach=16.0, fine=1):
    """swing.py's search in a facet's own axes, against the real section (neighbours included). The stack is out when all of it is
    in front of its own bars and a straight pull from there stays clear. Returns (lift needed, poses passed through) or (None, [])."""
    from shapely import prepare
    from shapely import affinity
    prepare(plastic)
    lifts = np.arange(-drop, 5.0, swing.STEP_LIFT / fine); depths = np.arange(-reach, 4.6, swing.STEP_DEPTH / fine); tilts = np.arange(0, 20.1, swing.STEP_TILT / fine)
    c = types.SimpleNamespace(SEAT=-M, LIP=-CH + 0.15)
    known = {}
    def look(n):
        if n not in known:
            p = swing.pose(height, thick, lifts[n[0]], depths[n[1]], tilts[n[2]], c)
            free = not plastic.intersects(p)
            out = free and p.bounds[3] < -(T + FRONT) - 0.5 and all(not plastic.intersects(affinity.translate(p, 0, -d)) for d in range(2, 60, 2))
            known[n] = (free, out, p)
        return known[n]
    zero = (int(np.argmin(abs(lifts))), int(np.argmin(abs(depths))))
    starts = sorted(((zero[0], j, k) for j in range(len(depths)) for k in range(6 * fine) if abs(depths[j]) < 2.0), key=lambda n: abs(depths[n[1]]) + tilts[n[2]])
    seat = next((n for n in starts if look(n)[0]), None)
    if seat is None:
        return None, []
    steps = [s for s in product((-1, 0, 1), repeat=3) if any(s)]
    for cap in range(seat[0], len(lifts)):
        came, todo = {seat: None}, deque([seat])
        while todo:
            at = todo.popleft()
            if look(at)[1]:
                path = []
                while at is not None:
                    path.append(look(at)[2]); at = came[at]
                return float(lifts[cap]), path[::-1]
            for s in steps:
                n = (at[0] + s[0], at[1] + s[1], at[2] + s[2])
                if 0 <= n[0] <= cap and 0 <= n[1] < len(depths) and 0 <= n[2] < len(tilts) and n not in came and look(n)[0]:
                    came[n] = at; todo.append(n)
    return None, []


def checks(one):
    mounts, _ = slides()
    names = {(0, 0): "lower left (leans forward)", (0, 1): "upper left (leans back)", (1, 0): "lower right (leans forward)", (1, 1): "upper right (leans back)"}
    comune.clash_report("bugnato", [one], [("seated slide, " + names[c, r], mounts[2 * c + r]) for c in (0, 1) for r in (0, 1)])
    around = {"above": (0, TALL), "below": (0, -TALL), "left": (-WIDE, 0), "right": (WIDE, 0)}
    print("clash bugnato: tile against its neighbours: " + "; ".join("%s %.3f mm3" % (k, kit.clash(one, one.translate([x, y, 0]))) for k, (x, y) in around.items()))
    rod = Manifold.cylinder(WIDE, 6.35 / 2, 6.35 / 2, 48).rotate([0, 90, 0]).translate([0, PITCH, ROD_Z])
    comune.clash_report("bugnato", [one], [("rod", rod)])
    for name, (x, y) in (("above", (0, TALL)), ("below", (0, -TALL))):
        up = Manifold.cube([400, 400, 5]).translate([-100, -100, -5 if name == "above" else 0])       # can the tile move toward the front (rear) of its neighbour?
        for way, dz in (("front", -0.6), ("rear", 0.6)):
            print("key bugnato: tile pushed 0.6 mm toward the %s against the tile %s: %.2f mm3 of the tongues collide (more than 0 means it is held)" % (way, name, kit.clash(one.translate([0, 0, dz]), one.translate([x, y, 0]))))
    block = Manifold.batch_boolean([one] + [one.translate([x, y, 0]) for x, y in around.values()], OpType.Add)
    paths = {}
    for (c, r) in ((0, 0), (0, 1)):
        plastic = local_section(block, c, r)
        for label, h, th in (("as measured", MOUNT, STACK), ("0.3 mm taller", MOUNT + 0.3, STACK), ("0.4 mm thicker", MOUNT, STACK + 0.4)):
            lift, path = way_out(plastic, h, th)
            if lift is None:                       # the usual steps (0.2 mm, 0.5 degrees) are coarser than the 0.3 mm this stack has to spare: try half steps
                lift, path = way_out(plastic, h, th, fine=2); label += " (half steps)"
            if lift is None:
                print("way out bugnato %-27s %-28s %.1f x %.1f: DOES NOT GO IN" % (names[c, r], label, h, th)); continue
            worst = max(kit.clash(block, place(prism(list(p.exterior.coords)[:-1], MOUNT, "x").translate([-M, 0, 0]), c, r)) for p in path[::2] + path[-1:])
            print("way out bugnato %-27s %-28s %.1f x %.1f: goes in; %.2f mm of lift needed to come out; %d poses, the worst shares %.3f mm3 with the tiles in 3D" % (names[c, r], label, h, th, lift, len(path), worst))
            if label.startswith("as measured"):
                paths[c, r] = (plastic, path)
    for (c, r) in ((0, 0), (0, 1), (1, 0), (1, 1)):
        print("angles bugnato %-27s catch %.1f degrees from the slide, foot lip %.1f degrees" % (names[c, r], np.degrees(face_angle(c, r, -1)), np.degrees(face_angle(c, r, +1))))
    return paths


# --- Pictures -------------------------------------------------------------------------------------
def flip(solid, wide):
    """Front face up for the renderer."""
    return solid.rotate([0, 180, 0]).translate([wide, 0, 0])


def door_scene(tiles, mounts, films, rear, deep_from_front):
    """The whole door lying on its back (or its face): frame, canvas, lattice, slides. tiles etc. are in field axes, z from the frame's front face."""
    import trimesh
    fr = comune.frame(FIELD_TALL); W, H = fr["door_mm"]; s, D = door.STILE, door.FRAME_DEEP
    box = lambda x, y, w, h, z0=0.0, d=D: Manifold.cube([w, h, d]).translate([x, y, z0])
    wood = [box(0, 0, s, H), box(W - s, 0, s, H), box(s, 0, W - 2 * s, door.BOTTOM_RAIL), box(s, door.BOTTOM_RAIL + door.CANVAS[1], W - 2 * s, door.MID_RAIL), box(s, H - fr["top_rail"], W - 2 * s, fr["top_rail"])]
    canvas = [box(s, door.BOTTOM_RAIL, door.CANVAS[0], door.CANVAS[1], 0.5, D - 1.0)]
    shift = lambda solids: [m.translate([s + (fr["between"] - comune.FIELD_W) / 2, fr["field_from"], deep_from_front]) for m in solids]
    turned = (lambda m: m.translate([0, 0, -D]).rotate([0, 0, 0])) if rear else (lambda m: flip(m, W))
    mesh = lambda solids: trimesh.util.concatenate([kit.to_mesh(turned(m)) for m in solids])
    return [(mesh(wood), comune.WOOD * 1.5, 0.25), (mesh(canvas), comune.CANVAS, 0.05), (mesh(shift(tiles)), comune.PRINT * 1.7, 0.3), (mesh(shift(mounts)), comune.MOUNT, 0.1), (mesh(shift(films)), comune.FILM, 0.3)]


def three_tones(images, wide=80):
    """Her test from rendered doors: each shrunk to 80 pixels across, then black, grey or white. The two thresholds are the same for
    every image: the lower and upper thirds of all the lattice pixels (the top 41 percent of each door) taken together."""
    small = []
    for image in images:
        grey = image[:, :, :3].mean(axis=2); k = max(1, grey.shape[1] // wide)
        small.append(grey[:grey.shape[0] // k * k, :grey.shape[1] // k * k].reshape(grey.shape[0] // k, k, grey.shape[1] // k, k).mean(axis=(1, 3)))
    field = np.concatenate([t[int(0.03 * t.shape[0]):int(0.41 * t.shape[0]), 6:-8].ravel() for t in small])
    cuts = np.percentile(field, [33.3, 66.7])
    return [np.digitize(t, cuts) / 2.0 for t in small]


def picture(path, one, paths):
    import matplotlib.pyplot as plt, trimesh
    from matplotlib.patches import Polygon as Patch
    fr = door_facts()
    spots = [(i * WIDE, Y0 + j * TALL) for i in range(door.COLS // 2) for j in range(ROWS // 2)]
    mounts, films = slides(spots)
    all_tiles = [one.translate([x, y, 0]) for x, y in spots]
    side = (0.86, 0.10, 0.50)                                    # a lamp or window to one side, 30 degrees off the door's face
    front = scandola.raking(door_scene(all_tiles, mounts, films, False, Z0), -90, 82, 1.1, side)
    rear = scandola.raking(door_scene(all_tiles, mounts, films, True, Z0), -90, 82, 1.1, side)
    n_one = nuvola.tile(2, 2)
    n_spots = [(i * WIDE, nuvola.ROW0 + j * TALL) for i in range(door.COLS // 2) for j in range(ROWS // 2)]
    n_m, n_f = comune.slides([((c + .5) * PITCH_X, nuvola.ROW0 + r * PITCH + specchio.SEAT + M) for c in range(door.COLS) for r in range(ROWS)], specchio.LIP + 0.3)
    n_front = scandola.raking(door_scene([n_one.translate([x, y, 0]) for x, y in n_spots], n_m, n_f, False, (door.FRAME_DEEP - nuvola.DEPTH) / 2), -90, 82, 1.1, side)

    four = [(i * WIDE, j * TALL) for i in (0, 1) for j in (0, 1)]
    m4, f4 = slides(four); t4 = [one.translate([x, y, 0]) for x, y in four]
    mesh = lambda solids, turned: trimesh.util.concatenate([kit.to_mesh(turned(m)) for m in solids])
    scene = lambda turned: [(mesh(t4, turned), comune.PRINT * 1.7, 0.35), (mesh(m4, turned), comune.MOUNT, 0.1), (mesh(f4, turned), comune.FILM, 0.3)]
    whole = lambda turned: [(mesh(all_tiles, turned), comune.PRINT * 1.7, 0.35), (mesh(mounts, turned), comune.MOUNT, 0.1), (mesh(films, turned), comune.FILM, 0.3)]
    oblique = scandola.raking(whole(lambda m: flip(m, 760)), -90, 9, 0.6, (0.5, -0.3, 0.8))
    m1, f1 = slides()
    groups = [([one], comune.PRINT * 1.6, 0.3), (m1, comune.MOUNT, 0.1), (f1, comune.FILM, 0.3)]

    def diagonal(ax):
        """Two tiles cut from a hollow, over a peak, to the next hollow, along the cells' diagonals. Front is up."""
        a = np.arctan2(PITCH, PITCH_X); ca, sa = np.cos(a), np.sin(a)
        m = [[ca, sa, 0, 0], [0, 0, 1, 0], [-sa, ca, 0, 0]]               # along the diagonal, depth, across
        for solids, colour in (([one, one.translate([WIDE, TALL, 0])], comune.PRINT * 1.6), (sum(slides(((0, 0), (WIDE, TALL))), []), comune.FILM)):
            for solid in solids:
                for ring in solid.transform(m).slice(0.0).to_polygons():
                    ax.add_patch(Patch(np.asarray(ring), closed=True, facecolor=colour, edgecolor="k", linewidth=0.5))
        length = 2 * np.hypot(WIDE, TALL)
        for z, label, va in ((-Z0, "frame, front face", "bottom"), (door.FRAME_DEEP - Z0, "frame, rear face (the tile prints this side down)", "top")):
            ax.plot([-10, length + 10], [z, z], color="k", linewidth=1.6); ax.text(length / 2, z + (-1.5 if va == "bottom" else 1.5), label, ha="center", va=va, fontsize=11)
        ax.text(length / 4, PEAK - 9, "peak: %.1f mm proud of the frame" % fr["peak_proud_of_frame_front"], ha="center", fontsize=11)
        ax.set_xlim(-14, length + 14); ax.set_ylim(door.FRAME_DEEP - Z0 + 8, -Z0 - 16); ax.set_aspect(2.0)

    def loading(ax):
        """The search's own path, drawn: the cell that leans forward (left) and the one that leans back (right), each in its own axes."""
        for k, key in enumerate(((0, 0), (0, 1))):
            if key not in paths:
                continue
            plastic, path = paths[key]; x0 = k * 110
            for g in getattr(plastic, "geoms", [plastic]):
                ax.add_patch(Patch(np.asarray(g.exterior.coords)[:, ::-1] * [1, 1] + [x0, 0], closed=True, facecolor=comune.PRINT * 1.6, edgecolor="k", linewidth=0.4))
            for i, p in enumerate(path[::max(1, len(path) // 7)] + path[-1:]):
                ax.add_patch(Patch(np.asarray(p.exterior.coords)[:, ::-1] + [x0, 0], closed=True, facecolor="none", edgecolor=plt.cm.autumn(i / 9), linewidth=1.3))
            ax.text(x0 - 4, 62, ("leans forward: head back, up, foot out" if key == (0, 0) else "leans back: up, foot out"), ha="center", fontsize=11)
        ax.set_xlim(-38, 150); ax.set_ylim(-58, 68); ax.set_aspect("equal")

    def thumbs(ax):
        a, b = three_tones([n_front, front])
        gap = np.ones((max(a.shape[0], b.shape[0]), 12))
        pad = lambda t: np.vstack([t, np.ones((gap.shape[0] - t.shape[0], t.shape[1]))])
        ax.imshow(np.hstack([pad(a), gap, pad(b)]), cmap="gray", vmin=0, vmax=1, interpolation="nearest")

    panels = [
        ("front, lit from the right: %d x %d mm, %d slides, %d tiles of one kind" % (*fr["door_mm"], fr["slides"], fr["tiles"]), "image", front, (slice(None), 0)),
        ("rear, lit from the same side: flat, 25 funnels", "image", rear, (slice(None), 1)),
        ("the field alone, lying front up, seen from its foot almost along the face: the profile", "image", oblique, (0, slice(2, 4))),
        ("three tones at 80 pixels wide, same lamp, same two thresholds:\nNuvola (left), Bugnato (right)", "draw", thumbs, (1, 2)),
        ("the way out, from the search\n(yellow seated, red out)", "draw", loading, (1, 3)),
        ("four tiles, front, light raking across", "image", scandola.raking(scene(lambda m: flip(m, 2 * WIDE)), -90, 55, 0.3, (0.9, 0.2, 0.38)), (0, 4)),
        ("four tiles, rear, light raking across", "image", scandola.raking(scene(lambda m: m), -90, 55, 0.3, (0.9, 0.2, 0.38)), (1, 4)),
        ("one tile, front up, as it prints", "image", comune.shot_groups(groups, front_up=True, depth=0, wide=WIDE, azimuth=-65, elevation=32), (0, 5)),
        ("one tile, rear up: the face that lies on the bed", "image", comune.shot_groups(groups, azimuth=-65, elevation=40), (1, 5))]
    fig = plt.figure(figsize=(46, 19))
    grid = fig.add_gridspec(3, 6, width_ratios=[1.0, 1.0, 1.0, 1.0, 1.35, 1.35], height_ratios=[1, 1, 0.5])
    for label, kind, thing, spot in panels:
        ax = fig.add_subplot(grid[spot] if spot[0] != slice(None) else grid[0:2, spot[1]]); ax.set_title(label, fontsize=15)
        thing(ax) if kind == "draw" else ax.imshow(thing)
        ax.axis("off")
    ax = fig.add_subplot(grid[2, :]); ax.set_title("cut along the diagonals of two tiles, hollow to peak to hollow to peak to hollow (depth drawn twice true size); slides in orange", fontsize=15)
    diagonal(ax); ax.axis("off")
    fig.suptitle("Bugnato: each slide turned %.0f degrees about its diagonal; four make a pyramid %.0f mm high; printed rear face down in one piece, no pegs" % (TILT, 2 * RISE - TABLE), fontsize=23)
    fig.tight_layout(); fig.savefig(path, dpi=55, bbox_inches="tight", facecolor="white"); plt.close(fig)


def main():
    one = tile()
    proof = tile((0,))                           # proof: the left column, one cell that leans forward under one that leans back, rod hole and both keys
    for name, solid in (("bugnato-tile", one), ("bugnato-proof", proof)):
        comune.export(name, as_printed(solid))
    paths = checks(one)
    print("door", door_facts())
    picture(os.path.join(comune.HERE, "bugnato.png"), one, paths)


if __name__ == "__main__":
    main()
