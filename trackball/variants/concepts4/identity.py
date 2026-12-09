import os, sys, json, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common4 import *

NAME = sys.argv[1]
BASE = ROOT + "/variants/concepts3/vite-m3/vite-m3"
stem = "%s/%s/%s" % (OUT, NAME, NAME)
plinth = json.load(open("%s/%s/facts.json" % (OUT, NAME)))["form"]["plinth"]


def outer(section):
    filled = CrossSection()
    for polygon in section.to_polygons():
        if signed_area(np.asarray(polygon)) > 100:
            filled += CrossSection([polygon])
    return filled


key, base_key = load(stem + "-key-only.stl"), load(BASE + "-key-only.stl")
print("%s | key and webs against the base file: only in mine %.4f mm3 | only in base %.4f mm3 | shared %.1f mm3" % (NAME, (key - base_key).volume(), (base_key - key).volume(), (key ^ base_key).volume()))
bottom, base_bottom, base_top, top = load(stem + "-bottom.stl"), load(BASE + "-bottom.stl"), load(BASE + "-top.stl"), load(stem + "-top.stl")
base_outline = outer(base_top.slice(PARTING_Z + 0.05))
joint_outline = outer(top.slice(PARTING_Z + 0.05)).offset(-plinth, JoinType.Round, 2.0, 64)
foot_outline = outer(bottom.slice(DESK_Z + 2.0))
wall_line = joint_outline.offset(-3.0, JoinType.Round, 2.0, 64) ^ foot_outline.offset(-3.0, JoinType.Round, 2.0, 64) ^ base_outline.offset(-2.6, JoinType.Round, 2.0, 64)
region = Manifold.extrude(wall_line, PARTING_Z - DESK_Z - 1.03).translate([0, 0, DESK_Z + 1.02])
extra, missing = (bottom ^ region) - base_bottom, (base_bottom ^ region) - bottom
print("   outline areas: base %.0f mm2 | mine at the joint %.0f | my foot %.0f | compared region %.0f" % (base_outline.area(), joint_outline.area(), foot_outline.area(), wall_line.area()))
print("   bottom, everything 3.0 mm or more inside my wall (at the joint and at the foot), from 1.02 mm above the desk to the joint: only in mine %.4f mm3 | only in base %.4f mm3" % (extra.volume(), missing.volume()))
for label, solid in (("only in mine", extra), ("only in base", missing)):
    for piece in sorted(solid.decompose(), key=lambda piece: -piece.volume())[:4]:
        if piece.volume() > 0.01:
            print("     %s: %.3f mm3 inside %s" % (label, piece.volume(), np.round(piece.bounding_box(), 1).tolist()))
pocket = biggest((Manifold.extrude(base_outline.offset(-2.6, JoinType.Round, 2.0, 64), 3.4).translate([0, 0, PARTING_Z - 3.4]) ^ on_board(box(-27.0, 27.0, -32.0, 26.0, -30.0, 30.0), clock(9), 0.0)) - base_bottom)
my_pocket = biggest((Manifold.extrude(joint_outline.offset(-1.0, JoinType.Round, 2.0, 64), 3.4).translate([0, 0, PARTING_Z - 3.4]) ^ on_board(box(-27.0, 27.0, -32.0, 26.0, -30.0, 30.0), clock(9), 0.0)) - bottom)
outside = box(-80, 80, -80, 80, PARTING_Z - 3.4, PARTING_Z) - Manifold.extrude(joint_outline, 3.4).translate([0, 0, PARTING_Z - 3.4])
print("   board pocket (largest hollow in the top 3.4 mm, cable channel beyond 26 mm left out): base %.3f mm3 %s | mine %.3f mm3 | only in mine %.4f | only in base %.4f | thinnest wall from the pocket to the outside of my bottom %.1f mm" % (pocket.volume(), np.round(pocket.bounding_box(), 1).tolist(), my_pocket.volume(), (my_pocket - pocket).volume(), (pocket - my_pocket).volume(), pocket.min_gap(outside, 30.0)))
core_zone = box(-24.0, 26.0, -40.0, 40.0, PARTING_Z - 3.4, PARTING_Z - 0.25)
core, my_core = (Manifold.extrude(base_outline.offset(-2.6, JoinType.Round, 2.0, 64), 10.0).translate([0, 0, PARTING_Z - 5.0]) ^ core_zone) - base_bottom, (Manifold.extrude(joint_outline.offset(-0.5, JoinType.Round, 2.0, 64), 10.0).translate([0, 0, PARTING_Z - 5.0]) ^ core_zone) - bottom
print("   board pocket proper (hollows 0.25 to 3.4 mm under the joint, between the key recess and 26 mm toward the cable): base %.3f mm3 inside %s | mine %.3f mm3 | only in mine %.4f | only in base %.4f | thinnest wall between it and the outside of my bottom %.1f mm" % (core.volume(), np.round(core.bounding_box(), 1).tolist(), my_core.volume(), (my_core - core).volume(), (core - my_core).volume(), core.min_gap(outside, 30.0)))
base_clip = Manifold.extrude(base_outline.offset(-2.6, JoinType.Round, 2.0, 64), 10.0).translate([0, 0, PARTING_Z - 5.0]) ^ core_zone
my_clip = Manifold.extrude(joint_outline.offset(-0.5, JoinType.Round, 2.0, 64), 10.0).translate([0, 0, PARTING_Z - 5.0]) ^ core_zone
shared_clip = base_clip ^ my_clip
base_hollow, my_hollow = shared_clip - base_bottom, shared_clip - bottom
lost = core - my_clip
print("   board pocket, same clip for both (base wall line and my joint line less 0.5): base hollow %.3f mm3 | mine %.3f mm3 | only in mine %.4f | only in base %.4f | base pocket lying outside my joint line %.4f mm3 %s" % (base_hollow.volume(), my_hollow.volume(), (my_hollow - base_hollow).volume(), (base_hollow - my_hollow).volume(), lost.volume(), np.round(lost.bounding_box(), 1).tolist() if lost.volume() > 0.001 else ""))
for label, part in (("only in base", base_hollow - my_hollow), ("only in mine", my_hollow - base_hollow)):
    for piece in part.decompose():
        if piece.volume() > 0.5:
            print("      %s: %.2f mm3 at %s" % (label, piece.volume(), np.round(piece.bounding_box(), 1).tolist()))
closed_outline = joint_outline.offset(8.0, JoinType.Round, 2.0, 64).offset(-8.0, JoinType.Round, 2.0, 64)
closed_clip = Manifold.extrude(closed_outline.offset(-1.5, JoinType.Round, 2.0, 64), 10.0).translate([0, 0, PARTING_Z - 5.0]) ^ core_zone
both_clip = base_clip ^ closed_clip
base_hollow, my_hollow = both_clip - base_bottom, both_clip - bottom
lost = core - closed_clip
print("   BOARD POCKET, final measure (same clip for both: base wall line, and my joint outline with notches under 16 mm closed, 1.5 mm in): base hollow %.3f mm3 | mine %.3f mm3 | only in mine %.4f | only in base %.4f | base pocket lying within 1.5 mm of my outside or beyond %.4f mm3 %s | joint outline area %.0f, closed %.0f mm2" % (base_hollow.volume(), my_hollow.volume(), (my_hollow - base_hollow).volume(), (base_hollow - my_hollow).volume(), lost.volume(), np.round(lost.bounding_box(), 1).tolist() if lost.volume() > 0.001 else "", joint_outline.area(), closed_outline.area()))
for wall in (1.3, 2.0, 2.6):
    print("      base pocket closer than %.1f mm to my closed joint outline: %.3f mm3" % (wall, (core - Manifold.extrude(closed_outline.offset(-wall, JoinType.Round, 2.0, 64), 10.0).translate([0, 0, PARTING_Z - 5.0])).volume()))
under_pocket = CrossSection([max((np.asarray(polygon) for polygon in bottom.slice(PARTING_Z - 4.4).to_polygons()), key=lambda polygon: np.ptp(polygon[:, 0]) * np.ptp(polygon[:, 1]))])
print("   BOARD POCKET against the real bottom wall (outer contour of my bottom 4.4 mm under the joint, area %.0f mm2, base %.0f):" % (under_pocket.area(), base_outline.area()))
for wall in (1.3, 2.0, 2.6):
    clip = base_clip ^ Manifold.extrude(under_pocket.offset(-wall, JoinType.Round, 2.0, 64), 10.0).translate([0, 0, PARTING_Z - 5.0])
    base_hollow, my_hollow = clip - base_bottom, clip - bottom
    print("      clip %.1f mm inside my wall: base hollow %.3f | mine %.3f | only in mine %.4f | only in base %.4f | base pocket outside this clip %.4f mm3" % (wall, base_hollow.volume(), my_hollow.volume(), (my_hollow - base_hollow).volume(), (base_hollow - my_hollow).volume(), (core - clip).volume()))
