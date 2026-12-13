import os, sys, json, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common4 import *

SWITCH_AZIMUTH = clock(9)
SKINS = (0.2, 0.4, 0.65, 0.9, 1.3, 1.8)
KEY_GAP = 1.1
TOUCH = 0.02


def envelope(azimuth, elevation, skin=0.0):
    return along_bearing_axis(axis_cylinder(FLANGE_BORE_RADIUS + skin, SEAT_DISTANCE - FLANGE_BORE_DEPTH - 0.01, SEAT_DISTANCE) + axis_cylinder(BODY_HOLE_RADIUS + skin, SEAT_DISTANCE - 0.01, SEAT_DISTANCE + BODY_HOLE_DEPTH + skin), azimuth, elevation)


def way_in(azimuth, elevation):
    return along_bearing_axis(axis_cylinder(CLEARANCE_BORE_RADIUS, 2.0, SEAT_DISTANCE - FLANGE_BORE_DEPTH), azimuth, elevation)


def keep_outs(key):
    voids, _ = board_voids(SWITCH_AZIMUTH)
    tray = on_board(load(NANO_TRAY), SWITCH_AZIMUTH, TRAY_SHIFT)
    board_pocket = on_board(box(-13.8, 13.8, -33.0, 31.0, -BIG, 0.0), SWITCH_AZIMUTH, PARTING_Z) ^ box(-BIG, BIG, -BIG, BIG, TRAY_SHIFT + 2.0, PARTING_Z) - tray
    screws = Manifold()
    for spot in SCREWS_ON_BOARD:
        place = board_point(spot, SWITCH_AZIMUTH)
        screws += disc(2.6, DESK_Z, TRAY_SHIFT + 0.3, place[0], place[1]) + disc(PILOT_RADIUS + 0.6, TRAY_SHIFT + 0.3, PARTING_Z, place[0], place[1]) + disc(PILOT_RADIUS + 1.2, PARTING_Z, PARTING_Z + 6.35, place[0], place[1])
    key_room = key
    for shift in ([KEY_GAP, 0, 0], [-KEY_GAP, 0, 0], [0, KEY_GAP, 0], [0, -KEY_GAP, 0]):
        key_room += key.translate(shift)
    return {"board parts above the joint": voids, "board pocket below the joint": board_pocket, "clamp screws": screws, "key and its gap": key_room + switch_pocket(SWITCH_AZIMUTH, 2.2)}


def skin_to(azimuth, elevation, solid):
    if (envelope(azimuth, elevation) ^ solid).volume() > TOUCH:
        return -1.0
    best = 0.0
    for skin in SKINS:
        if (envelope(azimuth, elevation, skin) ^ solid).volume() > TOUCH:
            break
        best = skin
    return best


def loads(bearings, push=(0.0, 0.0)):
    normals = np.array([[-np.cos(np.radians(e)) * np.cos(np.radians(a)), -np.cos(np.radians(e)) * np.sin(np.radians(a)), np.sin(np.radians(e))] for a, e in bearings]).T
    return np.linalg.solve(normals, np.array([-push[0], -push[1], 1.0]))


def lift_off(bearings, heading):
    rest = loads(bearings)
    change = loads(bearings, unit(heading)) - rest
    return min([-r / c for r, c in zip(rest, change) if c < -1e-9] or [np.inf])


def statics(label, bearings):
    rest = loads(bearings)
    pushes = [lift_off(bearings, heading) for heading in range(0, 360, 5)]
    worst = int(np.argmin(pushes))
    print("   %s: bearing loads %s x W | sum %.3f W | sideways push through the ball centre that unloads one bearing: least %.2f W toward %d deg, toward 3/6/9/12 o'clock %.2f / %.2f / %.2f / %.2f W" % (label, " / ".join("%.3f" % load for load in rest), rest.sum(), pushes[worst], worst * 5, lift_off(bearings, 0), lift_off(bearings, -90), lift_off(bearings, 180), lift_off(bearings, 90)))


def scan(zones):
    print("steepest elevation (1 deg steps from 30) at which the bearing pocket keeps the given plastic skin to every keep-out; the keep-out met first is named")
    for skin in (0.0, 0.65):
        print(" skin %.2f mm" % skin)
        for azimuth in range(-180, 180, 5):
            best, stopper = None, "-"
            for elevation in range(30, 61):
                hit = [name for name, zone in zones.items() if (envelope(azimuth, elevation, skin) ^ zone).volume() > TOUCH]
                if hit:
                    stopper = ", ".join(hit); break
                best = elevation
            print("   azimuth %4d: %s | stopped by: %s" % (azimuth, ("%d deg" % best) if best else "does not fit at 30", stopper))
    print(" the pocket with no skin at 60 deg, volume inside each keep-out (mm3):")
    for azimuth in (0, 60, 90, 120, -60, -90, -120):
        pocket = envelope(azimuth, 60.0)
        print("   azimuth %4d: %s | lowest point %.2f mm below the joint" % (azimuth, " | ".join("%s %.1f" % (name, (pocket ^ zone).volume()) for name, zone in zones.items()), PARTING_Z - pocket.bounding_box()[2]))
    first, second = envelope(0, 60.0), envelope(120, 60.0)
    print("   two pockets 120 deg apart at 60 deg: overlap %.2f mm3, gap %.2f mm" % ((first ^ second).volume(), first.min_gap(second, 30.0)))
    for elevation in (30, 35, 40, 45, 50, 55, 60):
        angle = np.radians(elevation)
        print("   %d deg: flange bore edge nearest the ball axis at radius %.2f mm, %.2f mm above the joint | body hole end at radius %.2f, %.2f above | three alike carry %.3f W, lift-off push %.2f W" % (elevation, SEAT_DISTANCE * np.cos(angle) - FLANGE_BORE_RADIUS * np.sin(angle), BALL_CENTRE_Z - SEAT_DISTANCE * np.sin(angle) - FLANGE_BORE_RADIUS * np.cos(angle) - PARTING_Z, (SEAT_DISTANCE + BODY_HOLE_DEPTH) * np.cos(angle) - BODY_HOLE_RADIUS * np.sin(angle), BALL_CENTRE_Z - (SEAT_DISTANCE + BODY_HOLE_DEPTH) * np.sin(angle) - BODY_HOLE_RADIUS * np.cos(angle) - PARTING_Z, 1 / np.sin(angle), min(lift_off([(a, elevation) for a in (0, 120, -120)], h) for h in range(0, 360, 5))))


folder, name = sys.argv[1], sys.argv[2]
facts = json.load(open(folder + "/facts.json"))
BEARINGS = [bearing(entry) for entry in facts.get("bearings", [clock(3), clock(7), clock(11)])]
fixed, key, bottom = (load("%s/%s-%s.stl" % (folder, name, part)) for part in ("fixed-only", "key-only", "bottom"))
zones = keep_outs(key)
if len(sys.argv) > 3 and sys.argv[3] == "scan":
    scan(zones); sys.exit()
print("==", name, "| bearings (azimuth, elevation):", BEARINGS, "==")
plastic = fixed + bottom
ball_air = Manifold.sphere(BALL_RADIUS + BOWL_CLEARANCE, 192).translate([0, 0, BALL_CENTRE_Z])
pockets = [envelope(azimuth, elevation) for azimuth, elevation in BEARINGS]
for index, (azimuth, elevation) in enumerate(BEARINGS):
    pocket, path = pockets[index], way_in(azimuth, elevation)
    print(" bearing %d at azimuth %.0f, %.0f deg below the equator: contact point %.2f mm above the joint, %.2f mm from the ball axis" % (index, azimuth, elevation, BALL_CENTRE_Z - BALL_RADIUS * np.sin(np.radians(elevation)) - PARTING_Z, BALL_RADIUS * np.cos(np.radians(elevation))))
    print("   pocket is open: plastic inside it, fixed top %.3f / key %.3f / bottom %.3f mm3 | way in along the axis from the bowl (%.2f mm bore): plastic in it %.3f mm3" % ((pocket ^ fixed).volume(), (pocket ^ key).volume(), (pocket ^ bottom).volume(), 2 * CLEARANCE_BORE_RADIUS, (path ^ (fixed + key)).volume()))
    print("   pocket against keep-outs, overlap mm3 and plastic skin at least (steps %s; -1 = overlap): %s" % (SKINS, " | ".join("%s %.2f, %.2f mm" % (label, (pocket ^ zone).volume(), skin_to(azimuth, elevation, zone)) for label, zone in zones.items())))
    print("   pocket lowest point %.2f mm above the joint (the top's first layers under it) | other pockets: overlap %.3f mm3" % (pocket.bounding_box()[2] - PARTING_Z, sum((pocket ^ other).volume() for other in pockets if other is not pocket)))
    row = []
    for skin in SKINS:
        shell = envelope(azimuth, elevation, skin) - pocket - path - ball_air
        missing = shell - plastic
        row.append("%.2f mm: %.1f of %.0f (%.1f open to the board)" % (skin, missing.volume(), shell.volume(), sum((missing ^ zone).volume() for label, zone in list(zones.items())[:2])))
    print("   plastic missing from a shell round the pocket, mm3: " + " | ".join(row))
whole = fixed + key
ball = Manifold.sphere(BALL_RADIUS, 192).translate([0, 0, BALL_CENTRE_Z])
print(" ball: overlap with the top %.3f mm3 | smallest gap to the top %.2f mm (bowl is cut %.1f mm clear)" % ((ball ^ whole).volume(), ball.min_gap(whole, 5.0), BOWL_CLEARANCE))
window = box(-2.0, 2.0, -2.0, 2.0, PARTING_Z + 2.4, BALL_CENTRE_Z - BALL_RADIUS)
print(" sensor: ball surface %.2f mm above the joint, set by BALL_CENTRE_Z and not by the bearings | plastic in the 4 x 4 mm column from the lens to the ball %.3f mm3 | board voids filled by the top %.3f mm3 | pockets inside the 12 x 12 mm sensor zone %.3f mm3" % (BALL_CENTRE_Z - BALL_RADIUS - PARTING_Z, (window ^ whole).volume(), (zones["board parts above the joint"] ^ fixed).volume(), sum((pocket ^ on_board(box(-6.0, 6.0, -6.0, 6.0, -5.0, 6.0), SWITCH_AZIMUTH, PARTING_Z)).volume() for pocket in pockets)))
print(" statics, frictionless contacts, W = ball weight plus any straight-down finger load:")
statics("this build", BEARINGS)
statics("three at 30 deg, 120 deg apart", [(0.0, 30.0), (-120.0, 30.0), (120.0, 30.0)])
statics("three at 60 deg, 120 deg apart", [(0.0, 60.0), (-120.0, 60.0), (120.0, 60.0)])
