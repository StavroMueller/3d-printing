"""Builds the raw (engineer's, unstyled) parts from the derivation result.

  top    = limbs from derive5-result.npz (smoothed, pruned to the no-supports rule)
           + the required solids (bearing nodes, screw bosses, lens hood, key anchors)
           - every keep-out, + the printed Vite key with its torsion webs
  bottom = the plan the optimiser kept, extruded desk to joint, with the community
           board tray, screw holes, USB channel and foot recesses (common4.make_bottom)
  roller cartridge and a bearing-node test piece as separate small prints.

Run after derive5.py:   STEP=0.4 python3 -I build5.py
"""
import os, sys, json, numpy as np, scipy.ndimage as ndi
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common5 import *
from skimage import measure as sk_measure

OUT_DIR = OUT5 + "/" + NAME
THRESHOLD = 0.5
SMOOTH_VOXELS = 0.6            # gaussian on the 1.2 mm density field before it is resampled
SKIN_SMOOTH = 1.0              # gaussian, in build steps, on the pruned solid before the surface is taken
RELIEF = 1.0                   # bottom is sunk this far under the key so the key can swing
LIP_INSET = 1.5
EDGE_STEP = 1.0                # make_bottom insets the desk edge by this much over this height
LANDING_DEPTH, BOARD_EDGE_GAP = 1.0, 0.3   # flush pads under the top: how deep they start, and how far they stay off the board's edge
SUPPORT_STEPS_PER_3_LAYERS = 2  # limb undersides may step out 2 cells in 3 layers: 34 degrees from vertical, margin on the 45 degree rule


def cross(mask):
    out = mask.copy()
    out[1:] |= mask[:-1]; out[:-1] |= mask[1:]; out[:, 1:] |= mask[:, :-1]; out[:, :-1] |= mask[:, 1:]
    return out


def prune_to_printable(solid, always):
    """Drop cells with nothing under them: each must be within one cell of the layer below and two cells of three layers below."""
    out = solid.copy()
    for k in range(1, solid.shape[2]):
        below = out[:, :, k - 1] | always[:, :, k - 1]
        allowed = cross(below)
        if k >= 3:
            deep = out[:, :, k - 3] | always[:, :, k - 3]
            for _ in range(SUPPORT_STEPS_PER_3_LAYERS):
                deep = cross(deep)
            allowed &= deep
        out[:, :, k] &= allowed | always[:, :, k]
    return out


def sample(field, xs0, ys0, zs0, gx, gy, gz):
    """Trilinear sample of a voxel field given its cell-centre axes; zero outside in plan, held constant below and above."""
    index = lambda g, axis: (g - axis[0]) / (axis[1] - axis[0])
    padded = np.pad(field, ((0, 0), (0, 0), (3, 3)), mode="edge")
    return ndi.map_coordinates(padded, [index(gx, xs0), index(gy, ys0), index(gz, zs0) + 3], order=1, mode="constant", cval=0.0)


def plan_section(plan, xs0, ys0, level=THRESHOLD, refine=4):
    """Smooth outline polygons of a plan density at `level`."""
    fine = ndi.gaussian_filter(ndi.zoom(np.pad(plan, 2), refine, order=1), refine * 0.5)
    step = (xs0[1] - xs0[0]) / refine
    origin = np.array([xs0[0] - 2 * (xs0[1] - xs0[0]), ys0[0] - 2 * (ys0[1] - ys0[0])]) - 0.5 * (xs0[1] - xs0[0]) + 0.5 * step
    polygons = [contour * step + origin for contour in sk_measure.find_contours(fine, level) if len(contour) > 8]
    areas = [signed_area(p) for p in polygons]
    if not polygons:
        return CrossSection()
    flip = areas[int(np.argmax(np.abs(areas)))] < 0            # make the largest loop an outer one
    polygons = [p[::-1] if flip else p for p in polygons]
    outers = CrossSection([p[:-1].tolist() for p in polygons if signed_area(p) > 0])
    holes = CrossSection([p[-2::-1].tolist() for p in polygons if signed_area(p) < 0])
    return outers - holes


def centroid(solid):
    mesh = solid.to_mesh()
    v, f = np.asarray(mesh.vert_properties[:, :3], np.float64), np.asarray(mesh.tri_verts)
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    signed = np.einsum("ij,ij->i", a, np.cross(b, c)) / 6.0
    return (signed[:, None] * (a + b + c) / 4.0).sum(0) / signed.sum()


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    result = np.load(OUT5 + "/derive5-result.npz")
    xs0, ys0, zs0, nzb = result["xs"], result["ys"], result["zs"], int(result["nz_bottom"])
    density = ndi.gaussian_filter(result["density"].astype(np.float64), SMOOTH_VOXELS)        # required solids count as 1, so limbs run into them
    print(NAME, "| step", STEP)
    zones = keep_outs()
    solids = required_solids(zones)
    cut = Manifold()
    for zone in zones.values():
        cut += zone
    required = Manifold()
    for solid in solids.values():
        required += solid

    # ---- top limbs: resample, prune to the print rule, skin
    low, gx, gy, gz = grid(46.0, 40.0, z_low=PARTING_Z, z_high=PARTING_Z + LIMB_TOP_LAYERS * VOXEL + 1.0, centre=(0.0, 0.0))
    xs, ys, zs = gx[:, 0, 0], gy[0, :, 0], gz[0, 0, :]
    fine = sample(density[:, :, nzb:], xs0, ys0, zs0[nzb:], gx, gy, gz) > THRESHOLD
    always = occupancy(required, xs, ys, zs)
    air = occupancy(cut + Manifold.sphere(BALL_RADIUS + LIMB_BALL_CLEARANCE, 128).translate([0, 0, BALL_CENTRE_Z]), xs, ys, zs)
    fine &= ~air
    before = fine.sum()
    pruned = prune_to_printable(fine, always)
    for _ in range(3):                                         # removing a cell can strand the ones above it
        pruned = prune_to_printable(pruned, always)
    print("   top field above the joint (limbs and the required solids they run into): %.2f cm3 as derived | %.2f cm3 after pruning to the print rule (%.1f %% removed)" % (before * STEP**3 / 1000, pruned.sum() * STEP**3 / 1000, 100 * (1 - pruned.sum() / max(before, 1))))
    skin = ndi.gaussian_filter(np.pad(pruned, ((0, 0), (0, 0), (4, 0)), mode="edge").astype(np.float32), SKIN_SMOOTH)[:, :, 4:]
    limbs = above_parting(solid_from_field(THRESHOLD - skin, low))
    limbs -= Manifold.sphere(BALL_RADIUS + LIMB_BALL_CLEARANCE, 128).translate([0, 0, BALL_CENTRE_Z])
    fixed = (limbs + required) - cut
    pieces = sorted(fixed.decompose(), key=lambda piece: -piece.volume())
    print("   fixed top before the key: %d bodies, volumes %s mm3" % (len(pieces), [round(p.volume(), 1) for p in pieces[:6]]))
    for name, solid in solids.items():
        print("   %-14s %7.0f mm3 | in the main body: %s" % (name, solid.volume(), "yes" if (solid ^ pieces[0]).volume() > 0.5 * solid.volume() else "NO"))

    # ---- bottom
    key, rooms, key_body = key_parts()
    bottom_plan = (result["density"][:, :, :nzb] * result["design"][:, :, :nzb]).mean(axis=2)
    pocket_plan, usb_plan, tray_outer = tray_plans()
    outline = plan_section(bottom_plan, xs0, ys0) + pocket_plan.offset(POCKET_WALL, JoinType.Round, 2.0, 64)
    for fx, fy in FEET:
        outline += CrossSection.circle(FOOT_PAD_RADIUS, 64).translate([fx, fy])
    for dx, dy in PALM_DOCKS:
        outline += CrossSection.circle(4.0, 48).translate([dx, dy])
    outline += pieces[0].slice(PARTING_Z + 0.05).offset(0.8, JoinType.Round, 2.0, 32)       # the top never lands on air
    outline = outline.offset(1.0, JoinType.Round, 2.0, 32).offset(-1.0, JoinType.Round, 2.0, 32)
    relief_plan = key.slice(PARTING_Z + 0.05).offset(1.2, JoinType.Round, 2.0, 32) + key.slice(PARTING_Z + KEY_PAD + 0.1).offset(1.2, JoinType.Round, 2.0, 32) + rooms.project().offset(0.6, JoinType.Round, 2.0, 32)
    lip_plan = pieces[0].slice(PARTING_Z + 0.05).offset(-LIP_INSET, JoinType.Round, 2.0, 32) - relief_plan
    bottom = make_bottom(outline, SWITCH_AZIMUTH, relief_plan, RELIEF, lip_plan, flare_scale=1.0)
    # the community tray's rim sits a little under the joint; bring it up flush wherever the top stands on it, so the screws do not bend the top
    landing = (pieces[0].slice(PARTING_Z + 0.05).offset(0.8, JoinType.Round, 2.0, 32) ^ outline.offset(-0.4, JoinType.Round, 2.0, 32)) - pocket_plan.offset(BOARD_EDGE_GAP, JoinType.Round, 2.0, 32) - usb_plan - relief_plan
    for place in screw_points():
        landing -= CrossSection.circle(1.3, 32).translate([place[0], place[1]])
    bottom += Manifold.extrude(landing, LANDING_DEPTH).translate([0, 0, PARTING_Z - LANDING_DEPTH])
    # desk edge: make_bottom steps the first millimetre in by 1 mm; fill that step as a 45 degree stair of whole layers
    for layer in range(1, int(round(EDGE_STEP / LAYER))):
        bottom += Manifold.extrude(outline.offset(-EDGE_STEP + layer * LAYER, JoinType.Round, 2.0, 32), LAYER).translate([0, 0, DESK_Z + layer * LAYER])
    for place in screw_points():
        bottom -= disc(2.6, DESK_Z - 1.0, DESK_Z + EDGE_STEP + 0.01, place[0], place[1])
    for fx, fy in FEET:
        bottom -= disc(FOOT_RADIUS, DESK_Z - 1.0, DESK_Z + FOOT_RECESS, fx, fy)
    bottom = biggest(bottom)

    # ---- seat the top on the bottom, add the key
    fixed = biggest(seat_on_bottom(pieces[0], bottom))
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
        report[label] = dict(total_g=total, centre=centre.tolist())
    facts = dict(name=NAME, bearings=BEARINGS, pivot_x=PIVOT_X, pivot_z=PARTING_Z + WEB["thickness"] / 2, switch_arm=abs(-SWITCH_RADIUS - PIVOT_X), hinge_boxes=json.load(open(ROOT + "/variants/concepts3/vite-m3/facts.json"))["hinge_boxes"], feet=FEET, top_cm3=top.volume() / 1000, bottom_cm3=bottom.volume() / 1000, mass=report, step=STEP, volume_fraction=float(result["volume_fraction"]), filter_radius_voxels=float(result["filter_radius"]))
    json.dump(facts, open(OUT_DIR + "/facts.json", "w"), indent=1)


if __name__ == "__main__":
    main()
