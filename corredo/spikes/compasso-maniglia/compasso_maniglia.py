"""Compasso + Maniglia - an integration spike for Corredo: the swing-handle cassette on the Compasso case's up edge.

One idea: the up edge becomes a CREST. The cassette lies inlaid in the middle of it, over the loaded centre of mass; the tray grows a
shoulder of the same section either side, and each shoulder holds two tills where dongles park by their plugs in TPU.
Nothing in concepts/compasso/ or spikes/maniglia/ is edited: the handle's parts come from maniglia.py unchanged (handle.py loads it),
the case from compasso_host.py, a copy of compasso.py whose every changed line is marked  #CM.

Run:  cd corredo && python3 -I spikes/compasso-maniglia/compasso_maniglia.py        (--no-render skips the sheet)
Frame: Compasso's. x along the case (front hinge at 0, the user sits at -x), y across (the up edge is y = WIDTH and beyond; in stand mode
that is the user's LEFT), z up from the PETG underside. The cassette's own frame (x from its middle, y out of its face, z from one outside
face) sits at PLACE.
"""
import os, sys, json, itertools, glob
HERE = os.path.dirname(os.path.abspath(__file__))
CORREDO = os.path.dirname(os.path.dirname(HERE))
for _p in (os.path.join(CORREDO, "concepts", "compasso"), HERE, CORREDO):
    sys.path.insert(0, _p)
import numpy as np, trimesh
import kit, render
from handle import M                    # maniglia.py, unchanged
import compasso_host as C               # the case with its crest
import compasso as C0                   # the case as it stands in concepts/, for before-and-after figures only
from manifold3d import Manifold

NAME = "compasso-maniglia"
PETG, TPU, STEEL = C.PETG, C.TPU, C.STEEL
box, union, swing = C.box, C.union, C.swing
FILL = {"tray": 0.85, "lid": 0.70, "shell": 0.85, "grip": 0.85}     # share of solid weight once sliced (Compasso's own estimate, extended to the cassette)
PLACE = [C.HANDLE_X, C.FACE_Y, -C.FOOT]                              # cassette frame -> case frame
GRIP_Y = C.FACE_Y + M.SILL + M.RISE                                  # underside of the bar when out: where the fingers pull
HAND = box(-44, 44, M.SILL + 3.0, M.SILL + 25.0, M.ZM - 30, M.ZM + 30).translate(PLACE)     # four fingers, as on Maniglia's sheet
screw_g = lambda length: 0.45 + 0.055 * length
NUT_G = 0.35

# --- The handle, placed -----------------------------------------------------------------------------
H_MAT = {"skin": TPU, "cas-screws": STEEL, "pin-l": STEEL, "pin-r": STEEL, "grip-screws": STEEL, "bolts": STEEL}
H_PRINT = {"shell-a": "shell", "shell-b": "shell", "grip-a": "grip", "grip-b": "grip"}
H_STEEL_G = {"cas-screws": 4 * screw_g(30) + 4 * NUT_G, "pin-l": screw_g(12) + NUT_G + 0.1, "pin-r": screw_g(12) + NUT_G + 0.1,
             "grip-screws": 4 * screw_g(12) + 4 * NUT_G, "bolts": 8 * screw_g(8) + 8 * NUT_G}


def handle(angle):
    """name -> dict(m, mat, g): the whole cassette with its mounting bolts, links at `angle` (0 stowed, M.SWING out)."""
    out = {}
    for k, m in {**M.fixed(host=False), **M.pose(angle, angle), "bolts": M.bolts}.items():
        mat = H_MAT.get(k, PETG); m = m.translate(PLACE)
        g = H_STEEL_G[k] if mat == STEEL else m.volume() / 1000 * kit.DENSITY[mat] * FILL.get(H_PRINT.get(k), 1.0)
        out[k] = dict(m=m, mat=mat, g=g)
    return out


STOWED, OUT = handle(0.0), handle(M.SWING)
H_GRAMS = sum(v["g"] for v in STOWED.values())
solid = lambda parts, mats: union([v["m"] for v in parts.values() if v["mat"] in mats])
DONGLES = [C.dongle(i, s) for i in range(len(C.TILL_X)) for s in (0, 1)]


# --- Print orientation, checks, STLs of what changed ---------------------------------------------------
def bed(m, how=None):
    m = {"flip": lambda: m.rotate([180, 0, 0]), "side": lambda: m.rotate([90, 0, 0]), "end": lambda: m.rotate([0, -90, 0]), None: lambda: m}[how]()
    lo = m.bounding_box()[:3]
    return m.translate([-lo[0], -lo[1], -lo[2]])


HOW = {"lid": ("flip", "outside face", "none; hinge barrels start tangent to the bed, tooth-window ledges and pad recesses are short bridges"),
       "tray": (None, "floor", "none; runner channels are 3.8 mm bridges; on the two right quadrants the till roofs bridge %g mm between 45 degree haunches and the nut traps %g mm" % (C.TILL["w"] - 2 * C.TILL["haunch"], M.NUT_T)),
       "tooth": ("side", "side (profile on the bed)", "none"), "shoe": ("side", "side (profile on the bed)", "none"), "nest": (None, "floor", "none; nails are 45 degree"),
       "sheet": (None, "flat", "none"), "pad": (None, "pad face", "none"), "clip": (None, "foot", "none"), "runner": (None, "pad face", "none"),
       "park": ("side", "its floor (slots open upward)", "none")}


def weigh(Cm, how):
    """Print-orientation facts and sliced-weight estimates for every part of a case module."""
    prints, facts, grams = {}, [], {}
    for name, v in Cm.ITEMS.items():
        if v["part"] in prints:
            prints[v["part"]]["count"] += 1; continue
        h, face, supports = how[v["part"].split("-")[0]]
        prints[v["part"]] = dict(m=bed(v["m"], h), mat=v["mat"], face=face, supports=supports, count=1, of=name)
    for label, pr in prints.items():
        f = kit.check_part(label, pr["m"], pr["mat"]) if Cm is C else {"solid_grams": round(pr["m"].volume() / 1000 * kit.DENSITY[pr["mat"]])}
        grams[label] = f["solid_grams"] * FILL.get(label.split("-")[0], 1.0)
        f.update(bed_face=pr["face"], count=pr["count"], supports=pr["supports"], estimated_grams=round(grams[label], 1))
        facts.append(f)
    return prints, facts, {k: grams[v["part"]] for k, v in Cm.ITEMS.items()}


HOW0 = dict(HOW, liner=("end", "", ""))
print("--- parts in print orientation")
PRINT, PARTS, GRAMS = weigh(C, HOW)
_, _, GRAMS0 = weigh(C0, HOW0)
for f in PARTS:
    assert f["fits_bed"] and f["pieces"] == 1 and f["on_bed_z0"], f["part"]


def differs(a, b):
    return abs(a.volume() - b.volume()) > 0.5 or max(abs(p - q) for p, q in zip(a.bounding_box(), b.bounding_box())) > 0.01 or kit.clash(a, b) < a.volume() - 0.5


CHANGED = {}
for label, pr in PRINT.items():
    old = C0.ITEMS.get(pr["of"])
    if old is None:
        CHANGED[label] = "new"
    elif differs(C.ITEMS[pr["of"]]["m"], old["m"]):
        CHANGED[label] = "changed"
REMOVED = sorted(set(v["part"] for v in C0.ITEMS.values()) - set(PRINT))
for old in glob.glob(os.path.join(HERE, NAME + "-*.stl")):
    os.remove(old)
for label in CHANGED:
    kit.to_mesh(PRINT[label]["m"]).export(os.path.join(HERE, "%s-%s.stl" % (NAME, label)))
for f in PARTS:
    f["versus_compasso"] = CHANGED.get(f["part"], "unchanged")
    if f["part"] in CHANGED:
        f["stl"] = "%s-%s.stl" % (NAME, f["part"])
print("changed against Compasso: %s; new: %s; removed: %s" % ([k for k, v in CHANGED.items() if v == "changed"], [k for k, v in CHANGED.items() if v == "new"], REMOVED))

# --- Weight and hardware ----------------------------------------------------------------------------------
case_solid = sum(f["solid_grams"] * f["count"] for f in PARTS); case_est = sum(f["estimated_grams"] * f["count"] for f in PARTS)
case_est0 = sum(GRAMS0.values())
used_case = {}
for kind, _, _, length, what in C.HARDWARE:
    if kind == "screw":
        used_case[length] = used_case.get(length, 0) + 1
hw_case = sum(n * screw_g(k) for k, n in used_case.items()) + len(C.HARDWARE) / 2 * NUT_G
hw_handle = sum(H_STEEL_G.values())
h_printed = H_GRAMS - hw_handle
gear = sum(kit.DEVICES[n]["grams"] for n, _, _ in C.DEV); gear0 = sum(kit.DEVICES[n]["grams"] for n, _, _ in C0.DEV)
carried = case_est + hw_case + H_GRAMS + gear
nuts = len(C.HARDWARE) // 2 + M.facts["hardware"]["total"]["M3 nut"]
STOCK = dict(C.STOCK); used = dict(C.used)                      # C.used already counts the handle's screws against the stock
used0 = {}
for kind, _, _, length, _ in C0.HARDWARE:
    if kind == "screw":
        used0[length] = used0.get(length, 0) + 1
naive = dict(used0)
for k, n in M.facts["hardware"]["total"].items():
    if k.startswith("M3x"):
        naive[int(k[3:])] = naive.get(int(k[3:]), 0) + n
assert all(used[k] <= STOCK[k] for k in used) and nuts <= 150
print("weight: case printed about %d g (Compasso alone %d), its hardware %d g, cassette %d g (%d printed + %d steel), gear %d g -> carried about %d g" % (
    case_est, case_est0, hw_case, H_GRAMS, h_printed, hw_handle, gear, carried))
print("M3 by length:", {("M3x%d" % k): "%d of %d" % (used[k], STOCK[k]) for k in sorted(used)}, "nuts %d of 150;" % nuts,
      "without the lid-seam change M3x8 would be %d of %d" % (naive[8], STOCK[8]))

# --- Poses (as in compasso.py's main, for either case module) -------------------------------------------------
OPEN_DEG = 180.0 + np.degrees(np.arcsin((C.AXIS_Z - C.BARREL + C.FOOT) / (C.BAR_X + C.BARREL - C.FRONT_X)))
MAC_Y = kit.size("macbook")[1]
S0 = C.TOOTH_X - C.FRONT_X + C.TOOTH_DN + C.SHOE_T + 0.05


def mover(mode, tilt=C.TILT):
    same = lambda m: m
    if mode == "closed":
        return dict(tray=same, front=same, back=same, tooth=same)
    f = lambda m: swing(m, tilt, C.FRONT_X, C.AXIS_Z)
    if mode == "swing":
        return dict(tray=same, front=f, back=f, tooth=f)
    apex, seat, strut = C.lectern(tilt)
    g = lambda m: swing(m, strut, C.MID_X, C.AXIS_Z).translate([apex[0] - C.MID_X, 0, apex[1] - C.AXIS_Z])
    return dict(tray=same, front=f, back=g, tooth=lambda m: f(swing(m, 90.0, C.TOOTH_X, C.BOSS_Z)))


def posed(Cm, mode, tilt=C.TILT):
    mv = mover(mode, tilt)
    return {k: mv[v["group"]](v["m"]) for k, v in Cm.ITEMS.items()}, [(kind, mv[g](m), what) for kind, m, g, _, what in Cm.HARDWARE]


def macbook(tilt, opened):
    f = lambda m: swing(m.translate([C.FRONT_X + S0 + MAC_Y / 2, C.WIDTH / 2, C.H + C.PAD]), tilt, C.FRONT_X, C.AXIS_Z)
    g = kit.ghost("macbook").rotate([0, 0, 90])
    if not opened:
        return [f(g)]
    big = 1000.0
    base, screen = g ^ box(-big, big, -big, big, -1, C.BASE_T), g ^ box(-big, big, -big, big, C.BASE_T, big)
    return [f(base), f(swing(screen, -C.OPEN_DEG, MAC_Y / 2 - 4.0, C.BASE_T + 2.0))]


def stand_geo(tilt):
    t = np.radians(tilt); apex, seat, strut = C.lectern(tilt)
    rear = C.FOOT + C.AXIS_Z + (S0 + MAC_Y) * np.sin(t) + (C.BARREL + C.PAD) * np.cos(t)
    return {"tilt_deg": tilt, "rear_edge_lift_mm": round(rear, 1), "hinge_line_height_mm": round(rear + C.HINGE_UP * np.cos(t), 1), "notch_x_mm": round(float(seat[0]), 1)}


# --- Clash proofs ---------------------------------------------------------------------------------------
def overlap(a, b):
    p, q = a.bounding_box(), b.bounding_box()
    if any(p[i] > q[i + 3] or q[i] > p[i + 3] for i in range(3)):
        return 0.0
    return kit.clash(a, b)


def pairs(parts, others=None):
    """Every pair inside `parts`, or every part of `parts` against every part of `others`; only overlaps over 0.005 mm3 are kept."""
    todo = itertools.combinations(parts, 2) if others is None else ((a, b) for a in parts for b in others)
    src = parts if others is None else others
    out = {}
    for a, b in todo:
        v = overlap(parts[a], src[b])
        if v > 0.005:
            out["%s/%s" % (a, b)] = round(v, 2)
    return out


worst = lambda d: max(d.values()) if d else 0.0
HANDLES = {"stowed": STOWED, "out": OUT}
hm = lambda h: {"handle:" + k: v["m"] for k, v in h.items()}
INTENDED = ("park-",)                                 # press beads of the TPU parks in their tills


def split(d):
    """(unintended, intended) overlaps."""
    return {k: v for k, v in d.items() if not any(t in k for t in INTENDED)}, {k: v for k, v in d.items() if any(t in k for t in INTENDED)}


print("--- clash proofs")
clash = {}
parts, hw = posed(C, "closed")
petg_all = union([m for k, m in parts.items() if C.ITEMS[k]["mat"] == PETG]); tpu_all = union([m for k, m in parts.items() if C.ITEMS[k]["mat"] == TPU])
h_petg = solid(STOWED, (PETG,)) + solid(OUT, (PETG,))
clash["devices_vs_closed_petg_and_cassette_mm3"] = {"%s@%s" % (n, k): round(overlap(g, petg_all) + overlap(g, h_petg), 2) for n, k, g in C.DEV}
squeeze = {}
for n, k, g in C.DEV:
    squeeze[k] = round(squeeze.get(k, 0.0) + overlap(g, tpu_all), 1)
clash["devices_vs_tpu_squeeze_mm3"] = squeeze
dev_dev = sum(overlap(a, b) for (_, _, a), (_, _, b) in itertools.combinations(C.DEV, 2))
clash["devices_vs_each_other_mm3"] = round(dev_dev, 2)
print("(a) devices vs closed PETG and cassette: worst %.2f mm3; vs each other %.2f; TPU squeeze %s" % (worst(clash["devices_vs_closed_petg_and_cassette_mm3"]), dev_dev, squeeze))
assert worst(clash["devices_vs_closed_petg_and_cassette_mm3"]) < 0.01 and dev_dev < 0.01, "a device does not seat"
assert all(squeeze[k] < 0.05 for k in squeeze if C.POCKETS[k]["kind"] == "coil" or k in ("legs",)), "an estimate-sized pocket squeezes"
closed_pairs, beads = split(pairs(parts))
clash["closed_case_parts_pairs_over_zero_mm3"] = closed_pairs
clash["intended_press_of_parks_in_tills_mm3"] = beads
print("(b) closed case parts vs each other: %d parts, worst %.2f mm3 %s (park beads pressed: %s)" % (len(parts), worst(closed_pairs), closed_pairs, beads))
assert worst(closed_pairs) < 0.01
dongle_all = union(DONGLES)
clash["dongles_vs_petg_and_cassette_mm3"] = round(kit.clash(dongle_all, petg_all) + kit.clash(dongle_all, solid(STOWED, (PETG, TPU, STEEL))) + kit.clash(dongle_all, solid(OUT, (PETG, TPU, STEEL))), 2)
clash["dongles_squeezed_in_parks_mm3"] = round(kit.clash(dongle_all, tpu_all), 1)
clash["dongles_reach_past_crest_mm"] = round(float(dongle_all.bounding_box()[4] - C.HEIGHT), 2)
assert clash["dongles_vs_petg_and_cassette_mm3"] < 0.01 and clash["dongles_reach_past_crest_mm"] <= 0


def hardware_check(parts, hw, hd):
    """Case screws and nuts against every case part and the cassette; the cassette's steel (mounting bolts and their nuts in the land
    included) against every case part and against the case's screws."""
    everything = union(list(parts.values())); cas = solid(hd, (PETG, TPU)); steel_h = solid(hd, (STEEL,))
    s = [overlap(m, everything) + overlap(m, cas) for kind, m, _ in hw if kind == "screw"]; n = [overlap(m, everything) + overlap(m, cas) for kind, m, _ in hw if kind == "nut"]
    screws = [m for kind, m, _ in hw if kind == "screw"]
    ss = [overlap(a, b) for a, b in itertools.combinations(screws, 2)] + [overlap(a, steel_h) for a in screws]
    return {"case_screws_vs_parts_and_cassette_worst_mm3": round(max(s), 3), "case_nuts_vs_parts_and_cassette_worst_mm3": round(max(n), 3),
            "screws_vs_screws_worst_mm3": round(max(ss), 3), "cassette_steel_vs_case_parts_mm3": round(kit.clash(steel_h, everything), 3)}


for state, hd in HANDLES.items():
    c = clash[state] = {}
    v = pairs(hm(hd), parts); c["cassette_vs_closed_case_pairs_over_zero_mm3"] = v
    c["hardware_closed"] = hardware_check(parts, hw, hd)
    print("(c) handle %-6s: cassette vs closed case: worst %.2f mm3 %s; hardware %s" % (state, worst(v), v, c["hardware_closed"]))
    assert worst(v) < 0.01 and max(c["hardware_closed"].values()) < 0.01
clash["cassette_internal_from_maniglia"] = {k: v for k, v in M.clash.items() if k != "intended"}

gear_all = union([g for _, _, g in C.DEV]) + dongle_all
fixed = union([m for k, m in parts.items() if C.ITEMS[k]["group"] == "tray"])
SWEEP = [4.0, 12.0, 30.0, 45.0, 60.0, 75.0, 90.0, 110.0, 135.0, 160.0, round(OPEN_DEG, 1)]
sweep = {s: {} for s in HANDLES}
lid_y = []
for deg in SWEEP:
    p2, _ = posed(C, "swing", deg)
    lid = union([m for k, m in p2.items() if C.ITEMS[k]["group"] != "tray"]); lid_y.append(lid.bounding_box()[4])
    base = kit.clash(lid, fixed) + kit.clash(lid, gear_all)
    for state, hd in HANDLES.items():
        sweep[state]["%g" % deg] = round(base + kit.clash(lid, solid(hd, (PETG, TPU, STEEL))), 2)
for state in HANDLES:
    clash[state]["lid_swing_vs_tray_nests_gear_cassette_mm3"] = sweep[state]
LID_CLEAR = C.FACE_Y - max(lid_y)
clash["lid_edge_to_cassette_face_mm"] = round(LID_CLEAR, 2)
print("(d) lid through its swing vs tray, nests, gear, dongles and cassette: stowed %s; out %s; lid edge stays %.2f mm from the cassette's face" % (sweep["stowed"], sweep["out"], LID_CLEAR))
assert max(max(s.values()) for s in sweep.values()) < 0.01 and LID_CLEAR > 0.3
tooth_sweep = {}
for deg in (15.0, 30.0, 45.0, 60.0, 75.0, 90.0):
    t = union([swing(C.ITEMS[k]["m"], deg, C.TOOTH_X, C.BOSS_Z) for k in ("tooth-2", "shoe-2")])          # the tooth nearer the handle
    tooth_sweep["%g" % deg] = round(kit.clash(t, C.ITEMS["lid-front-r"]["m"]) + kit.clash(t, fixed) + kit.clash(t, solid(OUT, (PETG, TPU, STEEL))), 2)
clash["tooth_swing_vs_lid_tray_cassette_mm3"] = tooth_sweep
print("    tooth nearest the handle through its 90 degrees: %s" % tooth_sweep)
rest = union([petg_all, tpu_all])
loose = {}
for i, (n, k, g) in enumerate(C.DEV):                  # nothing floats: nudge each item 1.5 mm each way (2.5 up); something must stop it
    others = rest + union([h for j, (_, _, h) in enumerate(C.DEV) if j != i])
    q = g.bounding_box(); c = [(q[0] + q[3]) / 2, (q[1] + q[4]) / 2, 0]
    core = g.translate([-c[0], -c[1], 0]).scale([1 - 0.8 / (q[3] - q[0]), 1 - 0.8 / (q[4] - q[1]), 1]).translate(c)
    free = [d for d, v in (("-x", (-1.5, 0, 0)), ("+x", (1.5, 0, 0)), ("-y", (0, -1.5, 0)), ("+y", (0, 1.5, 0)), ("+z", (0, 0, 2.5))) if kit.clash(core.translate(list(v)), others) < 0.5]
    if free:
        loose["%s@%s" % (n, k)] = free
clash["items_free_to_move_1.5mm"] = loose
print("(e) items not stopped within 1.5 mm (2.5 mm upward): %s" % (loose or "none"))
stand_facts = []
for tilt in C.TILTS:
    parts_s, hw_s = posed(C, "stand", tilt)
    geo = stand_geo(tilt)
    hard = union([m for k, m in parts_s.items() if not k.startswith("shoe")]); shoes = union([m for k, m in parts_s.items() if k.startswith("shoe")])
    base, screen = macbook(tilt, True); closed_mac = macbook(tilt, False)[0]
    pp, _ = split(pairs(parts_s)); geo["case_parts_pairs_over_zero_mm3"] = pp
    stay = union([g for _, k, g in C.DEV if k in C.STAYS])
    geo["ballast_left_in_vs_stand_mm3"] = round(kit.clash(stay, union([m for k, m in parts_s.items() if not k.startswith("nest")])), 2)
    for state, hd in HANDLES.items():
        cas = solid(hd, (PETG, TPU, STEEL))
        geo[state] = {"macbook_closed_vs_stand_and_cassette_mm3": round(kit.clash(closed_mac, hard) + kit.clash(closed_mac, cas), 2),
                      "macbook_open_vs_stand_shoes_cassette_mm3": round(kit.clash(base, hard + shoes) + kit.clash(screen, hard + shoes) + kit.clash(base + screen, cas), 2),
                      "cassette_vs_case_pairs_over_zero_mm3": pairs(hm(hd), parts_s), "hardware": hardware_check(parts_s, hw_s, hd)}
        assert geo[state]["macbook_closed_vs_stand_and_cassette_mm3"] < 0.01 and geo[state]["macbook_open_vs_stand_shoes_cassette_mm3"] < 0.01
        assert worst(geo[state]["cassette_vs_case_pairs_over_zero_mm3"]) < 0.01 and max(geo[state]["hardware"].values()) < 0.01
    geo["macbook_underside_above_crest_mm"] = round(float(base.bounding_box()[2] - (C.H + C.PAD)), 1)
    pp0, _ = split(pairs(posed(C0, "stand", tilt)[0])); geo["same_pairs_in_compasso_today_mm3"] = pp0      # the foot bar lies tangent in its notch: a sliver under 0.1 mm3 in both
    assert all(v <= pp0.get(k, 0.0) + 0.01 for k, v in pp.items()) and geo["ballast_left_in_vs_stand_mm3"] < 0.01, (pp, pp0)
    stand_facts.append(geo)
    print("(f) stand %2.0f deg: hinge line %.0f mm; MacBook closed/open clash, handle stowed %.2f/%.2f, out %.2f/%.2f; case parts worst %.2f; cassette vs case worst %.2f/%.2f; ballast %.2f; laptop clears the crest by %.1f mm" % (
        tilt, geo["hinge_line_height_mm"], geo["stowed"]["macbook_closed_vs_stand_and_cassette_mm3"], geo["stowed"]["macbook_open_vs_stand_shoes_cassette_mm3"],
        geo["out"]["macbook_closed_vs_stand_and_cassette_mm3"], geo["out"]["macbook_open_vs_stand_shoes_cassette_mm3"], worst(pp),
        worst(geo["stowed"]["cassette_vs_case_pairs_over_zero_mm3"]), worst(geo["out"]["cassette_vs_case_pairs_over_zero_mm3"]), geo["ballast_left_in_vs_stand_mm3"], geo["macbook_underside_above_crest_mm"]))

# --- Where the weight is: hang angle from the grip, for each way of settling the seam ---------------------------
centre = lambda m: kit.to_mesh(m).center_mass


def case_loads(Cm, grams, hw_g, parts=None, only=None):
    """[(grams, x, y, z)] for the printed case, its hardware and the gear in it (only: pocket keys that stay in)."""
    parts = parts or {k: v["m"] for k, v in Cm.ITEMS.items()}
    out = [(grams[k], *centre(m)) for k, m in parts.items()] + [(hw_g, Cm.LENGTH / 2, Cm.YS, Cm.H / 2)]
    for n, k, g in Cm.DEV:
        if only is None or k in only:
            b = g.bounding_box(); out.append((kit.DEVICES[n]["grams"], (b[0] + b[3]) / 2, (b[1] + b[4]) / 2, (b[2] + b[5]) / 2))
    return np.array(out)


def handle_loads(hd):
    return np.array([(v["g"], *centre(v["m"])) for v in hd.values()])


com = lambda l: (l[:, :1] * l[:, 1:]).sum(axis=0) / l[:, 0].sum()
L_CASE, L_OUT = case_loads(C, GRAMS, hw_case), handle_loads(OUT)
L0 = case_loads(C0, GRAMS0, sum(n * screw_g(k) for k, n in used0.items()) + len(C0.HARDWARE) / 2 * NUT_G)
COM_CASE, COM_ALL, COM0 = com(L_CASE), com(np.vstack([L_CASE, L_OUT])), com(L0)


def hang(handle_x):
    """Degrees the hanging case's long edge leaves level with the cassette's middle at handle_x (+ = the rear end, x = LENGTH, hangs low),
    and how far the centre of mass lies from the grip's centre along the edge. The cassette's own mass moves with it."""
    l = np.vstack([L_CASE, L_OUT + [0, handle_x - C.HANDLE_X, 0, 0]]); c = com(l)
    return float(np.degrees(np.arctan2(c[0] - handle_x, GRIP_Y - c[1]))), float(c[0] - handle_x)


LEVEL_X = float(COM_CASE[0])                                         # where the grip's centre must be for a level hang
HANG = {"as_built: handle over the centre of mass, seam under it at %+.1f" % C.SEAM_REL: (C.HANDLE_X, *hang(C.HANDLE_X)),
        "accept the offset: handle centred on the seam where it is (x = %.1f)" % C.XRS: (C.XRS, *hang(C.XRS)),
        "accept the offset, least bad: seam 4 mm off the cassette's middle (x = %.1f)" % (C.XRS - 4.0): (C.XRS - 4.0, *hang(C.XRS - 4.0)),
        "move the seam to the centre of mass (x = %.1f) and the handle with it" % LEVEL_X: (LEVEL_X, *hang(LEVEL_X))}
h_built = HANG[list(HANG)[0]]
LEAN = float(np.degrees(np.arctan2(COM_ALL[2] - (M.ZM - C.FOOT), GRIP_Y - COM_ALL[1])))       # across the thickness: toward the lid if positive
SEAM_MOVE_COST = ("the mains cord pocket spans x = %.1f to %.1f in bay c and ends %.1f mm short of the seam wall: a seam at x = %.0f cuts it in two, and neither "
                  "bay c (coil + cord = %.0f mm of %.0f) nor bay d (ball + trackball + cord) can then hold it. Not done." % (
                      C.POCKETS["cord"]["c"][0] - C.CDX / 2, C.POCKETS["cord"]["c"][0] + C.CDX / 2, C.XRS0 - C.POCKETS["cord"]["c"][0] - C.CDX / 2, LEVEL_X,
                      2 * C.RC + 2 * C.TW + C.CDX, LEVEL_X - C.XS_H - C.RAIL))
print("--- hang: loaded centre of mass at x %.1f, y %.1f, z %.1f (case and gear alone x %.1f; Compasso today x %.1f, y %.1f); grip at y %.1f" % (*COM_ALL, COM_CASE[0], COM0[0], COM0[1], GRIP_Y))
for k, (x, a, off) in HANG.items():
    print("    %-78s -> centre of mass %+5.1f mm from the grip's centre, hangs %+5.2f deg" % (k, off, a))
print("    across the thickness it leans %.2f deg toward the %s" % (abs(LEAN), "lid" if LEAN > 0 else "underside"))
assert abs(h_built[1]) < 1.0, "the case does not hang level: move HANDLE_X toward %.1f" % LEVEL_X

# the splice: who lifts what. Taken hard: each side of the seam hangs on its own bolts alone, as if the seam's screws and the spine were not there.
all_l = np.vstack([L_CASE, L_OUT])
rear_g = float(all_l[all_l[:, 1] > C.XRS, 0].sum()); front_g = float(all_l[:, 0].sum() - rear_g)
n_rear = sum(1 for x in M.BOLT_X if C.HANDLE_X + x > C.XRS); n_front = len(M.BOLT_X) - n_rear
snatch = M.SNATCH / M.STATIC
bolt_area = np.pi * 2.75 * 2 * 1.8                                    # Maniglia's own check: a cap head punching through the 1.8 mm sill, across layers
SPLICE = {"seam_under_cassette_at_mm": round(C.SEAM_REL, 1), "bolts_front_of_seam": n_front, "bolts_rear_of_seam": n_rear,
          "keys_front_of_seam": sum(1 for x in M.KEY_X if C.HANDLE_X + x < C.XRS), "keys_rear_of_seam": sum(1 for x in M.KEY_X if C.HANDLE_X + x > C.XRS),
          "carried_front_g": round(front_g), "carried_rear_g": round(rear_g),
          "per_rear_bolt_N_static": round(rear_g * 9.81e-3 / n_rear, 1), "per_rear_bolt_N_snatch": round(rear_g * 9.81e-3 * snatch / n_rear, 1),
          "rear_bolt_head_on_sill_MPa_snatch": round(rear_g * 9.81e-3 * snatch / n_rear / bolt_area, 2), "allow_across_layers_MPa": M.S_ACROSS,
          "note": "worst case: the rear quadrants hang on their %d bolts alone; in the case they also hang on the seam's three M3x6, its tongue and the spine" % n_rear}
print("    splice: %d bolts and %d keys in front of the seam carry %d g, %d bolts and %d key behind it carry %d g: %.1f N a bolt in a %.0f N snatch, %.2f MPa under the head (allow %.0f)" % (
    n_front, SPLICE["keys_front_of_seam"], front_g, n_rear, SPLICE["keys_rear_of_seam"], rear_g, SPLICE["per_rear_bolt_N_snatch"], M.SNATCH, SPLICE["rear_bolt_head_on_sill_MPa_snatch"], M.S_ACROSS))

# --- Stand stability at each tilt: tipping about the outermost contact on each side ------------------------------
X_FRONT, X_REAR = 3.5 - C.RUN_W / 2, C.LENGTH - 1.5
Y_FAR, Y_NEAR_TPU = 6.0, C.WIDTH - 6.0                                # outermost TPU toward y = 0 and toward the handle
Y_NEAR_CAS = C.FACE_Y + M.BAND - 1.2                                  # the cassette's underside is in the plane of the TPU feet: bare PETG lands there


def tipping(Cm, grams, hw_g, extra, tilt, ballast, y_near):
    parts_s, _ = posed(Cm, "stand", tilt); t = np.radians(tilt)
    s_cm, n_cm = S0 + MAC_Y / 2 + 20.0, C.BARREL + C.PAD + kit.size("macbook")[2] / 2
    l = np.vstack([case_loads(Cm, grams, hw_g, parts_s, ballast), [(kit.DEVICES["macbook"]["grams"], C.FRONT_X + s_cm * np.cos(t) - n_cm * np.sin(t), C.WIDTH / 2, 0)]] + ([extra] if extra is not None else []))
    w = l[:, 0] * 9.81e-3; push = stand_geo(tilt)["hinge_line_height_mm"] + C.SCREEN
    return {"total_weight_N": round(float(w.sum()), 1), "push_height_mm": round(push, 1), "com_y_mm": round(float((w * l[:, 2]).sum() / w.sum()), 1),
            "backward_push_N": round(float((w * (X_REAR - l[:, 1])).sum() / push), 1), "forward_pull_N": round(float((w * (l[:, 1] - X_FRONT)).sum() / push), 1),
            "sideways_over_far_edge_y0_N": round(float((w * (l[:, 2] - Y_FAR)).sum() / push), 1),
            "sideways_over_handle_edge_N": round(float((w * (y_near - l[:, 2])).sum() / push), 1),
            "sideways_over_handle_edge_if_only_TPU_counted_N": round(float((w * (Y_NEAR_TPU - l[:, 2])).sum() / push), 1),
            "slides_at_N_tpu_mu_0.6": round(float(0.6 * w.sum()), 1)}


L_STOW = handle_loads(STOWED)
hw0_g = sum(n * screw_g(k) for k, n in used0.items()) + len(C0.HARDWARE) / 2 * NUT_G
TIP = {"with_handle": {"%d" % t: tipping(C, GRAMS, hw_case, L_STOW, t, ["charger"], Y_NEAR_CAS) for t in C.TILTS},
       "compasso_today": {"%d" % t: tipping(C0, GRAMS0, hw0_g, None, t, ["charger"], Y_NEAR_TPU) for t in C.TILTS}}
a, b = TIP["with_handle"]["44"], TIP["compasso_today"]["44"]
print("--- tipping at 44 deg, charger as ballast (N to push the screen top over; Compasso today in brackets)")
print("    backward %.1f (%.1f), forward %.1f (%.1f); sideways over the far edge y = 0: %.1f (%.1f); over the handle edge: %.1f (%.1f), or %.1f if only TPU is counted" % (
    a["backward_push_N"], b["backward_push_N"], a["forward_pull_N"], b["forward_pull_N"], a["sideways_over_far_edge_y0_N"], b["sideways_over_far_edge_y0_N"],
    a["sideways_over_handle_edge_N"], b["sideways_over_handle_edge_N"], a["sideways_over_handle_edge_if_only_TPU_counted_N"]))
MEETS_8N = all(a[k] >= 8.0 for k in ("backward_push_N", "forward_pull_N", "sideways_over_far_edge_y0_N", "sideways_over_handle_edge_N"))

# --- What each pocket lost ------------------------------------------------------------------------------------
wall_gap = lambda Cm, p, q: float(Cm.footprint(q, Cm.TW).translate(Cm.POCKETS[q]["c"]).bounds()[1] - Cm.footprint(p, Cm.TW).translate(Cm.POCKETS[p]["c"]).bounds()[3])
tb = C.footprint("trackball", C.TW).translate(C.POCKETS["trackball"]["c"]).bounds()
root_skin = C.H - C.top_z("coil_c") - C.ROOT_PLAY
POCKET_COST = {
    "legs": "moved %.1f mm toward the spine to sit against the land; same size. Its wall now stands %.1f mm from the cord's (was %.1f), so each one's thumb scoop opens into the other's wall above 5 mm" % (
        C0.POCKETS["legs"]["c"][1] - C.POCKETS["legs"]["c"][1], wall_gap(C, "cord", "legs"), wall_gap(C0, "cord", "legs")),
    "finger well and liner": "removed: %g x %g mm of plan in bay c returned. An 'adapter' pocket (%g x %g x %g, a local estimate, not in devices.json) stands there" % (
        C0.WELL["x1"] - C0.WELL["x0"] + C0.WALL, C0.WELL["depth"] + C0.WELL["lip_t"] + C0.WELL["liner"] + C0.WALL, *kit.size("adapter")),
    "trackball": "nothing, because the land gives way instead: it is %g mm deep from x = %.1f to %.1f and only %.1f mm (wall + lid gap) from there to the cassette's end at %.1f. All bolts and keys (to x = %.1f) have the full %g mm" % (
        M.HOST_WALL, C.LAND_X0, C.LAND_X1, C.WALL + C.LID_GAP, C.HANDLE_X + M.CAS_X, C.HANDLE_X + M.BOLT_X[-1] + M.NUT_AF / 2, M.HOST_WALL),
    "coil_b, cord, ball": "nothing",
    "bays c and d": "%.1f mm of depth along the land (x = %.1f to %.1f)" % (C.WIDTH - C.WALL - C.LAND_Y, C.LAND_X0, C.LAND_X1),
    "coil_c (lid relief, the coupon flaw)": "the relief keeps its plan but within %.1f mm of the panel's front edge (x < %.1f) its ceiling drops to %.1f mm above the stack, so the hinge root stands on %.1f mm of skin, not %.1f. "
                                            "Pulling the pocket back is not possible: it is tangent to the charger's wall and bay a has %.1f mm to spare" % (
        C.ROOT, C.FRONT_X + C.PLATE_GAP + C.ROOT, C.ROOT_PLAY, root_skin, C.SKIN, C.XL0 - (C.POCKETS["charger"]["c"][0] + C.CHX / 2 + C.TW)),
    "foot bar": "ends at y = %.1f, not %.1f: its last seat in each rack notch is the inner %.1f mm of the land (it was the %.1f mm wall)" % (C.BAR_Y1, C.WIDTH - 0.5, C.NOTCH_Y1 - C.LAND_Y, C.WALL)}
nest_cm3 = {k: [round(C0.ITEMS[k]["m"].volume() / 1000, 1), round(C.ITEMS[k]["m"].volume() / 1000, 1)] for k in C.ITEMS if k.startswith("nest")}
# the land, measured on the built tray: solid PETG behind the face at each bolt (a ray along -y through the nut trap's flank)
tray_r = C.ITEMS["tray-fr"]["m"] + C.ITEMS["tray-rr"]["m"]
land_depth = {}
for x in M.BOLT_X:
    probe = box(C.HANDLE_X + x + M.NUT_AF / 2 + 0.3, C.HANDLE_X + x + M.NUT_AF / 2 + 0.5, C.FACE_Y - 20, C.FACE_Y, 20.0, 20.2)
    land_depth["%+g" % x] = round((probe ^ tray_r).volume() / (0.2 * 0.2), 1)
assert min(land_depth.values()) >= M.HOST_WALL - 0.05, "land thinner than the interface asks at a bolt: %s" % land_depth

thick = lambda Cm, x, y: round((box(x - 0.1, x + 0.1, y - 0.1, y + 0.1, 30, 50) ^ Cm.ITEMS["lid-front-l"]["m"]).volume() / 0.04, 2)
ROOT_PROBE = (C.FRONT_X + C.PLATE_GAP + 1.4, C.POCKETS["coil_c"]["c"][1] - 7.0)             # on the relief, just behind the hinge knuckle
ROOT_SKIN = {"probe_xy_mm": [round(v, 1) for v in ROOT_PROBE], "compasso_today_mm": thick(C0, *ROOT_PROBE), "now_mm": thick(C, *ROOT_PROBE)}
assert ROOT_SKIN["now_mm"] >= 2.0 > ROOT_SKIN["compasso_today_mm"]
right = lambda Cm: Cm.ITEMS["tray-fr"]["m"] + Cm.ITEMS["tray-rr"]["m"]
shoulders = (right(C) ^ box(-1, 400, C.FACE_Y, 400, -1, 99)).volume() / 1000
CREST = {"right_tray_quadrants_cm3_before_after": [round(right(C0).volume() / 1000, 1), round(right(C).volume() / 1000, 1)],
         "shoulders_and_keys_cm3": round(shoulders, 1), "land_and_the_rest_net_of_the_well_cm3": round((right(C).volume() - right(C0).volume()) / 1000 - shoulders, 1),
         "added_printed_grams_estimated": round(case_est - case_est0)}
print("--- crest: right quadrants %.1f -> %.1f cm3 (shoulders %.1f, land net of the well's cup %.1f); lid skin at the hinge root %.2f -> %.2f mm" % (
    *CREST["right_tray_quadrants_cm3_before_after"], CREST["shoulders_and_keys_cm3"], CREST["land_and_the_rest_net_of_the_well_cm3"], ROOT_SKIN["compasso_today_mm"], ROOT_SKIN["now_mm"]))

def crest_overhangs(m):
    """Downward faces steeper than kit allows on a right tray quadrant, in the crest only, sorted by what they are (the part prints as it lies in the case)."""
    mesh = kit.to_mesh(m); c = mesh.triangles_center
    down = (mesh.face_normals[:, 2] < -np.sin(np.radians(kit.MAX_OVERHANG_DEG))) & (c[:, 2] > 0.05) & (c[:, 1] > C.LAND_Y)
    roof = down & (c[:, 2] > C.H - C.TILL["skin"] - 0.1) & (c[:, 1] > C.FACE_Y)
    trap = down & (c[:, 2] < M.BOLT_Z[0] - C.FOOT + M.NUT_C + 0.1) & (c[:, 1] < C.FACE_Y) & (c[:, 2] > 2.0)
    return {"till_roofs_mm2": round(float(mesh.area_faces[roof].sum())), "nut_trap_roofs_mm2": round(float(mesh.area_faces[trap].sum())),
            "other_mm2": round(float(mesh.area_faces[down & ~roof & ~trap].sum()))}
BRIDGES = {"till_roof_span_mm": C.TILL["w"] - 2 * C.TILL["haunch"], "nut_trap_roof_span_mm": M.NUT_T, "limit_mm": kit.MAX_BRIDGE,
           "tray-fr": crest_overhangs(C.ITEMS["tray-fr"]["m"]), "tray-rr": crest_overhangs(C.ITEMS["tray-rr"]["m"]),
           "other": "runner stem domes and the teardrop bores' flats, as elsewhere on the tray"}
print("    crest overhangs, all bridges: tray-fr %s, tray-rr %s" % (BRIDGES["tray-fr"], BRIDGES["tray-rr"]))
assert BRIDGES["till_roof_span_mm"] <= kit.MAX_BRIDGE

MERGE = [
    "import the Maniglia generator (needs maniglia.py's body under a main() guard, or handle.py's loader) and take BAND, CAS_X, BOLT_X/Z, KEY_*, NUT_*, HOST_WALL from it",
    "new parameters LID_GAP 0.4, FACE_Y, HEIGHT, HEIGHT_MAX 270 (owner's word, not a measurement), HANDLE_X %.1f; CLOSED becomes (LENGTH, HEIGHT, 43); the bag assert splits into length/thickness vs kit and height vs HEIGHT_MAX" % C.HANDLE_X,
    "new OUTLINE_T / ENVELOPE_T (the 345 x %.1f outline), TRAY_PLAN (it, cut square at FACE_Y) and ENVELOPE_LID (square corners and a 0.6 bevel on the lid's up edge)" % C.HEIGHT,
    "build_tray: body from TRAY_PLAN and ENVELOPE_T; the finger well's cup and four cutters deleted; after the hinge is cut, body + crest() add - crest() cut",
    "new crest(): shoulders, land (LAND_X0..LAND_X1, %g deep), four keys, eight teardrop bores and nut traps, four tills, rack notches and fold clearance re-cut only to y = %.1f / %.1f" % (M.HOST_WALL, C.NOTCH_Y1, C.MID_SEGS[-1][1] + 0.6),
    "WELL and liner() deleted; the 'liner' item and its print rule deleted; the nests' keep-out box for the well replaced by one for the land",
    "POCKETS: legs' y from WIDTH - WALL to LAND_Y; new pocket 'adapter' where the well was (needs a devices.json entry or deletion)",
    "new asserts: no pocket in the land, land behind every bolt, SEAM_REL between the +27 and +45 bolts",
    "new till(), dongle(), TILL, TILL_X, TILL_KIND, USB, PARK_FLOOR; four 'park' TPU items (two designs)",
    "build_lid: ENVELOPE_LID instead of ENVELOPE; the coil_c relief stepped at the hinge root (ROOT %.1f, ROOT_PLAY %.1f); foot bar rod ends at BAR_Y1 = %.1f" % (C.ROOT, C.ROOT_PLAY, C.BAR_Y1),
    "lid seam joints: M3x6 with 1.8 mm under the head and 1.8 mm to the nut (were M3x8, 2.4 and 2.2), so the cassette's eight M3x8 fit the stock of twenty",
    "hardware count: add Maniglia's own screws to `used` before the stock assert",
    "main(): the cassette's parts ride with the tray group in every pose, clash proof and load list; tipping reports each side on its own; the grip/lip-stress block goes (Maniglia's load table replaces it)"]

INTERFACE_ASKS = [
    "Seam: 'a host seam may lie anywhere in |x| < 4' should also allow a seam between two bolts where no key stands: |x| from %.1f to %.1f. Compasso's seam lies at %+.1f. Why: the seam cannot follow the centre of mass (the cord pocket is in the way) and a handle on the seam hangs the case %.1f deg off level." % (
        27.0 + M.NUT_AF / 2 + 2.4, 45.0 - M.NUT_AF / 2 - C.XS_N, C.SEAM_REL, abs(HANG[list(HANG)[1]][1])),
    "Wall: '7 mm of solid PETG behind a face 208 mm long' is needed only where bolts and keys are, |x| <= %.0f. Compasso gives 7 mm from x = %+.0f to %+.1f and %.1f mm from there to +104, where the trackball's corner is. The face itself is flat for the full 208." % (
        M.BOLT_X[-1] + M.NUT_AF / 2 + 2, C.LAND_X0 - C.HANDLE_X, C.LAND_X1 - C.HANDLE_X, C.WALL + C.LID_GAP),
    "Thickness: the cassette is 43 thick, the case's PETG %.1f (its TPU feet and pads make up the 43). So the keys stand %.1f tall, not 43, and the cassette's faces lie in the planes of the feet and the pads: in stand mode bare PETG touches the desk beside the TPU. A cassette as thick as the host's PETG, or one with its own TPU foot, would cure it." % (C.H, C.H),
    "Loader: maniglia.py writes its STLs, facts and sheet at import. A main() guard would let a host import it without handle.py's detour.",
    "No change to any Maniglia part."]

# --- Facts -------------------------------------------------------------------------------------------------------
facts = {
    "name": "Compasso + Maniglia", "kind": "integration spike; nothing printed, every figure is this generator's own calculation", "slug": NAME,
    "closed_size_mm": [C.CLOSED[0], round(C.CLOSED[1], 1), round(C.CLOSED[2], 1)],
    "envelope": {"length_mm": C.LENGTH, "height_mm": round(C.HEIGHT, 1), "thickness_mm": round(C.CLOSED[2], 1), "bag_limit_mm": list(kit.size("bag")),
                 "length_and_thickness_within_bag": True, "height_limit_mm": C.HEIGHT_MAX,
                 "height_limit_rests_on": "the owner's statement that a taller case is fine the way the bag closes; the measured compartment is 254 mm tall, so the crest stands %.1f mm above it" % (C.HEIGHT - 254.0),
                 "height_stack_mm": {"lid and tray": C.WIDTH, "lid edge to cassette face": C.LID_GAP, "cassette band": M.BAND}, "bar_top_when_out_mm": round(C.FACE_Y + M.BAND + M.RISE, 1)},
    "handle": {"middle_x_mm": C.HANDLE_X, "mounting_face_y_mm": C.FACE_Y, "cassette_z0_at_case_z_mm": -C.FOOT, "finger_opening_mm": M.facts["finger_opening_mm"],
               "interface_followed": {"bolts": "8 x M3x8 at 18 mm pitch, zig-zag z 11 / 32 from the cassette's face", "nut_traps_in_land": "bottom-entered at x %s, top-entered (under the lid) at x %s" % (
                   [C.HANDLE_X + x for x, z in zip(M.BOLT_X, M.BOLT_Z) if z < M.ZM], [C.HANDLE_X + x for x, z in zip(M.BOLT_X, M.BOLT_Z) if z > M.ZM]),
                   "keys": "four, 6 x 2 mm, at x %s" % [C.HANDLE_X + x for x in M.KEY_X], "solid_PETG_behind_face_at_each_bolt_mm": land_depth, "keep_clear": "shoulders start at |x| = 104.5"},
               "asks_of_the_maniglia_interface": INTERFACE_ASKS},
    "hang": {"loaded_com_xyz_mm": [round(float(v), 1) for v in COM_ALL], "com_of_case_and_gear_without_cassette_x_mm": round(LEVEL_X, 1), "compasso_today_com_xy_mm": [round(float(COM0[0]), 1), round(float(COM0[1]), 1)],
             "grip_y_mm": round(GRIP_Y, 2), "options": {k: {"handle_x_mm": round(x, 1), "com_from_grip_centre_mm": round(off, 1), "hang_angle_deg": round(a, 2)} for k, (x, a, off) in HANG.items()},
             "decision": "move the handle, keep the seam", "why_not_move_the_seam": SEAM_MOVE_COST, "hang_angle_deg": round(h_built[1], 2), "lean_across_thickness_deg": round(LEAN, 2),
             "sign": "+ means the rear end (x = LENGTH) hangs low", "splice": SPLICE},
    "pockets_cost": POCKET_COST, "nest_volume_cm3_before_after": nest_cm3, "crest_volume": CREST, "lid_skin_at_hinge_root": ROOT_SKIN,
    "flanks": {"what": "two shoulders of the cassette's own section, %.1f and %.1f mm long; in each, two tills (%g x %.1f x %.1f mm, open to the up edge) with a TPU park that grips two dongles by their plugs" % (
                   C.HANDLE_X - M.CAS_X - 0.5, C.LENGTH - C.HANDLE_X - M.CAS_X - 0.5, C.TILL["w"], M.BAND - C.TILL["floor"], C.H - 2 * C.TILL["skin"]),
               "parks": {"a": "2 x USB-A plug, slot %s mm" % (list(C.USB["a"]["plug"]),), "c": "2 x USB-C plug, slot %s mm" % (list(C.USB["c"]["plug"]),), "layout_front_to_rear": list(C.TILL_KIND), "capacity": "8 dongles"},
               "room_for_a_dongle_body_above_its_plug_mm": {k: round(M.BAND - C.TILL["floor"] - C.PARK_FLOOR - v["plug"][2], 1) for k, v in C.USB.items()},
               "hub": "no: nothing longer than %g mm fits a till; the pocket where the finger well was takes %s mm" % (C.TILL["w"], list(kit.size("adapter"))),
               "unverified": "plug sizes typed from memory of the USB standard; dongle bodies and the adapter are placeholders"},
    "parts": PARTS, "parts_changed": CHANGED, "parts_removed": REMOVED,
    "bed": {"supports": "none", "bridges_in_the_crest": BRIDGES, "usable_mm": list(kit.USABLE), "largest_changed_parts": {f["part"]: f["extents"] for f in PARTS if f["part"].startswith("tray")}, "all_fit": all(f["fits_bed"] for f in PARTS), "re_split_needed": False},
    "weight_g": {"case_printed_solid_upper_bound": round(case_solid), "case_printed_estimated": round(case_est), "compasso_today_printed_estimated": round(case_est0), "fill_factors": FILL,
                 "case_hardware": round(hw_case), "cassette_printed": round(h_printed), "cassette_hardware": round(hw_handle), "gear": gear, "gear_compasso_today": gear0,
                 "carried_total": round(carried), "carried_N": round(carried * 9.81e-3, 1), "maniglia_static_design_load_N": M.STATIC},
    "hardware": {"screws": {("M3x%d" % k): {"used": used[k], "in_stock": STOCK[k], "case": used_case.get(k, 0), "cassette": used[k] - used_case.get(k, 0)} for k in sorted(used)},
                 "if_lid_seams_stayed_M3x8": {"M3x8": {"used": naive[8], "in_stock": STOCK[8]}}, "nuts": {"used": nuts, "in_stock": 150}, "lock_washers": M.facts["hardware"]["total"]["M3 lock washer"],
                 "flat_washers": 0, "filament_pins_1.75mm": 2},
    "stand": {"positions": stand_facts},
    "tipping": {"ballast": "charger alone", "by_tilt": TIP, "meets_8N_every_direction_at_44deg": MEETS_8N,
                "pivots": "far edge: outermost TPU at y = %g. Handle edge: the cassette's underside lies in the plane of the TPU feet, so the case lands on its PETG edge at y = %.1f; the TPU-only figure (y = %g) is given beside it" % (Y_FAR, Y_NEAR_CAS, Y_NEAR_TPU),
                "sides": "seen from the user in stand mode the handle edge is on the LEFT, the far edge y = 0 on the right",
                "compasso_today_sideways_8.0_was": "over the far edge y = 0"},
    "clash_mm3": clash,
    "merge_back_into_compasso_py": MERGE}
json.dump(facts, open(os.path.join(HERE, "facts.json"), "w"), indent=1)

# --- Sheet ---------------------------------------------------------------------------------------------------------
if "--no-render" not in sys.argv:
    LIGHT = np.clip(render.PETG * 1.45, 0, 1); DARK = render.PETG * 0.72
    LOOK = {PETG: (render.PETG, 0.25), TPU: (render.TPU, 0.12), STEEL: (np.array([0.62, 0.63, 0.66]), 0.6), "device": (render.DEVICE, 0.15), "ball": (render.ACCENT, 0.5),
            "mac": (render.ALUMINIUM, 0.35), "light": (LIGHT, 0.3), "dark": (DARK, 0.2), "hand": (np.array([0.80, 0.62, 0.50]), 0.1)}
    H_LOOK = {"link-l": "light", "link-r": "light", "cups-l": "light", "cups-r": "light", "leaf-l": "light", "leaf-r": "light"}
    T = trimesh.transformations

    def scene(groups, lift=C.FOOT, move=None):
        out = []
        for look, solids in groups.items():
            solids = [s for s in solids if s.volume() > 0]
            if solids:
                mesh = trimesh.util.concatenate([kit.to_mesh(s) for s in solids])
                mesh.apply_translation([0, 0, lift])
                if move is not None:
                    mesh.apply_transform(move)
                out.append((mesh, *LOOK[look]))
        return out

    def groups(parts, hw=(), hd=None, gear=(), mac=(), dongles=True, cut=None, hand=False):
        k = (lambda m: m ^ cut) if cut is not None else (lambda m: m)
        g = {look: [] for look in LOOK}
        for name, m in parts.items():
            g[C.ITEMS[name]["mat"]].append(k(m))
        g[STEEL] += [k(m) for _, m, _ in hw]
        for name, v in (hd or {}).items():
            g[H_LOOK.get(name, v["mat"])].append(k(v["m"]))
        g["device"] += [k(m) for n, _, m in gear if n != "ball"] + ([k(dongle_all)] if dongles else [])
        g["ball"] += [k(m) for n, _, m in gear if n == "ball"]
        g["mac"] += list(mac)
        if hand:
            g["hand"].append(HAND)
        return g

    def merged(a, b):
        return {k: a.get(k, []) + b.get(k, []) for k in set(a) | set(b)}

    pc, hc = posed(C, "closed"); po, ho = posed(C, "swing", OPEN_DEG); ps, hs = posed(C, "stand", 44.0); p60, h60 = posed(C, "swing", 60.0)
    stays = [d for d in C.DEV if d[1] in C.STAYS]
    # hanging: the up edge to the sky, lid toward the viewer, turned about the grip by the true hang angle, with a plumb line through the centre of mass
    up = T.rotation_matrix(np.pi / 2, [1, 0, 0])
    hung = T.translation_matrix([0, 0, 60]) @ T.rotation_matrix(np.radians(h_built[1]), [0, 1, 0], [C.HANDLE_X, 0, GRIP_Y]) @ up
    plumb = Manifold.cylinder(GRIP_Y - COM_ALL[1] + 30, 0.7, 0.7, 12).rotate([-90, 0, 0]).translate([C.HANDLE_X, COM_ALL[1] - 30, C.H + C.PAD + 1.5])
    bob = Manifold.sphere(5.0, 32).translate([COM_ALL[0], COM_ALL[1], C.H + C.PAD + 1.5])
    hang_g = groups(pc, [], OUT, hand=True); hang_g["dark"] = [plumb]; hang_g["ball"] = [bob]
    hang_scene = scene(hang_g, move=hung)
    # the up edge opened: lid off, cassette lifted clear; right of its middle the land is cut through the nut traps to show the nuts in them
    near = box(C.LAND_X0 - 24, C.HANDLE_X + M.CAS_X + 24, C.LAND_Y - 12, C.HEIGHT + 1, -1, C.H + 1) - box(C.HANDLE_X, C.HANDLE_X + 80, C.FACE_Y - 3.6, 400, -1, 99)
    lift = [0, 14, 62]
    in_host = box(-200, 200, -20, -2.35, -5, 50).translate(PLACE)
    land_g = {PETG: [pc["tray-fr"] ^ near] + [v["m"].translate(lift) for k, v in STOWED.items() if v["mat"] == PETG and k not in H_LOOK], "dark": [pc["tray-rr"] ^ near],
              TPU: [STOWED["skin"]["m"].translate(lift)] + [pc[k] ^ near for k in pc if k.startswith("park")],
              STEEL: [STOWED["bolts"]["m"] ^ in_host, (STOWED["bolts"]["m"] - in_host).translate(lift)] + [v["m"].translate(lift) for k, v in STOWED.items() if v["mat"] == STEEL and k != "bolts"]}
    # the rear shoulder: its two tills, one park drawn out with its dongles
    fl = box(C.HANDLE_X + M.CAS_X - 30, C.LENGTH + 1, C.LAND_Y - 12, C.HEIGHT + 60, -1, C.H + 1)
    flank_g = {PETG: [pc["tray-rr"] ^ fl, pc["lid-back-r"] ^ fl] + [v["m"] ^ fl for k, v in STOWED.items() if v["mat"] == PETG], TPU: [pc["park-3"], pc["park-4"].translate([0, 34, 0]), pc["clip-2"] ^ fl, STOWED["skin"]["m"] ^ fl],
               "device": [C.dongle(2, 0), C.dongle(2, 1), C.dongle(3, 0).translate([0, 50, 0]), C.dongle(3, 1).translate([0, 50, 0])], STEEL: [v["m"] ^ fl for k, v in STOWED.items() if v["mat"] == STEEL]}
    out_g = groups(pc, [], OUT); out_g["hand"] = [HAND ^ box(-1, 400, 0, 400, -C.FOOT, 99)]
    layout, x, y, rowh = {PETG: [], TPU: []}, 0.0, 0.0, 0.0
    for label in sorted(CHANGED, key=lambda k: (PRINT[k]["mat"] != PETG, -PRINT[k]["m"].bounding_box()[3])):
        pr = PRINT[label]
        for _ in range(pr["count"]):
            b = pr["m"].bounding_box()
            if x + b[3] > 620:
                x, y, rowh = 0.0, y - rowh - 14, 0.0
            layout[pr["mat"]].append(pr["m"].translate([x, y - b[4], 0])); x += b[3] + 12; rowh = max(rowh, b[4])
    title = "Compasso + Maniglia - the up edge becomes a crest: %g x %.1f x %g closed, about %.2f kg carried, hangs %.1f deg off level" % (C.LENGTH, C.HEIGHT, C.CLOSED[2], carried / 1000, abs(h_built[1]))
    panels = [("Closed, handle stowed, up edge toward you", scene(groups(pc, [], STOWED)), 68, 22),
              ("Handle out, four fingers in it (block 88 x 22)", scene(out_g), 68, 22),
              ("Open and packed, from above", scene(groups(po, ho, STOWED, C.DEV)), -90, 89.9),
              ("Hanging from the grip: plumb line and centre of mass, %.1f deg" % abs(h_built[1]), hang_scene, -90, 4),
              ("Cassette lifted off: keys, bores, nuts in their traps; rear quadrant dark", scene(land_g), 80, 24),
              ("Rear shoulder: two tills, one TPU park drawn out", scene(flank_g), 100, 28),
              ("Stand at 44 deg from the user's left: crest on the desk", scene(groups(ps, hs, STOWED, stays, macbook(44.0, True))), 152, 18),
              ("Lid at 60 deg, handle out: %.1f mm between lid and cassette" % LID_CLEAR, scene(groups(p60, h60, OUT, C.DEV)), 76, 20),
              ("Parts that changed, as they lie on the bed", scene(layout, lift=0.0), -75, 52)]
    one = [a for a in sys.argv if a.startswith("--panel=")]                  # --panel=5,6:/some/file.png  draws only those, larger, for a closer look
    if one:
        which, path = one[0][8:].split(":")
        render.sheet(path, title, [panels[int(k) - 1] for k in which.split(",")], columns=2, pixel=0.25)
    else:
        render.sheet(os.path.join(HERE, NAME + ".png"), title, panels, columns=3, pixel=0.45)
print("done")
