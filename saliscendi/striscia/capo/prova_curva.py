"""Lead's probe of curva/ (Tortile). Imports the engineer's module; writes nothing."""
import os, sys, io, contextlib
sys.dont_write_bytecode = True      # python -I ignores PYTHONDONTWRITEBYTECODE
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "curva"))
import curva as C

print("=== the engineer's own checks, re-run (no export) ===")
C.checks({"culla": C.cradle(), "rocchetto": C.spool()})

print("\n=== lead's independent figures ===")
tau = np.radians(C.TWIST) / C.SPAN
w = C.FILM_W
edge = np.sqrt(1 + (tau * w / 2) ** 2) - 1
print("helicoid, closed form: twist rate %.5f rad/mm; edge longer than axis by %.3f %% (script, with the 7.25 offset: 0.84)" % (tau, 100 * edge))
t = C.FILM_T
print("centre-line compression if helicoid and no pull: %.3f %%; plate-buckling strain scale (t/w)^2*pi^2/3 = %.5f %% -> ratio %.0fx"
      % (100 * tau ** 2 * w ** 2 / 24, 100 * (t / w) ** 2 * np.pi ** 2 / 3, (tau ** 2 * w ** 2 / 24) / ((t / w) ** 2 * np.pi ** 2 / 3)))
print("ridge radius scale if it facets, t^(1/3) w^(2/3): %.1f mm (order of magnitude only)" % (t ** (1 / 3) * w ** (2 / 3)))

ss = C.strips()
ys = np.arange(C.Y_BOTTOM, C.Y_TOP, 1.0)
cover = np.zeros((len(ys), 7620), bool)          # 0.1 mm columns across the zone
seen_w = []
for s in ss:
    g = C.ribbon(s, step=1.0, across=2)
    g = g[: len(ys)]
    lo, hi = g[:, :, 0].min(axis=1), g[:, :, 0].max(axis=1)
    seen_w.append(hi - lo)
    for i, (a, b) in enumerate(zip(lo, hi)):
        cover[i, max(0, int(a * 10)): min(7620, int(b * 10))] = True
seen_w = np.array(seen_w)
print("square on, between the cores: film covers %.1f %% of the 762 mm width, bare daylight %.1f %%" % (100 * cover.mean(), 100 * (1 - cover.mean())))
for i in (0, 1, 4):
    f = seen_w[i] / w
    print("strip %d: mean projected width %.0f %% of the strip; %.0f %% of its length seen under half width, %.0f %% under a quarter"
          % (i + 1, 100 * f.mean(), 100 * (f < 0.5).mean(), 100 * (f < 0.25).mean()))
inner = seen_w[1:8] / w
print("inner seven: %.0f %% of length under half width = %.1f frames of 12" % (100 * (inner < 0.5).mean(), 12 * (inner < 0.5).mean()))

# would a guard fin fit between strips? plane midway between neighbours, 5.2 thick
worst = 1e9
for s in ss:
    g = C.ribbon(s, step=1.0, across=9)
    worst = min(worst, (C.PITCH / 2 - 2.6) - np.abs(g[:, :, 0] - s["x"]).max())
print("film to a 5.2 mm fin standing midway between strips: nearest %.1f mm (ideal helicoid, no slack)" % worst)
zmax = max(np.abs(C.ribbon(s, step=1.0)[:, :, 2]).max() for s in ss)
print("film reaches |z| = %.1f; a fin that hides it with 3 mm to spare is %.0f mm deep (frame 38)" % (zmax, 2 * (zmax + 3)))
# where could a horizontal tie cross a twisted bay without meeting film? film z-range against height, strip 5
g = C.ribbon(ss[4], step=1.0, across=9)
for y in (20, 40, 60, 100, 150):
    row = g[np.argmin(np.abs(g[:, 0, 1] - (C.Y_BOTTOM + y)))]
    print("  strip 5, %3d mm above the lower core tangent: film z from %.1f to %.1f" % (y, row[:, 2].min(), row[:, 2].max()))

hexa = np.sqrt(3) / 2 * C.HEX ** 2
print("spool neck: 7 mm hexagon, %.0f mm2, layer lines across it, %.1f mm long, carrying a %.0f mm column" % (hexa, C.JOURNAL, C.spool().bounding_box()[5]))
print("slit: %.1f wide, tip radius %.1f mm (a 120 spool core is about 5.9); lip outside the slit at its root about %.1f mm"
      % (C.SLIT, C.CORE_R - C.SLIT_DEEP, C.SLIT_DEEP - C.SLIT / 2))
print("pieces: %d cradles + %d spools, %d screws; turns of leader on the film itself: up to %.2f" % (2 * C.STRIPS, 2 * C.STRIPS, 4 * C.STRIPS, (850 - C.SPAN - 2 * C.slit_length()) / 2 / (2 * np.pi * 7.15)))

print("\n=== slack, humidity, and the fins the lead proposes ===")
L0 = C.SPAN
belly = lambda extra: np.sqrt(3 * L0 * extra / 8)          # shallow arc: extra length = 8 a^2 / (3 L)
for extra in (0.1, 0.5, 1.0, 3.0):
    print("a strip %.1f mm longer than the distance between its cores can belly %.1f mm sideways at mid-height (flat strip; the twist takes up to 2 mm first)" % (extra, belly(extra)))
print("humidity: 0.3 %% of %.0f mm (the figure presa.py assumes) is %.1f mm: fixed cores swing between that much slack and that much pull" % (L0, 0.003 * L0))
print("slack that keeps the belly under the 7.7 mm to a mid-way fin: %.2f mm" % (8 * 7.7 ** 2 / (3 * L0)))
print("a spool weighs at most %.0f g solid: hung free on the film it pulls about %.2f N" % (13, 0.013 * 9.81))
fins = C.STRIPS - 1
print("fins between strips: %d, at x = %s from the left stile (nearest stile %.0f mm; brief keeps proud parts 60 mm off)" % (fins, [round(ss[i]["x"] + C.PITCH / 2) for i in range(fins)], ss[0]["x"] + C.PITCH / 2))
gap = C.PITCH / 2 - 2.6 - C.FILM_E
print("with fins 69 deep: at a waist the open gap each side of the edge-on film is about %.0f mm, so no straight line passes more than %.0f degrees off square (38 deep: %.0f)"
      % (gap, np.degrees(np.arctan(gap / 69)), np.degrees(np.arctan(gap / 38))))
