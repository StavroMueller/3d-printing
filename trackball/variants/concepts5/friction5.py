"""Ball-support friction comparison for the 38.1 mm trackball.

Prints breakaway force at the ball surface (torque / ball radius) for each support
type, cradle elevation and rotation axis. Run: python3 -I friction5.py

Model (all Coulomb, quasi-static, three supports unless stated):
  contact i sits at unit vector n_i from the ball centre, `elevation` below the equator.
  Frictionless statics give the normal loads N_i for a load W straight down.
  For a rotation about unit axis w the ball surface at contact i moves along w x n_i.
  static ball      : slides in every direction        f_i = mu_ceramic * N_i
  ball transfer    : rolls in every direction         f_i = min(F0 + mu_roll * N_i, mu_steel * N_i)
                     (the cap is the main ball sliding on a unit that does not turn)
  roller on a pin  : rolls across its pin (axis a_i), slides along it
                     slide part  mu_steel * N_i * |w . b_i|      b_i = n_i x a_i
                     roll part   (M0 / r_roller + c_roll * N_i) * |w . a_i|
  torque about w = R * sum(f_i * lever_i); the table gives torque / R.

Coefficients are TEXTBOOK RANGES, not measurements (low / nominal / high):
"""
import numpy as np

BALL_RADIUS = 19.05
BALL_MASS_G = 50.0                      # assumed, as in concepts4/forma.py; weigh the real ball
ROLLER_RADIUS = 3.0                     # MR63ZZ outer radius
COEFFICIENTS = {
    #                         low    nominal  high
    "mu_steel":            (0.15,   0.20,   0.30),   # bearing steel on polished phenolic, sliding or static
    "mu_ceramic":          (0.10,   0.15,   0.20),   # ZrO2 / Si3N4 ball on polished phenolic
    "mu_roll_btu":         (0.010,  0.020,  0.040),  # ball transfer unit, load-proportional part
    "btu_F0":              (0.003,  0.015,  0.040),  # N per unit, load-independent (grease, recirculating balls); UNKNOWN at 0.3 N load
    "roller_M0":           (2e-3,   6e-3,   20e-3),  # N.mm starting torque of a 3x6x2.5 bearing (oiled .. greased)
    "c_roll_roller":       (0.001,  0.002,  0.004),  # steel roller on phenolic ball
}
LOADS = {"ball alone": BALL_MASS_G / 1000 * 9.81, "ball + 1 N finger": BALL_MASS_G / 1000 * 9.81 + 1.0}
AXES = {"about x (cursor y)": (0.0, None), "about y (cursor x)": (90.0, None), "diagonal": (45.0, None), "twist": (None, None)}


def contacts(elevation_deg, azimuths):
    """Unit vectors from the ball centre to each contact; elevation may be one value or one per contact."""
    a = np.radians(np.asarray(azimuths, float))
    e = np.radians(np.broadcast_to(np.asarray(elevation_deg, float), a.shape))
    return np.column_stack([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), -np.sin(e)])


def normal_loads(n, push=(0.0, 0.0), weight=1.0):
    """Normal loads for a force (push_x, push_y, -weight) through the ball centre; contacts push along -n."""
    return np.linalg.solve(-n.T, -np.array([push[0], push[1], -weight]))


def lift_off(n, heading_deg):
    """Sideways push through the ball centre, per unit W, at which the first contact unloads."""
    rest = normal_loads(n)
    h = np.radians(heading_deg)
    change = normal_loads(n, (np.cos(h), np.sin(h))) - rest
    return min([-r / c for r, c in zip(rest, change) if c < -1e-9] or [np.inf])


def roller_axes(n, tilt_deg=0.0):
    """Pin axis a_i: horizontal tangent turned `tilt_deg` about the contact normal. b_i = n_i x a_i is the slide-free direction's normal."""
    axes = []
    for ni in n:
        horizontal = np.cross([0, 0, 1.0], ni); horizontal /= np.linalg.norm(horizontal)
        meridian = np.cross(ni, horizontal)
        t = np.radians(tilt_deg)
        axes.append(np.cos(t) * horizontal + np.sin(t) * meridian)
    return np.array(axes)


def breakaway(kind, n, w, weight, c, tilt_deg=0.0):
    """Force at the ball surface (torque about w divided by R) to start rotation about unit axis w."""
    N = normal_loads(n, weight=weight)
    lever = np.linalg.norm(np.cross(w, n), axis=1)
    if kind == "static":
        return float(np.sum(c["mu_ceramic"] * N * lever))
    if kind == "btu":
        return float(np.sum(np.minimum(c["btu_F0"] + c["mu_roll_btu"] * N, c["mu_steel"] * N) * lever))
    if kind == "btu_stuck":
        return float(np.sum(c["mu_steel"] * N * lever))
    a = roller_axes(n, tilt_deg)
    b = np.cross(n, a)
    slide = c["mu_steel"] * N * np.abs(b @ w)
    roll = (c["roller_M0"] / ROLLER_RADIUS + c["c_roll_roller"] * N) * np.abs(a @ w)
    return float(np.sum(slide + roll))


def axis_vector(name):
    heading = AXES[name][0]
    return np.array([0, 0, 1.0]) if heading is None else np.array([np.cos(np.radians(heading)), np.sin(np.radians(heading)), 0.0])


def horizontal_range(kind, n, weight, c, tilt_deg=0.0):
    values = [breakaway(kind, n, np.array([np.cos(h), np.sin(h), 0.0]), weight, c, tilt_deg) for h in np.radians(np.arange(0, 180, 2.5))]
    return min(values), max(values), float(np.mean(values))


def coefficient_set(level):
    return {key: value[level] for key, value in COEFFICIENTS.items()}


TODAY = (30.0, (0, 120, -120))
STEEPEST = ((30.0, 36.0, 36.0), (0, -114, 114))      # steepest positions a 12.6 mm bearing body fits (USB stops 3 o'clock at 30); concepts4 Ripido
CRADLE = TODAY                                       # chosen: see section 6
CANDIDATES = [
    # label, kind, elevation, azimuths, fits?
    ("a0 flanged BTU 30 deg (today)  <- seats kept", "btu", *TODAY, "printed"),
    ("a0' today, units not turning", "btu_stuck", *TODAY, "printed"),
    ("a  BTU, steepest cradle 30/36/36", "btu", *STEEPEST, "fits (Ripido)"),
    ("b' MR63 cartridge in the 30 deg seats", "roller", *CRADLE, "fits (checked)"),
    ("c  small BTU 60 deg", "btu", 60.0, (0, 120, -120), "NO standard part fits"),
    ("d  static ceramic 40 deg", "static", 40.0, (0, 120, -120), "fits"),
    ("d  static ceramic 60 deg", "static", 60.0, (0, 120, -120), "fits (3 mm ball)"),
    ("b  MR63 rollers 30 deg", "roller", 30.0, (0, 120, -120), "fits"),
    ("b  MR63 rollers 40 deg", "roller", 40.0, (0, 120, -120), "fits"),
    ("b  MR63 rollers 60 deg", "roller", 60.0, (0, 120, -120), "fits"),
    ("e  4 rollers 40 deg (90 apart)", "roller4", 40.0, (0, 90, 180, 270), "key is in the way"),
]


def four_point(kind_n, w, weight, c):
    """Four rollers: statically indeterminate; equal shares assumed for the straight-down load."""
    n = kind_n
    N = np.full(4, weight / (4 * np.sin(np.arcsin(-n[0, 2]))))
    a = roller_axes(n); b = np.cross(n, a)
    return float(np.sum(c["mu_steel"] * N * np.abs(b @ w) + (c["roller_M0"] / ROLLER_RADIUS + c["c_roll_roller"] * N) * np.abs(a @ w)))


def main():
    print(__doc__)
    for key, value in COEFFICIENTS.items():
        print("  %-14s %s" % (key, "  /  ".join("%g" % v for v in value)))
    print("  ball %.0f g assumed -> W = %.2f N; second load case adds a 1 N finger straight down\n" % (BALL_MASS_G, LOADS["ball alone"]))

    print("1. Geometry only (frictionless statics, per unit W)")
    print("   %-8s %-10s %-22s %-34s %-s" % ("elev", "sum N / W", "lift-off push / W", "ball drop per mm of seat error", "twist slip share"))
    for elevation in (30, 35, 37, 40, 45, 50, 60):
        n = contacts(elevation, (0, 120, -120))
        pushes = [lift_off(n, h) for h in range(0, 360, 5)]
        drop_all = 1 / np.sin(np.radians(elevation))
        one = np.linalg.solve(n, np.array([1.0, 0, 0]))        # one seat 1 mm low along its normal
        print("   %-8d %-10.3f least %.2f, most %.2f     all three %.2f mm | one seat: %.2f down, %.2f sideways   cot = %.2f" % (elevation, 3 * normal_loads(n)[0], min(pushes), max(pushes), drop_all, abs(one[2]), np.hypot(one[0], one[1]), 1 / np.tan(np.radians(elevation))))

    print("\n2. Roller orientation: slide share of a roller for horizontal rotation axes, pin turned by `tilt` from the horizontal tangent (40 deg cradle)")
    n = contacts(40.0, (0, 120, -120))
    c = coefficient_set(1)
    for tilt in (0, 15, 30, 45, 90):
        low, high, mean = horizontal_range("roller", n, 1.0, c, tilt)
        twist = breakaway("roller", n, np.array([0, 0, 1.0]), 1.0, c, tilt)
        print("   tilt %2d deg: cursor axes %.3f..%.3f W (mean %.3f) | twist %.3f W" % (tilt, low, high, mean, twist))
    print("   -> pins horizontal (tilt 0) are best for cursor motion; the slide part is then mu*W*(0.577..0.667) at ANY elevation,")
    print("      because the load falls as 1/sin(elev) while the slide share rises as sin(elev).")

    for level, level_name in enumerate(("LOW coefficients", "NOMINAL coefficients", "HIGH coefficients")):
        c = coefficient_set(level)
        print("\n3.%d Breakaway force at the ball surface, mN  [%s]" % (level + 1, level_name))
        for load_name, weight in LOADS.items():
            print("   load: %s (W = %.2f N)" % (load_name, weight))
            print("   %-44s %9s %9s %9s %9s %9s %9s   %s" % ("support", "about x", "about y", "diagonal", "worst", "worst/W", "twist", "fit"))
            for label, kind, elevation, azimuths, fits in CANDIDATES:
                n = contacts(elevation, azimuths)
                if kind == "roller4":
                    f = lambda w: four_point(n, w, weight, c)
                    worst = max(f(np.array([np.cos(h), np.sin(h), 0.0])) for h in np.radians(np.arange(0, 180, 2.5)))
                else:
                    f = lambda w: breakaway(kind, n, w, weight, c)
                    worst = horizontal_range(kind, n, weight, c)[1]
                row = [f(axis_vector(name)) for name in AXES]
                print("   %-44s %9.1f %9.1f %9.1f %9.1f %9.3f %9.1f   %s" % (label, 1000 * row[0], 1000 * row[1], 1000 * row[2], 1000 * worst, worst / weight, 1000 * row[3], fits))

    print("\n4. Gain over today's 30 deg BTUs, worst cursor axis, split into geometry (load) and bearing type")
    for load_name, weight in LOADS.items():
        print("   load: %s" % load_name)
        for level, level_name in enumerate(("low", "nominal", "high")):
            c = coefficient_set(level)
            today = horizontal_range("btu", contacts(*TODAY), weight, c)[1]
            steeper = horizontal_range("btu", contacts(*STEEPEST), weight, c)[1]
            good = horizontal_range("btu", contacts(*CRADLE), weight, dict(c, btu_F0=COEFFICIENTS["btu_F0"][0]))[1]
            roller = horizontal_range("roller", contacts(*CRADLE), weight, c)[1]
            print("   %-7s today %6.1f mN | geometry: same units in the steepest cradle %6.1f (%+.0f %%) | type, 30 deg seats: units with F0 = %.0f mN %6.1f (%+.0f %%), or roller cartridges %6.1f (%+.0f %%)" % (level_name, 1000 * today, 1000 * steeper, 100 * (steeper / today - 1), 1000 * COEFFICIENTS["btu_F0"][0], 1000 * good, 100 * (good / today - 1), 1000 * roller, 100 * (roller / today - 1)))
        c = coefficient_set(1)
        stuck = horizontal_range("btu_stuck", contacts(*TODAY), weight, c)[1]
        roller = horizontal_range("roller", contacts(*CRADLE), weight, c)[1]
        print("   if today's units do not turn at this light load (ball sliding on them): %.1f mN -> roller cartridges %.1f mN (%+.0f %%)" % (1000 * stuck, 1000 * roller, 100 * (roller / stuck - 1)))
    print("   normal load, sum over the three: today %.3f W, steepest cradle %.3f W (%+.0f %%). That is the whole geometry gain; it only scales the" % (normal_loads(contacts(*TODAY)).sum(), normal_loads(contacts(*STEEPEST)).sum(), 100 * (normal_loads(contacts(*STEEPEST)).sum() / 2 - 1)))
    print("   load-proportional part of a BTU's friction, and lower contacts have a longer lever. Roller slide friction ignores elevation (section 2).")

    print("\n5. The number that decides BTU against roller: the BTU's load-independent starting force F0 (not in any datasheet)")
    c = coefficient_set(1)
    for weight_name, weight in LOADS.items():
        roller = horizontal_range("roller", contacts(*CRADLE), weight, c)[1]
        for trial in np.arange(0.0, 0.12, 0.0005):
            if horizontal_range("btu", contacts(*CRADLE), weight, dict(c, btu_F0=trial))[1] > roller:
                break
        print("   %s: BTUs beat roller cartridges in the same seats only if F0 < %.1f mN per unit (%.1f gram-force), nominal mu" % (weight_name, 1000 * trial, trial / 9.81 * 1000))
    print("   test: stand a %d g flat plate on the three BTUs, balls up, and tilt it until it runs: tan(angle) is the BTUs' whole" % BALL_MASS_G)
    print("   friction coefficient at this load. Under about 0.07: the BTUs are fine, look for the ball rubbing plastic.")
    print("   Over about 0.12: fit the roller cartridges, or better BTUs and repeat the test.")

    print("\n6. Cradle: friction does not pay for a steeper cradle, so retention and ball-height sensitivity choose it")
    for label, cradle in (("kept: 30 deg, azimuth 0 / +120 / -120", CRADLE), ("rejected: steepest that fits, 30 / 36 / 36 deg", STEEPEST)):
        n = contacts(*cradle)
        print("   %s" % label)
        print("      normal loads %s W, sum %.3f W" % (" / ".join("%.3f" % v for v in normal_loads(n)), normal_loads(n).sum()))
        print("      sideways push through the ball centre that unloads a bearing: " + ", ".join("%s %.2f W" % (name, lift_off(n, heading)) for name, heading in (("toward 3 o'clock", 0), ("1", 60), ("12", 90), ("11", 120), ("9 (key)", 180), ("6", -90))) + " | least %.2f W" % min(lift_off(n, h) for h in range(0, 360, 5)))
        print("      ball drop if all three seats sit 0.10 mm low: %.2f mm | if one seat alone does: %.2f mm down, %.2f mm sideways" % (0.1 * abs(np.linalg.solve(n, np.ones(3))[2]), 0.1 * abs(np.linalg.solve(n, [0, 1.0, 0])[2]), 0.1 * np.hypot(*np.linalg.solve(n, [0, 1.0, 0])[:2])))
    print("   retention held: at least 0.87 W in every direction, because a finger resting on the side of the ball pushes sideways")
    print("   with 0.5 to 0.7 of its own load, and an unseated ball rubs plastic, which is the drag this redesign is meant to remove.")


if __name__ == "__main__":
    main()
