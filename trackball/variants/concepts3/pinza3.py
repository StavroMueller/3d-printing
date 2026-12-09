import os, sys, json, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common3 import *

VERSIONS = {
    "lamina": dict(key_half=17.0, chord_gap=1.0, key_top=None, pivot_x=-29.6, hinge="torsion", width=6 * LINE, thickness=0.4, free=5.0, pad=1.5, screw=False),
    "tirante": dict(key_half=16.0, chord_gap=1.2, key_top=7.4, pivot_x=-28.5, hinge="tension", width=4 * LINE, thickness=0.6, free=7.0, pad=2.3, screw=False),
    "vite": dict(key_half=12.0, chord_gap=1.1, key_top=None, pivot_x=-29.7, hinge="torsion", width=6 * LINE, thickness=0.6, free=4.0, pad=2.2, screw=True),
    "vite-m3": dict(key_half=12.0, chord_gap=1.1, key_top=None, pivot_x=-29.7, hinge="torsion", width=6 * LINE, thickness=0.6, free=4.0, pad=2.2, screw=True, pilot_radius=1.25, well_radius=3.3),
}
NAME = sys.argv[1]
V = VERSIONS[NAME]
BUDS = [clock(3), clock(7), clock(11)]
SWITCH_AZIMUTH = clock(9)
INNER_APOTHEM, CORNER_RADIUS = 11.0, 23.0
LEAN = np.tan(np.radians(14.0))
TOP_Z, EDGE_BLEND, BUD_BLEND = 12.0, 5.0, 4.0
CHORD_X, NOSE_X, NOSE_HALF, GAP = -19.9, -17.3, 8.6, 1.0
LIP_Z = 5.5
SCOOP_RADIUS, SCOOP_DEPTH, SCOOP_Z = 30.0, 1.6, 6.0
RELIEF = 1.0
KEY_HALF, CHORD_GAP, PIVOT_X = V["key_half"], V["chord_gap"], V["pivot_x"]

out_dir = OUT + "/" + NAME
os.makedirs(out_dir, exist_ok=True)
low, gx, gy, gz = grid(50.0, 46.0, centre=(4.0, 0.0))
corners = [unit(azimuth) * 2 * INNER_APOTHEM for azimuth in (0.0, 120.0, 240.0)]
px, py = gx[:, :, 0], gy[:, :, 0]
edge_distance, inside_value = np.full(px.shape, np.inf), np.full(px.shape, -np.inf)
for index in range(3):
    start, end = corners[index], corners[(index + 1) % 3]
    along = end - start
    reach = np.clip(((px - start[0]) * along[0] + (py - start[1]) * along[1]) / (along @ along), 0, 1)
    edge_distance = np.minimum(edge_distance, np.hypot(px - start[0] - reach * along[0], py - start[1] - reach * along[1]))
    normal = np.array([along[1], -along[0]]) / np.linalg.norm(along)
    inside_value = np.maximum(inside_value, (px - start[0]) * normal[0] + (py - start[1]) * normal[1])
triangle = np.where(inside_value < 0, inside_value, edge_distance)[:, :, None] - CORNER_RADIUS
body = smooth_max(triangle + (gz - PARTING_Z) * LEAN, gz - TOP_Z, EDGE_BLEND)
for azimuth in BUDS:
    body = smooth_min(body, bud_field(gx, gy, gz, azimuth, swept=False), BUD_BLEND)

face_x_at_scoop = -(INNER_APOTHEM + CORNER_RADIUS) + (SCOOP_Z - PARTING_Z) * LEAN
face_normal = np.array([-1.0, 0.0, LEAN]) / np.hypot(1.0, LEAN)
scoop_centre = np.array([face_x_at_scoop, 0.0, SCOOP_Z]) + face_normal * (SCOOP_RADIUS - SCOOP_DEPTH)
scoop = np.sqrt((gx - scoop_centre[0]) ** 2 + (gy - scoop_centre[1]) ** 2 + (gz - scoop_centre[2]) ** 2) - SCOOP_RADIUS
slab = np.maximum(gx - CHORD_X, np.abs(gy) - KEY_HALF)
nose = np.maximum(gx - NOSE_X, np.abs(gy) - NOSE_HALF)
if V["key_top"] is not None:
    slab = np.maximum(slab, gz - V["key_top"]); nose = np.maximum(nose, gz - V["key_top"])
zone = np.minimum(slab, nose)
zone_grown = np.minimum(np.maximum(gx - CHORD_X - CHORD_GAP, np.abs(gy) - KEY_HALF - GAP), np.maximum(gx - NOSE_X - CHORD_GAP, np.abs(gy) - NOSE_HALF - GAP))
key_field = np.maximum(smooth_max(body, zone, 0.8), -scoop)
fixed_field = smooth_max(body, -zone_grown, 0.8)

print(NAME, "| step", STEP)
whole_body = above_parting(solid_from_field(body, low))
fixed = above_parting(solid_from_field(fixed_field, low))
key = above_parting(solid_from_field(key_field, low))
open_air, walls = ball_and_bearings(BUDS)
voids, old_room = board_voids(SWITCH_AZIMUTH)
pocket = switch_pocket(SWITCH_AZIMUTH, V["pad"])
lip_notch = box(-60.0, NOSE_X + CHORD_GAP + 1.5, -(NOSE_HALF + GAP), NOSE_HALF + GAP, LIP_Z, 40.0)
fixed = fixed - open_air - voids - lip_notch
key = key - open_air - pocket
print("   board voids inside the key: %.2f mm3 (0 means the key stands only where the Ploopy top has plastic)" % (key ^ voids).volume())
fixed = screw_pilots(fixed, SWITCH_AZIMUTH)

hinge_boxes, strips, rooms, extra_key = [], Manifold(), Manifold(), Manifold()
half_room = V["width"] / 2 + 1.0
if V["hinge"] == "torsion":
    for side in (-1, 1):
        strip, room = flexure((PIVOT_X, side * (KEY_HALF + V["free"])), (0, -side), V["free"], V["width"], V["thickness"])
        strips += strip; rooms += room
        hinge_boxes.append([PIVOT_X - V["width"] / 2 - 0.3, PIVOT_X + V["width"] / 2 + 0.3, min(side * (KEY_HALF - 2.0), side * (KEY_HALF + V["free"] + 2.0)), max(side * (KEY_HALF - 2.0), side * (KEY_HALF + V["free"] + 2.0))])
    pivot_z = PARTING_Z + V["thickness"] / 2
else:
    leaf_y = KEY_HALF + 1.0 + V["width"] / 2
    anchor_x = PIVOT_X - V["free"] / 2
    ear_x0, ear_x1, ear_top = anchor_x + V["free"], anchor_x + V["free"] + 2.8, 2.4
    for side in (-1, 1):
        strip, room = flexure((anchor_x, side * leaf_y), (1, 0), V["free"], V["width"], V["thickness"])
        y_low, y_high = sorted((side * (KEY_HALF - 0.5), side * (leaf_y + V["width"] / 2)))
        extra_key += box(ear_x0, ear_x1, y_low, y_high, PARTING_Z, PARTING_Z + ear_top)
        y_low, y_high = sorted((side * (KEY_HALF + 0.2), side * (leaf_y + V["width"] / 2 + 1.0)))
        rooms += room + roofed_room(ear_x0 - 1.0, ear_x1 + 1.0, y_low, y_high, ear_top + 0.6)
        strips += strip
        hinge_boxes.append([anchor_x - 2.0, ear_x0 + 0.05, min(side * (leaf_y - V["width"] / 2 - 0.3), side * (leaf_y + V["width"] / 2 + 0.3)), max(side * (leaf_y - V["width"] / 2 - 0.3), side * (leaf_y + V["width"] / 2 + 0.3))])
    pivot_z = PARTING_Z + V["thickness"] / 2
fixed -= rooms
key = (key - rooms) + (extra_key ^ whole_body)
if V["screw"]:
    spot = unit(SWITCH_AZIMUTH) * SWITCH_RADIUS
    pilot_radius, well_radius = V.get("pilot_radius", 0.85), V.get("well_radius", 2.1)
    key -= disc(pilot_radius, PARTING_Z - 1.0, PARTING_Z + 6.5, spot[0], spot[1]) + disc(well_radius, PARTING_Z + 6.5, 40.0, spot[0], spot[1]) + box(CHORD_X, 0.0, -(NOSE_HALF + 0.5), NOSE_HALF + 0.5, 8.0, 40.0)
    if well_radius > 2.1:
        key -= box(CHORD_X - 0.01, 0.0, -well_radius, well_radius, PARTING_Z + 6.5, 40.0)

outline = whole_body.slice(PARTING_Z + 0.05)
relief_plan = (key.slice(PARTING_Z + 0.05) + key.slice(PARTING_Z + V["pad"] + 0.1)).offset(1.2, JoinType.Round, 2.0, 32) + (strips + rooms).project().offset(0.6, JoinType.Round, 2.0, 32)
lip_plan = fixed.slice(PARTING_Z + 0.05).offset(-1.5, JoinType.Round, 2.0, 32) - relief_plan
bottom = make_bottom(outline, SWITCH_AZIMUTH, relief_plan, RELIEF, lip_plan, flare_scale=0.94)
fixed = biggest(seat_on_bottom(fixed, bottom))
key = biggest(seat_on_bottom(key, bottom))
strips = seat_on_bottom(strips, bottom)
switch_arm = abs(-SWITCH_RADIUS - PIVOT_X)
top = report(NAME, fixed, key, strips, bottom, walls, SWITCH_AZIMUTH, (PIVOT_X, 0.0, pivot_z), (0.0, 1.0), switch_arm, 1.0)
cells = (key_field < 0) & (gz > PARTING_Z)
mass = key.volume() / 1000 * PETG_DENSITY * PRINT_FILL
felt = mass * float(np.mean((gx[cells] - PIVOT_X) ** 2 + (gz[cells] - pivot_z) ** 2)) / 10.0**2
kb = key.bounding_box()
print("   key %.1f mm thick at the foot, %.1f long, %.1f tall | %.2f g at %.0f %% fill, %.2f g solid | feels like %.2f g at a thumb 10 mm above the pivot" % (kb[3] - kb[0], kb[4] - kb[1], kb[5] - kb[2], mass, 100 * PRINT_FILL, mass / PRINT_FILL, felt))
overlap_report(fixed, key, strips, bottom)
save(top, out_dir + "/%s-top.stl" % NAME); save(bottom, out_dir + "/%s-bottom.stl" % NAME)
save(key + strips, out_dir + "/%s-key-only.stl" % NAME); save(fixed, out_dir + "/%s-fixed-only.stl" % NAME)
facts = dict(V, name=NAME, pivot_x=PIVOT_X, pivot_z=pivot_z, switch_arm=switch_arm, hinge_boxes=hinge_boxes, key_mass=mass, felt_mass=felt, chord_x=CHORD_X, nose_x=NOSE_X, face_foot_x=-(INNER_APOTHEM + CORNER_RADIUS), lean=LEAN, top_z=TOP_Z)
json.dump(facts, open(out_dir + "/facts.json", "w"), indent=1)
