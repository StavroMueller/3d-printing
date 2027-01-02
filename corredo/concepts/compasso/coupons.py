"""Compasso test coupons: small prints cut out of the REAL case parts, so a coupon that fits proves the case.

Run:  cd corredo && python3 -I concepts/compasso/coupons.py     (writes concepts/compasso/tests/)
Nothing here is redrawn: every coupon is a box sliced from the solids compasso.py builds, plus at most a closing wall.
"""
import os, sys, json
import numpy as np, trimesh
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
import kit, render
import compasso as C
from compasso import box, union, ITEMS, HARDWARE, H, Z_LID, YS, SP0, SP1, XRS, XRS0, XRS1, WALL, WIDTH, LENGTH, FLOOR

OUT = os.path.join(HERE, "tests")
RATE = {"PETG": 6.0, "TPU": C.TPU_SPEED}            # mm3/s caps; times are volume / rate, not sliced
part = lambda name: ITEMS[name]["m"]

def bed(m, how=None):
    if how == "bumper":
        return bed(ITEMS["bumper-1"]["flat"])
    m = {"flip": lambda: m.rotate([180, 0, 0]), "side": lambda: m.rotate([90, 0, 0]), "x-up": lambda: m.rotate([0, -90, 0]), None: lambda: m}[how]()
    lo = m.bounding_box()[:3]
    return m.translate([-lo[0], -lo[1], -lo[2]])

def hw_in(b, kinds=("spine", "cross seam", "tooth pivot", "lid seam")):
    """Screws and nuts whose centres lie in a box, for the picture."""
    out = []
    for kind, m, group, length, what in HARDWARE:
        q = m.bounding_box(); c = [(q[i] + q[i + 3]) / 2 for i in range(3)]; p = b.bounding_box()
        if what in kinds and all(p[i] <= c[i] <= p[i + 3] for i in range(3)):
            out.append(m)
    return out

COUPONS = []                                          # dict(n, name, pieces=[(label, material, solid in case coords, how to bed, bed face[, count])], hardware, steel)

def coupon(n, name, pieces, hardware="none", steel=()):
    COUPONS.append(dict(n=n, name=name, pieces=pieces, hardware=hardware, steel=list(steel)))

# 1  spine seam: 30 mm either side of the screw at x = 66, both flanges, full height so the nut drops down its real slot
x = C.SPINE_X[1]; b = box(x - 15, x + 15, SP0 - 8, SP1 + 8, -1, H + 1)
coupon(1, "seam-spine", [("head-side", "PETG", part("tray-fl") ^ b, None, "floor"), ("nut-side", "PETG", part("tray-fr") ^ b, None, "floor")], "1 x M3x8, 1 nut", hw_in(b))
# 2  cross seam, right one, round the screw at y = 202 (below the crest's land)
y = C.XSEAM_R_Y[1]; b = box(XRS0 - 8, XRS1 + 8, y - 17, y + 9, -1, H + 1)
coupon(2, "seam-cross", [("head-side", "PETG", part("tray-fr") ^ b, None, "floor"), ("nut-side", "PETG", part("tray-rr") ^ b, None, "floor")], "1 x M3x6, 1 nut", hw_in(b))
# 3  front hinge: knuckles 2, 3, 4 (tray, lid, tray). Tray leaf cut at z = 22 for a flat base; lid leaf is 15 mm of real panel
y0, y1 = C.FRONT_SEGS[2][0] - 0.3, C.FRONT_SEGS[4][1] + 0.3
coupon(3, "hinge", [("tray-leaf", "PETG", part("tray-fl") ^ box(-1, 12, y0, y1, 22, H + 1), None, "cut face at z = 22"),
                    ("lid-leaf", "PETG", part("lid-front-l") ^ box(-1, 22, y0, y1, 0, H + 1), "flip", "outside face")], "85 mm of 1.75 mm filament")
# 4  rack: spine with the 40 degree notch (both flanges fused, cut at z = 20), 40 mm of foot bar on its strut, the rear-rail corner that takes a clip
n = C.NOTCHES[1]; b = box(n - 20, n + 20, SP0 - 6, SP1 + 6, 20, H + 1)
coupon(4, "rack", [("spine-notch", "PETG", (part("tray-rl") ^ b) + (part("tray-rr") ^ b), None, "cut face at z = 20"),
                   ("foot-bar", "PETG", part("lid-back-l") ^ box(C.BAR_X - 16, LENGTH + 1, 60, 100, 0, H + 1), "flip", "outside face"),
                   ("rear-rail", "PETG", part("tray-rl") ^ box(325, LENGTH + 1, -1, 27, -1, H + 1), None, "floor"),
                   ("clip", "TPU", part("clip-1"), None, "foot")])
# 5  nests: ball socket + trackball pocket corner in its stub of tray (two closing walls added); the player's pocket alone
b = box(XRS1, 276, SP1, 226, -1, H + 1)
stub = (part("tray-rr") ^ box(XRS, 276, YS, 226, -1, 20)) + box(276, 277.8, YS, 227.8, 0, 20) + box(XRS, 277.8, 226, 227.8, 0, 20)
p = C.POCKETS["fiio"]; fx, fy = C.dims("fiio")
fb = box(p["c"][0] - fx / 2 - C.TW - 0.1, p["c"][0] + fx / 2 + C.TW + 0.1, p["c"][1] - fy / 2 - C.TW - 0.1, p["c"][1] + fy / 2 + C.TW + 0.1, -1, H + 1)
coupon(5, "nest", [("ball-trackball", "TPU", part("nest-d") ^ b, None, "floor"), ("tray-stub", "PETG", stub, None, "floor"), ("fiio-pocket", "TPU", part("nest-a") ^ fb, None, "floor")])
# 6  hold-down: tooth, shoe, and the piece of panel with window, ledge, cheeks, pivot bore and nut slot
ty = C.TOOTH_Y[0]; b = box(C.FRONT_X + C.PLATE_GAP + 0.1, 52, ty - 25, ty + 25, 0, H + 1)
coupon(6, "tooth", [("panel", "PETG", part("lid-front-l") ^ b, "flip", "outside face"), ("tooth", "PETG", part("tooth-1"), "side", "side"), ("shoe", "TPU", part("shoe-1"), "side", "side")],
       "1 x M3x20, 1 nut (a split lock washer under the head if you like)", hw_in(b))
# 7  runner: the keel strip and its channel, short. A rail as wide as the spine flange (so the PETG either side is the real 1.2 mm) and as
#    thick as the laptop panel (the thinnest roof), with a 40 mm runner channel and a pad channel; a 40 mm strip, the same strip with a
#    crest as wide as the channel (no play, as the skid was modelled), and one pad
_k = C.KEEL; _w = C.SP_N; _t = H - C.Z_LID; _strip = lambda crest=None: C.maniglia.keel_strip(40.0, C.FOOT, False, crest).translate([2.0, _w / 2, 0])
_rail = box(0, 62.0, 0, _w, 0, _t) - C.maniglia.keel_strip(40.0, C.FOOT, True).translate([2.0, _w / 2, 0]) - C.pad(True).rotate([0, 0, -90]).translate([46.0 + C.PAD_L / 2, _w / 2, 0])
assert C.maniglia.channel_wall(C.maniglia.keel_strip(40.0, C.FOOT, True).translate([2.0, _w / 2, 0]), _rail)[0] >= 1.2
coupon(7, "runner", [("rail", "PETG", _rail, None, "the face the channels open on"), ("strip", "TPU", _strip(), None, "foot"),
                     ("strip-tight", "TPU", _strip(_k["crest"] + 2 * _k["play"]).translate([0, 8.0, 0]), None, "foot"), ("pad", "TPU", C.pad().rotate([0, 0, -90]).translate([46.0 + C.PAD_L / 2, _w / 2, 0]), None, "foot")])
# 8  the handle's first print: shells, links, every leaf, the cups - and, as a second plate, the crest's land cut from the two right
#    quadrants (seam, keys, bores and all eight nut traps; the end ramps are left off), so the cassette is bolted to the real thing before the trays are printed
M = C.M; hp = lambda label: M.PRINT[label][0]
land = box(C.HANDLE_X - M.CAS_X - 0.5, C.HANDLE_X + M.CAS_X + 0.5, C.LAND_Y - 1.2, C.HEIGHT + 1, -1, H + 1)
coupon(8, "handle", [("shell", "PETG", hp("shell"), None, M.PRINT["shell"][2], 2), ("link", "PETG", hp("link"), None, M.PRINT["link"][2], 2)]
       + [("spring-" + k, "PETG", hp("spring-" + k), None, M.PRINT["spring-" + k][2], 2) for k in ("soft", "standard", "firm")]
       + [("cup", "PETG", hp("cup"), None, M.PRINT["cup"][2], 4),
          ("land-front", "PETG", part("tray-fr") ^ land, None, "floor"), ("land-rear", "PETG", part("tray-rr") ^ land, None, "floor")],
       "4 x M3x30, 2 x M3x12, 8 x M3x8, 14 nuts, 2 lock washers; no grip yet: the links swing free",
       [v["m"] for k, v in C.handle(M.SWING).items() if v["mat"] == C.STEEL and k != "grip-screws"])
# 9  skid: the front skid, the stretch of wall with its recess and two rails (and 12 mm of floor to stand on), and the lid edge that shuts it in
k = C.SKID; x0 = k["x"][0]
coupon(9, "skid", [("wall", "PETG", part("tray-fl") ^ box(x0 - 5, x0 + k["w"] + 5, -2, 12, -1, H + 1), None, "floor"),
                    ("lid-edge", "PETG", part("lid-front-l") ^ box(x0 - 5, x0 + k["w"] + 5, -1, 8, 0, H + 1), "flip", "outside face"),
                    ("skid", "TPU", part("skid-1"), "side", "outer face")])
# 10 detent only: the left end of one shell and the right end of the other (which, turned over, closes it), cut down to what holds the link and
#    spring pockets (6.4 mm, and BOSS more on the end that takes the link's thick foot), with one real link and one spring of each strength: the click
#    can be tried, and the spring redrawn, in half an hour
END_T = (6.4, 6.4 + M.BOSS)
_end = lambda s: (hp("shell") ^ box(-M.CAS_X - 1, -72.0, -1, M.BAND + 1, M.ZM - END_T[0], M.ZM + 1)) if s < 0 else (hp("shell") ^ box(72.0, M.CAS_X + 1, -1, M.BAND + 1, M.ZM - END_T[1], M.ZM + 1))
assert sum(END_T) + 2.4 <= 20.0                                                 # an M3x20 still takes a whole nut
coupon(10, "detent", [("end-a", "PETG", _end(-1), None, "cut face"), ("end-b", "PETG", _end(+1), None, "cut face"), ("link", "PETG", hp("link"), None, M.PRINT["link"][2])]
       + [("spring-" + k, "PETG", hp("spring-" + k), None, M.PRINT["spring-" + k][2]) for k in ("soft", "standard", "firm")],
       "2 x M3x20, 2 nuts (pivot and clamp; nothing is sunk on this coupon)")
# 11 knocks: the corner bumper and the closure. The front low corner of the tray, cut at z = 36, with its bumper; and the latch (scatto): the
#    thick end of the rear wave with the latch's pocket, the piece of back panel that carries the notch, the raked lip and its lead, and the
#    hook spring itself. On the case the cassette's end shuts the pocket; on the coupon a strip of tape over the end face does. It proves the
#    snap, the hold against a lifting lid, the bridged lip and the pull on the cap. New fit: nothing earlier in this file proves it.
_x0, _x1 = C.LATCH_X; _cb = box(_x0, _x1 + 16, C.WIDTH - 12, C.HEIGHT + 1, -1, H + 1)
coupon(11, "knocks", [("corner", "PETG", part("tray-fl") ^ box(-1, 16, -1, 16, -1, 36), None, "floor"), ("bumper", "TPU", ITEMS["bumper-1"]["m"], "bumper", "foot"),
                      ("latch-wave", "PETG", part("tray-rr") ^ _cb, None, "floor"), ("latch-lid", "PETG", part("lid-back-r") ^ box(_x0 - 10, _x1 + 16, C.WIDTH - 20, C.WIDTH + 1, 0, H + 1), "flip", "outside face"),
                      ("latch", "PETG", part("latch"), "x-up", "side (profile on the bed)")])

# --- check, export, time ------------------------------------------------------------------------------
os.makedirs(OUT, exist_ok=True)
for old in os.listdir(OUT):
    if old.endswith(".stl"):
        os.remove(os.path.join(OUT, old))
def pack(tagged, gap=5.0):
    """Pack (tag, bedded solid) pairs onto one usable bed: biggest footprint first, each into the lowest-y then lowest-x free spot on a 1 mm grid,
    in whichever of its two orientations sits lower. Returns one mesh centred on the bed, and each tag with its footprint there."""
    nx, ny = int(kit.USABLE[0]), int(kit.USABLE[1])
    taken, placed = np.zeros((ny, nx), bool), []
    def spot(w, d):                                       # first free (y, x) for a w x d footprint, or None
        w, d = int(np.ceil(w)), int(np.ceil(d))
        for y in range(ny - d + 1):
            for x in range(nx - w + 1):
                if not taken[y:y + d, x:x + w].any():
                    return y, x, w, d
    area = lambda m: (m.bounding_box()[3] - m.bounding_box()[0]) * (m.bounding_box()[4] - m.bounding_box()[1])
    for tag, m in sorted(tagged, key=lambda tm: -area(tm[1])):
        best = None
        for turn in (0, 90):
            t = m.rotate([0, 0, turn]); q = t.bounding_box(); s = spot(q[3] - q[0], q[4] - q[1])
            if s and (best is None or s[:2] < best[0][:2]):
                best = (s, t.translate([-q[0], -q[1], 0]))
        assert best, "coupons do not fit one plate"
        (y, x, w, d), t = best; g = int(gap)
        taken[max(0, y - g):y + d + g, max(0, x - g):x + w + g] = True
        placed.append((tag, t.translate([x, y, 0])))
    mesh = trimesh.util.concatenate([kit.to_mesh(m) for tag, m in placed])
    centre = (mesh.bounds[0][:2] + mesh.bounds[1][:2]) / 2
    mesh.apply_translation(-np.append(centre, 0))
    return mesh, [(tag, np.array(m.bounding_box())[[0, 1, 3, 4]] - np.tile(centre, 2)) for tag, m in placed]

def plate_map(path, plates):
    """Top view of each one-plate file as the slicer shows it, every piece tagged <coupon><letter>, with the key beside it."""
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    tint = plt.get_cmap("tab10")
    fig, axes = plt.subplots(1, len(plates), figsize=(9 * len(plates), 9))
    for ax, (mat, spots) in zip(axes, plates.items()):
        for (n, letter, label), (x0, y0, x1, y1) in spots:
            ax.add_patch(plt.Rectangle((x0, y0), x1 - x0, y1 - y0, fc=tint(n - 1), ec="black", alpha=0.75))
            ax.text((x0 + x1) / 2, (y0 + y1) / 2, "%d%s" % (n, letter), ha="center", va="center", fontsize=8, fontweight="bold")
        key = sorted({(n, letter, label) for (n, letter, label), _ in spots})
        ax.text(1.02, 1.0, "\n".join("%d%s  %s" % k for k in key), transform=ax.transAxes, va="top", fontsize=9, family="monospace")
        half = kit.BED[0] / 2
        ax.add_patch(plt.Rectangle((-half, -half), 2 * half, 2 * half, fill=False))
        ax.set_xlim(-half - 3, half + 3); ax.set_ylim(-half - 3, half + 3); ax.set_aspect("equal"); ax.set_xticks([]); ax.set_yticks([])
        ax.set_title("%s plate from above, front of the printer at the bottom" % mat); ax.set_xlabel("x: left to right")
    fig.tight_layout(); fig.savefig(path, dpi=90); plt.close(fig)

report, everything = [], {"PETG": [], "TPU": []}        # everything: ((coupon, letter, label), piece), as many times as it is printed
for c in COUPONS:
    plate, px, files, secs, mats, notes = [], 0.0, [], 0.0, set(), []
    for letter, (label, mat, solid, how, face, *count) in zip("abcdefghij", c["pieces"]):
        m = bed(solid, how); count = count[0] if count else 1
        f = kit.check_part("%d-%s-%s" % (c["n"], c["name"], label), m, mat)
        assert f["fits_bed"] and f["on_bed_z0"], label
        if f["pieces"] != 1:
            notes.append("%s is %d bodies" % (label, f["pieces"]))
        fn = "compasso-test-%d-%s-%s-%s.stl" % (c["n"], c["name"], label, mat)
        kit.to_mesh(m).export(os.path.join(OUT, fn)); files.append(fn)
        secs += count * m.volume() / RATE[mat]; mats.add(mat)
        everything[mat] += [((c["n"], letter, label), m)] * (count if c["name"] not in ("detent", "knocks") else 0)      # coupon 10 repeats coupon 8's parts: it stays off the one-plate print
        if mat == "PETG" and c["name"] != "handle":
            plate.append(m.translate([px, 0, 0])); px += m.bounding_box()[3] + 8.0
        if count > 1:
            notes.append("print %d of %s" % (count, label))
    if len(plate) > 1:
        fn = "compasso-test-%d-%s-plate-PETG.stl" % (c["n"], c["name"])
        trimesh.util.concatenate([kit.to_mesh(m) for m in plate]).export(os.path.join(OUT, fn)); files.append(fn)
    report.append(dict(n=c["n"], name=c["name"], files=files, materials=sorted(mats), minutes=round(secs / 60), hardware=c["hardware"], notes=notes,
                       faces={p[0]: p[4] for p in c["pieces"]}))
    print("coupon %d %-10s about %3d min  %s  %s" % (c["n"], c["name"], secs / 60, c["hardware"], notes or ""))
json.dump(report, open(os.path.join(OUT, "coupons.json"), "w"), indent=1)
for mat, solids in everything.items():                   # one plate per filament: every coupon in a single print
    mesh, everything[mat] = pack(solids); e = mesh.extents
    mesh.export(os.path.join(OUT, "compasso-test-all-%s.stl" % mat))
    print("all %-4s %d pieces on %.0f x %.0f x %.0f mm, about %.1f h" % (mat, len(solids), e[0], e[1], e[2], mesh.volume / RATE[mat] / 3600))

plate_map(os.path.join(OUT, "plate-map.png"), everything)

# --- sheet: every coupon as it goes together -------------------------------------------------------------
if "--no-render" not in sys.argv:
    LOOK = {"PETG": (render.PETG, 0.25), "TPU": (render.TPU, 0.12), "steel": (np.array([0.62, 0.63, 0.66]), 0.6)}
    VIEW = {1: (-60, 32), 2: (-150, 32), 3: (-150, 30), 4: (-60, 30), 5: (-60, 45), 6: (-140, 35), 7: (-60, 30), 8: (75, 30), 9: (-110, 25), 10: (-80, 60), 11: (-120, 30)}
    panels = []
    for c in COUPONS:
        groups, shift = {"PETG": [], "TPU": [], "steel": list(c["steel"])}, 0.0
        if c["name"] == "handle":                                            # shown bolted up, links out, on the two pieces of land
            hd = C.handle(M.SWING)
            groups["PETG"] = [p[2] for p in c["pieces"][-2:]] + [v["m"] for k, v in hd.items() if v["mat"] == C.PETG and not k.startswith("grip")]
        if c["name"] == "detent":                                            # shown open: one end, the link out, a spring in its seat
            groups["PETG"] = [c["pieces"][0][2], M.pose(M.SWING, M.SWING)["link-l"] ^ box(-200, -60, -50, 80, 0, 80), M.fixed(host=False)["spring-l"]]
        for label, mat, solid, how, face, *_ in c["pieces"] if c["name"] not in ("handle", "detent") else []:
            if c["name"] == "tooth" and label in ("tooth", "shoe"):          # shown swung up, as it holds the laptop
                solid = C.swing(solid, 90.0, C.TOOTH_X, C.BOSS_Z)
            if c["name"] == "rack":                                              # separate pieces: lay them side by side
                q = solid.bounding_box(); solid = solid.translate([shift - q[0], -q[1], -q[2]]); shift += q[3] - q[0] + 10
            if label == "fiio-pocket":                                           # its own piece, beside the stub
                q = solid.bounding_box(); solid = solid.translate([285 - q[0], YS - q[1], 0])
            if c["name"] == "knocks" and label in ("corner", "bumper"):          # the corner stands beside the latch for the picture
                solid = solid.translate([250.0, 228.0, 0.0])
            if c["name"] == "runner":                                            # shown underside up, the runner lifted out of its channel
                solid = solid.rotate([180, 0, 0]).translate([0, 0, 14 if mat == "TPU" else 0])
            groups[mat].append(solid)
        if c["name"] == "rack":                                              # the clip goes back into its rail
            clip = groups["TPU"].pop(); q = clip.bounding_box(); rail = groups["PETG"][2].bounding_box(); r0 = (C.part if False else part)("tray-rl").bounding_box()
            groups["TPU"].append(part("clip-1").translate([rail[0] - 325, rail[1] - (part("tray-rl") ^ box(325, LENGTH + 1, -1, 27, -1, H + 1)).bounding_box()[1], rail[2] + 0.0]))
        lo = min(m.bounding_box()[2] for g in groups.values() for m in g)
        scene = []
        for mat, solids in groups.items():
            if solids:
                mesh = trimesh.util.concatenate([kit.to_mesh(s) for s in solids]); mesh.apply_translation([0, 0, -lo + 0.3])
                scene.append((mesh, *LOOK[mat]))
        r = report[c["n"] - 1]
        panels.append(("%d  %s  (about %d min; %s)" % (c["n"], c["name"], r["minutes"], c["hardware"].split(" (")[0].split(";")[0]), scene, *VIEW[c["n"]]))
    render.sheet(os.path.join(OUT, "coupons.png"), "Compasso test coupons, cut from the case parts", panels, columns=5, pixel=0.16)
print("done")
