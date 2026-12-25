"""Leggio (the lectern): four keyed trays under four sliding lid plates; no hinge.

On the desk the two long lids become inclined planks and the two short lids become upright struts.
A strut drops into the gap between the left and right trays; a plank's plain end drops into a V notch
behind the front wall and its grip rib hooks over the strut. The MacBook lies on both planks.

Run:  cd corredo && python3 -I concepts/leggio/leggio.py
Frame of the closed case: x along its length (the laptop's depth in stand mode), y across, z up.
"""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
import numpy as np
import kit, render
from manifold3d import Manifold, CrossSection

# --- Parameters (everything about the devices comes from kit) ---------------------------------
BAG = kit.size("bag")
LENGTH, DEPTH, Z_TOP = BAG     # the closed case is exactly the bag envelope
T_LID = 2.4                    # lid plate: all the 43 mm bag leaves once the 40.2 mm charger is in
CHARGER_SKIN = 0.4             # the floor is thinned to two layers under the charger, with a window
BEVEL = 1.8                    # 45 degree dovetail on the upper part of each lid edge
SLIDE = 0.6                    # horizontal clearance, lid edge to rail (0.42 mm normal to the bevel)
GRIP, GRIP_DROP = 3.0, 8.0     # the rib across a lid's outer end: pull, stop and, on the stand, the hook
LID_A = 208.0                  # plank length; the strut takes the rest of the case length
LID_GAP = 0.4
SEAT_GAP = 0.5                 # air between the top of a packed stack and the lid
REST = 0.2                     # modelling gap under the lid and at the stand's contact points
MAT = 2.0                      # TPU sheet between the two Voyager halves
TILT_DEG = 31.0                # stand angle; fixed by plank and strut lengths, see solve below
LIP = 9.0                      # how far up the laptop's front face the end wall reaches
PLANK_START = 13.2             # plank begins this far behind the laptop's front edge
RAIL_START = 34.0              # rails begin here so a plank can drop into its seat
PULL = 8.0                     # finger hole radius in the short lids
PED_RIB, PED_PITCH = 1.8, 26.0 # pedestal bars that lift each device up to the lid
HOLE = 9.0                     # push-through hole radius
KEY_FIT = 0.15                 # dovetail keys between trays are a push fit, not a moving one
SPINE_KEY_Z = 12.0
SEG = 64

WALL, FLOOR, FIT = kit.WALL, kit.FLOOR, kit.FIT
BALL = kit.size("ball")[0]
Z_LID = Z_TOP - T_LID          # underside of the lids
assert CHARGER_SKIN + kit.size("charger")[2] <= Z_LID + 1e-6 and FLOOR + BALL + SEAT_GAP <= Z_LID
Z_SUP = Z_LID - REST           # top of everything the lids pass over
DEAD = WALL + BEVEL            # a pocket must start this far in from a railed edge to load from above
END = GRIP + 0.4               # x of the tray end walls' outer faces
ROW_A = kit.size("voyager_half")[1] + 2 * FIT + 2 * DEAD
ROW_B = DEPTH - ROW_A
SPINE = ROW_A
TRACKS = [(WALL, SPINE - WALL), (SPINE + WALL, DEPTH - WALL)]      # y range between rail walls
LID_W = [b - a - 2 * SLIDE for a, b in TRACKS]
LID_B = LENGTH - LID_A - LID_GAP


def prism_x(points_yz, x0, x1):
    m = Manifold.extrude(CrossSection([points_yz]), x1 - x0)
    return m.transform(np.array([[0, 0, 1, x0], [1, 0, 0, 0], [0, 1, 0, 0]], float))


def prism_y(section_xz, y0, y1):
    m = Manifold.extrude(section_xz, y1 - y0)
    return m.transform(np.array([[1, 0, 0, 0], [0, 0, -1, y1], [0, 1, 0, 0]], float))


def box(x0, x1, y0, y1, z0, z1):
    return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def place(m, rows):
    return m.transform(np.array(rows, float))


# --- The stand, solved in the x-z plane ---------------------------------------------------------
TH = np.radians(TILT_DEG); C, S = np.cos(TH), np.sin(TH)
T_, N_ = np.array([C, S]), np.array([-S, C])                   # up the slope, and normal to it
EDGE = np.array([END + WALL, Z_SUP])                           # inner top edge of the front (left end) wall: the lip
MAC0 = EDGE + 0.3 * T_ - LIP * N_                              # the laptop's bottom front corner
P_UP = MAC0 + PLANK_START * T_                                 # plank low end, upper corner
P_LOW = P_UP - T_LID * N_                                      # plank low end, lower corner
LEDGE = T_LID                                                  # depth of the strut's flat top
U_F = (LID_A - GRIP) - (LEDGE + 0.4) * C                       # where along the plank the strut's front corner bears
P_F = P_LOW + U_F * T_
STRUT_TOP = P_F[1] - REST
STRUT_FOOT = STRUT_TOP - LID_B
STRUT_X = P_F[0]                                   # strut front face
SLOT = (STRUT_X - 0.4, STRUT_X + T_LID + 0.4)                  # the gap between left and right trays
KEY_TOP = STRUT_FOOT - REST                                    # the seam keys are what the strut stands on
assert KEY_TOP > FLOOR + 1.5, "strut would go through the floor: raise TILT_DEG"

# --- Lids, in print orientation: outer face on the bed, grip rib up ---------------------------
def lid(length, width, grip=True):
    half, narrow = width / 2, width / 2 - BEVEL
    plate = prism_x([(-narrow, 0), (narrow, 0), (half, BEVEL), (half, T_LID), (-half, T_LID), (-half, BEVEL)], 0, length)
    rib = prism_x([(-half, T_LID - 0.1), (half, T_LID - 0.1), (half, T_LID + GRIP_DROP - 1), (half - 1, T_LID + GRIP_DROP),
                   (1 - half, T_LID + GRIP_DROP), (-half, T_LID + GRIP_DROP - 1)], 0, GRIP)
    groove = Manifold.cylinder(26, 1.4, 1.4, 24).rotate([90, 0, 0]).translate([(END if grip else 0) + WALL / 2, 13, T_LID + 0.3])
    if grip:
        return plate + rib - groove
    return plate - groove - Manifold.cylinder(9, PULL, PULL, 40).translate([16, 0, -1])


def lid_closed(m, row, short):
    yc = sum(TRACKS[row]) / 2
    if short:
        return place(m, [[-1, 0, 0, LENGTH], [0, 1, 0, yc], [0, 0, -1, Z_TOP]])
    return place(m, [[1, 0, 0, 0], [0, -1, 0, yc], [0, 0, -1, Z_TOP]])


def plank_pose(m, row):
    yc = sum(TRACKS[row]) / 2
    return place(m, [[-C, 0, S, P_LOW[0] + LID_A * C - T_LID * S], [0, 1, 0, yc], [-S, 0, -C, P_LOW[1] + LID_A * S + T_LID * C]])


def strut_pose(m, row):
    yc = sum(TRACKS[row]) / 2
    return place(m, [[0, 0, -1, STRUT_X + T_LID], [0, 1, 0, yc], [1, 0, 0, STRUT_FOOT]])


def mac_pose():
    depth = kit.size("macbook")[1]
    return place(kit.ghost("macbook").translate([0, depth / 2, 0]),
                 [[0, C, -S, MAC0[0]], [-1, 0, 0, DEPTH / 2], [0, S, C, MAC0[1]]])


# --- Where everything lives: (device, x centre, y centre, quarter turn, [stack bottom to top]) --
X0, X1 = END + WALL, SLOT[0] - WALL          # usable x in the left trays
X2, X3 = SLOT[1] + WALL, LENGTH - WALL       # usable x in the right trays (the short lids have no grip rib)
YA, YB = DEAD, SPINE + DEAD                  # first usable y in each row
SNUG = {"usbc_cable": 0.1, "iem": 0.1, "keyboard_cables": 0.1, "ac_cord": 0.25}   # soft things are pocketed close to nominal


def span(name, turn=False):
    x, y, _ = kit.size(name)
    f = SNUG.get(name, FIT)
    return (y + 2 * f, x + 2 * f) if turn else (x + 2 * f, y + 2 * f)


VX, VY = span("voyager_half"); TX, TY = span("trackball"); Q = span("usbc_cable")[0]
CX, CY = span("charger"); LX, LY = span("voyager_legs", True); AX, AY = span("ac_cord", True); FX, FY = span("fiio"); BX = span("ball")[0]
yb_mid = YB + (ROW_B - 2 * DEAD) / 2
x_q1 = X0 + TX + WALL + Q / 2
x_legs = x_q1 + Q / 2 + WALL + LX / 2
assert X0 + VX + WALL + AX <= X1 + 0.01 and x_legs + LX / 2 <= X1, "left trays overfull"
assert X2 + Q + WALL + Q <= X3 + 0.01 and X2 + FX + WALL + BX <= X3 and CY + WALL + FY <= ROW_A - 2 * DEAD, "right trays overfull"
assert TY <= ROW_B - 2 * DEAD + 0.01, "rear row too shallow"
POCKETS = [
    ("voyager_half", X0 + VX / 2, YA + VY / 2, False, ["voyager_half", "MAT", "voyager_half"]),
    ("ac_cord", X0 + VX + WALL + AX / 2, YA + AY / 2, True, ["ac_cord"]),
    ("trackball", X0 + TX / 2, yb_mid, False, ["trackball"]),
    ("iem", x_q1, yb_mid, False, ["iem", "keyboard_cables"]),
    ("voyager_legs", x_legs, yb_mid, True, ["voyager_legs"]),
    ("charger", X3 - CX / 2, YA + CY / 2, False, ["charger"]),
    ("fiio", X2 + FX / 2, YA + CY + WALL + FY / 2, False, ["fiio"]),
    ("ball", X2 + FX + WALL + BX / 2, YA + CY + WALL + FY / 2, False, ["ball"]),
    ("usbc_cable", X2 + Q / 2, yb_mid, False, ["usbc_cable", "usbc_cable"]),
    ("usbc_cable", X2 + Q + WALL + Q / 2, yb_mid, False, ["usbc_cable", "usbc_cable"]),
]


def outline(name, turn, grow=None):
    grow = SNUG.get(name, FIT) if grow is None else grow
    x, y, _ = kit.size(name)
    d = kit.DEVICES[name]
    if d.get("shape") in ("sphere", "disc"):
        return CrossSection.circle(x / 2 + grow, 96)
    if turn:
        x, y = y, x
    return kit.rounded_rect(x + 2 * grow, y + 2 * grow, d.get("corner_radius", 2.0) + grow, 24)


def height(item):
    return MAT if item == "MAT" else kit.size(item)[2]


def seat_z(stack):
    if stack == ["charger"]:
        return CHARGER_SKIN
    return max(FLOOR, Z_LID - SEAT_GAP - sum(height(i) for i in stack))


# --- The base, built whole in the closed frame and then cut into four trays --------------------
def build_base():
    shell = Manifold.extrude(kit.rounded_rect(LENGTH - END, DEPTH, 3.0, 16), Z_TOP).translate([(LENGTH + END) / 2, DEPTH / 2, 0])
    body = shell - box(X0, X3, WALL, DEPTH - WALL, FLOOR, 99)
    body += box(X0, X3, SPINE - WALL, SPINE + WALL, 0, Z_TOP)
    for a, b in TRACKS:                                         # dovetail rails, 45 degree corbels
        z0 = Z_LID + T_LID - BEVEL
        body += prism_x([(a - 0.1, z0 - 0.1), (a + BEVEL, Z_TOP), (a - 0.1, Z_TOP)], RAIL_START, X3)
        body += prism_x([(b + 0.1, z0 - 0.1), (b + 0.1, Z_TOP), (b - BEVEL, Z_TOP)], RAIL_START, X3)
        body += box(SLOT[0] - WALL, SLOT[0], a, b, 0, Z_SUP) + box(SLOT[1], SLOT[1] + WALL, a, b, 0, Z_SUP)   # seam walls
        body += box(X0, RAIL_START, a, a + DEAD, 0, Z_SUP) + box(X0, RAIL_START, b - DEAD, b, 0, Z_SUP)      # cheeks: the plank seats
        for x in (END + WALL / 2, LENGTH - WALL / 2):                                                       # lid detents
            body += Manifold.cylinder(20, 0.9, 0.9, 24).rotate([90, 0, 0]).translate([x, (a + b) / 2 + 10, Z_SUP - 0.1])
        for k in (-1, 0, 1):                                                                                # what the strut stands on
            body += box(SLOT[0] + 0.2, SLOT[1] + 0.1, (a + b) / 2 + k * (b - a) * 0.36 - 5, (a + b) / 2 + k * (b - a) * 0.36 + 5, 0, KEY_TOP)
    cuts, bars_all, holes = Manifold(), Manifold(), Manifold()
    for name, x, y, turn, stack in POCKETS:
        shape, z = outline(name, turn), seat_z(stack)
        body += Manifold.extrude(shape.offset(WALL, kit.JoinType.Round, 2.0, SEG), Z_SUP).translate([x, y, 0])
        if name == "ball":
            zc = z + BALL / 2
            bars_all += Manifold.cylinder(zc - 14.0, 11, 11, SEG).translate([x, y, 0]) - Manifold.sphere(BALL / 2 + 0.3, SEG).translate([x, y, zc])
            holes += Manifold.cylinder(60, 6, 6, 32).translate([x, y, -1])
        elif z > FLOOR + 0.5:
            w = shape.bounds()[2] - shape.bounds()[0]
            n = max(2, int(w // PED_PITCH))
            bars = Manifold()
            for k in range(n):
                bars += box(-PED_RIB / 2, PED_RIB / 2, -200, 200, 0, z).translate([(k - (n - 1) / 2) * w / n, 0, 0])
            bars_all += (bars ^ Manifold.extrude(shape, z)).translate([x, y, 0])
        cuts += Manifold.extrude(shape, 99).translate([x, y, min(z, FLOOR)])
        if name == "charger":
            holes += Manifold.extrude(kit.rounded_rect(CX - 36, CY - 36, 8, 16), 9).translate([x, y, -1])
        elif name != "ball":
            for dx in ((-35, 35) if name == "voyager_half" else (0,)):
                holes += Manifold.cylinder(z + 2, HOLE, HOLE, 32).translate([x + dx, y, -1])
    body = body - cuts + bars_all - holes
    body -= box(-9, RAIL_START, -9, DEPTH + 9, Z_SUP, 99) + box(X3, 999, -9, DEPTH + 9, Z_SUP, 99)     # lids pass over both ends
    nubs = body ^ box(SLOT[0], SLOT[1], -9, 999, FLOOR, KEY_TOP)
    for a, b in TRACKS:
        body -= box(SLOT[0], SLOT[1], a, b, FLOOR, 99)                                                # the strut slot
    body += nubs
    notch = CrossSection([[tuple(MAC0 + LIP * N_), tuple(MAC0), tuple(P_UP), tuple(P_LOW), tuple(P_LOW + 70 * T_),
                           (P_LOW[0] + 70 * C, 140.0), (MAC0[0] - LIP * S, 140.0)]]).offset(0.25, kit.JoinType.Round, 2.0, 16)
    body -= prism_y(notch, -9, DEPTH + 9)                                                             # laptop lip and plank seat
    return body


def key(nh, hh, reach_neck, reach_head, turn):
    """Dovetail tongue in plan, root at the origin, pointing along -x before `turn` degrees."""
    return CrossSection([[(0.5, -nh), (0.5, nh), (-reach_neck, nh), (-reach_head, hh), (-reach_head, -hh), (-reach_neck, -nh)]]).rotate(turn)


def join(t, owner, taker, tongue, pilaster, at, z):
    t[taker] += pilaster.translate([at[0], at[1], 0])
    t[taker] -= Manifold.extrude(tongue.offset(KEY_FIT, kit.JoinType.Miter, 2.0), 200).translate([at[0], at[1], -1])
    t[owner] += Manifold.extrude(tongue, z).translate([at[0], at[1], 0])


def build_trays():
    body = build_base()
    big = 999
    quarter = {"fl": box(-big, SLOT[0], -big, SPINE, -big, big), "rl": box(-big, SLOT[0], SPINE, big, -big, big),
               "fr": box(SLOT[0], big, -big, SPINE, -big, big), "rr": box(SLOT[0], big, SPINE, big, -big, big)}
    t = {k: body ^ q for k, q in quarter.items()}
    gap, head = SLOT[1] - SLOT[0], 4.2
    # Across the strut slot. Front row: tongue on the left tray into a pilaster beside the charger. Rear row: the other way.
    for y in (YA + 22, YA + CY - 22):
        join(t, "fl", "fr", key(4.0, 6.5, gap + WALL + 0.6, gap + WALL + 0.6 + head, 180),
             box(gap + WALL - 0.1, gap + WALL + 0.6 + head + WALL, -8.3, 8.3, 0, KEY_TOP), (SLOT[0], y), KEY_TOP)
    for y in (yb_mid - 18, yb_mid + 18):
        join(t, "rr", "rl", key(4.0, 6.5, gap + WALL + 0.6, gap + WALL + 0.6 + head, 0),
             box(-(gap + WALL + 0.6 + head + WALL), -(gap + WALL - 0.1), -8.3, 8.3, 0, KEY_TOP), (SLOT[1], y), KEY_TOP)
    # Across the spine: tongue on the front tray, pilaster in the rear tray in the spare corners beside a round pocket.
    for front, rear, xs in (("fl", "rl", (x_q1, x_legs)), ("fr", "rr", (X2 + Q / 2, X2 + Q + WALL + Q / 2))):
        for x in xs:
            join(t, front, rear, key(3.0, 5.0, WALL + 0.6, WALL + 0.6 + head, -90),
                 box(-6.8, 6.8, WALL - 0.1, WALL + 0.6 + head + WALL, 0, SPINE_KEY_Z), (x, SPINE), SPINE_KEY_Z)
    return t


def ghosts():
    out = []
    for name, x, y, turn, stack in POCKETS:
        z = seat_z(stack)
        for item in stack:
            if item != "MAT":
                g = kit.ghost(item).rotate([0, 0, 90 if turn else 0]).translate([x, y, z])
                out.append((item, g))
            z += height(item)
    return out


def scene(parts, colour, gloss=0.25):
    return [(kit.to_mesh(p), colour, gloss) for p in parts]


def main():
    trays = build_trays()
    lids = {"plank-a": lid(LID_A, LID_W[0]), "plank-b": lid(LID_A, LID_W[1]), "strut-a": lid(LID_B, LID_W[0], False), "strut-b": lid(LID_B, LID_W[1], False)}
    mat_name, mx, my = POCKETS[0][0], POCKETS[0][1], POCKETS[0][2]
    mat = Manifold.extrude(outline("voyager_half", False, 0.0), MAT)

    # Print orientation: trays as built (floor down), moved to the origin; lids as built.
    printed = {}
    for k, m in trays.items():
        lo = m.bounding_box()[:3]
        printed["tray-" + k] = (m.translate([-lo[0], -lo[1], -lo[2]]), "PETG", "floor")
    for k, m in lids.items():
        printed[k] = (m, "PETG", "outer face")
    printed["feltro"] = (mat, "TPU", "either face")
    assert LENGTH <= BAG[0] and DEPTH <= BAG[1] and Z_TOP <= BAG[2], "closed case does not fit the bag"
    print("Leggio  closed %.1f x %.1f x %.1f mm   tilt %.1f deg   seam slot x %.1f..%.1f   strut stands on nubs at z %.1f" % (
        LENGTH, DEPTH, Z_TOP, TILT_DEG, SLOT[0], SLOT[1], KEY_TOP))
    facts = {"name": "Leggio", "closed_mm": [LENGTH, round(DEPTH, 1), round(Z_TOP, 1)], "parts": []}
    for label, (m, material, face) in printed.items():
        f = kit.check_part("leggio-" + label, m, material)
        f.update({"bed_face": face, "supports": "none"})
        facts["parts"].append(f)
        kit.to_mesh(m).export(os.path.join(HERE, "leggio-%s.stl" % label))

    # Poses
    closed_lids = [lid_closed(lids["plank-a"], 0, False), lid_closed(lids["strut-a"], 0, True),
                   lid_closed(lids["plank-b"], 1, False), lid_closed(lids["strut-b"], 1, True)]
    mat_closed = mat.translate([mx, my, seat_z(POCKETS[0][4]) + kit.size("voyager_half")[2]])
    base = sum(trays.values(), Manifold())
    case = base + sum(closed_lids, Manifold()) + mat_closed
    gear = ghosts()
    planks = [plank_pose(lids["plank-a"], 0), plank_pose(lids["plank-b"], 1)]
    struts = [strut_pose(lids["strut-a"], 0), strut_pose(lids["strut-b"], 1)]
    mac = mac_pose()

    names = list(trays)
    clash = {
        "devices_vs_closed_case_max": max(kit.clash(g, case) for _, g in gear),
        "devices_vs_each_other_max": max(kit.clash(a[1], b[1]) for i, a in enumerate(gear) for b in gear[i + 1:]),
        "lids_vs_base_closed": sum(kit.clash(l, base) for l in closed_lids),
        "lids_vs_each_other_closed": sum(kit.clash(a, b) for i, a in enumerate(closed_lids) for b in closed_lids[i + 1:]),
        "mat_vs_base_and_lids": kit.clash(mat_closed, base) + sum(kit.clash(mat_closed, l) for l in closed_lids),
        "tray_vs_tray": sum(kit.clash(trays[a], trays[b]) for i, a in enumerate(names) for b in names[i + 1:]),
        "macbook_vs_stand": kit.clash(mac, base) + sum(kit.clash(mac, p) for p in planks + struts),
        "planks_vs_base": sum(kit.clash(p, base) for p in planks),
        "struts_vs_base": sum(kit.clash(s, base) for s in struts),
        "planks_vs_struts": sum(kit.clash(p, s) for p in planks for s in struts),
    }
    for n, g in gear:
        if kit.clash(g, case) > 0.01:
            print("  device clash: %s %.1f mm3 (base %.1f)" % (n, kit.clash(g, case), kit.clash(g, base)))
    for k, v in clash.items():
        print("clash %-28s %8.2f mm3  %s" % (k, v, "OK" if v < 0.01 else "FAIL"))

    # Stand numbers
    mac_x, mac_y, mac_z = kit.size("macbook"); mac_n = kit.DEVICES["macbook"]["grams"] / 1000 * 9.81
    rear_low = MAC0 + mac_y * T_; hinge = rear_low + mac_z * N_
    com = MAC0 + (mac_y / 2 + 20.0) * T_ + mac_z / 2 * N_                      # screen open: 20 mm behind the footprint centre
    plank_end = P_LOW + LID_A * T_ + T_LID * N_                                # last point of the bed under the laptop
    base_x = (END, LENGTH)
    petg = sum(f["solid_grams"] for f in facts["parts"] if f["material"] == "PETG")
    case_n = petg / 1000 * 9.81
    push_z = hinge[1] + 215.0
    rock = mac_n * (plank_end[0] - com[0]) / (push_z - plank_end[1])           # laptop rocks back over the plank ends
    tip = (mac_n * (base_x[1] - com[0]) + case_n * (base_x[1] - LENGTH / 2)) / push_z   # whole stand over its rear edge
    slide = 0.3 * (mac_n + case_n)
    stand = {"tilt_deg": TILT_DEG, "front_edge_lift_mm": round(MAC0[1], 1), "rear_edge_lift_mm": round(rear_low[1], 1),
             "hinge_line_height_mm": round(hinge[1], 1), "com_x_mm": round(com[0], 1),
             "margin_com_to_rear_of_bed_mm": round(plank_end[0] - com[0], 1), "margin_com_to_front_of_base_mm": round(com[0] - base_x[0], 1),
             "margin_com_to_rear_of_base_mm": round(base_x[1] - com[0], 1), "margin_sideways_mm": round(DEPTH / 2, 1),
             "push_to_rock_laptop_off_bed_N": round(rock, 2), "push_to_tip_whole_stand_N": round(tip, 2),
             "push_to_slide_on_desk_mu0.3_N": round(slide, 2), "bed_supports_laptop_from_to_mm": [PLANK_START, round(PLANK_START + LID_A, 1)],
             "strut_height_mm": round(LID_B, 1), "seam_key_top_z_mm": round(KEY_TOP, 1)}
    print("solid PETG %d g, TPU %d g" % (petg, sum(f["solid_grams"] for f in facts["parts"] if f["material"] == "TPU")))
    for k, v in stand.items():
        print("stand %-34s %s" % (k, v))
    facts.update({"stand": stand, "clash_mm3": {k: round(v, 3) for k, v in clash.items()},
                  "solid_grams_petg": petg, "solid_grams_tpu": sum(f["solid_grams"] for f in facts["parts"] if f["material"] == "TPU"),
                  "estimated_print_grams": round(sum(f["solid_grams"] * (0.9 if "tray" in f["part"] else 0.75 if f["material"] == "PETG" else 1.0) for f in facts["parts"])),
                  "bag_mm": list(BAG), "fits_bag": True, "charger_mm": list(kit.size("charger")),
                  "all_parts_fit_bed": all(f["fits_bed"] for f in facts["parts"]), "all_clashes_zero": all(v < 0.01 for v in clash.values())})
    json.dump(facts, open(os.path.join(HERE, "facts.json"), "w"), indent=1)

    if "--no-render" in sys.argv:
        return
    P, T, D, A = render.PETG, render.TPU, render.DEVICE, render.ACCENT
    gear_scene = [(kit.to_mesh(g), A if n == "ball" else D, 0.35) for n, g in gear] + scene([mat_closed], T)
    packed = scene(trays.values(), P) + gear_scene
    stand_scene = scene(list(trays.values()) + planks + struts, P) + scene([mac], render.ALUMINIUM, 0.5)
    layout, x = [], 0.0
    row_y = {"tray": 0.0, "plank": 190.0, "strut": 190.0, "feltro": 370.0}
    cursor = {0.0: 0.0, 190.0: 0.0, 370.0: 0.0}
    for label, (m, material, _) in printed.items():
        y = row_y[label.split("-")[0]]
        lo = m.bounding_box()
        layout += scene([m.translate([cursor[y] - lo[0], y - lo[1], 0])], T if material == "TPU" else P)
        cursor[y] += lo[3] - lo[0] + 14
    panels = [
        ("Closed: %.0f x %.0f x %.1f mm" % (LENGTH, DEPTH, Z_TOP), scene(list(trays.values()) + closed_lids, P), -62, 30),
        ("Open and packed, from above", packed, -90, 89.9),
        ("Open and packed", packed, -62, 38),
        ("Stand: %.0f deg, hinge line %.0f mm up" % (TILT_DEG, hinge[1]), stand_scene, -38, 15),
        ("Stand from the side (user at left)", stand_scene, -90, 0.5),
        ("Nine parts in print orientation", layout, -70, 42),
    ]
    render.sheet(os.path.join(HERE, "leggio.png"), "Leggio: four trays, four sliding lids; the lids plug in as planks and struts", panels)


if __name__ == "__main__":
    main()
