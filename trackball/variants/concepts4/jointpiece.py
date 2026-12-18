"""Cut the 3 o'clock end out of a built top and bottom: a small pair for trying the lip, the seam and two clamp screws.

Run: python3 -I jointpiece.py trifoglio
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common4 import *

NAME = sys.argv[1]
CUT_X, HALF_WIDTH = 21.0, 20.0          # keeps everything beyond CUT_X, this far either side of the cable

folder = OUT + "/" + NAME
piece = box(CUT_X, BIG, -HALF_WIDTH, HALF_WIDTH, -BIG, BIG)
for part in ("top", "bottom"):
    save(biggest(load("%s/%s-%s.stl" % (folder, NAME, part)) ^ piece), "%s/%s-joint-test-%s.stl" % (folder, NAME, part))
