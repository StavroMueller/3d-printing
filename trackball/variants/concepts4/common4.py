import os, numpy as np, trimesh, manifold3d as m3
from manifold3d import Manifold, CrossSection, JoinType
from skimage import measure

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
UPLOADS = ROOT + "/inputs"
NANO_TOP = UPLOADS + "/nano2-40mm-btu-big-button-torus.stl"
NANO_TRAY = UPLOADS + "/nano2-40mm-btu-bottom.stl"
OUT = ROOT + "/variants/concepts4"

DESK_Z, PARTING_Z = -14.23, -4.6
BALL_RADIUS, BALL_CENTRE_Z = 19.05, -4.6 + 4.83 + 19.05
BOWL_CLEARANCE = 1.0
SEAT_DISTANCE = BALL_RADIUS + 5.0
BODY_HOLE_RADIUS, BODY_HOLE_DEPTH = 6.45, 6.6
FLANGE_BORE_RADIUS, FLANGE_BORE_DEPTH = 8.56, 1.6
CLEARANCE_BORE_RADIUS = 8.75
BOSS_FLOOR = 1.8
SWITCH_RADIUS = 21.4
SWITCH_TOP = 1.7
TRAY_SHIFT = PARTING_Z - 5.55
FIT = 0.45
PILOT_RADIUS = 1.0
SCREWS_ON_BOARD = [(-18.0, 5.0), (16.0, 5.0)]
STRIP_THICKNESS, STRIP_WIDTH, STRIP_AIR, STRIP_SLOT = 0.6, 2.4, 0.4, 1.0
PETG_DENSITY = 1.27
PRINT_FILL = 0.45
BIG = 300.0
LIP_INSET, LIP_BASE_WIDTH, LIP_TOP_WIDTH, LIP_HEIGHT = 3.2, 1.8, 1.0, 1.2    # tight joint: lip centre line inside the outline, and its tapered section
LIP_CLEARANCE, LIP_HEADROOM = 0.2, 0.4                                       # air beside the seated lip and above it, so the joint faces meet first
GROOVE_LEAD_IN, GROOVE_LEAD_IN_HEIGHT = 0.3, 0.4                             # the groove mouth is this much wider at the bed face
LIP_SHORTEST = 4.0                                                           # lip pieces with less plan area than this (mm2) are dropped
REVEAL_DEPTH, REVEAL_HEIGHT = 0.5, 0.6                                       # shadow groove round the seam, cut in the bottom
SEAM_CHAMFER = 0.3                                                           # on the top's bed edge, above the shadow groove
CLAMP_PILOT_RADIUS, CLAMP_PILOT_DEPTH = 1.25, 7.0                            # M3 x 6 or x 8 driven into the top, the key screw's pilot
CLAMP_SHANK_RADIUS, CLAMP_HEAD_RADIUS, CLAMP_UNDER_HEAD = 1.7, 3.1, 2.0      # through the bottom: clearance hole, counterbore, plastic under the head
CLAMP_WALL = 1.6
TAPER_STEPS = 12
STEP = float(os.environ.get("STEP", "0.5"))
BEARING_ELEVATION_DEG = 30.0


def clock(hour):
    return 90.0 - 30.0 * hour


def unit(azimuth):
    return np.array([np.cos(np.radians(azimuth)), np.sin(np.radians(azimuth))])


def smooth_min(first, second, blend):
    mix = np.clip(0.5 + 0.5 * (second - first) / blend, 0.0, 1.0)
    return second * (1 - mix) + first * mix - blend * mix * (1 - mix)


def smooth_max(first, second, blend):
    return -smooth_min(-first, -second, blend)


def ellipsoid_distance(px, py, pz, radii):
    scaled = np.sqrt((px / radii[0]) ** 2 + (py / radii[1]) ** 2 + (pz / radii[2]) ** 2)
    gradient = np.sqrt((px / radii[0] ** 2) ** 2 + (py / radii[1] ** 2) ** 2 + (pz / radii[2] ** 2) ** 2)
    return scaled * (scaled - 1.0) / np.maximum(gradient, 1e-9)


def grid(half_x, half_y, z_low=-6.0, z_high=24.0, centre=(0.0, 0.0)):
    low = np.array([centre[0] - half_x, centre[1] - half_y, z_low])
    axes = [np.arange(low[i], high + STEP, STEP, dtype=np.float32) for i, high in enumerate((centre[0] + half_x, centre[1] + half_y, z_high))]
    gx, gy, gz = np.meshgrid(*axes, indexing="ij")
    return low, gx, gy, gz


def bearing(entry):
    return (float(entry[0]), float(entry[1])) if np.ndim(entry) else (float(entry), BEARING_ELEVATION_DEG)


def bud_field(gx, gy, gz, azimuth, grow=0.0, swept=True, elevation_deg=None):
    elevation = np.radians(BEARING_ELEVATION_DEG if elevation_deg is None else elevation_deg)
    direction = unit(azimuth)
    outward = np.array([direction[0] * np.cos(elevation), direction[1] * np.cos(elevation), -np.sin(elevation)])
    sideways = np.array([-direction[1], direction[0], 0.0])
    upward = np.cross(sideways, outward)
    radii = (9.5 + grow, 12.0 + grow, 11.5 + grow)
    best = None
    for drop in (np.arange(0.0, 22.0, 2.0) if swept else (0.0,)):
        rz = gz + drop - BALL_CENTRE_Z
        field = ellipsoid_distance(gx * outward[0] + gy * outward[1] + rz * outward[2] - 27.5, gx * sideways[0] + gy * sideways[1], gx * upward[0] + gy * upward[1] + rz * upward[2], radii)
        best = field if best is None else np.minimum(best, field)
    return best


def solid_from_field(field, low):
    closed = np.pad(field, 1, constant_values=float(np.abs(field).max()) + 1.0)
    vertices, faces, _, _ = measure.marching_cubes(closed, level=1e-4, spacing=(STEP, STEP, STEP))
    mesh = trimesh.Trimesh(vertices + low - STEP, faces, process=True)
    mesh.update_faces(mesh.nondegenerate_faces()); mesh.remove_unreferenced_vertices(); trimesh.repair.fix_normals(mesh)
    return Manifold(m3.Mesh(np.asarray(mesh.vertices, np.float32), np.asarray(mesh.faces, np.uint32)))


def box(x0, x1, y0, y1, z0, z1):
    return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def disc(radius, z0, z1, x=0.0, y=0.0):
    return Manifold.cylinder(z1 - z0, radius, radius, 96).translate([x, y, z0])


def above_parting(solid):
    return solid ^ box(-BIG, BIG, -BIG, BIG, PARTING_Z, BIG)


def turned(solid, azimuth):
    return solid.rotate([0, 0, float(azimuth)])


def load(path):
    mesh = trimesh.load(path, process=True)
    return Manifold(m3.Mesh(np.asarray(mesh.vertices, np.float32), np.asarray(mesh.faces, np.uint32)))


def biggest(solid):
    return sorted(solid.decompose(), key=lambda piece: -piece.volume())[0]


def save(solid, path):
    out = solid.to_mesh()
    vertices, faces = np.asarray(out.vert_properties[:, :3], np.float64), np.asarray(out.tri_verts)
    mesh = trimesh.Trimesh(vertices, faces, process=False)
    for attempt in range(4):
        _, inverse, counts = np.unique(np.round(mesh.vertices.astype(np.float32).astype(np.float64), 5), axis=0, return_inverse=True, return_counts=True)
        shared = counts[inverse.ravel()] > 1
        if not shared.any():
            break
        moved = mesh.vertices.copy(); moved[shared] -= 0.002 * (attempt + 1) * mesh.vertex_normals[shared]
        mesh = trimesh.Trimesh(moved, faces, process=False)
    mesh.export(path)
    check = trimesh.load(path, process=True)
    print("saved %s | watertight %s | bodies %d | volume %.1f cm3 | box %s" % (os.path.basename(path), check.is_watertight, len(solid.decompose()), solid.volume() / 1000, np.round(solid.bounding_box(), 1).tolist()))


def along_bearing_axis(solid, azimuth, elevation_deg=None):
    return solid.rotate([0, 90.0 + (BEARING_ELEVATION_DEG if elevation_deg is None else elevation_deg), 0]).rotate([0, 0, float(azimuth)]).translate([0, 0, BALL_CENTRE_Z])


def axis_cylinder(radius, near, far):
    return Manifold.cylinder(far - near, radius, radius, 96).translate([0, 0, near])


def ball_and_bearings(bearings):
    open_air = Manifold.sphere(BALL_RADIUS + BOWL_CLEARANCE, 192).translate([0, 0, BALL_CENTRE_Z])
    walls = []
    for azimuth, elevation in map(bearing, bearings):
        walls.append(along_bearing_axis((axis_cylinder(FLANGE_BORE_RADIUS + 1.2, SEAT_DISTANCE - FLANGE_BORE_DEPTH, SEAT_DISTANCE) - axis_cylinder(FLANGE_BORE_RADIUS, 0, 60)) + (axis_cylinder(BODY_HOLE_RADIUS + 1.5, SEAT_DISTANCE, SEAT_DISTANCE + BODY_HOLE_DEPTH + BOSS_FLOOR) - axis_cylinder(BODY_HOLE_RADIUS, 0, SEAT_DISTANCE + BODY_HOLE_DEPTH)), azimuth, elevation))
        open_air += along_bearing_axis(axis_cylinder(BODY_HOLE_RADIUS, SEAT_DISTANCE - 0.01, SEAT_DISTANCE + BODY_HOLE_DEPTH) + axis_cylinder(FLANGE_BORE_RADIUS, SEAT_DISTANCE - FLANGE_BORE_DEPTH - 0.01, SEAT_DISTANCE) + axis_cylinder(CLEARANCE_BORE_RADIUS, 2.0, SEAT_DISTANCE - FLANGE_BORE_DEPTH), azimuth, elevation)
    return open_air, walls


def on_board(solid, switch_azimuth, z_shift):
    return solid.rotate([0, 0, float(switch_azimuth) + 90.0]).translate([0, 0, z_shift])


def board_point(point, switch_azimuth):
    angle = np.radians(switch_azimuth + 90.0)
    return np.array([point[0] * np.cos(angle) - point[1] * np.sin(angle), point[0] * np.sin(angle) + point[1] * np.cos(angle)])


def board_voids(switch_azimuth):
    nano_top = load(NANO_TOP)
    board_zone = box(-13.5, 13.5, -15.5, 29.5, 0, 3.3)
    sensor_zone = box(-6.0, 6.0, -6.0, 6.0, 0, 4.6)
    fixed = ((board_zone + sensor_zone) - nano_top) + box(-6.5, 6.5, 27.0, 45.0, -4.0, 3.0)
    lens_half_width, lens_half_length, lens_pocket_height, lens_entry_chamfer = 7.4 / 2 + FIT, 9.0 / 2 + FIT, 2.4, 0.4
    lens_entry = [[x, y, 0.0] for x in (-lens_half_width - lens_entry_chamfer, lens_half_width + lens_entry_chamfer) for y in (-lens_half_length - lens_entry_chamfer, lens_half_length + lens_entry_chamfer)]
    lens_throat = [[x, y, lens_entry_chamfer] for x in (-lens_half_width, lens_half_width) for y in (-lens_half_length, lens_half_length)]
    fixed += box(-lens_half_width, lens_half_width, -lens_half_length, lens_half_length, 0, lens_pocket_height) + Manifold.hull_points(np.asarray(lens_entry + lens_throat, dtype=np.float64))
    switch_room = box(-8.2, 8.2, -29.7, -15.3, -1.0, SWITCH_TOP)
    return on_board(fixed, switch_azimuth, PARTING_Z), on_board(switch_room, switch_azimuth, PARTING_Z)


def screw_pilots(fixed, switch_azimuth):
    for spot in SCREWS_ON_BOARD:
        place = board_point(spot, switch_azimuth)
        column = box(place[0] - 0.05, place[0] + 0.05, place[1] - 0.05, place[1] + 0.05, PARTING_Z, 40) ^ fixed
        spans = ["%.1f..%.1f" % (piece.bounding_box()[2] - PARTING_Z, piece.bounding_box()[5] - PARTING_Z) for piece in sorted(column.decompose(), key=lambda piece: piece.bounding_box()[2])] if column.volume() > 0 else []
        wall = (disc(PILOT_RADIUS + 1.2, PARTING_Z + 0.6, PARTING_Z + 6.0, place[0], place[1]) - disc(PILOT_RADIUS, -BIG, BIG, place[0], place[1]))
        fixed -= disc(PILOT_RADIUS, PARTING_Z - 0.5, PARTING_Z + 6.35, place[0], place[1])
        print("   screw at %5.1f mm, %5.1f deg: fixed plastic above the joint %s mm | wall round the pilot %.0f %% solid" % (np.hypot(*place), np.degrees(np.arctan2(place[1], place[0])), spans, 100 * (wall ^ fixed).volume() / wall.volume()))
    return fixed


def signed_area(polygon):
    xs, ys = polygon[:, 0], polygon[:, 1]
    return 0.5 * float(np.sum(xs * np.roll(ys, -1) - np.roll(xs, -1) * ys))


def stacked(plan, z_low, height, grow_at):
    """Thin slabs of `plan` from z_low up; each is grown by grow_at(height above z_low), negative draws it in."""
    rise = height / TAPER_STEPS
    slabs = [Manifold.extrude(plan.offset(grow_at((index + 0.5) * rise), JoinType.Round, 2.0, 32), rise).translate([0, 0, z_low + index * rise]) for index in range(TAPER_STEPS)]
    return Manifold.batch_boolean(slabs, m3.OpType.Add)


def lip_footprint(outline, lip_plan, switch_azimuth):
    """Plan of the lip where it leaves the joint face: a band inside the outline, kept clear of the key and the cable."""
    band = outline.offset(-(LIP_INSET - LIP_BASE_WIDTH / 2), JoinType.Round, 2.0, 64) - outline.offset(-(LIP_INSET + LIP_BASE_WIDTH / 2), JoinType.Round, 2.0, 64)
    cable = on_board(box(-9.0, 9.0, 20.0, 80.0, 0.0, 1.0), switch_azimuth, 0.0).project()
    pieces = [piece for piece in ((band ^ lip_plan) - cable).decompose() if piece.area() >= LIP_SHORTEST]
    return CrossSection.batch_boolean(pieces, m3.OpType.Add)


def lip_draw_in(height):
    return (LIP_BASE_WIDTH - LIP_TOP_WIDTH) / 2 * min(height, LIP_HEIGHT) / LIP_HEIGHT


def tapered_lip(footprint):
    root = Manifold.extrude(footprint, 0.5).translate([0, 0, PARTING_Z - 0.5])
    return root + stacked(footprint, PARTING_Z, LIP_HEIGHT, lambda height: -lip_draw_in(height))


def lip_groove(footprint):
    """The air the top leaves for the lip: the lip's own taper plus LIP_CLEARANCE, wider at the mouth, with headroom above."""
    lead_in = lambda height: GROOVE_LEAD_IN * max(0.0, 1.0 - height / GROOVE_LEAD_IN_HEIGHT)
    return stacked(footprint, PARTING_Z - 0.01, LIP_HEIGHT + LIP_HEADROOM, lambda height: LIP_CLEARANCE + lead_in(height) - lip_draw_in(height))


def outside_of(outline, inset):
    return outline.offset(5.0, JoinType.Round, 2.0, 64) - outline.offset(-inset, JoinType.Round, 2.0, 64)


def seam_reveal(outline):
    return Manifold.extrude(outside_of(outline, REVEAL_DEPTH), REVEAL_HEIGHT).translate([0, 0, PARTING_Z - REVEAL_HEIGHT])


def seam_chamfer(outline):
    rise = SEAM_CHAMFER / 3
    return Manifold.batch_boolean([Manifold.extrude(outside_of(outline, SEAM_CHAMFER - (index + 0.5) * rise), rise).translate([0, 0, PARTING_Z + index * rise]) for index in range(3)], m3.OpType.Add)


def clamp_screws(fixed, bottom, spots):
    """Extra screws from below, away from the board: a pilot in the top, a clearance hole and counterbore in the bottom."""
    seat_z = PARTING_Z - CLAMP_UNDER_HEAD
    for x, y in spots:
        boss = disc(CLAMP_PILOT_RADIUS + CLAMP_WALL, PARTING_Z + LIP_HEIGHT + LIP_HEADROOM, PARTING_Z + CLAMP_PILOT_DEPTH + 1.0, x, y)
        land = disc(CLAMP_HEAD_RADIUS, seat_z, PARTING_Z, x, y)
        print("   clamp screw at (%5.1f, %5.1f): top boss %.0f %% solid | bottom under the head %.0f %% solid, %.1f mm thick | head seat %.1f mm above the desk" % (x, y, 100 * (boss ^ fixed).volume() / boss.volume(), 100 * (land ^ bottom).volume() / land.volume(), CLAMP_UNDER_HEAD, seat_z - DESK_Z))
        fixed -= disc(CLAMP_PILOT_RADIUS, PARTING_Z - 0.5, PARTING_Z + CLAMP_PILOT_DEPTH, x, y)
        bottom -= disc(CLAMP_SHANK_RADIUS, DESK_Z - 1.0, PARTING_Z + LIP_HEIGHT + 1.0, x, y) + disc(CLAMP_HEAD_RADIUS, DESK_Z - 1.0, seat_z, x, y)
    return fixed, bottom


def make_bottom(outline, switch_azimuth, relief_plan, relief_depth, lip_plan, flare_scale=0.965, tight_joint=False):
    height = PARTING_Z - DESK_Z
    foot = outline.scale([1 / flare_scale, 1 / flare_scale])
    bottom = Manifold.extrude(foot, height - 1.0, scale_top=[flare_scale + (1 - flare_scale) / height, flare_scale + (1 - flare_scale) / height]).translate([0, 0, DESK_Z + 1.0])
    bottom += Manifold.extrude(foot.offset(-1.0, JoinType.Round, 2.0, 64), 1.0, scale_top=[1 + 1.0 / 40.0, 1 + 1.0 / 40.0]).translate([0, 0, DESK_Z])
    bottom = bottom ^ box(-BIG, BIG, -BIG, BIG, DESK_Z, PARTING_Z)
    nano_tray = load(NANO_TRAY)
    inside = Manifold.extrude(outline.offset(-2.6, JoinType.Round, 2.0, 64), 2 * BIG).translate([0, 0, -BIG])
    tray_in_place = on_board(nano_tray, switch_azimuth, TRAY_SHIFT) ^ inside
    tray_plan = nano_tray.project()
    tray_outline = CrossSection([polygon for polygon in tray_plan.to_polygons() if signed_area(np.asarray(polygon)) > 0])
    tray_hole = on_board(Manifold.extrude(tray_outline, 40.0).translate([0, 0, 2.0]), switch_azimuth, TRAY_SHIFT) ^ inside
    tray_low_voids = on_board(Manifold.extrude(tray_outline, 1.75).translate([0, 0, 0.25]) - nano_tray, switch_azimuth, TRAY_SHIFT) ^ inside
    joint_in_tray = PARTING_Z - TRAY_SHIFT
    tray_in_place = tray_in_place ^ box(-BIG, BIG, -BIG, BIG, -BIG, PARTING_Z)
    plastic_beside_board = nano_tray.slice(4.0)
    below_joint_deck = (plastic_beside_board - nano_tray.slice(joint_in_tray - 0.05)).offset(0.15, JoinType.Round, 2.0, 16) ^ plastic_beside_board
    slivers_beside_tray_wall = CrossSection()
    for opening in (tray_outline - plastic_beside_board).decompose():
        if opening.offset(-0.3, JoinType.Miter, 2.0).area() < 1e-6:
            slivers_beside_tray_wall += opening
    below_joint_deck += slivers_beside_tray_wall.offset(0.1, JoinType.Round, 2.0, 16) ^ tray_outline
    tray_in_place += on_board(Manifold.extrude(slivers_beside_tray_wall, 2.1).translate([0, 0, 1.9]), switch_azimuth, TRAY_SHIFT) ^ inside
    deck_fill = on_board(Manifold.extrude(below_joint_deck, joint_in_tray - 3.9).translate([0, 0, 3.9]), switch_azimuth, TRAY_SHIFT) ^ inside
    bottom = (bottom - tray_hole - tray_low_voids) + tray_in_place + deck_fill
    for spot in SCREWS_ON_BOARD:
        bottom -= on_board(disc(2.6, -30.0, 0.3, spot[0], spot[1]), switch_azimuth, TRAY_SHIFT)
    bottom -= on_board(box(-6.5, 6.5, 27.0, 80.0, 2.1, 30.0), switch_azimuth, TRAY_SHIFT)
    if tight_joint:
        bottom = (bottom + tapered_lip(lip_footprint(outline, lip_plan, switch_azimuth))) - seam_reveal(outline)
    else:
        lip_band = (outline.offset(-2.6, JoinType.Round, 2.0, 64) - outline.offset(-3.8, JoinType.Round, 2.0, 64)) ^ lip_plan
        bottom += Manifold.extrude(lip_band, 1.7).translate([0, 0, PARTING_Z - 0.5]) - on_board(box(-9.0, 9.0, 20.0, 80.0, -20.0, 30.0), switch_azimuth, 0.0)
    bottom -= Manifold.extrude(relief_plan, 12.0).translate([0, 0, PARTING_Z - relief_depth])
    bottom = biggest(bottom)
    print("   tray kept inside the body: %.0f %% of the tray volume | bottom bodies %d" % (100 * tray_in_place.volume() / nano_tray.volume(), len(bottom.decompose())))
    return bottom


def seat_on_bottom(part, bottom):
    proud = bottom ^ box(-BIG, BIG, -BIG, BIG, PARTING_Z + 0.02, BIG)
    fit = bottom + proud.translate([0, 0, FIT])
    for shift in ([FIT, 0, 0], [-FIT, 0, 0], [0, FIT, 0], [0, -FIT, 0]):
        fit += bottom.translate(shift) + proud.translate([shift[0], shift[1], FIT])
    return part - fit.translate([0, 0, -0.01]) - proud.translate([0, 0, 0.005])


def strip_hinge(anchor_point, toward_key, free_length, embed=1.6):
    direction = np.asarray(toward_key, dtype=float) / np.linalg.norm(toward_key)
    angle = float(np.degrees(np.arctan2(direction[1], direction[0])))
    half = STRIP_WIDTH / 2
    strip = box(-embed, free_length + embed, -half, half, 0, STRIP_THICKNESS)
    reach = half + STRIP_SLOT
    flat_top = STRIP_THICKNESS + STRIP_AIR
    points = [[s, w, z] for s in (0.0, free_length) for w, z in ((-reach, -0.5), (reach, -0.5), (-reach, flat_top), (reach, flat_top), (0.0, flat_top + reach))]
    room = Manifold.hull_points(np.asarray(points, dtype=np.float64))
    place = lambda solid: solid.rotate([0, 0, angle]).translate([float(anchor_point[0]), float(anchor_point[1]), PARTING_Z])
    return place(strip), place(room)


def hinge_numbers(count, free_length, switch_arm, finger_arm, switch_force=0.70, switch_travel=0.40):
    inertia = STRIP_WIDTH * STRIP_THICKNESS**3 / 12
    for modulus in (1500.0, 2000.0):
        stiffness = count * modulus * inertia / free_length
        angle = switch_travel / switch_arm
        hinge_share = stiffness * angle / finger_arm
        print("   E=%.0f MPa: %d strips %.1f x %.1f x %.1f mm | hinge %.0f N.mm/rad | at the finger: switch share %.2f N + hinge %.2f N = %.2f N | finger travel %.2f mm for %.2f mm at the switch | strip strain %.2f %% | Euler load per strip %.0f N" % (modulus, count, STRIP_WIDTH, STRIP_THICKNESS, free_length, stiffness, switch_force * switch_arm / finger_arm, hinge_share, switch_force * switch_arm / finger_arm + hinge_share, switch_travel * finger_arm / switch_arm, switch_travel, 100 * STRIP_THICKNESS / 2 * angle / free_length, 4 * np.pi**2 * modulus * inertia / free_length**2))


def swing(solid, axis_point, axis_direction, angle_degrees):
    direction = np.asarray(axis_direction, dtype=float) / np.linalg.norm(axis_direction)
    yaw = float(np.degrees(np.arctan2(direction[1], direction[0])))
    moved = solid.translate([-axis_point[0], -axis_point[1], -axis_point[2]]).rotate([0, 0, -yaw]).rotate([float(angle_degrees), 0, 0]).rotate([0, 0, yaw])
    return moved.translate([axis_point[0], axis_point[1], axis_point[2]])


def report(name, fixed, key, strips, bottom, walls, switch_azimuth, axis_point, axis_direction, switch_arm, sign):
    whole = fixed + key + strips
    pieces = sorted((piece.volume() for piece in whole.decompose()), reverse=True)
    print("   top as one print: bodies %d %s | key alone touches fixed plastic %.4f mm3" % (len(pieces), [round(v, 1) for v in pieces[:4]], (key ^ fixed).volume()))
    for index, wall in enumerate(walls):
        print("   bearing %d: pocket wall missing %.2f mm3 of %.0f" % (index, (wall - whole).volume(), wall.volume()))
    ball = Manifold.sphere(BALL_RADIUS + 0.9, 128).translate([0, 0, BALL_CENTRE_Z])
    print("   ball grown 0.9 mm hits top %.3f mm3 | top overlaps bottom %.3f mm3" % ((ball ^ whole).volume(), (whole ^ bottom).volume()))
    place = unit(switch_azimuth) * SWITCH_RADIUS
    pad = key ^ box(place[0] - 1.5, place[0] + 1.5, place[1] - 1.5, place[1] + 1.5, PARTING_Z, PARTING_Z + 4)
    print("   key plastic over the switch: underside %.2f mm above the joint (switch top %.2f) | key volume %.2f cm3, about %.1f g at %.0f %% fill" % (pad.bounding_box()[2] - PARTING_Z if pad.volume() > 0 else float("nan"), SWITCH_TOP, key.volume() / 1000, key.volume() / 1000 * PETG_DENSITY * PRINT_FILL, 100 * PRINT_FILL))
    for travel in (0.3, 0.5, 0.8, 1.2):
        angle = sign * np.degrees(travel / switch_arm)
        moved = swing(key, axis_point, axis_direction, angle)
        probe = swing(box(place[0] - 0.1, place[0] + 0.1, place[1] - 0.1, place[1] + 0.1, PARTING_Z + SWITCH_TOP, PARTING_Z + SWITCH_TOP + 0.1), axis_point, axis_direction, angle)
        print("   key swung for %.1f mm at the switch (pad really drops %.2f): hits fixed top %.3f mm3 | hits bottom %.3f mm3" % (travel, PARTING_Z + SWITCH_TOP - probe.bounding_box()[2], (moved ^ fixed).volume(), (moved ^ bottom).volume()))
    return biggest(whole)


def overlap_report(fixed, key, strips, bottom):
    for label, part in (("fixed", fixed), ("key", key), ("strips", strips)):
        shared = part ^ bottom
        if shared.volume() > 1e-6:
            print("   %s overlaps bottom %.3f mm3 inside %s" % (label, shared.volume(), np.round(shared.bounding_box(), 2).tolist()))


SWITCH_FORCE, SWITCH_TRAVEL, SWITCH_BOTTOM = 0.5, 0.2, 0.25
LINE = 0.65
MODULUS, SHEAR_MODULUS = 1500.0, 1500.0 / 2.76
POCKET_HALF, POCKET_NEAR, POCKET_FAR = 7.2, 18.6, 25.4


def flexure(anchor_point, toward_key, free_length, width, thickness, rise=0.0, embed=1.6, slot=1.0, air=0.4):
    direction = np.asarray(toward_key, dtype=float) / np.linalg.norm(toward_key)
    angle = float(np.degrees(np.arctan2(direction[1], direction[0])))
    half = width / 2
    strip = box(-embed, free_length + embed, -half, half, 0, thickness)
    reach = half + slot
    flat_top = thickness + air
    points = [[s, w, z] for s in (0.0, free_length) for w, z in ((-reach, -0.5), (reach, -0.5), (-reach, flat_top), (reach, flat_top), (0.0, flat_top + reach))]
    room = Manifold.hull_points(np.asarray(points, dtype=np.float64))
    place = lambda solid: solid.rotate([0, 0, angle]).translate([float(anchor_point[0]), float(anchor_point[1]), PARTING_Z])
    return place(strip), place(room)


def roofed_room(x0, x1, y0, y1, top):
    middle, half = (x0 + x1) / 2, (x1 - x0) / 2
    points = [[x, y, z] for y in (y0, y1) for x, z in ((x0, -0.5), (x1, -0.5), (x0, top), (x1, top), (middle, top + half))]
    return Manifold.hull_points(np.asarray(points, dtype=np.float64)).translate([0, 0, PARTING_Z])


def switch_pocket(switch_azimuth, ceiling):
    return on_board(box(-POCKET_HALF, POCKET_HALF, -POCKET_FAR, -POCKET_NEAR, -1.0, ceiling), switch_azimuth, PARTING_Z)
