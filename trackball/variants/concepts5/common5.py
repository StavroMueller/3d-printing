"""Shared geometry for the concepts5 load-derived body ("Ossatura").

Everything fixed by the board, the ball and the bearings lives here: the cradle, the
keep-outs, the solid regions that must exist, the load cases and the voxel grid the
topology optimisation runs on. Board, switch, lens and tray geometry are reused from
concepts4/common4.py (which reads them from the community shells in trackball/inputs).

World frame (as concepts3/4): ball axis is z, x = 3 o'clock, y = 12 o'clock, the hand
comes from -y, the thumb key is at 9 o'clock (-x), the USB leaves at 3 o'clock (+x).
"""
import os, sys, numpy as np
from matplotlib.path import Path

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "concepts4"))
from common4 import *            # noqa: E402,F401  (ROOT, PARTING_Z, DESK_Z, BALL_*, board_voids, make_bottom, ...)

NAME = "ossatura"
OUT5 = HERE
KEY_STL = ROOT + "/variants/concepts3/vite-m3/vite-m3-key-only.stl"       # printed and confirmed key + torsion webs
SWITCH_AZIMUTH = clock(9)

# ---- cradle: friction5.py shows friction hardly changes with elevation, so the cradle is set by retention ----
BEARINGS = [(0.0, 30.0), (-120.0, 30.0), (120.0, 30.0)]      # (azimuth, elevation below the ball's equator), degrees
NODE_RADIUS = FLANGE_BORE_RADIUS + 1.6                      # solid round each bearing pocket
NODE_FLOOR = BOSS_FLOOR                                     # plastic behind the pocket
INSERT_RISE = 8.0                                           # bearing way-in is kept clear this far above its axis
KEY_SLOT_HALF, KEY_SLOT_REACH = 1.7, 11.6                   # slot beside each pocket that stops a roller cartridge turning

# ---- roller cartridge: an MR63ZZ on a dowel pin in a plug with the ball-transfer unit's outside ----
ROLLER_OD, ROLLER_WIDTH, ROLLER_BORE = 6.0, 2.5, 3.0        # MR63ZZ
PIN_DIAMETER, PIN_LENGTH = 3.0, 12.0                        # DIN 6325 / ISO 8734 dowel pin
CARTRIDGE_BODY_RADIUS, CARTRIDGE_FLANGE_RADIUS = BODY_HOLE_RADIUS - 0.15, FLANGE_BORE_RADIUS - 0.15
ROLLER_SIDE_GAP, ROLLER_RIM_GAP = 0.6, 0.5                  # air beside and under the roller in its slit
PIN_GROOVE_FIT = -0.05                                      # groove width minus pin diameter (light press; tune on the test print)
CARTRIDGE_TAB_HALF, CARTRIDGE_TAB_REACH = 1.45, 10.0
CARTRIDGE_BALL_GAP = 1.0                                    # plug top to ball

# ---- clearances ----
LIMB_BALL_CLEARANCE = 1.5                                   # limbs stay this far from the ball
HOOD_RADIUS, HOOD_TOP = 9.5, 3.0                            # dish under the ball that shades the lens; cut 1.0 mm clear of the ball
BOSS_RADIUS, BOSS_HEIGHT = 3.4, 7.5                         # screw boss round each M2 pilot
ANCHOR_HALF_X, ANCHOR_Y0, ANCHOR_Y1, ANCHOR_HEIGHT = 3.6, 16.0, 21.0, 5.0
PIVOT_X, KEY_HALF, KEY_GAP = -29.7, 12.0, 1.1               # from concepts3/vite-m3/facts.json
WEB = dict(free=4.0, width=6 * LINE, thickness=0.6)
KEY_PAD = 2.2
USB_PLUG_HALF, USB_PLUG_X = 8.0, 34.0                       # beyond the board-part voids (13 mm channel) nothing of the top reaches past this x over the plug
VARIANT = os.environ.get("VARIANT", "")                       # derive5.py only: "" reproduces the engineer's derivation, "zampe" derives the resolved stance
FEET_RAW = [(31.0, 25.0), (31.0, -25.0), (-27.0, 27.0), (-27.0, -27.0)]     # feet of the raw derivation (derive5-result.npz)
FEET = [(32.0, 34.0), (32.0, -34.0), (-27.0, 35.0), (-27.0, -35.0)]         # resolved stance: splayed 9 mm further out across the hand's swipe (derive5-zampe.npz)
FOOT_RADIUS, FOOT_RECESS, FOOT_PAD_RADIUS = 4.3, 1.0, 6.0
POCKET_WALL = 5.6                                           # tray wall plus skin kept solid round the board pocket
PALM_DOCKS = [(-12.0, -31.0), (12.0, -31.0)]                # where a palm rest would bear on the base

# ---- printing ----
NOZZLE, LAYER = 0.6, 0.2
MIN_SECTION = 2.4                                           # four 0.6 mm lines: two perimeters each side, no infill gap
OVERHANG_LIMIT_DEG = 45.0

# ---- material and masses (assumed, not measured) ----
E_PRINTED = 1500.0                                          # MPa, printed PETG, lower bound used in concepts3/4
POISSON = 0.38
BALL_MASS, BOARD_MASS, HARDWARE_MASS = 50.0, 12.0, 8.0      # grams

# ---- voxel grid for the derivation: the joint plane is a layer boundary ----
VOXEL = (PARTING_Z - DESK_Z) / 8.0                          # 1.204 mm
GRID_MARGIN_Y = 6 if VARIANT else 0                            # extra voxel rows each side so the splayed feet are inside the grid
GRID_X0, GRID_Y0 = -40.0, -36.0 - VOXEL * GRID_MARGIN_Y
NX, NY, NZ_BOTTOM, NZ_TOP = 68, 60 + 2 * GRID_MARGIN_Y, 8, 18
NZ = NZ_BOTTOM + NZ_TOP
FLOOR_LAYERS = 5                                            # base layers that stay solid under the board
LIMB_TOP_LAYERS = 12                                        # limbs may rise this many layers above the joint (14.4 mm)


def grid_axes():
    xs = GRID_X0 + VOXEL * (np.arange(NX) + 0.5)
    ys = GRID_Y0 + VOXEL * (np.arange(NY) + 0.5)
    zs = DESK_Z + VOXEL * (np.arange(NZ) + 0.5)
    return xs, ys, zs


def occupancy(solid, xs, ys, zs):
    """Boolean array [x, y, z]: is the sample point inside the solid (sliced per layer)."""
    gx, gy = np.meshgrid(xs, ys, indexing="ij")
    points = np.column_stack([gx.ravel(), gy.ravel()])
    out = np.zeros((len(xs), len(ys), len(zs)), bool)
    low, high = solid.bounding_box()[2], solid.bounding_box()[5]
    for k, z in enumerate(zs):
        if not (low < z < high):
            continue
        inside = np.zeros(len(points), bool)
        for polygon in solid.slice(float(z)).to_polygons():
            inside ^= Path(np.asarray(polygon)).contains_points(points)
        out[:, :, k] = inside.reshape(gx.shape)
    return out


def plan_mask(section, xs, ys):
    gx, gy = np.meshgrid(xs, ys, indexing="ij")
    points = np.column_stack([gx.ravel(), gy.ravel()])
    inside = np.zeros(len(points), bool)
    for polygon in section.to_polygons():
        inside ^= Path(np.asarray(polygon)).contains_points(points)
    return inside.reshape(gx.shape)


# ------------------------------------------------------------------ cradle

def bearing_axes(azimuth, elevation):
    """Unit vectors at a bearing: `out` from the ball centre through the contact, `pin` horizontal tangent, `up` the meridian."""
    a, e = np.radians(azimuth), np.radians(elevation)
    out = np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), -np.sin(e)])
    pin = np.array([-np.sin(a), np.cos(a), 0.0])
    return out, pin, np.cross(pin, out)


def ball_centre():
    return np.array([0.0, 0.0, BALL_CENTRE_Z])


def contact_loads(force):
    """Loads the three bearings carry for a force through the ball centre (frictionless contacts). Positive = pressing."""
    outs = np.array([bearing_axes(*b)[0] for b in BEARINGS]).T
    return np.linalg.solve(outs, np.asarray(force, float))


def lift_off(heading_deg):
    """Sideways push through the ball centre, per unit weight, at which the first bearing unloads."""
    rest = contact_loads([0, 0, -1.0])
    change = contact_loads([np.cos(np.radians(heading_deg)), np.sin(np.radians(heading_deg)), 0.0])
    return min([-r / c for r, c in zip(rest, change) if c < -1e-9] or [np.inf])


def pocket(azimuth, elevation, skin=0.0):
    """The bearing body and flange as the pocket holds them (same envelope as concepts4/cradle4.py)."""
    return along_bearing_axis(axis_cylinder(FLANGE_BORE_RADIUS + skin, SEAT_DISTANCE - FLANGE_BORE_DEPTH - 0.01, SEAT_DISTANCE) + axis_cylinder(BODY_HOLE_RADIUS + skin, SEAT_DISTANCE - 0.01, SEAT_DISTANCE + BODY_HOLE_DEPTH + skin), azimuth, elevation)


def way_in(azimuth, elevation):
    """Air a bearing passes through on its way into the pocket: along its axis from the bowl, and lifted toward the open top."""
    bore = along_bearing_axis(axis_cylinder(CLEARANCE_BORE_RADIUS, 2.0, SEAT_DISTANCE - FLANGE_BORE_DEPTH), azimuth, elevation)
    return Manifold.batch_hull([bore, bore.translate([0, 0, INSERT_RISE])])


def cartridge_key_slot(azimuth, elevation):
    """Slot beside the flange bore, along the pin direction, that the cartridge's tab drops into."""
    slot = Manifold.cube([KEY_SLOT_REACH, 2 * KEY_SLOT_HALF, SEAT_DISTANCE - 2.0]).translate([0, -KEY_SLOT_HALF, 2.0]).rotate([0, 0, 90.0])
    return along_bearing_axis(slot, azimuth, elevation)


def node(azimuth, elevation):
    """Solid round a bearing pocket, carried straight down to the joint so it prints without support."""
    barrel = along_bearing_axis(axis_cylinder(NODE_RADIUS, SEAT_DISTANCE - FLANGE_BORE_DEPTH, SEAT_DISTANCE + BODY_HOLE_DEPTH + NODE_FLOOR), azimuth, elevation)
    return above_parting(Manifold.batch_hull([barrel, barrel.translate([0, 0, -40.0])]))


def cartridge():
    """Roller cartridge in its own print frame: z is the bearing axis, flange seat face at z = 0, body below, ball above. Pin along y."""
    turret_top = (SEAT_DISTANCE - BALL_RADIUS) - CARTRIDGE_BALL_GAP      # the plug rises round the pin, stopping short of the ball
    plug = Manifold.cylinder(BODY_HOLE_DEPTH - 0.3, CARTRIDGE_BODY_RADIUS, CARTRIDGE_BODY_RADIUS, 96).translate([0, 0, -(BODY_HOLE_DEPTH - 0.3)])
    plug += Manifold.cylinder(turret_top, CARTRIDGE_FLANGE_RADIUS, CARTRIDGE_FLANGE_RADIUS, 96)
    plug += Manifold.cube([2 * CARTRIDGE_TAB_HALF, CARTRIDGE_TAB_REACH, turret_top]).translate([-CARTRIDGE_TAB_HALF, 0, 0])       # full height: it prints ball-side down
    pin_z = (SEAT_DISTANCE - BALL_RADIUS) - ROLLER_OD / 2          # roller top touches the ball where the BTU's ball did
    groove = PIN_DIAMETER + PIN_GROOVE_FIT
    plug -= Manifold.cube([groove, PIN_LENGTH + 0.4, 20.0]).translate([-groove / 2, -(PIN_LENGTH + 0.4) / 2, pin_z - PIN_DIAMETER / 2])
    slit_half, slit_radius = ROLLER_WIDTH / 2 + ROLLER_SIDE_GAP, ROLLER_OD / 2 + ROLLER_RIM_GAP
    slit = Manifold.cylinder(2 * slit_half, slit_radius, slit_radius, 64).rotate([90, 0, 0]).translate([0, slit_half, pin_z])
    plug -= slit + Manifold.cube([2 * slit_radius, 2 * slit_half, 20.0]).translate([-slit_radius, -slit_half, pin_z])
    return plug, pin_z


def cartridge_for_printing():
    """Ball side on the bed, so the flange seat (the datum) is a top surface and nothing overhangs but two short bridges."""
    plug, _ = cartridge()
    flipped = plug.rotate([180.0, 0, 0])
    return flipped.translate([0, 0, -flipped.bounding_box()[2]])


def cartridge_in_place(azimuth, elevation):
    """Cartridge, roller and pin where they sit in a pocket."""
    plug, pin_z = cartridge()
    roller = Manifold.cylinder(ROLLER_WIDTH, ROLLER_OD / 2, ROLLER_OD / 2, 64).rotate([90, 0, 0]).translate([0, ROLLER_WIDTH / 2, pin_z])
    pin = Manifold.cylinder(PIN_LENGTH, PIN_DIAMETER / 2, PIN_DIAMETER / 2, 32).rotate([90, 0, 0]).translate([0, PIN_LENGTH / 2, pin_z])
    place = lambda solid: along_bearing_axis(solid.rotate([0, 180.0, 0]).translate([0, 0, SEAT_DISTANCE]), azimuth, elevation)
    return place(plug), place(roller), place(pin)


# ------------------------------------------------------------------ keep-outs and required solids

def key_parts():
    """The printed key with its two torsion webs, the air the webs flex in, and the key body alone."""
    key = load(KEY_STL)
    rooms = Manifold()
    for side in (-1, 1):
        _, room = flexure((PIVOT_X, side * (KEY_HALF + WEB["free"])), (0, -side), WEB["free"], WEB["width"], WEB["thickness"])
        rooms += room
    body = key ^ box(-BIG, BIG, -(KEY_HALF + 0.05), KEY_HALF + 0.05, -BIG, BIG)
    return key, rooms, body


def screw_points():
    return [board_point(spot, SWITCH_AZIMUTH) for spot in SCREWS_ON_BOARD]


def keep_outs():
    """Named regions the fixed top must not enter."""
    voids, _ = board_voids(SWITCH_AZIMUTH)
    key, rooms, key_body = key_parts()
    key_room = key_body
    diagonal = KEY_GAP / np.sqrt(2)
    for shift in ([KEY_GAP, 0, 0], [-KEY_GAP, 0, 0], [0, KEY_GAP, 0], [0, -KEY_GAP, 0], [diagonal, diagonal, 0], [diagonal, -diagonal, 0], [-diagonal, diagonal, 0], [-diagonal, -diagonal, 0]):
        key_room += key_body.translate(shift)
    thumb_room = box(-BIG, -19.9 + KEY_GAP, -(KEY_HALF + KEY_GAP), KEY_HALF + KEY_GAP, PARTING_Z, BIG)       # the key's face and top stay reachable
    pockets, ways, slots = Manifold(), Manifold(), Manifold()
    for azimuth, elevation in BEARINGS:
        pockets += pocket(azimuth, elevation)
        ways += way_in(azimuth, elevation)
        slots += cartridge_key_slot(azimuth, elevation)
    pilots = Manifold()
    for place in screw_points():
        pilots += disc(PILOT_RADIUS, PARTING_Z - 0.5, PARTING_Z + 6.35, place[0], place[1])
    window = box(-2.0, 2.0, -2.0, 2.0, PARTING_Z + 2.4, BALL_CENTRE_Z - BALL_RADIUS + 0.5)
    return {
        "ball with 1.0 mm air": Manifold.sphere(BALL_RADIUS + BOWL_CLEARANCE, 192).translate([0, 0, BALL_CENTRE_Z]),
        "bearing pockets": pockets,
        "bearing way in": ways,
        "cartridge key slots": slots,
        "board parts above the joint": voids,
        "sensor column": window,
        "key and its gap": key_room + thumb_room + switch_pocket(SWITCH_AZIMUTH, KEY_PAD),
        "web flex room": rooms,
        "screw pilots": pilots,
        "USB plug": box(USB_PLUG_X, BIG, -USB_PLUG_HALF, USB_PLUG_HALF, PARTING_Z, PARTING_Z + 9.0),
    }


def required_solids(zones):
    """Named solid regions of the fixed top that are not up to the optimiser, already cut by the keep-outs."""
    cut = Manifold()
    for zone in zones.values():
        cut += zone
    parts = {}
    for index, (azimuth, elevation) in enumerate(BEARINGS):
        parts["node %d" % index] = node(azimuth, elevation) - cut
    for index, place in enumerate(screw_points()):
        parts["screw boss %d" % index] = disc(BOSS_RADIUS, PARTING_Z, PARTING_Z + BOSS_HEIGHT, place[0], place[1]) - cut
    parts["lens hood"] = disc(HOOD_RADIUS, PARTING_Z, HOOD_TOP) - cut
    for index, side in enumerate((-1, 1)):
        y0, y1 = sorted((side * ANCHOR_Y0, side * ANCHOR_Y1))
        parts["key anchor %d" % index] = box(PIVOT_X - ANCHOR_HALF_X, PIVOT_X + ANCHOR_HALF_X, y0, y1, PARTING_Z, PARTING_Z + ANCHOR_HEIGHT) - cut
    return parts


def tray_plans():
    """Plans of the board pocket (inside the tray outline and air at board height), the USB channel and the tray outline."""
    tray = on_board(load(NANO_TRAY), SWITCH_AZIMUTH, TRAY_SHIFT)
    outer = CrossSection([p for p in tray.project().to_polygons() if signed_area(np.asarray(p)) > 0])
    pocket_plan = CrossSection()
    for z in (-8.0, -7.0, -6.0):
        pocket_plan += outer - tray.slice(z)
    pocket_plan = pocket_plan.offset(-0.3, JoinType.Round, 2.0, 16).offset(0.3, JoinType.Round, 2.0, 16)
    usb = CrossSection.square([60.0, 13.0]).translate([27.0, -6.5])
    return pocket_plan, usb, outer


# ------------------------------------------------------------------ loads

FINGER_PRESS = 5.0          # N, a firm press straight down on the ball
PUSH_WEIGHT, PUSH_SIDE = 3.0, 1.5       # N, working load with a sideways push (0.5 W, inside the 0.60 W lift-off)
CLICK_PINCH = 5.0           # N, hard thumb pinch on the key (the click itself is about 1 N)
HOOD_HANDLING = 2.0         # N, lens fitting and cleaning
PALM_DOWN, PALM_FORWARD = 10.0, 3.0     # N, heel of the hand on a docked palm rest
ABUSE_PRESS = 30.0          # N, leaning on the ball; used for the stress check only
GRIP_POINT = (31.5, 0.0, 2.0)           # back of the 3 o'clock root, level with the key: where the fingers react the thumb's pinch


def load_cases(with_grip=False):
    """Each case: list of (point, force vector, spread radius, part) with part 'top' or 'bottom'.
    with_grip adds the pinch as the hand really makes it: thumb on the key, fingers on the back of the 3 o'clock root."""
    weight = BALL_MASS / 1000 * 9.81
    cases = {}

    def ball_case(force):
        shares = contact_loads(force)
        items = []
        for (azimuth, elevation), share in zip(BEARINGS, shares):
            out = bearing_axes(azimuth, elevation)[0]
            items.append((ball_centre() + out * (SEAT_DISTANCE + 3.0), out * share, 7.0, "top"))
        return items

    cases["press: ball weight + %.0f N finger" % FINGER_PRESS] = ball_case([0, 0, -(weight + FINGER_PRESS)])
    for label, heading in (("3 o'clock", 0.0), ("12 o'clock", 90.0), ("9 o'clock", 180.0), ("6 o'clock", -90.0)):
        h = np.radians(heading)
        cases["push toward %s: %.1f N down, %.1f N sideways" % (label, PUSH_WEIGHT, PUSH_SIDE)] = ball_case([PUSH_SIDE * np.cos(h), PUSH_SIDE * np.sin(h), -PUSH_WEIGHT])
    anchor_z = PARTING_Z + 1.0
    cases["click: %.0f N thumb pinch into the web anchors" % CLICK_PINCH] = [((PIVOT_X, side * 18.5, anchor_z), np.array([CLICK_PINCH / 2, 0.0, -0.5]), 3.5, "top") for side in (-1, 1)]
    if with_grip:
        cases["pinch: %.0f N thumb on the key against the fingers on the 3 o'clock root" % CLICK_PINCH] = cases["click: %.0f N thumb pinch into the web anchors" % CLICK_PINCH] + [(GRIP_POINT, np.array([-CLICK_PINCH, 0.0, 0.0]), 5.0, "top")]
    cases["hood handled along x"] = [((0.0, 0.0, PARTING_Z + 3.0), np.array([HOOD_HANDLING, 0.0, 0.0]), 9.0, "top")]
    cases["hood handled along y"] = [((0.0, 0.0, PARTING_Z + 3.0), np.array([0.0, HOOD_HANDLING, 0.0]), 9.0, "top")]
    cases["palm rest: %.0f N down, %.0f N forward" % (PALM_DOWN, PALM_FORWARD)] = [((x, y, PARTING_Z - 2.0), np.array([0.0, PALM_FORWARD / 2, -PALM_DOWN / 2]), 4.0, "bottom") for x, y in PALM_DOCKS]
    return cases
