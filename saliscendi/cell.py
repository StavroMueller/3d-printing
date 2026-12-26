"""One cell of Saliscendi: every dimension of the slide and the opening that holds it, in one place.

A cell is drawn as you face the door: x to the right, y up from the tile's bottom edge, z back from the front face.
The front face prints on the bed, so z is also the print height. Units are mm.
"""
# --- What goes in -------------------------------------------------------------------------------
MOUNT = 70.3          # slide mount, square, measured by the owner
MOUNT_T = 2.9         # its thickness, measured by the owner
WINDOW = 54.0         # its picture window: ESTIMATE, not measured
MASK_T = 1.6          # the loose printed mask in front of the mount
STACK = MASK_T + MOUNT_T

# --- The lattice --------------------------------------------------------------------------------
PITCH = 76.0
DEPTH = 20.0          # front to back: the rod's rib sets it
LIP = 3.0             # thickness of the front bars that hold the stack in
GROOVE = 5.2          # front-to-back room behind the bars: the 4.5 stack plus 0.7 to swing (swing.py)
LEDGE_Z = LIP + GROOVE
SIDE_GAP = 0.35       # clearance each side of the mount
BACK_STOP = LEDGE_Z + SIDE_GAP   # where the side flares stop the stack going back
OPEN_W = MOUNT + 2 * SIDE_GAP

SEAT = 3.0            # the web a slide stands on; its underside is the roof of the cell below
SEAM_Y = SEAT / 2     # tiles meet in the middle of the web, so every edge prints on solid plastic
LIP_UP = 2.0          # how far the lower bar stands up in front of the slide
CATCH = 2.0           # how far the upper bar hangs down in front of a seated slide
BEVEL = 1.0           # 45 degree nose on every front edge

REAR_BEVEL = 1.0      # the rear face is seen too: its openings get the same 45 degree edge
REAR_X, REAR_Y = 66.0, 61.0   # clear opening at the back, centred on the slide: what is left is the upright and level ribs
REAR_Y0 = SEAT + (MOUNT - REAR_Y) / 2
REAR_Y1 = REAR_Y0 + REAR_Y
ROD_Z = 14.8          # rod centre behind the front face, in the level rib


def section_yz():
    """The opening cut on a vertical plane, as (y, z) points. Every slope is 45 degrees so nothing needs support."""
    low, high = SEAT + LIP_UP, SEAT + MOUNT - CATCH
    return [(low - BEVEL, 0), (low, BEVEL), (low, LIP), (SEAT, LIP), (SEAT, LEDGE_Z),
            (REAR_Y0, LEDGE_Z + REAR_Y0 - SEAT), (REAR_Y0, DEPTH - REAR_BEVEL), (REAR_Y0 - REAR_BEVEL, DEPTH), (REAR_Y1 + REAR_BEVEL, DEPTH), (REAR_Y1, DEPTH - REAR_BEVEL),
            (REAR_Y1, LEDGE_Z + PITCH - REAR_Y1), (PITCH, LEDGE_Z), (PITCH, LIP),
            (high + BEVEL, LIP), (high, LIP - BEVEL), (high, BEVEL), (high + BEVEL, 0)]


def section_xz():
    """The opening cut on a horizontal plane, as (x, z) points. The sides have no lips, so two thumbs reach the slide."""
    mid, w, r = PITCH / 2, OPEN_W / 2, REAR_X / 2
    right = [(w + BEVEL / 2, 0), (w, BEVEL / 2), (w, LEDGE_Z), (r, LEDGE_Z + w - r), (r, DEPTH - REAR_BEVEL), (r + REAR_BEVEL, DEPTH)]
    return [(mid + x, z) for x, z in right] + [(mid - x, z) for x, z in reversed(right)]
