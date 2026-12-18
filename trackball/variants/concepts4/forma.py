import os, sys, json, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common4 import *

FORMS = {
    "trifoglio": dict(apothem=8.0, radius=26.0, waist=26.5, tuck_radius=30.0, tuck_blend=6.0, deck=12.0, edge=5.0, lean_deg=14.0, flare=0.97, plinth=0.0, feet=[(33.0, 0.0), (-2.0, 27.0), (-2.0, -27.0), (-21.0, 25.0), (-21.0, -25.0), (-28.5, 0.0)]),
    "corona": dict(apothem=9.0, radius=25.0, waist=30.0, tuck_radius=45.0, tuck_blend=6.0, deck=3.6, edge=3.0, lean_deg=14.0, flare=0.98, plinth=0.0, feet=[(34.0, 0.0), (-2.0, 28.0), (-2.0, -28.0), (-21.0, 26.0), (-21.0, -26.0), (-28.5, 0.0)]),
    "ripido": dict(apothem=8.0, radius=26.0, waist=26.5, tuck_radius=30.0, tuck_blend=6.0, deck=12.0, edge=5.0, lean_deg=14.0, flare=0.97, plinth=0.0, feet=[(33.0, 0.0), (-2.0, 27.0), (-2.0, -27.0), (-21.0, 25.0), (-21.0, -25.0), (-28.5, 0.0)], bearings=[(0.0, 30.0), (-114.0, 36.0), (114.0, 36.0)], collar_skin=1.3, collar_radius=27.0, collar_lean_deg=30.0, collar_rim=2.5, collar_blend=4.0),
    "sospeso": dict(apothem=8.0, radius=26.0, waist=29.0, tuck_radius=40.0, tuck_blend=6.0, deck=12.0, edge=8.0, lean_deg=14.0, flare=1.06, plinth=3.5, feet=[(29.0, 0.0), (-3.0, 24.0), (-3.0, -24.0), (-18.0, 22.0), (-18.0, -22.0), (-23.0, 0.0)]),
}
NAME = sys.argv[1]
FORM = FORMS[NAME]
V = dict(key_half=12.0, chord_gap=1.1, key_top=None, pivot_x=-29.7, hinge="torsion", width=6 * LINE, thickness=0.6, free=4.0, pad=2.2, screw=True, pilot_radius=1.25, well_radius=3.3)
BUDS = [clock(3), clock(7), clock(11)]
BEARINGS = [bearing(entry) for entry in FORM.get("bearings", BUDS)]
SWITCH_AZIMUTH = clock(9)
INNER_APOTHEM, CORNER_RADIUS = 11.0, 23.0
LEAN = np.tan(np.radians(14.0))
TOP_Z, EDGE_BLEND, BUD_BLEND = 12.0, 5.0, 4.0
CHORD_X, NOSE_X, NOSE_HALF, GAP = -19.9, -17.3, 8.6, 1.0
LIP_Z = 5.5
SCOOP_RADIUS, SCOOP_DEPTH, SCOOP_Z = 30.0, 1.6, 6.0
RELIEF = 1.0
NOTCH_RISE = 8.0
KEY_BLOCK_HALF, KEY_BLOCK_BACK = 20.5, -15.0
FOOT_RADIUS, FOOT_RECESS = 4.3, 1.0
CLAMPS = [(30.0, 11.5), (30.0, -11.5), (-24.0, 18.0), (-24.0, -18.0)]      # extra screws: either side of the cable, either side of the key
KEY_HALF, CHORD_GAP, PIVOT_X = V["key_half"], V["chord_gap"], V["pivot_x"]


def triangle_field(px, py, apothem, radius):
    corners = [unit(azimuth) * 2 * apothem for azimuth in (0.0, 120.0, 240.0)]
    edge_distance, inside_value = np.full(px.shape, np.inf), np.full(px.shape, -np.inf)
    for index in range(3):
        start, end = corners[index], corners[(index + 1) % 3]
        along = end - start
        reach = np.clip(((px - start[0]) * along[0] + (py - start[1]) * along[1]) / (along @ along), 0, 1)
        edge_distance = np.minimum(edge_distance, np.hypot(px - start[0] - reach * along[0], py - start[1] - reach * along[1]))
        normal = np.array([along[1], -along[0]]) / np.linalg.norm(along)
        inside_value = np.maximum(inside_value, (px - start[0]) * normal[0] + (py - start[1]) * normal[1])
    return np.where(inside_value < 0, inside_value, edge_distance) - radius


def cradle_pole(bearings):
    toward_bearing = np.array([[np.cos(np.radians(e)) * np.cos(np.radians(a)), np.cos(np.radians(e)) * np.sin(np.radians(a)), -np.sin(np.radians(e))] for a, e in bearings])
    pole = np.cross(toward_bearing[1] - toward_bearing[0], toward_bearing[2] - toward_bearing[0])
    pole *= np.sign(pole[2]) / np.linalg.norm(pole)
    return pole, float(np.arcsin(-toward_bearing[0] @ pole))


def collar_field(gx, gy, gz, bearings, skin, radius, lean_deg, rim):
    pole, elevation = cradle_pole(bearings)
    pocket_top = -(SEAT_DISTANCE - FLANGE_BORE_DEPTH) * np.sin(elevation) + FLANGE_BORE_RADIUS * np.cos(elevation)
    rz = gz - BALL_CENTRE_Z
    up_pole = gx * pole[0] + gy * pole[1] + rz * pole[2]
    from_pole = np.sqrt(np.maximum(gx**2 + gy**2 + rz**2 - up_pole**2, 0.0))
    below_rim = pocket_top + skin - up_pole
    lean = np.radians(lean_deg)
    flank = (from_pole - radius - below_rim * np.tan(lean)) * np.cos(lean)
    return smooth_max(flank, -below_rim, rim)


out_dir = OUT + "/" + NAME
os.makedirs(out_dir, exist_ok=True)
low, gx, gy, gz = grid(50.0, 46.0, centre=(4.0, 0.0))
px, py = gx[:, :, 0], gy[:, :, 0]
base_plan = triangle_field(px, py, INNER_APOTHEM, CORNER_RADIUS)[:, :, None]
base_body = smooth_max(base_plan + (gz - PARTING_Z) * LEAN, gz - TOP_Z, EDGE_BLEND)
for azimuth in BUDS:
    base_body = smooth_min(base_body, bud_field(gx, gy, gz, azimuth, swept=False), BUD_BLEND)

plan = triangle_field(px, py, FORM["apothem"], FORM["radius"])
for azimuth in (60.0, -60.0):
    centre = unit(azimuth) * (FORM["waist"] + FORM["tuck_radius"])
    plan = smooth_max(plan, FORM["tuck_radius"] - np.hypot(px - centre[0], py - centre[1]), FORM["tuck_blend"])
plan = plan[:, :, None]
leaning_side = plan + (gz - PARTING_Z) * np.tan(np.radians(FORM["lean_deg"]))
if "collar_radius" in FORM:
    collar = collar_field(gx, gy, gz, BEARINGS, FORM["collar_skin"], FORM["collar_radius"], FORM["collar_lean_deg"], FORM["collar_rim"])
    form = smooth_max(leaning_side, smooth_min(gz - FORM["deck"], collar, FORM["collar_blend"]), FORM["edge"])
else:
    form = smooth_max(leaning_side, gz - FORM["deck"], FORM["edge"])
    for azimuth, elevation in BEARINGS:
        form = smooth_min(form, bud_field(gx, gy, gz, azimuth, swept=False, elevation_deg=elevation), BUD_BLEND)
key_block = np.maximum(base_body, np.maximum(np.abs(gy) - KEY_BLOCK_HALF, gx - KEY_BLOCK_BACK))
body = smooth_min(form, key_block, 3.0)

face_x_at_scoop = -(INNER_APOTHEM + CORNER_RADIUS) + (SCOOP_Z - PARTING_Z) * LEAN
face_normal = np.array([-1.0, 0.0, LEAN]) / np.hypot(1.0, LEAN)
scoop_centre = np.array([face_x_at_scoop, 0.0, SCOOP_Z]) + face_normal * (SCOOP_RADIUS - SCOOP_DEPTH)
scoop = np.sqrt((gx - scoop_centre[0]) ** 2 + (gy - scoop_centre[1]) ** 2 + (gz - scoop_centre[2]) ** 2) - SCOOP_RADIUS
slab = np.maximum(gx - CHORD_X, np.abs(gy) - KEY_HALF)
nose = np.maximum(gx - NOSE_X, np.abs(gy) - NOSE_HALF)
zone = np.minimum(slab, nose)
zone_grown = np.minimum(np.maximum(gx - CHORD_X - CHORD_GAP, np.abs(gy) - KEY_HALF - GAP), np.maximum(gx - NOSE_X - CHORD_GAP, np.abs(gy) - NOSE_HALF - GAP))
key_field = np.maximum(smooth_max(base_body, zone, 0.8), -scoop)
fixed_field = smooth_max(body, -zone_grown, 0.8)

print(NAME, "| step", STEP)
whole_body = above_parting(solid_from_field(body, low))
fixed = above_parting(solid_from_field(fixed_field, low))
key = above_parting(solid_from_field(key_field, low))
open_air, walls = ball_and_bearings(BEARINGS)
voids, old_room = board_voids(SWITCH_AZIMUTH)
pocket = switch_pocket(SWITCH_AZIMUTH, V["pad"])
lip_notch = box(-60.0, NOSE_X + CHORD_GAP + 1.5, -(NOSE_HALF + GAP), NOSE_HALF + GAP, LIP_Z, 40.0)
fixed = fixed - open_air - voids - lip_notch
if "collar_radius" in FORM:
    for azimuth, elevation in BEARINGS:
        way_in = along_bearing_axis(axis_cylinder(CLEARANCE_BORE_RADIUS, 2.0, SEAT_DISTANCE - FLANGE_BORE_DEPTH), azimuth, elevation)
        fixed -= Manifold.batch_hull([way_in, way_in.translate([0, 0, NOTCH_RISE])])
key = key - open_air - pocket
print("   board voids inside the key: %.2f mm3" % (key ^ voids).volume())
fixed = screw_pilots(fixed, SWITCH_AZIMUTH)

hinge_boxes, strips, rooms = [], Manifold(), Manifold()
for side in (-1, 1):
    strip, room = flexure((PIVOT_X, side * (KEY_HALF + V["free"])), (0, -side), V["free"], V["width"], V["thickness"])
    strips += strip; rooms += room
    hinge_boxes.append([PIVOT_X - V["width"] / 2 - 0.3, PIVOT_X + V["width"] / 2 + 0.3, min(side * (KEY_HALF - 2.0), side * (KEY_HALF + V["free"] + 2.0)), max(side * (KEY_HALF - 2.0), side * (KEY_HALF + V["free"] + 2.0))])
pivot_z = PARTING_Z + V["thickness"] / 2
fixed -= rooms
key = key - rooms
spot = unit(SWITCH_AZIMUTH) * SWITCH_RADIUS
pilot_radius, well_radius = V["pilot_radius"], V["well_radius"]
key -= disc(pilot_radius, PARTING_Z - 1.0, PARTING_Z + 6.5, spot[0], spot[1]) + disc(well_radius, PARTING_Z + 6.5, 40.0, spot[0], spot[1]) + box(CHORD_X, 0.0, -(NOSE_HALF + 0.5), NOSE_HALF + 0.5, 8.0, 40.0)
key -= box(CHORD_X - 0.01, 0.0, -well_radius, well_radius, PARTING_Z + 6.5, 40.0)

top_outline = whole_body.slice(PARTING_Z + 0.05)
outline = top_outline.offset(-FORM["plinth"], JoinType.Round, 2.0, 64) if FORM["plinth"] > 0 else top_outline
relief_plan = (key.slice(PARTING_Z + 0.05) + key.slice(PARTING_Z + V["pad"] + 0.1)).offset(1.2, JoinType.Round, 2.0, 32) + (strips + rooms).project().offset(0.6, JoinType.Round, 2.0, 32)
lip_plan = fixed.slice(PARTING_Z + 0.05).offset(-1.5, JoinType.Round, 2.0, 32) - relief_plan
bottom = make_bottom(outline, SWITCH_AZIMUTH, relief_plan, RELIEF, lip_plan, flare_scale=FORM["flare"], tight_joint=True)
for foot in FORM["feet"]:
    bottom -= disc(FOOT_RADIUS, DESK_Z - 1.0, DESK_Z + FOOT_RECESS, foot[0], foot[1])
    column = bottom ^ disc(FOOT_RADIUS, DESK_Z, DESK_Z + 3.0, foot[0], foot[1])
    print("   foot recess at (%.1f, %.1f): plastic left over it in the next 2 mm %.0f %% | inside the foot outline by %.1f mm" % (foot[0], foot[1], 100 * column.volume() / (np.pi * FOOT_RADIUS**2 * 2.0), -float(np.min([np.hypot(*(np.asarray(polygon) - np.asarray(foot)).T).min() for polygon in bottom.slice(DESK_Z + 0.5).to_polygons() if signed_area(np.asarray(polygon)) > 100])) + 0.0))
fixed = fixed - lip_groove(lip_footprint(outline, lip_plan, SWITCH_AZIMUTH)) - seam_chamfer(outline)
fixed, bottom = clamp_screws(fixed, bottom, CLAMPS)
bottom = biggest(bottom)
fixed = biggest(fixed)
key = biggest(seat_on_bottom(key, bottom))
strips = seat_on_bottom(strips, bottom)
switch_arm = abs(-SWITCH_RADIUS - PIVOT_X)
top = report(NAME, fixed, key, strips, bottom, walls, SWITCH_AZIMUTH, (PIVOT_X, 0.0, pivot_z), (0.0, 1.0), switch_arm, 1.0)
overlap_report(fixed, key, strips, bottom)
save(top, out_dir + "/%s-top.stl" % NAME); save(bottom, out_dir + "/%s-bottom.stl" % NAME)
save(key + strips, out_dir + "/%s-key-only.stl" % NAME); save(fixed, out_dir + "/%s-fixed-only.stl" % NAME)

BASE = ROOT + "/variants/concepts3/vite-m3/vite-m3"
base_key, base_bottom, base_top = load(BASE + "-key-only.stl"), load(BASE + "-bottom.stl"), load(BASE + "-top.stl")
mine = key + strips
print("   identity, key and webs: only in mine %.4f mm3 | only in base %.4f mm3 | shared %.1f mm3" % ((mine - base_key).volume(), (base_key - mine).volume(), (mine ^ base_key).volume()))
base_inside = base_top.slice(PARTING_Z + 0.05).offset(-2.6, JoinType.Round, 2.0, 64)
my_inside = outline.offset(-2.6, JoinType.Round, 2.0, 64)
foot_inside = CrossSection([polygon for polygon in bottom.slice(DESK_Z + 1.2).to_polygons() if signed_area(np.asarray(polygon)) > 100]).offset(-3.0, JoinType.Round, 2.0, 64)
region = Manifold.extrude(base_inside ^ outline.offset(-3.0, JoinType.Round, 2.0, 64) ^ foot_inside, PARTING_Z - DESK_Z - FOOT_RECESS - 0.02).translate([0, 0, DESK_Z + FOOT_RECESS + 0.01])
print("   identity, bottom inside both wall lines (3.0 mm in from my outline and my foot, 2.6 mm in from the base outline, from above the foot recesses to the joint): only in mine %.4f mm3 | only in base %.4f mm3" % (((bottom ^ region) - base_bottom).volume(), ((base_bottom ^ region) - bottom).volume()))
tray_zone = on_board(box(-27.0, 27.0, -32.0, 30.0, -30.0, 30.0), SWITCH_AZIMUTH, 0.0) ^ Manifold.extrude(base_inside, PARTING_Z - DESK_Z).translate([0, 0, DESK_Z])
base_hollows = tray_zone - base_bottom
print("   base bottom hollows inside the tray footprint: %.1f mm3, of which outside my wall line %.1f mm3 (these are filled solid in mine)" % (base_hollows.volume(), (base_hollows - Manifold.extrude(my_inside, 60.0).translate([0, 0, -30.0])).volume()))
print("   volumes: top %.1f cm3 (base %.1f, %+.0f %%) | bottom %.1f cm3 (base %.1f, %+.0f %%) | both %.1f cm3 (base %.1f, %+.0f %%)" % (top.volume() / 1000, base_top.volume() / 1000, 100 * (top.volume() / base_top.volume() - 1), bottom.volume() / 1000, base_bottom.volume() / 1000, 100 * (bottom.volume() / base_bottom.volume() - 1), (top.volume() + bottom.volume()) / 1000, (base_top.volume() + base_bottom.volume()) / 1000, 100 * ((top.volume() + bottom.volume()) / (base_top.volume() + base_bottom.volume()) - 1)))


def centroid(solid):
    mesh = solid.to_mesh()
    vertices, faces = np.asarray(mesh.vert_properties[:, :3], np.float64), np.asarray(mesh.tri_verts)
    first, second, third = vertices[faces[:, 0]], vertices[faces[:, 1]], vertices[faces[:, 2]]
    signed = np.einsum("ij,ij->i", first, np.cross(second, third)) / 6.0
    return (signed[:, None] * (first + second + third) / 4.0).sum(0) / signed.sum()


EFFECTIVE_DENSITY = 80.0 / ((base_top.volume() + base_bottom.volume()) / 1000)
BALL_MASS, BOARD_MASS = 50.0, 20.0
print_mass = EFFECTIVE_DENSITY * (top.volume() + bottom.volume()) / 1000
total = print_mass + BALL_MASS + BOARD_MASS
centre = (EFFECTIVE_DENSITY * top.volume() / 1000 * centroid(top) + EFFECTIVE_DENSITY * bottom.volume() / 1000 * centroid(bottom) + BALL_MASS * np.array([0, 0, BALL_CENTRE_Z]) + BOARD_MASS * np.array([7.0, 0.0, PARTING_Z])) / total
weight = total / 1000 * 9.81
print("   mass: prints %.0f g at %.3f g/cm3 (set so the base comes to 150 g with a 50 g ball and 20 g of board, bearings and screws, all three assumed) | total %.0f g, weight %.2f N | centre of mass x %.1f, y %.1f, %.1f mm above the desk" % (print_mass, EFFECTIVE_DENSITY, total, weight, centre[0], centre[1], centre[2] - DESK_Z))
feet = np.asarray(FORM["feet"])
order = np.argsort(np.arctan2(feet[:, 1] - feet[:, 1].mean(), feet[:, 0] - feet[:, 0].mean()))
ring = feet[order]


def margin(point):
    worst = np.inf
    for index in range(len(ring)):
        start, end = ring[index], ring[(index + 1) % len(ring)]
        along = (end - start) / np.linalg.norm(end - start)
        worst = min(worst, along[0] * (point[1] - start[1]) - along[1] * (point[0] - start[0]))
    return worst


print("   feet (8 mm round, 1.5 mm thick assumed, in 8.6 mm recesses 1.0 mm deep): %s | centre of mass sits %.1f mm inside the nearest edge of the foot polygon" % (np.round(ring, 1).tolist(), margin(centre[:2])))
for height, force in ((7.0, 1.01), (10.0, 0.70)):
    face_x = -34.0 + height * LEAN
    lever = PARTING_Z + height - DESK_Z
    for tilt in (0.0, 45.0):
        cos, sin = np.cos(np.radians(tilt)), np.sin(np.radians(tilt))
        click = force if tilt == 0 else force * (1.66 / 1.01 if height == 7.0 else 0.98 / 0.70)
        tipping = None
        for trial in np.arange(0.1, 60.0, 0.1):
            vertical = weight + trial * sin
            point = np.array([(weight * centre[0] + trial * sin * face_x + trial * cos * lever) / vertical, weight * centre[1] / vertical])
            if margin(point) < 0:
                tipping = trial; break
        print("   thumb %2.0f mm up the face, %2.0f deg down, click %.2f N: friction needed %.2f | tips at %s" % (height, tilt, click, click * cos / (weight + click * sin), ("%.1f N, %.1f times the click" % (tipping, tipping / click)) if tipping else "more than 60 N"))
rim = np.vstack([np.asarray(polygon) for polygon in whole_body.slice(PARTING_Z + 6.0).to_polygons()])
near_axis = rim[np.abs(rim[:, 0]) < 1.0]
rim_six = np.array([0.0, near_axis[:, 1].min() + 3.0])
for label, spot in (("hand pressing straight down 3 mm inside the body edge at 6 o'clock", rim_six), ("pressing straight down on the key top edge", np.array([-30.0, 0.0])), ("finger pressing down on the 3 o'clock knuckle", np.array([36.0, 0.0]))):
    tipping = None
    for trial in np.arange(0.1, 80.0, 0.1):
        point = (weight * centre[:2] + trial * spot) / (weight + trial)
        if margin(point) < 0:
            tipping = trial; break
    print("   %s at (%.0f, %.0f): %s" % (label, spot[0], spot[1], ("tips at %.1f N" % tipping) if tipping else "never tips (the point is inside the feet)"))
facts = dict(V, name=NAME, pivot_x=PIVOT_X, pivot_z=pivot_z, switch_arm=switch_arm, hinge_boxes=hinge_boxes, form=FORM, bearings=BEARINGS, total_mass=total, top_cm3=top.volume() / 1000, bottom_cm3=bottom.volume() / 1000)
json.dump(facts, open(out_dir + "/facts.json", "w"), indent=1)
