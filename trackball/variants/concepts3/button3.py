import os, sys, json, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common3 import *

NAME = sys.argv[1]
F = json.load(open("%s/%s/facts.json" % (OUT, NAME)))
STOP_HEIGHT = {"lamina": 16.0, "tirante": 11.8, "vite": 16.0}[NAME]
TIP = 1.7
SAG = (0.2, 0.3, 0.4)
TOLERANCE = 0.2
WEIGHT = 0.150 * 9.81
YIELD, FATIGUE_TENSION, FATIGUE_SHEAR = 45.0, 15.0, 9.0
a, xp, zp = F["switch_arm"], F["pivot_x"], F["pivot_z"]
b, t, L, half = F["width"], F["thickness"], F["free"], F["key_half"]
torsion = F["hinge"] == "torsion"
area = b * t
if torsion:
    J = b * t**3 / 3 * (1 - 0.63 * t / b)
    K = 2 * SHEAR_MODULUS * J / L
    lift_each = 1 / (L**3 / (12 * MODULUS * b * t**3 / 12) + 1.2 * L / (SHEAR_MODULUS * area))
    side_each = 1 / (L**3 / (12 * MODULUS * t * b**3 / 12) + 1.2 * L / (SHEAR_MODULUS * area))
    hinge_y = half + L / 2
    print("%s | torsion webs: b %.2f mm (%d lines) x t %.1f mm (%d layers) x L %.1f mm free, two of them" % (NAME, b, round(b / LINE), t, round(t / 0.2), L))
    print("  J = b t^3/3 (1 - 0.63 t/b) = %.4f mm4 | K = 2 G J / L = 2 x %.0f x %.4f / %.1f = %.1f N.mm/rad (G = E/2.76, E = %.0f MPa assumed; E = 2000 gives %.1f)" % (J, SHEAR_MODULUS, J, L, K, MODULUS, K * 2000 / MODULUS))
else:
    inertia = b * t**3 / 12
    K = 2 * MODULUS * inertia / L
    lift_each = 12 * MODULUS * inertia / L**3
    side_each = MODULUS * area / L
    hinge_y = half + 1.0 + b / 2
    print("%s | tension straps: b %.2f mm (%d lines) x t %.1f mm (%d layers) x L %.1f mm free, two of them" % (NAME, b, round(b / LINE), t, round(t / 0.2), L))
    print("  I = b t^3/12 = %.4f mm4 | K = 2 E I / L = 2 x %.0f x %.4f / %.1f = %.1f N.mm/rad (E = %.0f MPa assumed; E = 2000 gives %.1f)" % (inertia, MODULUS, inertia, L, K, MODULUS, K * 2000 / MODULUS))
rate = K / a**2
lift = 2 * lift_each
print("  switch arm a = %.1f mm | hinge rate felt at the switch K/a^2 = %.3f N/mm | lift stiffness of both hinges %.1f N/mm | sideways (inward) stiffness of both %.0f N/mm" % (a, rate, lift, 2 * side_each))
gaps = [F["pad"] - TIP - sag + sign * TOLERANCE for sag, sign in zip(SAG[::-1], (-1, 0, 1))]
if F["screw"]:
    gaps = [0.05, 0.10, 0.15]
    print("  rest: the screw is turned in until the switch clicks, then backed off a quarter turn (0.4 mm pitch, so 0.10 mm). Gap under the screw taken as 0.05 / 0.10 / 0.15 mm.")
else:
    print("  rest: printed pad %.1f mm above the joint, switch tip %.1f, bridge sag 0.2..0.4, print tolerance +-%.1f: gap under the pad (minus = pad pressed onto the switch) min %.2f / nominal %.2f / max %.2f mm" % (F["pad"], TIP, TOLERANCE, *gaps))
    print("  the same with the switch tip at 1.45 (what the Ploopy pad suggests): %.2f / %.2f / %.2f mm" % tuple(gap + 0.25 for gap in gaps))
if NAME == "tirante":
    print("  the pad is printed high on purpose so the only adjustment is adding tape (about 0.1 mm a layer) until the gap is 0.1 to 0.3 mm; every line below uses 0.1 / 0.2 / 0.3 mm")
    gaps = [0.1, 0.2, 0.3]
print("  preload on the switch at rest = rate x interference: %s N" % " / ".join("%.3f" % (rate * max(-gap, 0)) for gap in gaps))


def scoop(height):
    return max(0.0, 1.6 - (10.6 - height) ** 2 / 60.0)


def press(height, tilt, gap, quiet=False):
    zt, xt = PARTING_Z + height, F["face_foot_x"] + height * F["lean"] + scoop(height)
    cos, sin = np.cos(np.radians(tilt)), np.sin(np.radians(tilt))
    arm = cos * (zt - zp) + sin * (xt - xp)
    if arm < 1.0:
        return dict(arm=arm, force=float("nan"), rise=float("nan"), angle=float("nan"), travel=float("nan"), zt=zt, xt=xt, cos=cos, sin=sin)
    force, rise = 1.0, 0.0
    for _ in range(40):
        rise = (SWITCH_FORCE - force * sin) / lift
        force = (SWITCH_FORCE * a + K * (gap + SWITCH_TRAVEL + rise) / a) / arm
    angle = (max(gap, 0) + SWITCH_TRAVEL + rise) / a
    return dict(arm=arm, force=force, rise=rise, angle=angle, travel=angle * arm - rise * sin, zt=zt, xt=xt, cos=cos, sin=sin)


print("  thumb force F = (Fs a + K (g + s + d)/a) / arm, arm = cos(tilt)(zt - zp) + sin(tilt)(xt - xp), d = hinge lift = (Fs - F sin(tilt)) / lift stiffness, Fs = %.1f N, s = %.1f mm" % (SWITCH_FORCE, SWITCH_TRAVEL))
for height in (4.0, 7.0, 10.0):
    for tilt in (0.0, 30.0, 45.0):
        low, mid, high = (press(height, tilt, gap) for gap in gaps)
        if mid["arm"] < 1.0:
            print("   thumb %.0f mm above the joint, %2.0f deg down: arm %5.2f mm | no click: the push passes through or under the pivot line" % (height, tilt, mid["arm"]))
            continue
        print("   thumb %.0f mm above the joint, %2.0f deg down: arm %5.2f mm | click force %.2f N nominal (%.2f..%.2f over the gap range) | thumb travel %.2f mm (%.2f..%.2f) | hinge lifts %.3f mm | friction the body needs %.2f" % (height, tilt, mid["arm"], mid["force"], low["force"], high["force"], mid["travel"], low["travel"], high["travel"], mid["rise"], mid["force"] * mid["cos"] / (WEIGHT + mid["force"] * mid["sin"])))
end = half - 3.0
for tilt in (0.0, 30.0, 45.0):
    result = press(7.0, tilt, gaps[1])
    inward, down = result["force"] * result["cos"], result["force"] * result["sin"]
    yaw = inward * end / hinge_y / side_each / (2 * hinge_y)
    roll = down * end / hinge_y / lift_each / (2 * hinge_y)
    print("   pressed 3 mm from one end (y = %.1f), 7 mm up, %2.0f deg down: same click force %.2f N (rigid key, same torque about the pivot line) | hinge nearer the thumb carries %.0f %% of the inward push | key yaws %.4f deg, rolls %.4f deg | pad edge 1.5 mm off the switch centre moves %.4f mm relative to the centre" % (end, tilt, result["force"], 100 * (0.5 + end / (2 * hinge_y)), np.degrees(yaw), np.degrees(roll), roll * 1.5))
nominal = press(7.0, 0.0, gaps[1]); worst = press(7.0, 0.0, gaps[2])
stop_equivalent = [(F["chord_gap"] + sign * TOLERANCE) * a / (STOP_HEIGHT - (zp - PARTING_Z)) for sign in (-1, 0, 1)]
print("  travel budget at the switch (mm of pad drop): pretravel %.2f / %.2f / %.2f | click after %.2f more | switch bottoms %.2f after the click (assumed, not in the data found) | rotation spent lifting the hinge counts as %.2f mm" % (*[max(gap, 0) for gap in gaps], SWITCH_TRAVEL, SWITCH_BOTTOM - SWITCH_TRAVEL, nominal["rise"]))
needs = [max(gap, 0) + SWITCH_TRAVEL + nominal["rise"] for gap in gaps]
print("  face stop: gap %.1f +-%.1f behind the key at %.1f mm above the joint closes after %.2f / %.2f / %.2f mm at the switch | the click needs %.2f / %.2f / %.2f | smallest margin %.2f mm, nominal %.2f mm" % (F["chord_gap"], TOLERANCE, STOP_HEIGHT, *stop_equivalent, *needs, stop_equivalent[0] - needs[2], stop_equivalent[1] - needs[1]))
print("  at the thumb 7 mm up, horizontal: click after %.2f mm, face stop after %.2f mm nominal" % (nominal["travel"], stop_equivalent[1] / a * nominal["arm"]))
angle = worst["angle"] + max(-gaps[0], 0) / a
if torsion:
    print("  per click (largest gap case): twist %.2f deg | shear stress G t theta / L = %.0f x %.1f x %.4f / %.1f = %.2f MPa | held twist at rest from the preload: up to %.2f deg, %.2f MPa" % (np.degrees(worst["angle"]), SHEAR_MODULUS, t, worst["angle"], L, SHEAR_MODULUS * t * worst["angle"] / L, np.degrees(max(-gaps[0], 0) / a), SHEAR_MODULUS * t * max(-gaps[0], 0) / a / L))
    print("  fatigue: %.2f MPa shear per click against about %.0f MPa assumed for printed PETG at 100,000 cycles (not measured)" % (SHEAR_MODULUS * t * worst["angle"] / L, FATIGUE_SHEAR))
else:
    strain = t / 2 * worst["angle"] / L
    print("  per click (largest gap case): rotation %.2f deg | bending strain t theta / (2 L) = %.1f x %.4f / (2 x %.1f) = %.3f %% | stress %.1f MPa against about %.0f MPa assumed for printed PETG at 100,000 cycles (not measured)" % (np.degrees(worst["angle"]), t, worst["angle"], L, 100 * strain, MODULUS * strain, FATIGUE_TENSION))
for label, force, height, tilt in (("click, horizontal, 7 mm up", nominal["force"], 7.0, 0.0), ("click, 45 deg down, 7 mm up", press(7.0, 45.0, gaps[1])["force"], 7.0, 45.0)):
    cos, sin = np.cos(np.radians(tilt)), np.sin(np.radians(tilt))
    inward, vertical = force * cos / 2, (SWITCH_FORCE - force * sin) / 2
    if torsion:
        print("  %s: each web carries %.2f N inward (bending in its own plane: M = F L/2, stress %.2f MPa, shear %.2f MPa) and %.2f N upward (bending across its thickness: stress %.2f MPa, lift %.3f mm)" % (label, inward, inward * L / 2 / (t * b**2 / 6), 1.5 * inward / area, vertical, abs(vertical) * L / 2 / (b * t**2 / 6), vertical / lift_each))
    else:
        print("  %s: each strap carries %.2f N in tension (%.2f MPa, stretch %.4f mm) and %.2f N upward (bending: stress %.2f MPa, lift %.3f mm)" % (label, inward, inward / area, inward / side_each, vertical, abs(vertical) * L / 2 / (b * t**2 / 6), vertical / lift_each))
print("  careless squeeze, 10 N horizontal:")
for height in (4.0, 10.0):
    zt = PARTING_Z + height
    hold_down = (10.0 * (zt - zp) - K * (gaps[1] + SWITCH_BOTTOM) / a) / a
    remaining = F["chord_gap"] - (max(gaps[1], 0) + SWITCH_BOTTOM) / a * (STOP_HEIGHT - (zp - PARTING_Z))
    rise_to_stop = remaining * a / (STOP_HEIGHT - SWITCH_TOP)
    force_to_stop = lift * rise_to_stop
    if force_to_stop < hold_down:
        hinge_inward = 10.0 * (STOP_HEIGHT - height) / (STOP_HEIGHT - (zp - PARTING_Z))
        vertical, inward = force_to_stop / 2, hinge_inward / 2
        outcome = "the hinge lifts %.2f mm and the key lands on the face stop; switch carries %.1f N, stop %.1f N, hinge %.1f N inward" % (rise_to_stop, force_to_stop + SWITCH_FORCE, 10.0 - hinge_inward, hinge_inward)
    else:
        vertical, inward = hold_down / 2, 5.0
        outcome = "the hinge holds the key down (it would need %.1f N to lift to the stop, the squeeze asks %.1f N); switch carries %.1f N, hinge lifts %.3f mm" % (force_to_stop, hold_down, hold_down, hold_down / lift)
    if torsion:
        stress = "web stress: inward bending %.1f MPa, lift bending %.1f MPa" % (inward * L / 2 / (t * b**2 / 6), vertical * L / 2 / (b * t**2 / 6))
    else:
        stress = "strap stress: tension %.1f MPa, lift bending %.1f MPa" % (inward / area, vertical * L / 2 / (b * t**2 / 6))
    print("   thumb %.0f mm up: %s | %s (yield about %.0f MPa)" % (height, outcome, stress, YIELD))
if torsion:
    print("  compression: a web lies along the key, the push is across it, so no load runs along a web and nothing can buckle it. Pulled outward by 10 N it bends in its own plane the same %.1f MPa." % (5.0 * L / 2 / (t * b**2 / 6)))
else:
    euler = 4 * np.pi**2 * MODULUS * b * t**3 / 12 / L**2
    print("  compression: an inward push stretches the straps. Only a pull outward on the key compresses them: Euler load per strap, both ends built in, 4 pi^2 E I / L^2 = %.0f N, so a 10 N pull (5 N each) has a margin of %.0f." % (euler, euler / 5.0))
print("  moving mass: key %.2f g at 45 %% fill | feels like %.2f g at a thumb 10 mm above the pivot" % (F["key_mass"], F["felt_mass"]))
print("  sliding: body about 150 g (brief), weight %.2f N. Friction needed = F cos(tilt) / (W + F sin(tilt)); see the last figure on each thumb line. Bare PETG on a desk gives about 0.2 to 0.3 (assumed), rubber feet 0.6 to 1.0 (assumed)." % WEIGHT)
