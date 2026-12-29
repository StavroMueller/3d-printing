"""Lead's probe of presa/. Imports the engineer's module; writes nothing."""
import os, sys
sys.dont_write_bytecode = True      # python -I ignores PYTHONDONTWRITEBYTECODE
import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import fsolve
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "presa"))
import presa as P
from presa import kit

print("=== the engineer's own checks, re-run (no export) ===")
total = 0
for name, (build, pose, count) in P.PARTS.items():
    f = kit.check_part(name, P.on_bed(build(), pose), "PETG"); total += count
print("pieces", total)
P.checks()

print("\n=== lead's independent elastica (shooting, no elliptic integrals) ===")
def shoot(arc, chord):
    def end(v):
        th0, p = v
        sol = solve_ivp(lambda s, y: [y[1], -p * np.sin(y[0]), np.cos(y[0]), np.sin(y[0])], (0, arc), [th0, 0, 0, 0], rtol=1e-10, atol=1e-12, dense_output=True)
        return [sol.y[2, -1] - chord, sol.y[3, -1]], sol
    th0, p = fsolve(lambda v: end(v)[0], [0.5, (np.pi / arc) ** 2])
    sol = end([th0, p])[1]
    s = np.linspace(0, arc, 2001); y = sol.sol(s)
    return np.degrees(abs(th0)), abs(y[3]).max(), 1 / abs(y[1]).max(), p
EI = P.FILM_E * P.FILM_W[0] * P.FILM_T ** 3 / 12
for length in (790.0, 850.0):
    a, amp, rad, p = shoot(length / P.SPANS, P.SPAN)
    w = P.wave(length / P.SPANS)
    print("film %.0f: mine  angle %.1f deg, ripple %.2f, radius %.1f, thrust %.3f N | his %.1f, %.2f, %.1f, %.3f"
          % (length, a, amp, rad, EI * p, w["angle_deg"], w["amplitude"], w["radius"], w["thrust_N"]))

print("\n=== what the owner sees and does ===")
print("rails: %d x %.1f = %.1f mm of the %.1f mm height is dark rail square on (%.0f %%); windows %d x %.1f" % (P.STRIPS + 1, P.RAIL_H, (P.STRIPS + 1) * P.RAIL_H, P.ZONE_H, 100 * (P.STRIPS + 1) * P.RAIL_H / P.ZONE_H, P.STRIPS, P.WINDOW))
print("ripple +-9.4 to +-14.2 over a %.1f mm half-wave: seen square on the film's projected length is the chord; nothing of the wave shows but shading" % P.SPAN)
print("node operations to load the door: %d strips x %d nodes = %d lift-swing-drops, each into a notch %.1f mm long" % (P.STRIPS, P.SPANS - 1, P.STRIPS * (P.SPANS - 1), P.GAP))
print("picture margin: with a 56.0 picture centred the rail above clears it by %.2f mm on the widest film; a 57 mm gate or 0.6 mm off centre puts picture behind the rail" % ((P.FILM_W[1] - P.PICTURE) / 2 - (P.FILM_W[1] - P.LOWER - P.WINDOW)))
print("lift needed %.1f; narrowest film is held by %.2f mm at the top: a %.2f mm rise of the strip (or sag of a rail) frees its foot" % (P.LIFT, P.FILM_W[0] - P.LOWER - P.WINDOW, P.LOWER))
# the lattice out of plane: 3 mm blades with a 3.6 x 6 rib that stops 10 mm short of each segment end
I0 = P.RAIL_H * P.BLADE ** 3 / 12
rw, rh = P.RIB[1] - P.RIB[0], P.RIB[2]
A1, A2 = P.RAIL_H * P.BLADE, rw * rh
zb = A2 * (P.BLADE / 2 + rh / 2) / (A1 + A2)
I1 = I0 + A1 * zb ** 2 + rw * rh ** 3 / 12 + A2 * (P.BLADE / 2 + rh / 2 - zb) ** 2
print("one rail out of plane: ribbed section I = %.0f mm4, bare blade at each joint I = %.0f mm4 (the rib stops 10 mm short of the ends; the joint itself is a press key with %.2f clearance)" % (I1, I0, P.FIT))
print("  a 0.5 N touch at mid-span of a 742 mm rail held only at its ends: %.1f mm if it were one ribbed piece (E 3000), %.0f mm if bare blade; the real jointed rail lies between and hinges at three keys"
      % (0.5 * P.CHORD ** 3 / (48 * 3000 * I1), 0.5 * P.CHORD ** 3 / (48 * 3000 * I0)))
print("posts: %.1f x %.1f mm section, %.1f long, %d of them" % (P.POST_W, P.BLADE, P.WINDOW + P.HEAD, 5 * P.STRIPS))
# film's own lengthwise curl against the ripple
for R0 in (30.0, 60.0, 120.0):
    print("if a strip keeps a curl of radius %.0f mm, the ripple's own radius is %.0f to %.0f mm: curl/ripple curvature ratio %.2f to %.2f (the equal alternating waves assume 0)" % (R0, 28.5, 38.8, 28.5 / R0, 38.8 / R0))
