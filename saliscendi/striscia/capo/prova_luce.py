"""Lead's probe of luce/ (Persiana). Imports the engineer's module; writes nothing."""
import os, sys
sys.dont_write_bytecode = True      # python -I ignores PYTHONDONTWRITEBYTECODE
import numpy as np
from scipy.integrate import quad
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "luce"))
import luce as L
from luce import kit
from manifold3d import CrossSection

print("=== the engineer's own checks, re-run (no export) ===")
kinds, fins, heads, tubes, rods = L.assemble()
parts = {"lama-piede-a": (kinds[0, 1], 7), "lama-piede-b": (kinds[0, -1], 6), "lama-mezzo": (kinds[1, 1], 26), "lama-testa-a": (kinds[3, 1], 7),
         "lama-testa-b": (kinds[3, -1], 6), "testata": (L.header(), 12), "distanziale": (L.tube(), 36)}
vol = 0
for name, (solid, count) in parts.items():
    b = solid.bounding_box()
    f = kit.check_part("luce-" + name, solid.translate([-(b[0] + b[3]) / 2, -(b[1] + b[4]) / 2, -b[2]]), "PETG"); vol += f["solid_cm3"] * count
print("pieces %d, %.0f cm3 solid" % (sum(c for _, c in parts.values()), vol))
L.check_flip(kinds)
L.check_lengths()
L.check_clashes(fins, heads, tubes, rods)
L.check_no_bare_light()

print("\n=== lead's independent figures ===")
A, S = L.AMP, L.SEG
wave_len = quad(lambda y: np.sqrt(1 + (A * np.pi / S * np.cos(np.pi * y / S)) ** 2), 0, L.CREST, limit=200)[0]
print("track, rail to turn, by quadrature: %.2f mm (script %.1f); smallest radius of the wave S^2/(pi^2 A) = %.1f mm; steepest tilt %.1f deg"
      % (wave_len + L.TURN_Y - L.CREST, L.TO_TURN, S ** 2 / (np.pi ** 2 * A), np.degrees(np.arctan(A * np.pi / S))))
print("the wave uses %.2f mm of surplus over its %.1f mm height: the curve absorbs none of the film's length; the U-turn does" % (wave_len - L.CREST, L.CREST))
for length in (790, 820, 850):
    past = length - L.TO_TURN
    print("strip %d: %.1f mm of its top end is in or past the R %.1f turn; everything above y = %.0f (%.1f mm of strip) is behind the header block"
          % (length, past, L.TURN_R, L.HEAD_FROM, past))
print("  12 frames of 56 with 2 to 8 mm gaps run 694 to 760 mm: an 850 strip has 90 to 156 mm of blank shared by its two ends, an 820 strip 60 to 126.")
print("  So a picture reaches the R 9.5 turn, and goes out of sight, whenever the upper blank end is shorter than the figure above.")

# thin web where the grooves on a fin's two faces overlap, per segment
web = L.FIN - 2 * L.GROOVE_DEEP
for k, name in ((0, "piede"), (1, "mezzo"), (2, "mezzo (2)"), (3, "testa")):
    both = L.track_region(1, k * L.SEG) ^ L.track_region(-1, k * L.SEG) ^ CrossSection.square([L.SEG, L.DEEP])
    polys = both.to_polygons()
    print("fin segment %-9s: %.2f mm web over %5.1f mm2 in %d patches; largest patch %.1f mm2" % (name, web, both.area(), len(polys), max([abs(CrossSection([p]).area()) for p in polys], default=0)))
one = (L.track_region(1, 0) ^ CrossSection.square([L.SEG * 4, L.DEEP])).area()
print("groove floor (%.2f mm left under ONE groove, %.1f mm wide) runs the whole fin: %.0f mm2 per face" % (L.FIN - L.GROOVE_DEEP, L.GROOVE_WIDE, one))
print("fin section for bending across the door: %.1f thick; at a groove %.2f; tongue %.1f x %.1f x %.1f at each joint" % (L.FIN, L.FIN - L.GROOVE_DEEP, *L.TONGUE))

# what stands behind a picture after all
bars = 3 * L.TUBE_OD
print("square on: dowel tubes %.0f mm dia cross every strip at y = %s -> %.0f mm of each strip has a bar %.0f mm behind or before it (%.1f %% of %.0f)"
      % (L.TUBE_OD, [round(y, 1) for y in L.ROD_Y[:3]], bars, A, 100 * bars / L.TURN_Y, L.TURN_Y))
print("square on: fins %.1f of every %.2f mm (%.1f %%); header band %.1f mm of %.1f (%.1f %%)" % (L.FIN, L.PITCH, 100 * L.FIN / L.PITCH, L.ZONE_TALL - L.HEAD_FROM, L.ZONE_TALL, 100 * (L.ZONE_TALL - L.HEAD_FROM) / L.ZONE_TALL))
play = L.BOTTOMS - L.FILM_WIDE[0]
print("picture against the fin: clear %.2f, picture 56 -> %.2f mm each side centred; narrowest film hard over: %.2f mm on one side" % (L.CLEAR, (L.CLEAR - 56) / 2, (L.CLEAR - 56) / 2 - play / 2))
print("stack across the door: 13 fins + 12 header blocks/tubes = 25 printed faces in series must total %.1f mm; engagement to lose on the narrowest film: %.2f mm in a bay"
      % (L.ZONE_WIDE, L.FILM_WIDE[0] - L.CLEAR - L.GROOVE_DEEP))

# pushing: can the film carry the push without buckling between its two grooves?
E, t, b = 4000.0, 0.13, L.CLEAR
weight = 0.85 * 0.0617 * t * 1e-3 * 1300 * 9.81
plate = 4 * np.pi ** 2 * E / (12 * (1 - 0.35 ** 2)) * (t / b) ** 2 * b * t
EI = E * 61.0 * t ** 3 / 12
angle = 2 * 4 * np.arctan(A * np.pi / S) + 1.0          # eight swings of the wave plus about a radian in the branch
print("push estimate (lead's, E 4000, 0.13 thick, friction 0.3; NOT a test): strip weighs %.3f N; turning through %.1f rad of groove multiplies the push by %.1f;"
      % (weight, angle, np.exp(0.3 * angle)))
print("  bending the head into the R %.1f turn takes about EI/(2R^2) = %.2f N more, times %.1f for the half-turn's friction; the film panel between its grooves buckles at about %.2f N"
      % (L.TURN_R, EI / (2 * L.TURN_R ** 2), np.exp(0.3 * np.pi), plate))
print("bed: longest part %.1f mm on a 220 mm bed (brief: about 200)" % max(s.bounding_box()[3] - s.bounding_box()[0] for s, _ in parts.values()))
