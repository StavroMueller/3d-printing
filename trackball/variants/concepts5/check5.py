"""Geometry checks on the built concepts5 parts. Extends the idea of concepts4/cradle4.py.

  python3 -I check5.py           all checks, then concepts4/check4.py for overhangs and key travel (3-4 min)
  python3 -I check5.py quick     skip the check4.py run

Everything here is measured on the STL files. Loads, deflections, mass and tipping are
calculations and are printed by derive5.py and build5.py, not here.
Sections 7b and 7c are for the resolved parts: the section of each bone and leg, the counter-grip,
and how much of the derivations (derive5-zampe.npz, which the parts follow, and the engineer's
derive5-result.npz) lies inside the plastic.
"""
import os, sys, json, subprocess, numpy as np, trimesh, scipy.ndimage as ndi
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common5 import *
import build5

FOLDER = OUT5 + "/" + NAME
TOUCH = 0.02                    # mm3 below which an overlap is meshing noise
FAILS = []


def row(label, text, ok=None):
    mark = "      " if ok is None else ("PASS  " if ok else "FAIL  ")
    if ok is not None and not ok:                 # numpy booleans too
        FAILS.append(label)
    print(" %s%-46s %s" % (mark, label, text))


def share(region, plastic):
    return 100 * (region ^ plastic).volume() / max(region.volume(), 1e-9)


def main():
    quick = len(sys.argv) > 1 and sys.argv[1] == "quick"
    parts = {part: load("%s/%s-%s.stl" % (FOLDER, NAME, part)) for part in ("top", "fixed-only", "key-only", "bottom", "roller-cartridge", "node-test-piece")}
    fixed, key, bottom, top = parts["fixed-only"], parts["key-only"], parts["bottom"], parts["top"]
    plastic = fixed + key + bottom
    zones = keep_outs()
    print("== %s ==" % NAME)

    print("1. files")
    for part, solid in parts.items():
        mesh = trimesh.load("%s/%s-%s.stl" % (FOLDER, NAME, part), process=True)
        row(part, "watertight %s | bodies %d | %.1f cm3 | box %s" % (mesh.is_watertight, len(solid.decompose()), solid.volume() / 1000, np.round(solid.bounding_box(), 1).tolist()), mesh.is_watertight and len(solid.decompose()) == 1)

    print("2. fixed top against every keep-out (overlap, mm3)")
    for name, zone in zones.items():
        overlap = (zone ^ fixed).volume()
        row(name, "%.3f" % overlap, overlap < TOUCH)
    dish_zone = Manifold.cylinder(60.0, HOOD_RADIUS + build5.DISH_LIP, HOOD_RADIUS + build5.DISH_LIP, 96).translate([0, 0, PARTING_Z - 1.0])
    near_ball = (Manifold.sphere(BALL_RADIUS + LIMB_BALL_CLEARANCE - 0.03, 192).translate([0, 0, BALL_CENTRE_Z]) - dish_zone) ^ fixed
    row("limbs %.1f mm off the ball" % LIMB_BALL_CLEARANCE, "plastic nearer than that outside the dish and its %.1f mm lip: %.3f mm3" % (build5.DISH_LIP, near_ball.volume()), near_ball.volume() < TOUCH)
    row("bottom in the bearing pockets and ways in", "%.3f" % ((zones["bearing pockets"] + zones["bearing way in"]) ^ bottom).volume(), ((zones["bearing pockets"] + zones["bearing way in"]) ^ bottom).volume() < TOUCH)

    print("3. bearings")
    ball = Manifold.sphere(BALL_RADIUS, 192).translate([0, 0, BALL_CENTRE_Z])
    pockets = [pocket(*b) for b in BEARINGS]
    for index, (azimuth, elevation) in enumerate(BEARINGS):
        this = pockets[index]
        inside = (this ^ plastic).volume()
        path = (way_in(azimuth, elevation) ^ plastic).volume()
        row("bearing %d at %.0f deg, %.0f deg down" % (index, azimuth, elevation), "plastic in the pocket %.3f mm3 | in the way in (axis, lifted %.0f mm) %.3f mm3 | other pockets %.3f mm3" % (inside, INSERT_RISE, path, sum((this ^ other).volume() for other in pockets if other is not this)), inside < TOUCH and path < TOUCH)
        seat_ring = along_bearing_axis(axis_cylinder(FLANGE_BORE_RADIUS - 0.1, SEAT_DISTANCE + 0.05, SEAT_DISTANCE + 0.8) - axis_cylinder(BODY_HOLE_RADIUS + 0.1, 0, 60), azimuth, elevation)
        floor = along_bearing_axis(axis_cylinder(BODY_HOLE_RADIUS, SEAT_DISTANCE + BODY_HOLE_DEPTH + 0.05, SEAT_DISTANCE + BODY_HOLE_DEPTH + NODE_FLOOR - 0.2), azimuth, elevation)
        shell = pocket(azimuth, elevation, 1.3) - this - way_in(azimuth, elevation) - zones["ball with 1.0 mm air"] - cartridge_key_slot(azimuth, elevation)
        missing = shell - fixed
        open_to_board = (missing ^ zones["board parts above the joint"]).volume()
        row("   flange seat, floor, 1.3 mm wall", "seat ring %.0f %% solid | floor %.0f %% | wall %.0f %% (missing %.1f mm3, of it %.1f open to board parts, %.1f below the joint)" % (share(seat_ring, fixed), share(floor ^ box(-BIG, BIG, -BIG, BIG, PARTING_Z, BIG), fixed), share(shell ^ box(-BIG, BIG, -BIG, BIG, PARTING_Z, BIG), fixed), missing.volume(), open_to_board, (missing ^ box(-BIG, BIG, -BIG, BIG, -BIG, PARTING_Z)).volume()), share(seat_ring, fixed) > 97)
        row("   pocket lowest point", "%.2f mm above the joint" % (this.bounding_box()[2] - PARTING_Z), this.bounding_box()[2] > PARTING_Z)
        plug, roller, pin = cartridge_in_place(azimuth, elevation)
        hit = ((plug + roller + pin) ^ plastic).volume()
        row("   roller cartridge in this pocket", "into plastic %.3f mm3 | plug to ball %.2f mm | roller to ball %.3f mm (0 = touching) | roller into ball %.4f mm3" % (hit, plug.min_gap(ball, 5.0), roller.min_gap(ball, 5.0), (roller ^ ball).volume()), hit < TOUCH and plug.min_gap(ball, 5.0) > 0.8 and roller.min_gap(ball, 5.0) < 0.03)
    plug, pin_z = cartridge()
    row("cartridge as printed", "pin axis %.2f mm above the flange seat, groove %.2f mm wide for a %.1f mm pin, slit %.1f mm for the %.1f mm roller | flat-bottomed, all walls vertical" % (pin_z, PIN_DIAMETER + PIN_GROOVE_FIT, PIN_DIAMETER, ROLLER_WIDTH + 2 * ROLLER_SIDE_GAP, ROLLER_WIDTH))

    print("4. ball")
    whole_top = fixed + key
    gap_top, gap_bottom = ball.min_gap(whole_top, 6.0), ball.min_gap(bottom, 12.0)
    row("ball in its seat", "overlap with top %.3f mm3 | smallest gap to top %.2f mm | to bottom %.2f mm" % ((ball ^ whole_top).volume(), gap_top, gap_bottom), gap_top > 0.9)
    for label, shift in (("0.5 mm toward 9 o'clock", [-0.5, 0, 0]), ("0.5 mm toward 1 o'clock", [0.25, 0.43, 0]), ("0.4 mm down", [0, 0, -0.4])):
        moved = ball.translate(shift)
        row("ball displaced " + label, "gap to top %.2f mm" % moved.min_gap(whole_top, 6.0), moved.min_gap(whole_top, 6.0) > 0.3)

    print("5. sensor and lens")
    column = (zones["sensor column"] ^ whole_top).volume()
    voids = (zones["board parts above the joint"] ^ fixed).volume()
    lens = box(-(9.0 / 2 + FIT), 9.0 / 2 + FIT, -(7.4 / 2 + FIT), 7.4 / 2 + FIT, PARTING_Z, PARTING_Z + 2.4)          # lens pocket in the world frame (board turned 90 degrees)
    lens_wall = box(-(9.0 / 2 + FIT + 1.2), 9.0 / 2 + FIT + 1.2, -(7.4 / 2 + FIT + 1.2), 7.4 / 2 + FIT + 1.2, PARTING_Z + 0.5, PARTING_Z + 2.4) - lens - zones["board parts above the joint"]
    row("sensor column, 4 x 4 mm, lens to ball", "plastic in it %.3f mm3" % column, column < TOUCH)
    row("board part voids", "plastic in them %.3f mm3" % voids, voids < TOUCH)
    row("wall round the lens pocket, 1.2 mm", "%.0f %% solid | ball surface %.2f mm above the joint, set by the bearing seats" % (share(lens_wall, fixed), BALL_CENTRE_Z - BALL_RADIUS - PARTING_Z), share(lens_wall, fixed) > 90)
    hood_gap = Manifold.sphere(BALL_RADIUS + 0.6, 128).translate([0, 0, BALL_CENTRE_Z]) ^ fixed
    row("light gap under the ball", "hood dish is %.1f mm clear of the ball out to radius %.1f mm; plastic nearer than 0.6 mm: %.3f mm3" % (BOWL_CLEARANCE, HOOD_RADIUS, hood_gap.volume()))

    print("6. joint")
    clash = (fixed ^ bottom).volume()
    row("top into bottom", "fixed %.3f mm3 | key %.3f mm3" % (clash, (key ^ bottom).volume()), clash < TOUCH and (key ^ bottom).volume() < TOUCH)
    footprint = fixed.slice(PARTING_Z + 0.05)
    deck = bottom.slice(PARTING_Z - 0.05)
    pocket_plan, usb_plan, _ = tray_plans()
    on_deck = (footprint ^ deck).area()
    on_board = (footprint ^ pocket_plan).area()
    deliberate = pocket_plan.offset(0.35, JoinType.Round, 2.0, 16) + usb_plan          # board edge gap and USB channel
    for place in screw_points():
        deliberate += CrossSection.circle(1.35, 32).translate([place[0], place[1]])
    _, rooms, _ = key_parts()
    deliberate += rooms.project().offset(0.6, JoinType.Round, 2.0, 16) + key.slice(PARTING_Z + 0.05).offset(1.2, JoinType.Round, 2.0, 16)      # the bottom is sunk under the key and its webs
    over_air = footprint - deck - deliberate
    spots = sorted(over_air.decompose(), key=lambda piece: -piece.area())[:4]
    row("top's footprint on the joint", "%.0f mm2: %.0f on the bottom, %.0f over the board pocket (rests on the board if the board is flush), %.1f over air %s" % (footprint.area(), on_deck, on_board, over_air.area(), ["%.1f mm2 near (%.0f, %.0f)" % (piece.area(), (piece.bounds()[0] + piece.bounds()[2]) / 2, (piece.bounds()[1] + piece.bounds()[3]) / 2) for piece in spots]), over_air.area() < 25.0)
    for index, place in enumerate(screw_points()):
        wall = disc(PILOT_RADIUS + 1.2, PARTING_Z + 0.6, PARTING_Z + 6.0, place[0], place[1]) - disc(PILOT_RADIUS, -BIG, BIG, place[0], place[1])
        through = (disc(1.0, DESK_Z - 1, PARTING_Z + 6.3, place[0], place[1]) ^ plastic).volume()
        row("screw %d at (%.0f, %.0f)" % (index, place[0], place[1]), "wall round the pilot %.0f %% solid | plastic in the screw's path %.3f mm3" % (share(wall, fixed), through), share(wall, fixed) > 95 and through < TOUCH)
    for index, side in enumerate((-1, 1)):
        embed = box(PIVOT_X - WEB["width"] / 2, PIVOT_X + WEB["width"] / 2, min(side * 16.0, side * 17.6), max(side * 16.0, side * 17.6), PARTING_Z, PARTING_Z + WEB["thickness"])
        block = box(PIVOT_X - 3.0, PIVOT_X + 3.0, min(side * 16.3, side * 20.5), max(side * 16.3, side * 20.5), PARTING_Z + 0.8, PARTING_Z + 4.5)
        row("key web anchor %d" % index, "web end buried in the top: %.0f %% | anchor block %.0f %% solid | part of the one-body top: %s" % (share(embed, top), share(block, fixed), len(top.decompose()) == 1), share(block, fixed) > 95)

    print("7. smallest sections of the fixed top (rule: %.1f mm = four %.1f mm lines)" % (MIN_SECTION, NOZZLE))
    cell = 0.3
    low, high = fixed.bounding_box()[:3], fixed.bounding_box()[3:]
    xs, ys, zs = (np.arange(low[a] - 1.0, high[a] + 1.0, cell) for a in range(3))
    solid = occupancy(fixed, xs, ys, zs)
    reach = int(round(MIN_SECTION / 2 / cell))
    g = np.mgrid[-reach:reach + 1, -reach:reach + 1, -reach:reach + 1]
    ball_shape = (g ** 2).sum(0) <= reach ** 2
    padded = np.pad(solid, reach + 1, mode="edge")           # the bed and the box sides do not count as thin
    opened = ndi.binary_opening(padded, ball_shape)[reach + 1:-reach - 1, reach + 1:-reach - 1, reach + 1:-reach - 1]
    thin = solid & ~opened
    labels, count = ndi.label(thin)
    sizes = ndi.sum(thin, labels, range(1, count + 1)) * cell**3
    big = [(sizes[i], np.array(ndi.center_of_mass(thin, labels, i + 1)) * cell + [xs[0], ys[0], zs[0]]) for i in np.argsort(-sizes)[:8] if sizes[i] > 4.0]
    row("material thinner than %.1f mm" % MIN_SECTION, "%.1f %% of the fixed top's volume (edges and fillets included) | pieces over 4 mm3: %s" % (100 * thin.sum() / max(solid.sum(), 1), "; ".join("%.0f mm3 at (%.0f, %.0f, %.0f)" % (size, *where) for size, where in big) or "none"))
    known = "the lens pocket wall, pocket rims and the dish edge are thin by function; a thin LIMB would be a fault"
    row("", known)

    walls = ndi.binary_opening(padded, ball_shape[:, :, reach:reach + 1])[reach + 1:-reach - 1, reach + 1:-reach - 1, reach + 1:-reach - 1]       # the same, layer by layer: what the nozzle sees
    narrow = solid & ~walls
    labels, count = ndi.label(narrow)
    sizes = ndi.sum(narrow, labels, range(1, count + 1)) * cell**3
    spots = [(sizes[i], np.array(ndi.center_of_mass(narrow, labels, i + 1)) * cell + [xs[0], ys[0], zs[0]]) for i in np.argsort(-sizes)[:8] if sizes[i] > 4.0]
    row("walls narrower than %.1f mm in a layer" % MIN_SECTION, "%.1f %% of the fixed top's volume | pieces over 4 mm3: %s" % (100 * narrow.sum() / max(solid.sum(), 1), "; ".join("%.0f mm3 at (%.0f, %.0f, %.0f)" % (size, *where) for size, where in spots) or "none"))
    row("", "the skin over the board is %.1f mm thick by design (a cover, flat on the bed, %d layers): it shows in the first figure, not in the second" % (build5.DECK, round(build5.DECK / LAYER)))

    print("7b. resolved members")
    for name, kind, note, pieces in build5.bones_of_the_top():
        widths = [2 * (waist if waist is not None else min(r0, r1)) for _, _, r0, r1, waist in pieces]
        crests = [min(a[2] + r0, b[2] + r1, (a[2] + b[2]) / 2 + (waist if waist is not None else min(r0, r1))) - PARTING_Z for a, b, r0, r1, waist in pieces]
        probes = []
        for a, b, r0, r1, waist in pieces:                    # the STL at mid-span: height of plastic on the bone's centre line
            mid = (np.asarray(a) + np.asarray(b)) / 2
            column = box(mid[0] - 0.15, mid[0] + 0.15, mid[1] - 0.15, mid[1] + 0.15, PARTING_Z, 30.0) ^ fixed
            probes.append(column.volume() / 0.09)
        row(name.split(" (")[0], "%s | drawn %.1f mm wide, %.1f mm tall at the waist | plastic on the centre line at mid-span: %s mm" % (kind, min(widths), min(crests), ", ".join("%.1f" % p for p in probes)), min(widths) >= MIN_SECTION and min(probes) >= MIN_SECTION)
    for index, (root, foot) in enumerate(zip(build5.LEG_ROOTS, FEET)):
        root, foot = np.asarray(root), np.asarray(foot)
        mid, along = root + 0.6 * (foot - root), (foot - root) / np.linalg.norm(foot - root)          # the waist, clear of the fillet at the tray
        strip = CrossSection.square([0.3, 40.0]).translate([-0.15, -20.0]).rotate(float(np.degrees(np.arctan2(along[1], along[0])))).translate([mid[0], mid[1]])
        across = sorted((bottom.slice(DESK_Z + 2.0) ^ strip).decompose(), key=lambda piece: np.hypot((piece.bounds()[0] + piece.bounds()[2]) / 2 - mid[0], (piece.bounds()[1] + piece.bounds()[3]) / 2 - mid[1]))
        width = across[0].area() / 0.3 if across else 0.0
        column = box(mid[0] - 0.15, mid[0] + 0.15, mid[1] - 0.15, mid[1] + 0.15, DESK_Z - 1.0, 30.0) ^ bottom
        over_foot = box(foot[0] - 0.15, foot[0] + 0.15, foot[1] - 0.15, foot[1] + 0.15, DESK_Z - 1.0, 30.0) ^ bottom
        row("leg %d to the foot at (%.0f, %.0f)" % (index, *foot), "load path | waist %.1f mm wide, %.1f mm tall | %.1f mm of plastic over the foot recess | foot %.0f and %.0f mm from the centre lines" % (width, column.volume() / 0.09, over_foot.volume() / 0.09, abs(foot[0]), abs(foot[1])), width >= MIN_SECTION and column.volume() / 0.09 >= MIN_SECTION and min(abs(foot[0]), abs(foot[1])) >= 25.0)
    pad = box(33.0, 34.2, -4.0, 4.0, 6.0, 10.0)
    plug = zones["USB plug"]
    row("counter-grip on the 3 o'clock root", "functional | pad zone %.0f %% solid | reaches x = %.1f mm, %.1f mm above the joint at its middle (the key's face spans 0..%.1f) | into the USB plug's room %.3f mm3" % (share(pad, fixed), fixed.bounding_box()[3], build5.GRIP_DIMPLE_Z - PARTING_Z, key.bounding_box()[5] - PARTING_Z, (plug ^ fixed).volume()), share(pad, fixed) > 90)

    print("7c. how much of the derivation the parts cover (voxel centres of derived material that lie in plastic)")
    for label, name in (("derive5-zampe (the stance built)", "zampe"), ("derive5-result (the engineer's)", "result")):
        derived = np.load(OUT5 + "/derive5-%s.npz" % name)
        nzb = int(derived["nz_bottom"])
        kept = derived["design"] & (derived["density"] > 0.5)
        in_top = occupancy(fixed, derived["xs"], derived["ys"], derived["zs"][nzb:])
        in_bottom = occupancy(bottom, derived["xs"], derived["ys"], derived["zs"][:nzb])
        top_cells, bottom_cells = kept[:, :, nzb:], kept[:, :, :nzb]
        missed = top_cells & ~in_top
        where = np.array(ndi.center_of_mass(missed)) * float(derived["voxel"]) + [derived["xs"][0], derived["ys"][0], derived["zs"][nzb]] if missed.any() else np.zeros(3)
        covered_top, covered_bottom = 100 * (top_cells & in_top).sum() / max(top_cells.sum(), 1), 100 * (bottom_cells & in_bottom).sum() / max(bottom_cells.sum(), 1)
        plan_top = 100 * (top_cells.any(axis=2) & in_top.any(axis=2)).sum() / max(top_cells.any(axis=2).sum(), 1)          # is there a member where the derivation drew one, whatever its height
        plan_bottom = 100 * (bottom_cells.any(axis=2) & in_bottom[:, :, 1]).sum() / max(bottom_cells.any(axis=2).sum(), 1)
        row(label, "top limbs: %.0f %% of their plan has a member on it, %.0f %% of their volume is plastic (%.2f of %.2f cm3; what is missed centres on (%.0f, %.0f, %.0f)) | bottom limbs: plan %.0f %%, volume %.0f %% (the legs and struts fall below joint height)" % (plan_top, covered_top, (top_cells & in_top).sum() * float(derived["voxel"]) ** 3 / 1000, top_cells.sum() * float(derived["voxel"]) ** 3 / 1000, *where, plan_bottom, covered_bottom), (plan_top > 90 and plan_bottom > 90 and covered_top > 80) if name == "zampe" else None)

    print("8. calculated, not measured (from build5.py)")
    facts = json.load(open(FOLDER + "/facts.json"))
    for label, entry in facts["mass"].items():
        row(label, "total %.0f g, centre of mass (%.1f, %.1f, %.1f)" % (entry["total_g"], *entry["centre"]))

    result = np.load(OUT5 + "/derive5-zampe.npz")                # the derivation these parts follow
    solid_cells = result["binary"]
    stress = np.sqrt(E_PRINTED * result["strain_energy"][solid_cells] / float(result["voxel"]) ** 3)        # sqrt(2 E w), all load cases added together
    scale = (ABUSE_PRESS + BALL_MASS / 1000 * 9.81) / (FINGER_PRESS + BALL_MASS / 1000 * 9.81)
    row("stress in the voxel model", "all %d load cases of derive5-zampe added: 99.9th percentile %.2f MPa, peak cell %.2f MPa | scaled to a %.0f N lean on the ball: under %.1f MPa (printed PETG carries about 20 MPa across layers)" % (len(result["case_names"]), np.percentile(stress, 99.9), stress.max(), ABUSE_PRESS, stress.max() * scale))
    row("summed compliance by load case, N.mm", "; ".join("%s %.4f" % (str(name).split(":")[0], value) for name, value in zip(result["case_names"], result["compliance"])))

    if not quick:
        print("9. overhangs, bridges, key gap and key travel: concepts4/check4.py on these files", flush=True)
        subprocess.run([sys.executable, "-I", os.path.join(os.path.dirname(OUT5), "concepts4", "check4.py"), FOLDER, NAME], check=False)
        for part in ("roller-cartridge", "node-test-piece"):
            subprocess.run([sys.executable, "-I", os.path.join(os.path.dirname(OUT5), "concepts4", "check4.py"), "reference", "%s/%s-%s.stl" % (FOLDER, NAME, part)], check=False)
    print("== %d failed%s ==" % (len(FAILS), (": " + "; ".join(FAILS)) if FAILS else ""))


if __name__ == "__main__":
    main()
