"""Compasso cable nests, round four: nests a, c and d re-cut for the owner's real cables, and three lift-out trays (TPU only).

build(C) takes the compasso module once its PETG, its first nests and its device ghosts exist, and returns (items, devices).
No PETG part changes, so these can be tried in the silk proof case already printed. The rigid parts are free to change for the final.

  nest-a        wavy walls instead of two coil pockets: cables snap into the necks, plugs sit in the bellies
  nest-c        a 3.5 m C7 mains cord wound on two posts, with a shaped socket for each plug end
  nest-d        two wells beside the trackball's ball
  insert-fiio   sits on the player, holds it down, carries the in-ear monitors
  insert-cord   sits on the wound cord, carries two USB-C cables
  insert-plug   sits on the wall plug and the keyboard legs, carries small things
Pack order for the cord: C7 end in first, wind clockwise seen from above, wall plug in last.
"""
import itertools, os, sys
import numpy as np
from manifold3d import Manifold, CrossSection, JoinType, OpType
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(os.path.dirname(HERE))]
import kit

CORD = dict(t=3.81, w=6.86, length=3500.0)     # measured by the owner: 0.15 x 0.27 in, 3.5 m, flat and braided
C7 = dict(length=45.5, depth=35.2, body=11.8, nose=8.0, nose_w=15.8, nose_l=15.7)   # measured with calipers; nose width and length scaled from the photo
BLADES = dict(pitch=12.7, length=17.5)         # a two-blade US plug. Its body is scaled from a photo, its thickness is ASSUMED (16)
TRAY_TOP = 37.8                                # the lid is at 38.2
CABLE_R = 2.0                                  # ASSUMED: USB-C cables 4 mm thick


def rr(x0, x1, y0, y1, r):
    return kit.rounded_rect(x1 - x0, y1 - y0, r).translate([(x0 + x1) / 2, (y0 + y1) / 2])


def ex(cs, z0, z1):
    return Manifold.extrude(cs, z1 - z0).translate([0, 0, z0])


def union2(items):
    return CrossSection.batch_boolean(list(items), OpType.Add)


def grow(cs, d):
    return cs.offset(d, JoinType.Round, 2.0, 24)


def biggest(m, label):
    """The part itself; fails if anything bigger than a sliver came loose."""
    parts = sorted(m.decompose(), key=lambda q: -q.volume())
    assert all(p.volume() < 5 for p in parts[1:]), "%s is in pieces: %s" % (label, [round(p.volume()) for p in parts])
    return parts[0]


def tube_path(pts, r):
    balls = [Manifold.sphere(r, 16).translate([float(v) for v in p]) for p in pts]
    return Manifold.batch_boolean([Manifold.batch_hull([p, q]) for p, q in zip(balls, balls[1:])], OpType.Add)


def bezier(p, n=14):
    p = np.array(p, float)
    return [(1 - t) ** 3 * p[0] + 3 * t * (1 - t) ** 2 * p[1] + 3 * t * t * (1 - t) * p[2] + t ** 3 * p[3] for t in np.linspace(0, 1, n)]


def tray(C, x0, x1, y0, y1, z0, wall=1.8, floor=1.4):
    """An open box up to just under the lid, with a finger notch in each short end."""
    o = rr(x0, x1, y0, y1, 4.0); ym = (y0 + y1) / 2
    m = ex(o, z0, TRAY_TOP) - ex(grow(o, -wall), z0 + floor, 99)
    return m - C.union([C.cylx(8, x - 3, x + 3).translate([0, ym, 38]) for x in (x0, x1)])


def trim(C, m, bay):
    """Inside its bay, off the PETG and off the fillets, as build_nest does it."""
    x0, x1, y0, y1 = C.BAYS[bay]; g = C.GAP
    m = (m - C._petg) ^ C.box(x0 + g, x1 - g, y0 + g, y1 - g, C.FLOOR, C.Z_LID - 0.1)
    return m - (C.runner_fillets() + C.runner_fillets().translate([g, 0, 0]) + C.junction_fillets(g) + C.gussets(g))


def nest_a(C, old):
    F, (bx0, bx1, by0, by1), xe = C.FLOOR, C.BAYS["a"], C.X2 - C.TW
    x0, x1, y0, y1 = bx0 + C.GAP, xe + 0.4, by0 + C.GAP, by1 - C.GAP
    floor, top, pitch, n, amp, wave_l, th = 1.2, F + 30.0, 11.7, 6, 3.1, 36.0, 1.3          # necks 4.2 (2.6 at the lips), bellies 16.6
    first = (x0 + xe) / 2 - pitch * (n - 1) / 2; ya, yb = 16.0, 134.0

    def wave(i, t):
        a = (amp if 0 < i < n - 1 else 1.6) * (1 if i % 2 else -1)
        ys = np.linspace(ya, yb, 80); xs = first + i * pitch + a * np.cos(2 * np.pi * (ys - ya - 7) / wave_l)
        cs = [CrossSection.circle(t / 2, 12).translate([float(x), float(y)]) for x, y in zip(xs, ys)]
        return union2(CrossSection.batch_hull([p, q]) for p, q in zip(cs, cs[1:]))

    gaps = union2(C.R2(first + i * pitch - 7, first + i * pitch + 7, y - 4.5, y + 4.5) for i in range(n) for y in ((52, 88) if i % 2 else (34, 70, 106)))
    layer = lambda t: union2(wave(i, t) for i in range(n)) - gaps
    walls = ex(layer(th), F, top) + ex(layer(th + 1.4), F, F + floor + 0.5) + ex(layer(th + 0.8), top - 2.4, top) + ex(layer(th + 1.6), top - 1.6, top - 0.5)
    slab = C.box(x0, x1, y0, y1, F, F + floor) - C.union([C.box(first + (i + .5) * pitch - 2.5, first + (i + .5) * pitch + 2.5, y, y + 12, 0, 9) for i in range(n - 1) for y in range(20, 125, 18)])
    # the player's tray, and the corner posts that keep it over the player
    tx0, tx1, ty0, ty1, zt = 78.4, 175.2, 3.0, 47.8, 12.5
    posts = C.union([C.box(a, b, c, d, F, 24) for a, b, c, d in ((tx0 - 2.6, tx0 - .2, 41.0, 49.2), (tx0 - 2.6, tx0 + 9, ty1 + .2, 49.2), (tx0 - 2.6, tx0 - .2, 2.0, 9.0),
                                                                 (tx1 + .2, tx1 + 2.6, 38.0, 49.2), (tx1 - 9, tx1 + 2.6, ty1 + .2, 49.2), (tx1 + .2, tx1 + 2.6, 2.0, 9.0))])
    posts -= C.box(78.1, 173.3, 3.2, 48.2, F, 12.45)
    nest = biggest(trim(C, (old ^ C.box(xe + 0.01, bx1, by0, by1, 0, 99)) + posts + slab + walls, "a"), "nest-a")
    lo, hi = rr(80.6, 172.0, 6.6, 44.6, 4), rr(tx0, tx1, ty0, ty1, 5)                         # the foot widens at about 45 degrees
    cup = Manifold.batch_hull([ex(lo, zt, zt + .3), ex(hi, zt + 3.4, zt + 3.7)]) + ex(hi, zt + 3.6, TRAY_TOP)
    cup -= Manifold.batch_hull([ex(grow(lo, -2), zt + 1.6, zt + 1.9), ex(grow(hi, -2), zt + 5.4, zt + 5.7)]) + ex(grow(hi, -2), zt + 5.6, 99)
    cup -= C.union([C.cylx(9, x - 5, x + 5).translate([0, 25, 38]) for x in (tx0, tx1)]) + C.box(115.5, 136, 0, 6.3, 12, 15.9)      # finger notches; room for the nest's own nail

    def snake(lanes, z):
        pts, up = [], True
        for k, l in enumerate(lanes):
            x = first + (l + .5) * pitch; pts += [(x, 15.5, z), (x, 136.5, z)][::1 if up else -1]
            if k < len(lanes) - 1:
                x2 = first + (lanes[k + 1] + .5) * pitch; r = (x2 - x) / 2
                pts += [((x + x2) / 2 - r * np.cos(t), (136.5 if up else 15.5) + (1 if up else -1) * min(abs(r), 9.5) * np.sin(t), z) for t in np.linspace(.2, np.pi - .2, 9)]
            up = not up
        return tube_path(pts, CABLE_R)

    z = F + floor + CABLE_R + 0.1
    monitors = ex(rr(84, 170, 8, 43, 15) - rr(96, 158, 20, 31, 5), zt + 6, zt + 18)
    ghosts = [("usbc_cable", "coil_a", snake([0, 2, 4], z)), ("usbc_cable", "coil_a", snake([1, 3], z + 4.2)), ("keyboard_cables", "coil_c", snake([0, 2, 4], z + 8.4)), ("iem", "coil_c", monitors)]
    return nest, cup, ghosts


def nest_c(C, old):
    F, NF, GAP = C.FLOOR, C.NF, C.GAP
    x0, x1, y0, y1 = C.BAYS["c"]; zp = F + NF; box, tube = C.box, C.tube
    # winding channel
    w = 1.8; hx0, hx1, hy0, hy1 = x0 + GAP + w, x1 - GAP - w, y0 + GAP + w, 206.4; rad = 21.0
    inn = rr(hx0, hx1, hy0, hy1, rad); out = inn.offset(w, JoinType.Round, 2.0, 48); ring = out - inn
    cy, px, half, pr, top = (hy0 + hy1) / 2, (hx0 + hx1) / 2, (hx1 - hx0) / 2 - rad, 8.0, zp + 29.0
    posts = [(px - half + .5, cy), (px + half - .5, cy)]
    s = [ex(ring, F, zp + 12), ex(out - rr(hx0 + 8, hx1 - 8, hy0 + 8, hy1 - 8, 13), F, zp), box(hx0, hx1, cy - 3, cy + 3, F, zp)]
    s.append(ex(ring, F, top + 3.1) ^ C.union([box(a - 9, a + 9, hy0 - 3, hy1 + 3, 0, 99) for a in (px - 45, px + 45)]))
    nail = C.xz([(0.4, top), (-2.6, top + 2.9), (0.4, top + 2.9)], -7, 7)
    for a in (px - 45, px + 45):
        s += [nail.rotate([0, 0, 90]).translate([a, hy1, 0]), nail.rotate([0, 0, -90]).translate([a, hy0, 0])]
    for x, y in posts:
        s += [tube(pr, x, y, F, top), tube(pr, x, y, top - 2, top, pr + 2), tube(pr + 9, x, y, F, zp)]
    # wall plug: blades press into two slots, flange drops into a notch, body lies in a channel of its own shape
    sw, hp = 2.4, 18.0; wy = (hy1 + w + y1 - GAP) / 2; wx1 = C.X2 - C.TW - sw; wb = wx1 - BLADES["length"] - 0.8; hw = 14.2
    rect = lambda a, b, h: CrossSection.square([b - a, 2 * h]).translate([wb + a, wy - h])
    plug2 = rect(-4.6, 0, 12.6) + rect(-13.1, -4.6, 10.1) + CrossSection.batch_hull([rect(-13.1, -13, 10.1), rect(-21.7, -21.6, 4.6)]) + rect(-38.4, -21.6, 3.6)
    s.append(ex(rr(wb - 36 - sw, wx1 + sw, wy - hw - sw, wy + hw + sw, 4.0), F, zp + hp))
    cut = [ex((grow(plug2, 0.6) ^ C.R2(0, wb + .2, wy - 20, wy + 20)) + rect(-45, -15, 4.5), zp, 99), ex(rr(wb - 17, wb - 7, wy - 5, wy + 5, 2), 0, 99)]
    cut += [tube(7.5, wb - 11, wy + k * 12.5, zp + 4, 99) for k in (-1, 1)]                    # finger scoops
    for d in (-BLADES["pitch"] / 2, BLADES["pitch"] / 2):
        cut.append(box(wb - 1, wx1, wy + d - .6, wy + d + .6, zp + 1, 99))
        cut.append(C.xz([(0, zp + hp - 2.2), (2.2, zp + hp + .01), (-2.2, zp + hp + .01)], wb - 1, wx1).rotate([0, 0, -90]).translate([0, wy + d, 0]))
    # C7 end: nose down in a keyed slot, turned 15 degrees so the cord leads straight round the post
    rot, at = -15.0, (143.6, 219.5)
    bar = lambda a, b, h, r: rr(a, b, -h, h, r)
    put = lambda m, z=F: m.rotate([0, 0, rot]).translate([at[0], at[1], z])
    nb, hb = C7["nose"] / 2, C7["body"] / 2
    c7 = put(ex(bar(2.6, 2.6 + C7["nose_w"], nb, 3.9), 0, C7["nose_l"]) + ex(bar(0, 20.2, hb, 2.0), C7["nose_l"] - .1, C7["depth"]) + ex(bar(15, C7["length"], hb, 1.5), 22.9, C7["depth"]), F + .05)
    s.append(put(ex(bar(-3.2, 23.4, 10.5, 3.0), 0, 29.0) + ex(bar(10, 33, 8.5, 2.0), 0, 22.6)) ^ box(140.2, x1 - GAP, hy1 + .3, 229.0, 0, 99))
    cut += [put(ex(bar(2.75, 2.45 + C7["nose_w"], nb - .15, 3.8), -1, 16)), put(ex(bar(.1, 20.1, hb - .1, 2.0), 15.6, 99)), put(ex(bar(15, 60, 6.0, 1.0), 22.9, 99))]
    cut.append(box(9.0, 20.0, hy1 - 16, hy1 + w + .05, zp + 6, 99))                            # where the cord climbs from the wall plug
    # floor ties, and the tracker's pocket as it was
    s += [box(x0 + GAP, x1 - GAP, y1 - GAP - 3, y1 - GAP, F, zp), box(x0 + GAP, x0 + GAP + 3, hy1 - 20, y1 - GAP, F, zp), box(x1 - GAP - 3, x1 - GAP, hy1 - 20, y1 - GAP, F, zp)]
    s += [box(x, x + 4, hy1, y1 - 4, F, zp) for x in (100, 125, 152, 170)]
    m = C.union(s) - C.union(cut) + (old ^ box(C.X2 - C.TW - .6, 185, hy1 + C.TW + 2.5, y1, 0, 99))
    # the legs, lifted level with the wall plug so one flat tray lies on both
    lift, lc = 6.0, C.POCKETS["legs"]["c"]
    m -= box(C.X2 - C.TW + .05, 139.6, 211.0, 239.0, zp, 99)
    m += (ex(C.footprint("legs", 1.6).translate(lc), F, zp + lift + 7) - ex(C.footprint("legs").translate(lc), zp + lift, 99)) ^ box(C.X2 - C.TW, 140, hy1 + w + 1, y1 - GAP, 0, 99)
    nest = biggest(trim(C, m, "c"), "nest-c")
    # the cord, wound
    t, h = CORD["t"], CORD["w"]; turns, wound = [], 0.0
    loop = lambda r: union2(CrossSection.circle(r, 64).translate(list(p)) for p in posts).hull()
    for lay, col in itertools.product(range(4), range(3)):
        if wound >= CORD["length"] - 230:                                                       # the two leads
            break
        r, z = pr + .6 + col * (t + .3), zp + .1 + lay * (h + .3)
        turns.append(ex(loop(r + t) - loop(r), z, z + h)); wound += 2 * (posts[1][0] - posts[0][0]) + 2 * np.pi * (r + t / 2); high = z + h
    za, zt, co, si = zp + 10, 27.4, np.cos(np.radians(rot)), np.sin(np.radians(rot)); ex0, ey0 = at[0] + 45 * co, at[1] + 45 * si
    lead1 = tube_path(bezier([(wb - 38.4, wy, za), (4.5, wy, za), (9.7, 212, zt - 5), (9.7, 195, zt - 1)]) + bezier([(9.7, 195, zt - 1), (9.7, 172, zt), (18, hy0 + 2.2, zt), (40, hy0 + 2.2, zt)]), 1.9)
    lead2 = tube_path(bezier([(ex0, ey0, F + 29), (ex0 + 6, ey0 + 6 * si / co, F + 29), (196, 198, zt + 1), (196, 188, zt)]) + bezier([(196, 188, zt), (196, 172, zt), (185, hy0 + 2.2, zt), (166, hy0 + 2.2, zt)]), 1.9)
    blades = C.union([box(wb - .1, wx1 - .3, wy + d - .75, wy + d + .75, za - 3.2, za + 3.2) for d in (-BLADES["pitch"] / 2, BLADES["pitch"] / 2)])
    plug = ex(plug2, zp + 2, zp + hp)
    legs = next(g for n, k, g in C.DEV if k == "legs").translate([0, 0, lift])
    over_plug = tray(C, 21.0, 139.0, 209.0, 237.8, max(zp + hp, legs.bounding_box()[5]) + .3) - box(19, 37.5, 208, 212.3, 31.4, 39)      # the notch clears the stowed tooth and its shoe
    zc = high + .3; over_cord = tray(C, 42.0, 164.5, 167.6, 203.3, zc)
    flat = lambda r, z: ex(union2(CrossSection.circle(r, 40).translate([a, 185.5]) for a in (58.5, 148)).hull() - union2(CrossSection.circle(r - 4, 40).translate([a, 185.5]) for a in (58.5, 148)).hull(), z, z + 4)
    ghosts = [("ac_cord", "cord", C.union(turns + [lead1, lead2, plug, blades, c7])), ("voyager_legs", "legs", legs),
              ("usbc_cable", "coil_b", flat(13.9, zc + 1.5) + flat(9.8, zc + 1.5)), ("usbc_cable", "coil_b", flat(13.9, zc + 5.7) + flat(9.8, zc + 5.7))]
    facts = {"cord_turns": len(turns), "cord_stack_top_z": round(high, 1), "c7_top_z": round(c7.bounding_box()[5], 1)}
    return nest, over_plug, over_cord, ghosts, facts


def nest_d(C, old):
    x0, _, y0, y1 = C.BAYS["d"]; g, F = C.GAP, C.FLOOR
    wells = Manifold()
    for a in ((x0 + g, 251.3, y0 + g, 181.2), (x0 + g, 251.3, 222.8, y1 - g)):
        o = rr(*a, 2.5); wells += ex(o, F, TRAY_TOP) - ex(grow(o, -1.6), F + 1.2, 99)
    ball = next(d[2] for d in C.DEV if d[0] == "ball")
    keep_out = C.RACK_CUT + ex(C.footprint("trackball", .2).translate(C.POCKETS["trackball"]["c"]), 0, 99) + Manifold.batch_hull([ball, ball.translate([0, 0, 30])])
    return biggest(old + trim(C, wells - keep_out, "d"), "nest-d")


def build(C):
    """({part name: solid in case coordinates}, the device list with the re-packed ones moved, facts)"""
    a, fiio, dev_a = nest_a(C, C.ITEMS["nest-a"]["m"])
    c, over_plug, over_cord, dev_c, facts = nest_c(C, C.ITEMS["nest-c"]["m"])
    items = {"nest-a": a, "nest-c": c, "nest-d": nest_d(C, C.ITEMS["nest-d"]["m"]), "insert-fiio": fiio, "insert-plug": over_plug, "insert-cord": over_cord}
    moved = dev_a + dev_c; keys = {k for _, k, _ in moved}
    return items, [d for d in C.DEV if d[1] not in keys] + moved, facts


def test_pieces(C):
    """Small prints before the long ones: the C7 socket, the wall plug's blade slots, and a strip of wavy wall. On the bed, side by side."""
    c, a = C.ITEMS["nest-c"]["m"], C.ITEMS["nest-a"]["m"]
    cuts = [biggest(c ^ C.box(40.5, 76.9, 208.3, 243, 0, 99), "plug test"), max((c ^ C.box(140.3, 172, 207, 229, 0, 99)).decompose(), key=lambda q: q.volume()),
            max((a ^ C.box(5, 54, 8, 48, 0, 99)).decompose(), key=lambda q: q.volume())]
    out, y = Manifold(), 0.0
    for m in cuts:
        b = m.bounding_box(); out += m.translate([-b[0], y - b[1], -b[2]]); y += b[4] - b[1] + 8
    return out


if __name__ == "__main__":
    import compasso
    path = os.path.join(HERE, "tests", "compasso-test-12-plugs-and-waves-TPU.stl")
    mesh = kit.to_mesh(test_pieces(compasso)); mesh.export(path); print(path, mesh.extents.round(1), "watertight", mesh.is_watertight)
