import os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common3 import *

NAME = sys.argv[1]
top = load("%s/%s/%s-top.stl" % (OUT, NAME, NAME))
piece = top ^ box(-34.5, -13.5, -19.2, 19.2, PARTING_Z, PARTING_Z + 17.4)
bodies = sorted(piece.decompose(), key=lambda body: -body.volume())
print("test piece bodies:", [round(body.volume(), 1) for body in bodies], "| footprint %.1f x %.1f mm, %.1f tall | %.1f cm3" % (piece.bounding_box()[3] - piece.bounding_box()[0], piece.bounding_box()[4] - piece.bounding_box()[1], piece.bounding_box()[5] - piece.bounding_box()[2], piece.volume() / 1000))
save(piece, "%s/%s/%s-test-piece.stl" % (OUT, NAME, NAME))
