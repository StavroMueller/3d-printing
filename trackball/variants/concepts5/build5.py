"""Builds the resolved Ossatura parts: the engineer's load paths re-skinned as bones.

  top    = one smooth skin (signed-distance fields joined with smooth-min blends) over
             radici    the three bearing nodes, each swept straight down to the joint and flared at the foot
             cratere   the lens dish with the collar the optimiser drew round it
             ossa      the collar's ties to the screw bosses and roots, the tie behind the key, the key-anchor ties
             pelle     a low skin over the board, raised into a blister over each tall board part
             presa     the back of the 3 o'clock root, crowned for the fingers that answer the thumb
           + the required solids of common5 - every keep-out, + the printed Vite key with its torsion webs
  bottom = the board tray (common4.make_bottom) with four zampe: legs that fall from the joint to the splayed feet,
           and the palm-rest dock struts from derive5-zampe.npz
  roller cartridge and a bearing-node test piece as separate small prints.

Which members are load paths and which are not is listed in MEMBERS and printed by the build.
Run after derive5.py:   STEP=0.4 python3 -I build5.py
"""
import os, sys, json, numpy as np, scipy.ndimage as ndi
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common5 import *

OUT_DIR = OUT5 + "/" + NAME
RELIEF = 1.0                   # bottom is sunk this far under the key so the key can swing
LIP_INSET = 1.5
EDGE_STEP = 1.0                # make_bottom insets the desk edge by this much over this height
LANDING_DEPTH, BOARD_EDGE_GAP = 1.0, 0.3   # flush pads under the top: how deep they start, and how far they stay off the board's edge

# ---- radici: skin round each bearing node (the required node of common5 stays inside it)
ROOT_SKIN, ROOT_NEAR_SKIN = 0.7, 0.6       # skin outside the required barrel: round it and behind it | toward the ball
ROOT_EDGE = 2.0                            # radius on the barrel's edges
ROOT_FLARE, ROOT_FLARE_HEIGHT = 2.2, 11.0  # how much wider the root is at the joint than at the barrel, and the height the flare dies out at
ROOT_FILLET = 3.0                          # blend where a root meets the skin over the board
# ---- cratere: the lens dish and the collar round it
CRATER_RIM_RADIUS, CRATER_TOP = HOOD_RADIUS + 0.8, HOOD_TOP
COLLAR_RADIUS, COLLAR_SECTION, COLLAR_HEIGHT = 12.8, 3.0, 3.4      # ring the optimiser kept round the dish: plan radius, half width, axis above the joint
DISH_GAP, DISH_LIP = 1.0, 2.5              # the dish is 1.0 mm off the ball; the clearance opens to LIMB_BALL_CLEARANCE over this distance outside HOOD_RADIUS
# ---- pelle: skin over the board
DECK, DECK_INSET, DECK_EDGE = 1.6, 0.6, 1.0       # thickness (eight layers; a cover, not a member), set-back from the bottom's outline, radius on its shoulder
BLISTER_ROOF, BLISTER_WALL = 1.2, 1.4      # plastic over and round a board part that stands taller than the skin
KEY_SKIN_MARGIN = 0.35                     # extra air between the skin and the key's gap, so the resolved top is no nearer the key than the raw one
BLEND = 1.6                                # fillet where bones meet each other and the skin
# ---- presa: counter-grip on the back of the 3 o'clock root
GRIP_CENTRE, GRIP_RADII = (32.0, 0.0, 8.3), (3.4, 9.5, 4.2)       # a pad that thickens the root's back above the cable, level with the key
GRIP_UNDERCUT_DEG = 52.0                   # its underside rises this steeply (from horizontal) off the root, clear of the USB plug
GRIP_DIMPLE_RADIUS, GRIP_DIMPLE_DEPTH, GRIP_DIMPLE_Z = 12.0, 1.3, 7.8      # the fingertip's place, pressed into the pad: read by touch
# ---- zampe: legs of the bottom, where derive5-zampe.npz drew them
LEG_ROOTS = [(26.0, 19.5), (26.5, -19.5), (-22.5, 20.5), (-22.5, -20.5)]     # where each leg leaves the tray wall, in FEET order
LEG_ROOT_RADIUS, LEG_WAIST_RADIUS, LEG_FOOT_RADIUS = 5.6, 3.5, FOOT_PAD_RADIUS
LEG_FOOT_HEIGHT = 5.4                      # nominal top of the foot pad above the desk (it comes out about 4.8; the joint is 9.6 mm up)
DOCK_RADIUS = 4.0                          # palm-rest dock: a flat-topped post at joint height
STRUT_RADIUS, STRUT_HEIGHT = 3.2, 7.0      # dock struts: plan half-width and top above the desk
DOCK_TRAY_POINT = (3.5, -22.5)             # where the 5 o'clock dock's strut meets the tray wall
STRUT_BOW_FAR, STRUT_BOW_NEAR = (22.0, -35.4), (-19.5, -36.2)      # the struts to the feet bow outward through these points, as derived
BOTTOM_BLEND = 3.0                         # fillet where legs and struts meet the tray and each other
BODY_OVERLAP = 1.0                         # how far the limbs run into the tray wall they grow from
LEG_DESK_CHAMFER = 0.8                     # legs are drawn in this much at the desk, like the tray's edge
LIP_UNDER = 6.0                            # the locating lip runs only where the top is at least this tall: under the three roots


def bone(gx, gy, gz, start, end, start_radius, end_radius, waist_radius=None):
    """Distance field of a bone: round at both ends, thinning to waist_radius at mid-length."""
    a, b = np.asarray(start, np.float32), np.asarray(end, np.float32)
    axis = b - a
    px, py, pz = gx - a[0], gy - a[1], gz - a[2]
    t = np.clip((px * axis[0] + py * axis[1] + pz * axis[2]) / float(axis @ axis), 0.0, 1.0)
    radius = start_radius * (1 - t) + end_radius * t
    if waist_radius is not None:
        radius -= (0.5 * (start_radius + end_radius) - waist_radius) * 4 * t * (1 - t)
    return np.sqrt((px - t * axis[0]) ** 2 + (py - t * axis[1]) ** 2 + (pz - t * axis[2]) ** 2) - radius


def swept_down(field_at, gz, reach, step=1.0):
    """Lowest value of field_at(z + drop) over drops 0..reach: the shape carried straight down, so nothing hangs."""
    best = None
    for drop in np.arange(0.0, reach + step, step):
        field = field_at(gz + drop)
        best = field if best is None else np.minimum(best, field)
    return best


def root_field(gx, gy, gz, azimuth, elevation):
    """A bearing node as a round-edged barrel on the bearing axis, carried down to the joint and flared there."""
    out = bearing_axes(azimuth, elevation)[0]
    near, far = SEAT_DISTANCE - FLANGE_BORE_DEPTH - ROOT_NEAR_SKIN, SEAT_DISTANCE + BODY_HOLE_DEPTH + NODE_FLOOR + ROOT_SKIN
    radius = NODE_RADIUS + ROOT_SKIN

    def barrel(z):
        qz = z - BALL_CENTRE_Z
        along = gx * out[0] + gy * out[1] + qz * out[2]
        across = np.sqrt(np.maximum(gx ** 2 + gy ** 2 + qz ** 2 - along ** 2, 0.0))
        u, v = across - (radius - ROOT_EDGE), np.abs(along - (near + far) / 2) - ((far - near) / 2 - ROOT_EDGE)
        return np.hypot(np.maximum(u, 0), np.maximum(v, 0)) + np.minimum(np.maximum(u, v), 0) - ROOT_EDGE

    foot = np.clip((PARTING_Z + ROOT_FLARE_HEIGHT - gz) / ROOT_FLARE_HEIGHT, 0.0, 1.0)
    return swept_down(barrel, gz, 22.0, step=0.5) - ROOT_FLARE * foot * foot        # widens toward the joint, 2 * ROOT_FLARE / ROOT_FLARE_HEIGHT steep at most (22 degrees off vertical)


def plan_distance(section, xs, ys):
    """Signed distance (mm, negative inside) to a plan outline, sampled on the grid and lightly smoothed."""
    inside = plan_mask(section, xs, ys)
    step = float(xs[1] - xs[0])
    signed = (ndi.distance_transform_edt(~inside) - ndi.distance_transform_edt(inside)) * step
    return ndi.gaussian_filter(signed, 1.5).astype(np.float32)


def ball_gap(gx, gy):
    """Clearance to the ball: DISH_GAP over the lens dish, opening to LIMB_BALL_CLEARANCE outside it."""
    rise = np.clip((np.hypot(gx, gy) - HOOD_RADIUS) / DISH_LIP, 0.0, 1.0)
    return DISH_GAP + (LIMB_BALL_CLEARANCE - DISH_GAP) * rise * rise * (3 - 2 * rise)


# Every member of the skin: (name, kind, what it is). kind is "load path" (drawn by derive5.py), "functional" or "formal".
MEMBERS = []


def member(name, kind, note):
    MEMBERS.append((name, kind, note))


def top_skin(low, gx, gy, gz, deck_plan, voids):
    """The whole fixed top as one field (negative inside), before the ball, the keep-outs and the required solids."""
    xs, ys = gx[:, 0, 0], gy[0, :, 0]
    join = lambda field, other, blend=BLEND: smooth_min(field, other, blend)
    # pelle
    deck_top = PARTING_Z + DECK
    field = smooth_max(plan_distance(deck_plan, xs, ys)[:, :, None] + 0 * gz, gz - deck_top, DECK_EDGE)
    member("pelle (skin over the board)", "functional", "cover: fingers, dust and stray light off the board; %.1f mm thick" % DECK)
    for void in voids:
        x0, y0, z0, x1, y1, z1 = void
        cx, cy, hx, hy = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2 + BLISTER_WALL, (y1 - y0) / 2 + BLISTER_WALL
        top = z1 + BLISTER_ROOF
        corner = min(hx, hy, 2.0)
        u, v, w = np.abs(gx - cx) - (hx - corner), np.abs(gy - cy) - (hy - corner), gz - (top - corner)
        blister = np.sqrt(np.maximum(u, 0) ** 2 + np.maximum(v, 0) ** 2 + np.maximum(w, 0) ** 2) + np.minimum(np.maximum(np.maximum(u, v), w), 0) - corner
        field = join(field, blister, 2.0)
    member("bolle (blisters in the skin)", "functional", "cover over each board part taller than the skin, %.1f mm roof" % BLISTER_ROOF)
    # cratere and collar
    radial = np.hypot(gx, gy)
    dish = np.maximum(radial - CRATER_RIM_RADIUS, gz - CRATER_TOP)
    collar = np.hypot(radial - COLLAR_RADIUS, gz - (PARTING_Z + COLLAR_HEIGHT)) - COLLAR_SECTION
    field = join(field, smooth_min(dish, collar, 2.0))
    member("cratere (lens dish)", "load path", "required lens hood, %.1f mm off the ball" % DISH_GAP)
    member("collare (ring round the dish)", "load path", "derive5 limb 9: ties the three roots and the two screw bosses")
    # radici
    roots = [root_field(gx, gy, gz, azimuth, elevation) for azimuth, elevation in BEARINGS]
    for root in roots:
        field = join(field, root, ROOT_FILLET)
    member("radici (three bearing roots)", "load path", "required nodes carried straight down to the joint; skin %.1f mm, flare %.1f mm at the foot (formal)" % (ROOT_SKIN, ROOT_FLARE))
    # ossa
    for name, kind, note, pieces in bones_of_the_top():
        for start, end, r0, r1, waist in pieces:
            field = join(field, swept_down(lambda z: bone(gx, gy, z, start, end, r0, r1, waist), gz, 8.0))
        member(name, kind, note)
    # screw bosses and key anchors as knuckles
    for place in screw_points():
        knuckle = bone(gx, gy, gz, (place[0], place[1], PARTING_Z), (place[0], place[1], PARTING_Z + BOSS_HEIGHT - 2.6), BOSS_RADIUS + 0.6, BOSS_RADIUS + 0.2)
        field = join(field, knuckle, 2.0)
    member("nocche (screw-boss knuckles)", "load path", "required bosses, domed")
    for side in (-1, 1):
        u, v, w = np.abs(gx - PIVOT_X) - (ANCHOR_HALF_X - 0.7), np.abs(gy - side * (ANCHOR_Y0 + ANCHOR_Y1) / 2) - ((ANCHOR_Y1 - ANCHOR_Y0) / 2 - 0.7), gz - (PARTING_Z + ANCHOR_HEIGHT - 0.7)
        anchor = np.sqrt(np.maximum(u, 0) ** 2 + np.maximum(v, 0) ** 2 + np.maximum(w, 0) ** 2) + np.minimum(np.maximum(np.maximum(u, v), w), 0) - 1.2
        field = join(field, anchor, 1.5)
    member("ancore (key anchors)", "load path", "required anchor blocks, edges rounded")
    # presa
    lean = np.radians(GRIP_UNDERCUT_DEG)
    crown = None
    for slide in np.arange(0.0, 14.0, 0.5):                    # carried down and back into the root, so its underside stands at GRIP_UNDERCUT_DEG
        px, pz = gx - GRIP_CENTRE[0] + slide * np.cos(lean), gz - GRIP_CENTRE[2] + slide * np.sin(lean)
        one = ellipsoid_distance(px, gy - GRIP_CENTRE[1], pz, GRIP_RADII)
        crown = one if crown is None else np.minimum(crown, one)
    field = join(field, crown, 3.0)
    dimple_x = GRIP_CENTRE[0] + GRIP_RADII[0] - GRIP_DIMPLE_DEPTH + GRIP_DIMPLE_RADIUS
    field = smooth_max(field, GRIP_DIMPLE_RADIUS - np.sqrt((gx - dimple_x) ** 2 + gy ** 2 + (gz - GRIP_DIMPLE_Z) ** 2), 0.8)
    member("presa (counter-grip)", "functional", "crown on the back of the 3 o'clock root for the fingers that answer the thumb; cable leaves under it")
    return field


def bones_of_the_top():
    """(name, kind, note, [(start, end, start radius, end radius, waist radius)]) for each bone of the top."""
    joint = PARTING_Z
    tie_x = -13.4
    screws = screw_points()
    bones = []
    # the tie behind the key: roots 1 and 2 push apart under the ball's weight and this holds them together
    pieces = [((-12.0, side * 11.5, joint + 6.4), (tie_x, 0.0, joint + 4.4), 3.4, 2.8, None) for side in (-1, 1)]
    bones.append(("tirante (tie behind the key)", "load path", "derive5 limb 9, its tallest part: joins the two hand-side roots across the key gap", pieces))
    pieces = []
    for place, side in zip(screws, (1, -1)):
        pieces.append(((19.5, side * 7.0, joint + 4.6), (place[0], place[1], joint + 4.2), 3.0, 2.8, 2.4))          # 3 o'clock root to this boss
        pieces.append(((place[0], place[1], joint + 4.2), (-4.0, side * 19.0, joint + 4.8), 2.8, 3.0, 2.6))        # boss to the hand-side root
    bones.append(("raggi (collar to bosses and roots)", "load path", "derive5 limb 9: each root to both screw bosses", pieces))
    pieces = [((PIVOT_X, side * 18.5, joint + 1.8), (-20.5, side * 20.0, joint + 2.4), 2.6, 3.0, 2.3) for side in (-1, 1)]
    bones.append(("briglie (key-anchor ties)", "load path", "derive5 limbs 6 and 7: each key anchor to its nearest root", pieces))
    pieces = [((-17.0, side * 24.0, joint + 3.6), (-20.0, side * 32.5, joint + 1.2), 3.6, 3.2, None) for side in (-1, 1)]
    bones.append(("speroni (root spurs over the legs)", "load path", "derive5-zampe top limbs 6 and 8: each hand-side root bears on the leg under it (the derivation lets the top lean on the bottom everywhere on the joint, so trust these less than the rest)", pieces))
    return bones


def bottom_limbs(gx, gy, gz, body_plan):
    """Legs, palm-rest docks and their struts as one field, filleted into the tray body (given as a plan outline)."""
    xs, ys = gx[:, 0, 0], gy[0, :, 0]
    height = PARTING_Z - DESK_Z
    crest = lambda point, radius, top: (point[0], point[1], DESK_Z + top - radius)           # bone axis whose top is `top` above the desk
    standing = lambda start, end, r0, r1, waist: swept_down(lambda z: bone(gx, gy, z, start, end, r0, r1, waist), gz, height)
    body = plan_distance(body_plan, xs, ys)[:, :, None] + 0 * gz
    field, members = body, None
    for root, foot in zip(LEG_ROOTS, FEET):
        leg = standing(crest(root, LEG_ROOT_RADIUS, height), crest(foot, LEG_FOOT_RADIUS, LEG_FOOT_HEIGHT), LEG_ROOT_RADIUS, LEG_FOOT_RADIUS, LEG_WAIST_RADIUS)
        field, members = smooth_min(field, leg, BOTTOM_BLEND), leg if members is None else np.minimum(members, leg)
    member("zampe (four legs)", "load path", "derive5-zampe bottom limbs 1, 2, 4, 5: tray wall to each splayed foot; the fall from joint to foot is formal (the derivation extrudes one plan)")
    near_dock, far_dock = PALM_DOCKS                              # 7 o'clock side, 5 o'clock side
    for path in ((far_dock, STRUT_BOW_FAR, FEET[1]), (far_dock, DOCK_TRAY_POINT), (near_dock, STRUT_BOW_NEAR, FEET[3])):
        tops = [LEG_FOOT_HEIGHT if point in FEET else STRUT_HEIGHT for point in path]
        for start, end, top0, top1 in zip(path[:-1], path[1:], tops[:-1], tops[1:]):
            strut = standing(crest(start, STRUT_RADIUS, top0), crest(end, STRUT_RADIUS, top1), STRUT_RADIUS, STRUT_RADIUS, None)
            field, members = smooth_min(field, strut, BOTTOM_BLEND), np.minimum(members, strut)
    member("puntoni (palm-rest dock struts)", "load path", "derive5-zampe bottom limbs 1, 3, 4: each dock to the nearest foot, the 5 o'clock dock also to the tray")
    for dock in PALM_DOCKS:
        post = np.hypot(gx - dock[0], gy - dock[1]) - DOCK_RADIUS
        field, members = smooth_min(field, post, 1.5), np.minimum(members, post)
    member("appoggi (palm-rest docks)", "functional", "required pads a palm rest bears on, flat at joint height")
    field = np.maximum(field, np.maximum(-(body + BODY_OVERLAP), members - (BOTTOM_BLEND + 1.0)))      # keep the limbs and their fillets; the tray body itself comes from make_bottom
    return field + LEG_DESK_CHAMFER * np.clip(1.0 - (gz - DESK_Z) / EDGE_STEP, 0.0, 1.0)      # the same drawn-in desk edge as the tray


def sample(field, xs0, ys0, zs0, gx, gy, gz):
    """Trilinear sample of a voxel field given its cell-centre axes; zero outside in plan, held constant below and above."""
    index = lambda g, axis: (g - axis[0]) / (axis[1] - axis[0])
    padded = np.pad(field, ((0, 0), (0, 0), (3, 3)), mode="edge")
    return ndi.map_coordinates(padded, [index(gx, xs0), index(gy, ys0), index(gz, zs0) + 3], order=1, mode="constant", cval=0.0)


def centroid(solid):
    mesh = solid.to_mesh()
    v, f = np.asarray(mesh.vert_properties[:, :3], np.float64), np.asarray(mesh.tri_verts)
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    signed = np.einsum("ij,ij->i", a, np.cross(b, c)) / 6.0
    return (signed[:, None] * (a + b + c) / 4.0).sum(0) / signed.sum()


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    stance = np.load(OUT5 + "/derive5-zampe.npz")                # the derivation these parts follow (VARIANT=zampe python3 -I derive5.py); check5.py measures how well
    print(NAME, "| step", STEP)
    zones = keep_outs()
    solids = required_solids(zones)
    cut = Manifold()
    for zone in zones.values():
        cut += zone
    required = Manifold()
    for solid in solids.values():
        required += solid
    pocket_plan, usb_plan, tray_outer = tray_plans()
    core = pocket_plan.offset(POCKET_WALL, JoinType.Round, 2.0, 64)                # the tray: board pocket and its wall

    # ---- top: one skin over the load paths
    low, gx, gy, gz = grid(40.0, 37.0, z_low=PARTING_Z - 2 * STEP, z_high=15.0, centre=(0.0, 0.0))
    tall = [piece.bounding_box() for piece in zones["board parts above the joint"].decompose()]
    tall = [b for b in tall if b[5] + BLISTER_ROOF > PARTING_Z + DECK and b[3] < 21.0 and np.hypot((b[0] + b[3]) / 2, (b[1] + b[4]) / 2) > 6.0 and (b[3] - b[0]) * (b[4] - b[1]) > 4.0]
    field = top_skin(low, gx, gy, gz, core.offset(-DECK_INSET, JoinType.Round, 2.0, 64), tall)
    field = np.maximum(field, BALL_RADIUS + ball_gap(gx, gy) - np.sqrt(gx ** 2 + gy ** 2 + (gz - BALL_CENTRE_Z) ** 2))
    skin = above_parting(solid_from_field(field, low))
    key_zone = zones["key and its gap"]
    for shift in ([KEY_SKIN_MARGIN, 0, 0], [-KEY_SKIN_MARGIN, 0, 0], [0, KEY_SKIN_MARGIN, 0], [0, -KEY_SKIN_MARGIN, 0]):
        skin -= key_zone.translate(shift)                        # the skin stands a little further off the key than the required solids must
    fixed = (skin + required) - cut
    pieces = sorted(fixed.decompose(), key=lambda piece: -piece.volume())
    print("   skin %.2f cm3 | required solids %.2f cm3, of them outside the skin %.3f cm3 | fixed top before the key: %d bodies, volumes %s mm3" % (skin.volume() / 1000, required.volume() / 1000, (required - skin).volume() / 1000, len(pieces), [round(p.volume(), 1) for p in pieces[:6]]))
    for name, solid in solids.items():
        print("   %-14s %7.0f mm3 | in the main body: %s" % (name, solid.volume(), "yes" if (solid ^ pieces[0]).volume() > 0.5 * solid.volume() else "NO"))

    # ---- bottom: tray, dock struts from the derivation, legs
    key, rooms, key_body = key_parts()
    footprint = pieces[0].slice(PARTING_Z + 0.05)
    outline = core + footprint.offset(0.8, JoinType.Round, 2.0, 32)       # the top never lands on air
    outline = outline.offset(1.0, JoinType.Round, 2.0, 32).offset(-1.0, JoinType.Round, 2.0, 32)
    relief_plan = key.slice(PARTING_Z + 0.05).offset(1.2, JoinType.Round, 2.0, 32) + key.slice(PARTING_Z + KEY_PAD + 0.1).offset(1.2, JoinType.Round, 2.0, 32) + rooms.project().offset(0.6, JoinType.Round, 2.0, 32)
    lip_plan = pieces[0].slice(PARTING_Z + LIP_UNDER).offset(-LIP_INSET, JoinType.Round, 2.0, 32) - relief_plan       # the locating lip runs only under plastic thick enough to take its groove
    bottom = make_bottom(outline, SWITCH_AZIMUTH, relief_plan, RELIEF, lip_plan, flare_scale=1.0)
    # the community tray's rim sits a little under the joint; bring it up flush wherever the top stands on it, so the screws do not bend the top
    landing = (footprint.offset(0.8, JoinType.Round, 2.0, 32) ^ outline.offset(-0.4, JoinType.Round, 2.0, 32)) - pocket_plan.offset(BOARD_EDGE_GAP, JoinType.Round, 2.0, 32) - usb_plan - relief_plan
    for place in screw_points():
        landing -= CrossSection.circle(1.3, 32).translate([place[0], place[1]])
    bottom += Manifold.extrude(landing, LANDING_DEPTH).translate([0, 0, PARTING_Z - LANDING_DEPTH])
    # desk edge: make_bottom steps the first millimetre in by 1 mm; fill that step as a 45 degree stair of whole layers
    for layer in range(1, int(round(EDGE_STEP / LAYER))):
        bottom += Manifold.extrude(outline.offset(-EDGE_STEP + layer * LAYER, JoinType.Round, 2.0, 32), LAYER).translate([0, 0, DESK_Z + layer * LAYER])
    # zampe, docks and struts
    low_b, bx, by, bz = grid(42.0, 44.0, z_low=DESK_Z - 2 * STEP, z_high=PARTING_Z + 2 * STEP, centre=(0.0, 0.0))
    bottom += solid_from_field(bottom_limbs(bx, by, bz, outline), low_b) ^ box(-BIG, BIG, -BIG, BIG, DESK_Z, PARTING_Z)
    bottom -= Manifold.extrude(relief_plan, 12.0).translate([0, 0, PARTING_Z - RELIEF])           # a leg root must not fill the room under the key and its webs
    for place in screw_points():
        bottom -= disc(2.6, DESK_Z - 1.0, DESK_Z + EDGE_STEP + 0.01, place[0], place[1])
    for fx, fy in FEET:
        bottom -= disc(FOOT_RADIUS, DESK_Z - 1.0, DESK_Z + FOOT_RECESS, fx, fy)
    bottom = biggest(bottom)
    print("   members:")
    for name, kind, note in MEMBERS:
        print("      %-36s %-10s %s" % (name, kind, note))

    # ---- seat the top on the bottom, add the key
    fixed = biggest(seat_on_bottom(pieces[0], bottom ^ box(-BIG, BIG, -BIG, BIG, PARTING_Z - 0.5, BIG)))       # only the bottom's joint face and lip matter to the top
    top = fixed + key
    bodies = sorted((piece.volume() for piece in top.decompose()), reverse=True)
    print("   top with key: bodies %d %s | key touches fixed plastic outside its webs: %.4f mm3 | key into bottom %.4f mm3 | fixed into bottom %.4f mm3" % (len(bodies), [round(v, 1) for v in bodies[:4]], (key_body ^ fixed).volume(), (key ^ bottom).volume(), (fixed ^ bottom).volume()))
    top = biggest(top)
    save(top, OUT_DIR + "/%s-top.stl" % NAME); save(bottom, OUT_DIR + "/%s-bottom.stl" % NAME)
    save(fixed, OUT_DIR + "/%s-fixed-only.stl" % NAME); save(key, OUT_DIR + "/%s-key-only.stl" % NAME)

    # ---- small prints: roller cartridge (print three) and one bearing node to try the fits
    plug, pin_z = cartridge()
    save(cartridge_for_printing(), OUT_DIR + "/%s-roller-cartridge.stl" % NAME)
    azimuth, elevation = BEARINGS[1]
    out = bearing_axes(azimuth, elevation)[0]
    spot = ball_centre() + out * (SEAT_DISTANCE + 2.0)
    test = biggest(fixed ^ Manifold.cylinder(60.0, NODE_RADIUS + 1.5, NODE_RADIUS + 1.5, 64).translate([spot[0], spot[1], PARTING_Z - 1.0]))
    save(test, OUT_DIR + "/%s-node-test-piece.stl" % NAME)

    # ---- mass, tipping, skating (calculated)
    grams = lambda solid, fill: solid.volume() / 1000 * PETG_DENSITY * fill
    report = {}
    for label, fill in (("as sliced before, %.0f %% of solid" % (100 * PRINT_FILL), PRINT_FILL), ("printed solid", 1.0)):
        m_top, m_bottom = grams(top, fill), grams(bottom, fill)
        total = m_top + m_bottom + BALL_MASS + BOARD_MASS + HARDWARE_MASS
        centre = (m_top * centroid(top) + m_bottom * centroid(bottom) + BALL_MASS * ball_centre() + (BOARD_MASS + HARDWARE_MASS) * np.array([5.0, 0.0, PARTING_Z])) / total
        weight = total / 1000 * 9.81
        feet = np.array(FEET)
        edge = lambda direction: float(np.max(feet @ direction) - centre[:2] @ direction)       # centre of mass to the tipping line
        click_height = PARTING_Z + 8.0 - DESK_Z
        swipe_height = BALL_CENTRE_Z + BALL_RADIUS - DESK_Z
        print("   %s: top %.0f g, bottom %.0f g, with ball %.0f g, board %.0f g, bearings and screws %.0f g (assumed): %.0f g, %.2f N | centre of mass (%.1f, %.1f), %.1f mm above the desk" % (label, m_top, m_bottom, BALL_MASS, BOARD_MASS, HARDWARE_MASS, total, weight, centre[0], centre[1], centre[2] - DESK_Z))
        for case, direction, force, height, extra in (("1 N click pushing toward 3 o'clock, %.0f mm up" % click_height, np.array([1.0, 0]), 1.0, click_height, 0.0), ("5 N pinch on the key alone", np.array([1.0, 0]), 5.0, click_height, 0.0), ("0.5 N swipe at the ball top toward 12 o'clock with 0.6 N finger weight", np.array([0, 1.0]), 0.5, swipe_height, 0.6), ("same toward 6 o'clock", np.array([0, -1.0]), 0.5, swipe_height, 0.6), ("same toward 3 o'clock", np.array([1.0, 0]), 0.5, swipe_height, 0.6), ("same toward 9 o'clock", np.array([-1.0, 0]), 0.5, swipe_height, 0.6)):
            arm = edge(direction) if extra == 0 else (weight * edge(direction) + extra * float(np.max(feet @ direction))) / (weight + extra)
            tip_force = (weight + extra) * arm / height
            print("      %-70s tips at %.2f N (%.1f x) | foot friction needed %.2f" % (case, tip_force, tip_force / force, force / (weight + extra)))
        grip_height = GRIP_DIMPLE_Z - DESK_Z
        couple = CLICK_PINCH * abs(grip_height - click_height)
        righting = weight * min(edge(np.array([1.0, 0])), edge(np.array([-1.0, 0])))
        print("      %.0f N pinch between the key (%.0f mm up) and the counter-grip (%.0f mm up): no net push on the feet; the couple %.0f N.mm against %.0f N.mm of weight (%.1f x)" % (CLICK_PINCH, click_height, grip_height, couple, righting, righting / couple))
        report[label] = dict(total_g=total, centre=centre.tolist())
    facts = dict(name=NAME, bearings=BEARINGS, pivot_x=PIVOT_X, pivot_z=PARTING_Z + WEB["thickness"] / 2, switch_arm=abs(-SWITCH_RADIUS - PIVOT_X), hinge_boxes=json.load(open(ROOT + "/variants/concepts3/vite-m3/facts.json"))["hinge_boxes"], feet=FEET, top_cm3=top.volume() / 1000, bottom_cm3=bottom.volume() / 1000, mass=report, step=STEP, volume_fraction=float(stance["volume_fraction"]), filter_radius_voxels=float(stance["filter_radius"]), members=MEMBERS)
    json.dump(facts, open(OUT_DIR + "/facts.json", "w"), indent=1)


if __name__ == "__main__":
    main()
