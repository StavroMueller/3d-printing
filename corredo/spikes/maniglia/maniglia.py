"""Maniglia (the handle) - a design spike for Corredo. Chosen variant: "Altalena" (the swing).

One idea: the grip bar hangs on two swinging links. Each link pivots on an M3 in the case edge and carries an
M3 pin that runs in a groove inside the bar; stowed, the links fold flat INSIDE the bar and the bar sits flush
in a notch of the top edge. After the owner's photographs of the Panasonic Toughbook CF-33 handle; the inside
is invented here, not copied. The rail-slide studied first is kept on the sheet as the comparison.

Run:  cd corredo && python3 -I spikes/maniglia/maniglia.py        (--no-render skips the sheet)
Frame: x along the case's top edge (0 = middle of the handle), y = out of the edge (0 = today's 245 mm edge,
the notch floor), z = through the 43 mm thickness.  A spike: nothing here is wired into a concept.
"""
import os, sys, json
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
import kit, render
from kit import WALL
from manifold3d import Manifold, CrossSection, OpType, JoinType
import trimesh

# --- Parameters -----------------------------------------------------------------------------------
NAME = "maniglia"
CASE_T = kit.size("bag")[2]                    # 43: the thickness the handle must stay inside
PIVOT_X, PIVOT_Y = 72.0, 8.1                   # link pivot (M3) in the cheek, each side of the notch
ARM_R = 32.0                                   # pivot to pin
SWING = 62.0                                   # degrees a link turns, flat to standing
ARM_T, ARM_W = 8.0, 8.0                        # link thickness (z) and shank width
FOOT_R, TIP_R = 5.6, 4.0
SLEEVE_D = 6.0                                 # printed sleeve the link turns on; the M3 runs through it
PIVOT_BORE, PIN_TAP, M3_CLEAR = 6.3, 2.7, 3.4  # link foot bore, self-tapped pin hole, clearance bore
SLIDE = 0.2                                    # running clearance per side
BAND = 20.6                                    # height added to the case: notch depth = bar depth
RAKE = np.tan(np.radians(20.0))                # notch ends lean out 20 degrees
NOTCH_X = 63.3                                 # notch half-width at its floor
BAR_X, BAR_T = 62.5, 24.0                      # bar half-length at its underside, thickness (z)
SKIN = 1.6                                     # TPU grip skin
WEB_Y = 12.6                                   # underside of the bar's solid top; below it the bar is a channel
BAR_SCREWS = ((-50.0, 16.6), (-16.0, 16.6), (16.0, 16.6), (50.0, 16.6))
LIP = 3.6                                      # bar material under the pin groove
BEAM_W, RING_R, RING_FROM, BUMP_DEG, BUMP_R = 1.8, 9.0, 18.0, 150.0, 2.0   # detent: a hook-shaped finger curling round the link foot
PROUD = 1.4                                    # bump height on the finger
RIDE, SEAT = 0.8, 0.25                         # radial deflection riding the track / left in a notch
E_PETG, MU = 2000.0, 0.3                       # ASSUMED: modulus MPa, PETG on PETG friction
S_IN, S_ACROSS, S_STEEL = 25.0, 10.0, 400.0    # ASSUMED allowables, MPa: PETG in the layers, across them; M3 screw
STATIC, SNATCH, HAND = 27.0, 100.0, 100.0      # N, N, mm of bar the hand loads
SEG = 64
HALF = (ARM_T + 2 * SLIDE) / 2                 # half the channel the links live in = 4.2
STEEL = np.array([0.62, 0.64, 0.67])

rect = lambda x0, x1, y0, y1: CrossSection.square([x1 - x0, y1 - y0]).translate([x0, y0])
disc = lambda r, x=0.0, y=0.0: CrossSection.circle(r, SEG).translate([x, y])
ext = lambda cs, z0, z1: Manifold.extrude(cs, z1 - z0).translate([0, 0, z0])
cyl = lambda r, x, y, z0, z1, n=SEG: Manifold.cylinder(z1 - z0, r, r, n).translate([x, y, z0])
union = lambda items: Manifold.batch_boolean(list(items), OpType.Add)
union2 = lambda items: CrossSection.batch_boolean(list(items), OpType.Add)
mirror = lambda m: m.mirror([1, 0, 0])
def sector(r, a0, a1, x=0.0, y=0.0):
    a = np.radians(np.linspace(a0, a1, 40))
    return CrossSection([[(0.0, 0.0)] + [(r * np.cos(t), r * np.sin(t)) for t in a]]).translate([x, y])
def prism_x(yz, x0, x1):
    """Extrude a polygon drawn in (y, z) along x."""
    return Manifold.extrude(CrossSection([yz]), x1 - x0).transform(np.array([[0, 0, 1.0, x0], [1.0, 0, 0, 0], [0, 1.0, 0, 0]]))
def on_bed(m):
    b = m.bounding_box()
    return m.translate([-(b[0] + b[3]) / 2, -(b[1] + b[4]) / 2, -b[2]])

# --- Kinematics -------------------------------------------------------------------------------------
RISE = ARM_R * np.sin(np.radians(SWING))                     # how far the bar comes out
PIN_STOW, PIN_OUT = PIVOT_X - ARM_R, PIVOT_X - ARM_R * np.cos(np.radians(SWING))   # pin x in the bar: groove ends
OPEN_H = RISE                                                # notch floor to the grip skin (which rests on the floor when stowed)
OPEN_W = 2 * (PIN_OUT - ARM_W / 2 / np.sin(np.radians(SWING)))   # between the links where they meet the bar
assert OPEN_W >= 90 and OPEN_H >= 25, "finger opening too small"
BUMP_RAD = RING_R + BEAM_W / 2 - BUMP_R + PROUD               # bump centre, from the pivot; it sits BUMP_DEG round from the shank
TRACK = BUMP_RAD + BUMP_R - RIDE                             # radius of the wall the bump rides
APEX = BUMP_RAD - SEAT + BUMP_R * np.sqrt(2)                 # tip of a 90 degree notch that seats the bump with SEAT left
assert PIVOT_Y + TRACK + WALL <= BAND + 0.31 and PIVOT_Y - APEX * np.sin(np.radians(BUMP_DEG + SWING - 180)) > 1.0, "no wall left over the stowed notch"

# --- The link: one flat plate, used twice (the right one is the left one turned over) -----------------
def link_2d(bump=True):
    ring = (disc(RING_R + BEAM_W / 2) - disc(RING_R - BEAM_W / 2)) ^ sector(20, RING_FROM, BUMP_DEG + 8)
    body = union2([disc(FOOT_R), rect(0, ARM_R, -ARM_W / 2, ARM_W / 2), disc(TIP_R, ARM_R), ring])
    body = body.offset(0.5, JoinType.Round, 2.0, 24).offset(-0.5, JoinType.Round, 2.0, 24)      # fillet the finger's root
    if bump:
        t = np.radians(BUMP_DEG)
        body += disc(BUMP_R, BUMP_RAD * np.cos(t), BUMP_RAD * np.sin(t)) - disc(RING_R)
    return body - disc(PIVOT_BORE / 2) - disc(PIN_TAP / 2, ARM_R)
link = ext(link_2d(), 0, ARM_T)                              # print orientation: flat, pull along the layers
link_bare = ext(link_2d(False), 0, ARM_T)

# --- The bar: a clamshell of two flat halves; the links fold into its channel ---------------------------
BAR_TOP_X = BAR_X + (BAND - SKIN) * RAKE
def groove(w, z0, z1):
    s = union2([rect(PIN_STOW, PIN_OUT, PIVOT_Y - w / 2, PIVOT_Y + w / 2), disc(w / 2, PIN_STOW, PIVOT_Y), disc(w / 2, PIN_OUT, PIVOT_Y)])
    return ext(s + s.mirror([1, 0]), z0, z1)
def build_bar():
    """Assembly frame, z = 0 on the mid-plane of the links. Returns the half with the nuts (-z) and the half with the heads (+z)."""
    h = BAR_T / 2
    bar = ext(CrossSection([[(-BAR_X, SKIN), (BAR_X, SKIN), (BAR_TOP_X, BAND), (-BAR_TOP_X, BAND)]]), -h, h)
    cuts = [ext(rect(-80, 80, 0, WEB_Y), -HALF, HALF)]                                           # the channel
    cuts += [ext(rect(s * 57.5, s * 80, 0, BAND - 3.0) if s > 0 else rect(-80, -57.5, 0, BAND - 3.0), -HALF, HALF) for s in (1, -1)]   # room for the detent fingers
    cuts += [groove(5.9, HALF - 0.01, HALF + 3.3), groove(M3_CLEAR, -HALF - 4.2, -HALF + 0.01)]  # pin head runs in +z, pin end in -z
    for x, y in BAR_SCREWS:
        cuts += [cyl(M3_CLEAR / 2, x, y, -h - 1, h + 1), cyl(3.1, x, y, h - 3.2, h + 1), cyl(3.25, x, y, -h - 1, -h + 3.4, 6)]
    for s in (1, -1):                                                                             # grip-skin grooves and soft top edges
        cuts.append(prism_x([(11.2, s * (h + 0.01)), (13.6, s * (h + 0.01)), (12.4, s * (h - 1.2))][::-s], -BAR_X + 0.3, BAR_X - 0.3))
        cuts.append(prism_x([(BAND - 2, s * (h + 0.01)), (BAND + 0.01, s * (h + 0.01)), (BAND + 0.01, s * (h - 2))][::-s], -80, 80))
    bar -= union(cuts)
    big = Manifold.cube([400, 400, 50]).translate([-200, -200, 0])
    return bar - big, bar ^ big
bar_nut, bar_head = build_bar()

def build_skin():
    """TPU grip skin, assembly frame: a U pushed on from below, lips in the bar's grooves, slotted where the links come out."""
    h, o = BAR_T / 2, BAR_T / 2 + SKIN
    prof = [(-o + 1.5, 0), (o - 1.5, 0), (o, 1.5), (o, 13.6), (h, 13.6), (h - 1.2, 12.4), (h, 11.2), (h, SKIN),
            (-h, SKIN), (-h, 11.2), (-h + 1.2, 12.4), (-h, 13.6), (-o, 13.6), (-o, 1.5)]
    u = Manifold.extrude(CrossSection([prof]), 2 * BAR_X - 1).transform(np.array([[0, 0, 1.0, -BAR_X + 0.5], [0, 1.0, 0, 0], [-1.0, 0, 0, 0]]))
    slots = [ext(rect(30, 80, -1, SKIN + 0.1), -HALF - 0.1, HALF + 0.1)]
    return u - union(slots + [mirror(slots[0])])
skin = build_skin()

# --- The case edge: a base with a pocket for each link foot, and a cap over each pocket -------------------
def pocket_2d():
    """Left pocket: where the link foot and its finger swing, the track the bump rides, and the two notches."""
    px, py = -PIVOT_X, PIVOT_Y
    def notch(deg):
        t = np.radians(deg)
        return CrossSection.square([4.0, 4.0]).translate([-4.0, -4.0]).rotate(-45).rotate(deg).translate([px + APEX * np.cos(t), py + APEX * np.sin(t)])
    sweep = [rect(0, 45, -ARM_W / 2 - 0.3, ARM_W / 2 + 0.3).rotate(a).translate([px, py]) for a in np.arange(0, SWING + 0.1, 2.0)]
    return union2([disc(FOOT_R + 0.4, px, py), sector(TRACK, RING_FROM - 6, BUMP_DEG + SWING + 14, px, py),
                   notch(BUMP_DEG), notch(BUMP_DEG + SWING)] + sweep)
CLAMP = (80.0, -9.0)                                                                              # second screw of each cap
def build_edge(floor, cap, xlen, skirt, full):
    """Base and right-hand cap of a piece of case edge. z = 0 is the outside face; links run on z = floor + HALF.
    full: the 43 mm case edge with sunk heads and trapped nuts. Otherwise the thin test slice with proud hardware."""
    top = floor + 2 * HALF
    notch = CrossSection([[(-NOTCH_X, 0), (NOTCH_X, 0), (NOTCH_X + RAKE * (BAND + 1), BAND + 1), (-NOTCH_X - RAKE * (BAND + 1), BAND + 1)]])
    plan = kit.rounded_rect(2 * xlen, BAND + skirt, 0.01 if full else 3.0).translate([0, (BAND - skirt) / 2]) - notch
    pk = pocket_2d()
    base = ext(plan, 0, top) - ext(pk + pk.mirror([1, 0]), floor, top + 1)
    cap_r = ext(plan - rect(-xlen - 1, NOTCH_X, -skirt - 1, BAND + 1), top, top + cap)
    holes = [(PIVOT_X, PIVOT_Y), CLAMP]
    for s in (1, -1):
        base += cyl(SLEEVE_D / 2, s * PIVOT_X, PIVOT_Y, floor - 0.01, top)
        for x, y in holes:
            base -= cyl(M3_CLEAR / 2, s * x, y, -1, top + 1)
            if full:
                base -= cyl(3.25, s * x, y, -1, NUT_Z + 2.6, 6)
    for x, y in holes:
        cap_r -= cyl(M3_CLEAR / 2, x, y, top - 1, top + cap + 1)
        if full:
            cap_r -= cyl(3.1, x, y, HEAD_Z, top + cap + 1)
    if full:                                                                                       # the case's own edge chamfer
        e, t = 1.2, top + cap
        env = prism_x([(-skirt - 1, 0), (BAND - e, 0), (BAND, e), (BAND, t - e), (BAND - e, t), (-skirt - 1, t)], -xlen - 1, xlen + 1)
        base, cap_r = base ^ env, cap_r ^ env
    else:
        base -= union([cyl(4.0, s * 40.0, -8.0, -1, top + 1) for s in (1, -1)])                  # hang or clamp here
    return base, cap_r
HEAD_Z, NUT_Z = 37.5, 7.5                      # full edge: M3x30 head seat and screw tip, z from the outside face
T_FLOOR = T_CAP = 4.0                          # test slice: skins under and over the links
test_base, test_cap = build_edge(T_FLOOR, T_CAP, 88.0, 16.0, False)
F_FLOOR = CASE_T / 2 - HALF                    # full edge: links on the middle of the 43
edge_base, edge_cap = build_edge(F_FLOOR, CASE_T - F_FLOOR - 2 * HALF, 100.0, 25.0, True)

# --- Hardware ----------------------------------------------------------------------------------------
def screw(length, x, y, seat_z, nut_z=None, washer=False):
    """M3 cap screw pointing -z with its head seated at seat_z; nut_z is the nut's lower face."""
    w = 0.5 if washer else 0.0
    parts = [cyl(1.5, x, y, seat_z + w - length, seat_z + w), cyl(2.75, x, y, seat_z + w, seat_z + w + 3.0)]
    if washer:
        parts.append(cyl(3.5, x, y, seat_z, seat_z + w) - cyl(1.6, x, y, seat_z - 1, seat_z + 1))
    if nut_z is not None:
        parts.append(cyl(3.175, x, y, nut_z, nut_z + 2.4, 6))
    return union(parts)
both = lambda f: [f(1), f(-1)]
pin = lambda: screw(12, ARM_R, 0, ARM_T)                     # in the link frame: head on +z, driven through the tip
bar_screws = [screw(20, x, y, BAR_T / 2 - 3.2, -BAR_T / 2 + 0.6) for x, y in BAR_SCREWS]      # bar frame
def edge_screws(full):
    if full:
        return [screw(30, s * x, y, HEAD_Z, NUT_Z) for s in (1, -1) for x, y in ((PIVOT_X, PIVOT_Y), CLAMP)]
    t = T_FLOOR + 2 * HALF + T_CAP
    return [screw(20, s * x, y, t, t + 0.5 - 20, washer=True) for s in (1, -1) for x, y in ((PIVOT_X, PIVOT_Y), CLAMP)]

# --- Poses ---------------------------------------------------------------------------------------------
def pose(zm, left, right, bare=False):
    """Everything that moves, for link angles left/right in degrees. zm = z of the links' mid-plane.
    The bar rides on the two pins; if the angles differ it tilts and centres itself between them."""
    src, out = (link_bare if bare else link), {}
    place = lambda m, a: m.translate([0, 0, zm - ARM_T / 2]).rotate([0, 0, a]).translate([-PIVOT_X, PIVOT_Y, 0])
    out["link-l"], out["pin-l"] = place(src, left), place(pin(), left)
    out["link-r"], out["pin-r"] = mirror(place(src, right)), mirror(place(pin(), right))
    tl = np.array([-PIVOT_X + ARM_R * np.cos(np.radians(left)), PIVOT_Y + ARM_R * np.sin(np.radians(left))])
    tr = np.array([PIVOT_X - ARM_R * np.cos(np.radians(right)), PIVOT_Y + ARM_R * np.sin(np.radians(right))])
    tilt = np.degrees(np.arctan2(tr[1] - tl[1], tr[0] - tl[0])); mid = (tl + tr) / 2
    move = lambda m: m.translate([0, -PIVOT_Y, zm]).rotate([0, 0, tilt]).translate([mid[0], mid[1], 0])
    out.update({"bar-nut": move(bar_nut), "bar-head": move(bar_head), "skin": move(skin), "bar-screws": move(union(bar_screws))})
    out["_pins_in_bar"] = [round(float(np.linalg.norm(tr - tl)) / 2, 2)] * 2
    return out
TZ, FZ = T_FLOOR + HALF, F_FLOOR + HALF
def follow(lifted):
    """Lift one end: the other link cannot stay flat, it lies along the tilted bar. Returns its angle (degrees)."""
    b = 0.0
    for _ in range(60):
        dy = ARM_R * (np.sin(np.radians(lifted)) - np.sin(np.radians(b)))
        dx = 2 * PIVOT_X - ARM_R * (np.cos(np.radians(lifted)) + np.cos(np.radians(b)))
        b = float(np.degrees(np.arctan2(dy, dx)))
    return b
FOLLOW = follow(SWING)
def fixed(full):
    base, cap = (edge_base, edge_cap) if full else (test_base, test_cap)
    return {"base": base, "cap-r": cap, "cap-l": mirror(cap), "edge-screws": union(edge_screws(full))}

# --- Print orientation and checks ------------------------------------------------------------------------
PRINT = {  # name: (solid on the bed, material, bed face, count, supports, exported as)
    "link":      (link, "PETG", "flat: the pull runs along the layers", 2, "none", "maniglia-link"),
    "bar-nut":   (on_bed(bar_nut), "PETG", "outside face", 1, "none; four 6.5 mm nut-pocket ceilings bridge", "maniglia-bar-nut"),
    "bar-head":  (on_bed(bar_head.rotate([180, 0, 0])), "PETG", "outside face", 1, "none; four 6.2 mm counterbore ceilings bridge", "maniglia-bar-head"),
    "skin":      (on_bed(skin.transform(np.array([[0, 0, 1.0, 0], [1.0, 0, 0, 0], [0, 1.0, 0, 0]]))), "TPU", "underside of the grip", 1, "none; 45 degree lips", "maniglia-skin"),
    "test-base": (on_bed(test_base), "PETG", "outside face", 1, "none", "maniglia-test-base"),
    "test-cap":  (on_bed(test_cap), "PETG", "flat; print two, turn one over", 2, "none", "maniglia-test-cap"),
}
ILLUSTRATIVE = {"edge-base": (on_bed(edge_base), "PETG"), "edge-cap": (on_bed(edge_cap), "PETG")}
print("Maniglia / Altalena: band +%.1f mm, bar rises %.1f mm, opening %.0f x %.1f mm" % (BAND, RISE, OPEN_W, OPEN_H))
facts = {"name": "Maniglia", "variant": "Altalena: a grip bar on two swinging links", "parts": [], "illustrative_case_edge": []}
FLOW = {"PETG": 6.0, "TPU": 3.0}                             # mm3/s caps; 70 % of the cap is taken as the average
def print_minutes(m, material, count):
    shell = min(m.volume(), m.surface_area() * 1.2)          # three perimeters, 0.9 mm skins
    return count * (shell + 0.2 * (m.volume() - shell)) / (FLOW[material] * 0.7) / 60.0
minutes = {}
for label, (m, material, face, count, supports, stl) in PRINT.items():
    f = kit.check_part(label, m, material)
    assert f["fits_bed"] and f["pieces"] == 1 and f["on_bed_z0"], label
    minutes[label] = print_minutes(m, material, count)
    f.update(bed_face=face, count=count, supports=supports, stl=stl + ".stl", estimated_print_min=round(minutes[label]))
    facts["parts"].append(f)
    kit.to_mesh(m).export(os.path.join(HERE, stl + ".stl"))
for label, (m, material) in ILLUSTRATIVE.items():
    facts["illustrative_case_edge"].append(kit.check_part(label, m, material))

# --- Clash: the linkage through its whole travel, and screws against everything but their own bores -----------
def clash_report(full, zm):
    fx = fixed(full); housing = fx["base"] + fx["cap-r"] + fx["cap-l"]
    worst = {"links_vs_edge": 0.0, "bar_vs_edge": 0.0, "links_vs_bar": 0.0, "pins_vs_bar": 0.0, "screws_vs_printed": 0.0, "skin_vs_all": 0.0}
    poses = [(a, a) for a in np.linspace(0, SWING, 12)] + [(a, follow(a)) for a in np.linspace(8, SWING, 6)] + [(follow(a), a) for a in (20.0, SWING)]
    for left, right in poses:
        p = pose(zm, left, right, bare=True)
        links, pins, bar = p["link-l"] + p["link-r"], p["pin-l"] + p["pin-r"], p["bar-nut"] + p["bar-head"]
        printed = housing + links + bar
        for key, v in (("links_vs_edge", kit.clash(links, housing)), ("bar_vs_edge", kit.clash(bar + p["skin"], housing)),
                       ("links_vs_bar", kit.clash(links, bar)), ("pins_vs_bar", kit.clash(pins, bar)),
                       ("screws_vs_printed", kit.clash(fx["edge-screws"] + p["bar-screws"], printed) + kit.clash(pins, housing)
                        + kit.clash(fx["edge-screws"], p["skin"])),
                       ("skin_vs_all", kit.clash(p["skin"], links + pins))):
            worst[key] = max(worst[key], round(v, 2))
    worst["poses_checked"] = len(poses)
    seat = lambda a: round(kit.clash(pose(zm, a, a)["link-l"], housing) - kit.clash(pose(zm, a, a, True)["link-l"], housing), 2)
    worst["detent_preload_overlap_stowed_mm3"], worst["detent_preload_overlap_out_mm3"] = seat(0.0), seat(SWING)
    worst["skin_seated_on_bar_mm3"] = round(kit.clash(skin, bar_nut + bar_head), 1)
    worst["pin_thread_in_link_mm3"] = round(kit.clash(pin(), link), 1)
    return worst
clash = {"test_piece": clash_report(False, TZ), "full_case_edge": clash_report(True, FZ)}
for k, v in clash.items():
    print("clash %-15s %s" % (k, v))
    assert all(v[n] < 0.05 for n in ("links_vs_edge", "bar_vs_edge", "links_vs_bar", "pins_vs_bar", "screws_vs_printed", "skin_vs_all")), k

# --- Detent: a cantilever finger on each link foot, its bump riding a track with a notch at each end --------
ARC = np.radians(BUMP_DEG - 26.0)                            # free length of the hook, from where it leaves the shank
I_BEAM = ARM_T * BEAM_W ** 3 / 12
K_BEAM = E_PETG * I_BEAM / (RING_R ** 3 * (ARC / 2 - np.sin(2 * ARC) / 4))   # curved cantilever, radial load at its tip
N_RIDE = K_BEAM * RIDE
F_TAN = N_RIDE * (1 + MU) / (1 - MU)                         # to climb a 45 degree flank
CLICK = 2 * F_TAN * TRACK / ARM_R                            # pull on the bar that turns both links out of their notches
STRAIN = N_RIDE * RING_R * BEAM_W / (2 * E_PETG * I_BEAM)    # greatest a quarter turn back from the bump
DRAG = 2 * MU * N_RIDE * TRACK / ARM_R
L_BEAM = RING_R * ARC
assert STRAIN < 0.02 and 5.0 <= CLICK <= 10.0, (STRAIN, CLICK)
print("detent: hook %.1f x %.1f x %.0f mm of arc, %.2f N/mm, strain %.2f %%, click %.1f N on the bar, drag between clicks %.1f N" % (
    BEAM_W, ARM_T, L_BEAM, K_BEAM, 100 * STRAIN, CLICK, DRAG))

# --- Loads. Fingers -> skin -> bar -> two pin grooves -> pins -> links in tension -> pivot screws -> base and caps -> case walls
def stresses(per_side):
    t = per_side / np.sin(np.radians(SWING))                 # tension in one link
    flange = (BAR_T - 2 * HALF) / 2
    m_bar = 2 * per_side * (2 * PIN_OUT / 4 - HAND / 8)
    out = {
        "link_tension_N": t,
        "bar_bending_flanges_only_MPa": (m_bar / (2 * flange * (BAND - SKIN) ** 2 / 6), S_IN),
        "link_net_at_foot_MPa": (t / ((2 * FOOT_R - PIVOT_BORE) * ARM_T), S_IN),
        "link_net_at_pin_MPa": (t / ((ARM_W - PIN_TAP) * ARM_T), S_IN),
        "link_bearing_on_sleeve_MPa": (t / (SLEEVE_D * ARM_T), S_IN),
        "pin_bearing_in_groove_MPa": (t / 2 / (3.0 * 4.0), S_IN),
        "groove_lip_bending_ACROSS_layers_MPa": (6 * (t / 2) * 1.65 / (10.0 * LIP ** 2), S_ACROSS),
        "pivot_screw_bearing_in_4mm_skin_MPa": (t / 2 / (3.0 * 4.0), S_IN),
        "pivot_screw_bending_steel_MPa": (t * (2 * HALF) / 8 / (np.pi * 2.39 ** 3 / 32), S_STEEL),
        "pin_screw_bending_steel_MPa": (t / 2 * 2.3 / (np.pi * 2.39 ** 3 / 32), S_STEEL),
    }
    res = {k: (round(float(v), 1) if not isinstance(v, tuple) else {"stress": round(float(v[0]), 2), "allow": v[1], "safety_factor": round(float(v[1] / v[0]), 1)}) for k, v in out.items()}
    gov = min((v for v in res.values() if isinstance(v, dict)), key=lambda v: v["safety_factor"])
    res["governing"] = [k for k, v in res.items() if v is gov][0]; res["governing_safety_factor"] = gov["safety_factor"]
    return res
load = {"snatch_100N_shared": stresses(SNATCH / 2), "snatch_100N_all_on_one_link": stresses(SNATCH), "static_27N_shared": stresses(STATIC / 2)}
for k, v in load.items():
    print("load %-28s governing: %s, safety factor %.1f" % (k, v["governing"], v["governing_safety_factor"]))

# --- Facts ---------------------------------------------------------------------------------------------------
case_y = 245.0
petg_min = sum(v for k, v in minutes.items() if PRINT[k][1] == "PETG"); tpu_min = minutes["skin"]
facts.update(
    kinematics={"pivot_xy_mm": [PIVOT_X, PIVOT_Y], "link_pivot_to_pin_mm": ARM_R, "swing_deg": SWING, "rise_mm": round(RISE, 2),
                "pin_groove_in_bar_mm": [round(PIN_STOW, 2), round(PIN_OUT, 2)], "groove_travel_mm": round(PIN_OUT - PIN_STOW, 2),
                "stops": "out: both pins at the outer ends of their grooves (the links lean in 28 degrees, so a pull squares it up); in: the grip skin lands on the notch floor",
                "one_end_lifted_fully_other_link_follows_deg": round(FOLLOW, 1), "freedom_between_clicks": "three (lift, tilt, shift) as on the Toughbook; both clicks remove all three"},
    finger_opening_mm=[round(OPEN_W, 1), round(OPEN_H, 1)],
    added_height_mm={"band_stowed": BAND, "bar_top_when_out": round(BAND + RISE, 1), "case_stowed": case_y + BAND, "case_in_the_hand": round(case_y + BAND + RISE, 1)},
    thickness_mm={"bar_with_skin": BAR_T + 2 * SKIN, "limit": CASE_T},
    detent={"type": "PETG hook-shaped cantilever curling round each link foot; bump rides a track in the cheek with a notch at stowed and at out",
            "finger_mm": [BEAM_W, ARM_T, round(L_BEAM, 1)], "stiffness_N_per_mm": round(K_BEAM, 2), "peak_strain_percent": round(100 * STRAIN, 2),
            "click_force_on_bar_N": round(CLICK, 1), "drag_between_clicks_N": round(DRAG, 1), "strain_left_in_a_notch_percent": round(100 * STRAIN * SEAT / RIDE, 2),
            "assumed": {"E_MPa": E_PETG, "friction": MU}, "range_note": "E 1700-2100 MPa and friction 0.2-0.4 put the click between about 6 and 11 N"},
    loads={"assumed_allowables_MPa": {"PETG_in_plane": S_IN, "PETG_across_layers": S_ACROSS, "M3_steel": S_STEEL}, **load},
    hardware={"case_edge_full": {"M3x30": 4, "M3x20": 4, "M3x12": 2, "M3_nut": 8},
              "test_piece": {"M3x20": 8, "M3x12": 2, "M3_nut": 8, "M3_flat_washer": 4}},
    print_time_estimate_min={"test_piece_PETG_0.3mm": round(petg_min), "grip_skin_TPU": round(tpu_min),
                             "note": "volume of shells plus 20 % infill over 70 % of the flow cap (PETG 6, TPU 3 mm3/s); not sliced"},
    clash_mm3=clash,
    variants={"altalena_chosen": {"band_mm": BAND, "opening_mm": [round(OPEN_W, 1), round(OPEN_H, 1)]},
              "asola_rail_slide": {"band_mm": 43.0, "travel_mm": 26.0, "opening_mm": [96.0, 26.0], "status": "worked out on paper before the photographs; drawn as a schematic only, not modelled or clash-checked"},
              "aste_bar_on_M3x30_rods": {"band_mm": 37.0, "travel_mm": 14.0, "status": "schematic only; fails the 25 mm opening"}})
json.dump(facts, open(os.path.join(HERE, "facts.json"), "w"), indent=1)

# --- Sheet -------------------------------------------------------------------------------------------------------
DETAIL = "--detail" in sys.argv
if "--no-render" not in sys.argv:
    MAT = {"skin": (render.TPU, 0.15), "link-l": (np.clip(render.PETG * 1.45, 0, 1), 0.3), "link-r": (np.clip(render.PETG * 1.45, 0, 1), 0.3)}
    MAT.update({k: (STEEL, 0.6) for k in ("pin-l", "pin-r", "bar-screws", "edge-screws")})
    def scene(parts, up=None, hide=()):
        groups = {}
        for k, m in parts.items():
            if k.startswith("_") or k in hide:
                continue
            colour, gloss = MAT.get(k, (render.PETG, 0.25))
            groups.setdefault((tuple(colour), gloss), []).append(up(m) if up else m)
        return [(kit.to_mesh(union(ms)), np.array(c), g) for (c, g), ms in groups.items()]
    stand = lambda skirt: (lambda m: m.rotate([90, 0, 0]).translate([0, 0, skirt]))               # on edge, as in the bag
    flat = lambda m: m.translate([0, 0, 6.0])
    full_in, full_out = {**fixed(True), **pose(FZ, 0, 0)}, {**fixed(True), **pose(FZ, SWING, SWING)}
    hand = Manifold.cube([88, 22, 60]).translate([-44, 3.0, FZ - 30])
    out_scene = scene(full_out, stand(25)) + [(kit.to_mesh(stand(25)(hand)), render.DEVICE, 0.1)]
    t_in, t_out, t_half = ({**fixed(False), **pose(TZ, a, b)} for a, b in ((0, 0), (SWING, SWING), (SWING, FOLLOW)))
    open_up = ("cap-l", "cap-r", "bar-head", "skin", "bar-screws", "edge-screws")
    box = lambda x0, x1, y0, y1, z0, z1: Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])
    def variant(x0, kind):
        slab = box(-172.5, 172.5, -30, 0, 0, CASE_T)
        if kind == "altalena":
            band = box(-172.5, 172.5, 0, BAND, 0, CASE_T) - box(-66, 66, 0, BAND + 1, -1, CASE_T + 1)
            mv = {k: v for k, v in pose(CASE_T / 2, SWING, SWING).items() if not k.startswith("_")}
            petg, tpu, steel = [slab + band, mv["bar-nut"], mv["bar-head"], mv["link-l"], mv["link-r"]], [mv["skin"]], [mv["bar-screws"]]
        elif kind == "asola":
            band = box(-172.5, 172.5, 0, 43, 0, CASE_T) - box(-48, 48, 31, 44, -1, CASE_T + 1)
            legs = [box(s * 62.5 - 12, s * 62.5 + 12, 27, 69, 16, 28) - box(s * 62.5 - 3.3, s * 62.5 + 3.3, 34, 66, 15, 29) for s in (1, -1)]
            petg, tpu = [slab + band - union([box(s * 62.5 - 12.2, s * 62.5 + 12.2, 0, 44, 15.8, 28.2) for s in (1, -1)])] + legs + [box(-51, 51, 58.8, 69, 11, 32)], [box(-47.5, 47.5, 57, 69, 9.5, 33.5) - box(-48, 48, 58.8, 70, 11, 32)]
            steel = [cyl(1.5, s * 62.5, 37, 6, 37.5) for s in (1, -1)]
        else:
            band = box(-172.5, 172.5, 0, 37, 0, CASE_T) - box(-66, 66, 25, 38, -1, CASE_T + 1)
            petg, tpu = [slab + band, box(-65, 65, 39, 51, 9.5, 33.5)], []
            steel = [Manifold.cylinder(30, 1.5, 1.5, 24).rotate([-90, 0, 0]).translate([s * 55, 17, CASE_T / 2]) for s in (1, -1)]
        place = lambda ms: kit.to_mesh(union(ms).rotate([90, 0, 0]).translate([0, x0, 30]))
        return [(place(petg), render.PETG, 0.25), (place(steel), STEEL, 0.6)] + ([(place(tpu), render.TPU, 0.15)] if tpu else [])
    variants = variant(0, "altalena") + variant(150, "asola") + variant(300, "aste")
    layout = []
    for label, x, y in (("test-base", 0, 0), ("bar-nut", 0, -60), ("bar-head", 0, -95), ("skin", 190, -40), ("test-cap", 150, -75),
                        ("test-cap", 150, -125), ("link", 20, -135), ("link", 80, -135)):
        m, material = PRINT[label][0], PRINT[label][1]
        b = m.bounding_box()
        layout.append((kit.to_mesh(m.translate([x - b[0], y - b[4], 0])), render.TPU if material == "TPU" else render.PETG, 0.25))
    cut = lambda p: scene(p, flat, hide=open_up)
    if DETAIL:
        import matplotlib.pyplot as plt
        for tag, sc, az, el in (("cut", cut(t_out), -90, 89.9), ("stow", cut(t_in), -90, 89.9), ("out", out_scene, -115, 12)):
            plt.imsave(os.path.join(sys.argv[sys.argv.index("--detail") + 1], tag + ".png"), render.render(sc, az, el, 0.16))
        sys.exit()
    render.sheet(os.path.join(HERE, NAME + ".png"),
                 "Maniglia / Altalena - the grip bar swings out on two links: +%.1f mm of case, %.0f x %.0f mm for the hand, %.0f N click" % (BAND, OPEN_W, OPEN_H, CLICK),
                 [("Stowed: flush in a %.1f mm band on the case's top edge" % BAND, scene(full_in, stand(25)), -62, 22),
                  ("Out: the bar has risen %.0f mm; block = four fingers, 88 x 22" % RISE, out_scene, -115, 12),
                  ("One end lifted: the ends move on their own, as on the Toughbook", scene(t_half, stand(16)), -90, 4),
                  ("Variants: Altalena +%.1f  |  rail slide (Asola) +43  |  bar on M3x30 rods +37, 14 travel" % BAND, variants, -70, 28),
                  ("Cut-away, stowed: links folded inside the bar, bumps in their notches", cut(t_in), -90, 89.9),
                  ("Cut-away, out: pins at the groove ends (stops), fingers clicked in the second notch", cut(t_out), -90, 89.9),
                  ("Printed parts as they lie on the bed", layout, -70, 52),
                  ("TEST PIECE: 176 mm slice of edge, 8 x M3x20 + 2 x M3x12; hang it by the two holes", scene(t_out, flat), -60, 35)], columns=4, pixel=0.3)
print("done")
